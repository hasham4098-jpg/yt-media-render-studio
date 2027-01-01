"""Documentary-grade 1080p visuals and 720p thumbnail generator (Pillow + Matplotlib)."""

from __future__ import annotations

import io
import os
import textwrap
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1920, 1080
THUMB_W, THUMB_H = 1280, 720

BG_DARK = (11, 18, 32)
BG_CARD = (20, 32, 54)
ACCENT_GOLD = (218, 175, 76)
ACCENT_TEAL = (45, 186, 152)
TEXT_LIGHT = (244, 246, 250)
TEXT_MUTED = (166, 180, 204)
BORDER_SUBTLE = (46, 66, 98)


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _try_fetch_pexels_background(query: str) -> Image.Image | None:
    """Optionally pull a landscape stock photo from Pexels if PEXELS_API_KEY is set."""
    api_key = os.getenv("PEXELS_API_KEY", "").strip()
    if not api_key or not query:
        return None
    try:
        import requests

        resp = requests.get(
            "https://api.pexels.com/v1/search",
            headers={"Authorization": api_key},
            params={"query": query, "orientation": "landscape", "per_page": 1},
            timeout=15,
        )
        resp.raise_for_status()
        photos = resp.json().get("photos") or []
        if not photos:
            return None
        img_url = photos[0]["src"].get("large2x") or photos[0]["src"].get("large")
        if not img_url:
            return None
        img_resp = requests.get(img_url, timeout=20)
        img_resp.raise_for_status()
        bg = Image.open(io.BytesIO(img_resp.content)).convert("RGB")
        bg = bg.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        # Apply dark navy overlay for crisp readability
        overlay = Image.new("RGBA", (WIDTH, HEIGHT), (11, 18, 32, 200))
        return Image.alpha_composite(bg.convert("RGBA"), overlay).convert("RGB")
    except Exception:  # noqa: BLE001
        return None


def _base_canvas(query: str = "") -> Image.Image:
    bg = _try_fetch_pexels_background(query)
    if bg is not None:
        return bg
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_DARK)
    draw = ImageDraw.Draw(img)
    # Subtle top gradient band & gold bar
    for y in range(0, 260, 4):
        shade = int(11 + (260 - y) * 0.05)
        draw.rectangle([0, y, WIDTH, y + 4], fill=(shade, shade + 10, shade + 28))
    draw.rectangle([0, 0, WIDTH, 8], fill=ACCENT_GOLD)
    draw.rectangle([0, HEIGHT - 6, WIDTH, HEIGHT], fill=ACCENT_TEAL)
    return img


def _render_chart_image(labels: list[str], values: list[float]) -> Image.Image:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(11.5, 5.2), dpi=140)
    fig.patch.set_facecolor("#142036")
    ax.set_facecolor("#142036")

    colors = ["#2dba98", "#3b9ec4", "#d9a74a", "#e8c56b"]
    bar_colors = [colors[i % len(colors)] for i in range(len(labels))]
    bars = ax.bar(labels, values, color=bar_colors, width=0.56, edgecolor="none")

    for bar, val in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(values) * 0.03,
            f"{val:g}",
            ha="center",
            va="bottom",
            color="#f4f6fa",
            fontsize=15,
            fontweight="bold",
        )

    ax.tick_params(axis="x", colors="#f4f6fa", labelsize=14)
    ax.tick_params(axis="y", colors="#a6b4cc", labelsize=12)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#2e4262")
    ax.spines["bottom"].set_color("#2e4262")
    ax.grid(axis="y", linestyle="--", alpha=0.25, color="#a6b4cc")
    ax.set_ylim(0, max(values) * 1.22 if values else 10)

    buf = io.BytesIO()
    plt.tight_layout(pad=1.6)
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def render_scene_frame(
    scene: dict[str, Any],
    out_path: Path,
    channel_name: str = "Wealth & Wisdom Global",
) -> Path:
    """Render a crisp 1920x1080 PNG slide for a documentary scene."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = _base_canvas(str(scene.get("pexels_query", "")))
    draw = ImageDraw.Draw(img)

    font_tag = _load_font(28, bold=True)
    font_title = _load_font(66, bold=True)
    font_sub = _load_font(36, bold=False)
    font_body = _load_font(38, bold=False)
    font_stat = _load_font(112, bold=True)
    font_small = _load_font(26, bold=False)

    chapter = str(scene.get("chapter", "DOCUMENTARY")).upper()
    heading = str(scene.get("heading", ""))
    vtype = str(scene.get("visual_type", "bullets")).lower()
    vdata = scene.get("visual_data") or {}

    # Header bar
    draw.text((110, 62), channel_name.upper(), font=font_small, fill=TEXT_MUTED)
    draw.text((110, 108), f"CHAPTER {scene.get('id', 1):02d}  •  {chapter}", font=font_tag, fill=ACCENT_GOLD)

    heading_lines = textwrap.wrap(heading, width=38)[:2]
    y = 175
    for line in heading_lines:
        draw.text((110, y), line, font=font_title, fill=TEXT_LIGHT)
        y += 80

    y += 30
    draw.line([(110, y), (WIDTH - 110, y)], fill=BORDER_SUBTLE, width=3)
    y += 50

    if vtype == "title":
        subtitle = str(vdata.get("subtitle") or "Global Business & Ethical Wealth Documentary")
        for line in textwrap.wrap(subtitle, width=52)[:3]:
            draw.text((110, y + 40), line, font=font_sub, fill=TEXT_MUTED)
            y += 54
        badge_val = str(vdata.get("stat_value") or "")
        if badge_val:
            draw.rounded_rectangle([110, y + 100, 760, y + 230], radius=18, fill=BG_CARD, outline=ACCENT_GOLD, width=3)
            draw.text((150, y + 124), str(vdata.get("stat_label", "FOCUS")).upper(), font=font_small, fill=ACCENT_GOLD)
            draw.text((150, y + 160), badge_val, font=_load_font(44, bold=True), fill=TEXT_LIGHT)

    elif vtype == "stat":
        stat_val = str(vdata.get("stat_value") or "KEY INSIGHT")
        stat_lbl = str(vdata.get("stat_label") or "DOCUMENTARY METRIC").upper()
        subtitle = str(vdata.get("subtitle") or "")
        draw.rounded_rectangle([110, y + 20, WIDTH - 110, HEIGHT - 190], radius=26, fill=BG_CARD, outline=ACCENT_TEAL, width=3)
        draw.text((180, y + 90), stat_lbl, font=font_tag, fill=ACCENT_TEAL)
        draw.text((180, y + 165), stat_val, font=font_stat, fill=ACCENT_GOLD)
        sub_y = y + 325
        for line in textwrap.wrap(subtitle, width=52)[:3]:
            draw.text((180, sub_y), line, font=font_sub, fill=TEXT_LIGHT)
            sub_y += 54

    elif vtype == "chart":
        labels = [str(x) for x in (vdata.get("labels") or ["P1", "P2", "P3", "P4"])][:6]
        raw_vals = vdata.get("values") or [20, 45, 70, 95]
        values = [float(v) for v in raw_vals[: len(labels)]]
        chart_img = _render_chart_image(labels, values)
        chart_img = chart_img.resize((WIDTH - 260, 560), Image.Resampling.LANCZOS)
        img.paste(chart_img, (130, y + 10))

    elif vtype == "comparison":
        items = [str(b) for b in (vdata.get("bullets") or [])][:2]
        if len(items) < 2:
            items = [
                "Debt-Heavy Model: Higher fragility during recessions.",
                "Ethical Real-Asset Model: Resilient cash flow and aligned trust.",
            ]
        card_w = (WIDTH - 280) // 2
        for idx, text in enumerate(items):
            x0 = 110 + idx * (card_w + 60)
            outline = (224, 108, 117) if idx == 0 else ACCENT_TEAL
            tag = "MODEL A" if idx == 0 else "MODEL B"
            draw.rounded_rectangle([x0, y + 30, x0 + card_w, HEIGHT - 200], radius=22, fill=BG_CARD, outline=outline, width=4)
            draw.text((x0 + 48, y + 80), tag, font=font_tag, fill=outline)
            ty = y + 150
            for line in textwrap.wrap(text, width=28)[:7]:
                draw.text((x0 + 48, ty), line, font=font_body, fill=TEXT_LIGHT)
                ty += 56

    else:
        bullets = [str(b) for b in (vdata.get("bullets") or [])][:4]
        if not bullets:
            bullets = textwrap.wrap(str(scene.get("narration", "")), width=56)[:4]
        by = y + 25
        for item in bullets:
            draw.rounded_rectangle([110, by, WIDTH - 110, by + 118], radius=16, fill=BG_CARD, outline=BORDER_SUBTLE, width=2)
            draw.rectangle([110, by, 126, by + 118], fill=ACCENT_GOLD)
            wrapped = textwrap.wrap(item, width=62)[:2]
            ty = by + (36 if len(wrapped) == 1 else 20)
            for line in wrapped:
                draw.text((160, ty), line, font=font_body, fill=TEXT_LIGHT)
                ty += 46
            by += 144

    # Footer
    draw.text(
        (110, HEIGHT - 66),
        "Educational Documentary  •  Global Economics & Ethical Wealth",
        font=font_small,
        fill=TEXT_MUTED,
    )
    img.save(out_path, format="PNG")
    return out_path


def render_thumbnail(
    headline: str,
    subtext: str,
    out_path: Path,
    channel_name: str = "Wealth & Wisdom Global",
) -> Path:
    """Render a bold, high-contrast 1280x720 YouTube thumbnail."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (THUMB_W, THUMB_H), (10, 16, 28))
    draw = ImageDraw.Draw(img)

    # Diagonal geometric highlight
    draw.polygon([(820, 0), (1280, 0), (1280, 720), (680, 720)], fill=(19, 44, 62))
    draw.rectangle([0, 0, THUMB_W, 14], fill=ACCENT_GOLD)
    draw.rectangle([0, THUMB_H - 14, THUMB_W, THUMB_H], fill=ACCENT_TEAL)

    # Minimal rising bar graphic on right side
    bars = [110, 185, 275, 390]
    bx = 845
    for i, bh in enumerate(bars):
        col = ACCENT_TEAL if i < 3 else ACCENT_GOLD
        draw.rounded_rectangle([bx, 560 - bh, bx + 78, 560], radius=10, fill=col)
        bx += 98

    font_big = _load_font(94, bold=True)
    font_sub = _load_font(42, bold=True)
    font_ch = _load_font(28, bold=False)

    draw.text((70, 70), channel_name.upper(), font=font_ch, fill=TEXT_MUTED)

    lines = textwrap.wrap(headline.upper(), width=14)[:3]
    ty = 175
    for line in lines:
        draw.text((70, ty), line, font=font_big, fill=TEXT_LIGHT)
        ty += 108

    if subtext:
        draw.rounded_rectangle([70, ty + 30, 620, ty + 108], radius=12, fill=ACCENT_GOLD)
        draw.text((98, ty + 46), subtext.upper()[:24], font=font_sub, fill=(11, 18, 32))

    img.save(out_path, format="PNG")
    return out_path
