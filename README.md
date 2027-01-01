# yt-media-render-studio

Free and open-source faceless video rendering studio for long-form YouTube documentaries.

## Stack (100% Free / Open Source)
- **Voiceover:** `edge-tts` (natural neural English voices)
- **Visuals & Charts:** `Pillow` + `Matplotlib` (1920×1080 dark documentary slides, comparison cards, stat callouts, bar charts)
- **Optional B-Roll:** Pexels API photo backgrounds (when `PEXELS_API_KEY` is set)
- **Assembly:** `FFmpeg` (1080p H.264/AAC MP4 + `captions.srt` + automatic chapter timestamps)
- **Thumbnail:** High-contrast 1280×720 PNG generator

## Usage
```bash
sudo apt-get install -y ffmpeg fonts-dejavu-core
pip install -r requirements.txt
python3 -m media_studio.renderer \
  --episode path/to/episode.json \
  --output-dir output/
```
