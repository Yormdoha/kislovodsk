#!/usr/bin/env python3
"""Process any number of source photos into the trip-gallery image structure.

Input files in images/incoming are never modified. Files are sorted naturally
(1.jpg, 2.jpg, ..., 10.jpg), then exported as photo-01.jpg, photo-02.jpg, ... .
EXIF orientation is applied and metadata is not copied to the output JPEGs.
"""
from __future__ import annotations

import json
import re
import shutil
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
    # A fresh Pillow image is saved without copying EXIF/GPS metadata.
    image.save(path, "JPEG", quality=quality, optimize=True,
               progressive=True, subsampling=0 if quality >= 90 else 2)


def remove_generated_files(folder: Path) -> None:
    if not folder.exists():
        return
    for old in folder.glob("photo-*.jpg"):
        if re.fullmatch(r"photo-\d+\.jpg", old.name, flags=re.IGNORECASE):
            old.unlink()


def main() -> int:
    INCOMING.mkdir(parents=True, exist_ok=True)
    sources = sorted((p for p in INCOMING.iterdir()
                      if p.is_file() and p.suffix.lower() in SUPPORTED), key=natural_key)
    if not sources:
        print(f"В папке {INCOMING} не найдено фотографий.")
        print("Добавьте JPG/JPEG/PNG/WEBP/TIFF/BMP и повторите запуск.")
        return 2

    full_tmp = FULLS.parent / ".fulls-build-tmp"
    thumb_tmp = THUMBS.parent / ".thumbs-build-tmp"
    for temp in (full_tmp, thumb_tmp):
        if temp.exists():
            shutil.rmtree(temp)
        temp.mkdir(parents=True, exist_ok=True)

    records = []
    try:
        for number, source_path in enumerate(sources, start=1):
            name = f"photo-{number:02d}.jpg"
            try:
                with Image.open(source_path) as opened:
                    image = to_rgb(opened)
                    full = resize(image, FULL_MAX_EDGE)
                    thumb = resize(image, THUMB_MAX_EDGE)
                    save_jpeg(full, full_tmp / name, quality=94)
                    save_jpeg(thumb, thumb_tmp / name, quality=84)
                    width, height = full.size
            except Exception as error:
                raise RuntimeError(f"Не удалось обработать {source_path.name}: {error}") from error

            encoded = quote(name)
            records.append({
                "index": number,
                "name": name,
                "full": f"/images/editorial/fulls/{encoded}",
                "thumb": f"/images/editorial/thumbs/{encoded}",
                "width": width,
                "height": height,
                "alt": f"Фотография из путевого дневника, кадр {number:02d}",
            })
            print(f"{number:02d}/{len(sources)}: {source_path.name} -> {name} ({width}x{height})")

        # Replace previously generated images only after every source was processed.
        FULLS.mkdir(parents=True, exist_ok=True)
        THUMBS.mkdir(parents=True, exist_ok=True)
        remove_generated_files(FULLS)
        remove_generated_files(THUMBS)
        for generated in full_tmp.glob("photo-*.jpg"):
            generated.replace(FULLS / generated.name)
        for generated in thumb_tmp.glob("photo-*.jpg"):
            generated.replace(THUMBS / generated.name)

        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        temp_manifest = DATA_FILE.with_suffix(".json.tmp")
        temp_manifest.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp_manifest.replace(DATA_FILE)
    except Exception as error:
        print(f"ОШИБКА: {error}", file=sys.stderr)
        return 1
    finally:
        for temp in (full_tmp, thumb_tmp):
            if temp.exists():
                shutil.rmtree(temp, ignore_errors=True)

    print(f"\nГотово: создано {len(records)} полноразмерных фото и {len(records)} миниатюр.")
    print(f"Манифест обновлён: {DATA_FILE}")
    print("Исходники в images/incoming не изменялись; EXIF/GPS не перенесены в JPEG-версии.")

    try:
        from create_social_preview import main as make_preview
        make_preview()
    except Exception as error:
        print(f"Предупреждение: не удалось обновить превью ссылки: {error}")
        print("Можно запустить отдельно: python scripts/create_social_preview.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
