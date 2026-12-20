#!/usr/bin/env python3
"""Process exactly 25 client photos for the Wedding Gallery Template.

Input originals stay untouched in images/incoming/. Output files are always
photo-01.jpg ... photo-25.jpg, so the five-chapter story YAML needs no manual
renaming after photo processing.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
INCOMING = ROOT / "images" / "incoming"
FULLS = ROOT / "images" / "editorial" / "fulls"
THUMBS = ROOT / "images" / "editorial" / "thumbs"
DATA_FILE = ROOT / "_data" / "editorial_gallery.json"
SUPPORTED = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}
PHOTO_COUNT = 25
FULL_MAX_EDGE = 3840
THUMB_MAX_EDGE = 900


def natural_key(path: Path):
    return tuple((0, int(part)) if part.isdigit() else (1, part.casefold())
                 for part in re.split(r"(\d+)", path.name))


def to_rgb(source: Image.Image) -> Image.Image:
    image = ImageOps.exif_transpose(source)
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        background.alpha_composite(rgba)
        return background.convert("RGB")
    return image.convert("RGB")


def resize(image: Image.Image, max_edge: int) -> Image.Image:
    result = image.copy()
    result.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
    return result


def save_jpeg(image: Image.Image, path: Path, quality: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "JPEG", quality=quality, optimize=True,
               progressive=True, subsampling=0 if quality >= 90 else 2)


def main() -> int:
    INCOMING.mkdir(parents=True, exist_ok=True)
    sources = sorted((p for p in INCOMING.iterdir()
                      if p.is_file() and p.suffix.lower() in SUPPORTED), key=natural_key)
    if len(sources) != PHOTO_COUNT:
        print(f"Найдено фотографий: {len(sources)}. Для этого шаблона нужно ровно {PHOTO_COUNT}.")
        print(f"Поместите 25 JPG/PNG/WEBP/TIFF-файлов в: {INCOMING}")
        print("Исходники не переименовывайте — скрипт создаст единые photo-01.jpg ... photo-25.jpg.")
        return 2

    FULLS.mkdir(parents=True, exist_ok=True)
    THUMBS.mkdir(parents=True, exist_ok=True)
    records = []

    for number, source_path in enumerate(sources, start=1):
        name = f"photo-{number:02d}.jpg"
        with Image.open(source_path) as opened:
            image = to_rgb(opened)
            full = resize(image, FULL_MAX_EDGE)
            thumb = resize(image, THUMB_MAX_EDGE)
            save_jpeg(full, FULLS / name, quality=92)
            save_jpeg(thumb, THUMBS / name, quality=82)
            width, height = full.size

        encoded = quote(name)
        records.append({
            "index": number,
            "name": name,
            "full": f"/images/editorial/fulls/{encoded}",
            "thumb": f"/images/editorial/thumbs/{encoded}",
            "width": width,
            "height": height,
            "alt": f"Свадебная фотография, кадр {number:02d}",
        })
        print(f"{number:02d}/25: {source_path.name} -> {name} ({width}x{height})")

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nГотово: 25 оригиналов и 25 миниатюр созданы.")
    print(f"Манифест обновлён: {DATA_FILE}")
    print("Исходные файлы в images/incoming не изменялись.")

    try:
        from create_social_preview import main as make_preview
        make_preview()
    except Exception as error:
        print(f"Предупреждение: не удалось обновить OG-превью: {error}")
        print("Запустите отдельно: python scripts/create_social_preview.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
