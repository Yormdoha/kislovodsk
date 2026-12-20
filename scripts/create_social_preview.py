#!/usr/bin/env python3
"""Create a 1200x630 Open Graph preview using the template's current names/date."""
from pathlib import Path
import re
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "images" / "editorial" / "fulls" / "photo-01.jpg"
OUTPUT = ROOT / "assets" / "images" / "og-wedding.jpg"
CONFIG = ROOT / "_config.yml"
W, H = 1200, 630
PAPER = (247, 245, 239)
INK = (41, 39, 34)
MUTED = (107, 100, 90)
ACCENT = (135, 107, 83)


def config_value(key: str, default: str) -> str:
    text = CONFIG.read_text(encoding="utf-8") if CONFIG.exists() else ""
    match = re.search(rf"^\s*{re.escape(key)}:\s*(?:\"([^\"]*)\"|'([^']*)'|([^#\n]*))\s*(?:#.*)?$", text, re.MULTILINE)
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


def main():
    one = config_value("partner_one", "Имя 1")
    two = config_value("partner_two", "Имя 2")
    date = config_value("date", "Укажите дату")
    canvas = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(canvas)
    if SOURCE.exists():
        with Image.open(SOURCE) as opened:
            photo = ImageOps.fit(opened.convert("RGB"), (465, H), method=Image.Resampling.LANCZOS)
        canvas.paste(photo, (W - 465, 0))
    else:
        draw.rectangle((735, 0, W, H), fill=(235, 231, 222))
        draw.ellipse((825, 125, 1120, 420), outline=(207, 198, 184), width=3)
        draw.line((820, 470, 1110, 170), fill=(218, 210, 197), width=2)

    draw.text((78, 142), "СВАДЕБНЫЙ АЛЬБОМ", font=font(17, True), fill=MUTED)
    title = f"{one} & {two}"
    title_font = font(68)
    while draw.textbbox((0, 0), title, font=title_font)[2] > 590 and getattr(title_font, "size", 20) > 34:
        title_font = font(getattr(title_font, "size", 68) - 2)
    draw.text((78, 218), title, font=title_font, fill=INK)
    draw.line((78, 340, 650, 340), fill=(217, 211, 200), width=2)
    draw.text((78, 380), date, font=font(30), fill=ACCENT)
    draw.text((78, 455), "Один день, который хочется сохранить", font=font(18, True), fill=MUTED)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUTPUT, "JPEG", quality=90, optimize=True, progressive=True)
    print(f"Готово: {OUTPUT} (1200 x 630 px)")


if __name__ == "__main__":
    main()
