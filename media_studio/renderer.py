"""End-to-end episode video renderer using edge-tts, Pillow, Matplotlib, and FFmpeg."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

from .tts import get_audio_duration, synthesize_narration
from .visuals import render_scene_frame, render_thumbnail


def _format_srt_time(seconds: float) -> str:
    ms = int(round((seconds - int(seconds)) * 1000))
    total = int(seconds)
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _format_chapter_time(seconds: float) -> str:
    total = int(seconds)
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hrs > 0:
        return f"{hrs:d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def _build_scene_clip(image_path: Path, audio_path: Path, out_clip: Path) -> Path:
    cmd = [
        "ffmpeg",
        "-y",
        "-loop",
        "1",
        "-i",
        str(image_path),
        "-i",
        str(audio_path),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-tune",
        "stillimage",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-pix_fmt",
        "yuv420p",
        "-shortest",
        str(out_clip),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return out_clip


def render_episode(
    episode_path: Path,
    output_dir: Path,
    voice: str = "en-US-AndrewMultilingualNeural",
    rate: str = "-2%",
) -> dict[str, Any]:
    """Render MP4 video, thumbnail PNG, SRT captions, and final SEO metadata JSON."""
    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    output_dir.mkdir(parents=True, exist_ok=True)
    work_dir = output_dir / "work"
    work_dir.mkdir(parents=True, exist_ok=True)

    channel_name = str(episode.get("channel_name", "Wealth & Wisdom Global"))
    scene_clips: list[Path] = []
    srt_entries: list[str] = []
    chapters: list[str] = []
    cursor = 0.0

    for scene in episode["scenes"]:
        sid = int(scene["id"])
        img_path = work_dir / f"scene_{sid:02d}.png"
        audio_path = work_dir / f"scene_{sid:02d}.mp3"
        clip_path = work_dir / f"scene_{sid:02d}.mp4"

        render_scene_frame(scene, img_path, channel_name=channel_name)
        synthesize_narration(scene["narration"], audio_path, voice=voice, rate=rate)
        duration = get_audio_duration(audio_path)

        _build_scene_clip(img_path, audio_path, clip_path)
        scene_clips.append(clip_path)

        chapters.append(f"{_format_chapter_time(cursor)} {scene['chapter']}")
        srt_entries.append(
            f"{sid}\n"
            f"{_format_srt_time(cursor)} --> {_format_srt_time(cursor + duration)}\n"
            f"{scene['narration']}\n"
        )
        cursor += duration

    concat_file = work_dir / "concat.txt"
    concat_file.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in scene_clips) + "\n",
        encoding="utf-8",
    )
    final_video = output_dir / "video.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(final_video),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )

    srt_path = output_dir / "captions.srt"
    srt_path.write_text("\n".join(srt_entries), encoding="utf-8")

    thumb_path = output_dir / "thumbnail.png"
    render_thumbnail(
        headline=str(episode.get("thumbnail_text", episode["title"])),
        subtext=str(episode.get("thumbnail_subtext", "DOCUMENTARY")),
        out_path=thumb_path,
        channel_name=channel_name,
    )

    chapters_block = "Chapters:\n" + "\n".join(chapters)
    desc = str(episode.get("description", ""))
    if "{CHAPTERS}" in desc:
        desc = desc.replace("{CHAPTERS}", chapters_block)
    else:
        desc = f"{desc}\n\n{chapters_block}"
    disclaimer = str(episode.get("disclaimer", "")).strip()
    if disclaimer and disclaimer not in desc:
        desc = f"{desc}\n\n{disclaimer}"

    metadata = {
        "title": episode["title"],
        "description": desc,
        "tags": episode.get("tags", []),
        "category_id": str(episode.get("category_id", "27")),
        "duration_seconds": round(cursor, 2),
        "video_path": str(final_video),
        "thumbnail_path": str(thumb_path),
        "captions_path": str(srt_path),
    }
    meta_path = output_dir / "metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a documentary episode JSON to 1080p MP4.")
    parser.add_argument("--episode", required=True, help="Input episode.json path")
    parser.add_argument("--output-dir", required=True, help="Output directory")
    parser.add_argument("--voice", default="en-US-AndrewMultilingualNeural", help="edge-tts voice")
    parser.add_argument("--rate", default="-2%", help="edge-tts speaking rate")
    args = parser.parse_args()

    meta = render_episode(
        episode_path=Path(args.episode),
        output_dir=Path(args.output_dir),
        voice=args.voice,
        rate=args.rate,
    )
    print(f"Rendered {meta['video_path']} ({meta['duration_seconds']}s)")


if __name__ == "__main__":
    main()
