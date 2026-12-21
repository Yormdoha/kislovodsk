#!/usr/bin/env python3
"""Create a 1200x630 Open Graph preview for the travel photo journal."""
from __future__ import annotations

import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "_config.yml"
OUTPUT = ROOT / "assets" / "images" / "og-trip.jpg"
W, H = 1200, 630
PAPER = (244, 239, 230)       # #f4efe6
INK = (35, 42, 38)            # #232a26
MUTED = (94, 103, 91)
ACCENT = (79, 107, 74)         # #4f6b4a
PINK = (201, 143, 179)         # #c98fb3


def config_value(key: str, default: str) -> str:
    text = CONFIG.read_text(encoding="utf-8-sig") if CONFIG.exists() else ""
    pattern = rf"^{re.escape(key)}:\s*(?:\"([^\"]*)\"|'([^']*)'|([^#\n]*))\s*(?:#.*)?$"
    match = re.search(pattern, text, re.MULTILINE)
    if not match:
        return default
    return next((part.strip() for part in match.groups() if part is not None), default)


def font(size: int, sans: bool = False):
    candidates = (
        [r"C:\Windows\Fonts\arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
        if sans else
        [r"C:\Windows\Fonts\georgia.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"]
    )
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def fit_text(draw, text: str, max_width: int, start_size: int, sans: bool = False):
    size = start_size
    selected = font(size, sans)
    while size > 28 and draw.textbbox((0, 0), text, font=selected)[2] > max_width:
        size -= 2
        selected = font(size, sans)
    return selected


def main() -> None:
    title = config_value("title", "Вдвоём по дороге")
    label = config_value("og_label", "ПУТЕВОЙ ДНЕВНИК")
    description = config_value("description", "Места, встречи и моменты, которые хочется сохранить.")
    cover_name = config_value("cover_photo", "photo-07.jpg")
    source = ROOT / "images" / "editorial" / "fulls" / cover_name

    canvas = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(canvas)
    image_left = 735
    if source.exists():
        with Image.open(source) as opened:
            photo = ImageOps.fit(opened.convert("RGB"), (W - image_left, H), method=Image.Resampling.LANCZOS, centering=(0.5, 0.42))
        canvas.paste(photo, (image_left, 0))
    else:
        draw.rectangle((image_left, 0, W, H), fill=(230, 229, 215))
        draw.ellipse((825, 130, 1130, 435), outline=(185, 178, 165), width=3)
        draw.line((850, 480, 1085, 215), fill=PINK, width=4)

    draw.text((76, 128), label, font=font(18, True), fill=ACCENT)
    title_font = fit_text(draw, title, 600, 68)
    draw.text((72, 218), title, font=title_font, fill=INK)
    draw.line((78, 333, 650, 333), fill=(185, 178, 165), width=2)

    # Wrap the short description into two lines without clipping.
    desc_font = font(22, True)
    words = description.split()
    lines, line = [], ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if draw.textbbox((0, 0), candidate, font=desc_font)[2] <= 590:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    for index, value in enumerate(lines[:3]):
        draw.text((78, 378 + index * 36), value, font=desc_font, fill=MUTED)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUTPUT, "JPEG", quality=92, optimize=True, progressive=True)
    old = ROOT / "assets" / "images" / "og-wedding.jpg"
    if old.exists():
        old.unlink()
    print(f"Готово: {OUTPUT} ({W} x {H} px), обложка: {cover_name}")


if __name__ == "__main__":
    main()
