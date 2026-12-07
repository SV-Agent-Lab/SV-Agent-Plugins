# -*- coding: utf-8 -*-
"""Make the two Bilibili covers from one 16:9 illustration: 1920x1080 (16:9, profile / player) and 1440x1080 (4:3, home feed).
The 4:3 cover keeps the whole picture: it is scaled to the full width and placed on a blurred, darkened copy of itself.

    python make_covers.py <art_16x9.png> <out_dir> [--name SongTitle]

Writes <out_dir>/<name>_cover_16x9.jpg and <out_dir>/<name>_cover_4x3.jpg (JPEG quality 93). Never overwrites existing files.
Requires: Python 3.10+, Pillow.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

from PIL import Image, ImageEnhance, ImageFilter


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Make 16:9 and 4:3 Bilibili covers from one 16:9 illustration")
    ap.add_argument("art")
    ap.add_argument("out")
    ap.add_argument("--name", default=None, help="file name prefix (default: the art file's name)")
    a = ap.parse_args()
    art, out = pathlib.Path(a.art), pathlib.Path(a.out)
    name = a.name or art.stem
    out.mkdir(parents=True, exist_ok=True)
    wide, tall = out / f"{name}_cover_16x9.jpg", out / f"{name}_cover_4x3.jpg"
    for p in (wide, tall):
        if p.exists():
            raise SystemExit(f"{p} already exists; this script never overwrites.")
    im = Image.open(art).convert("RGB")
    ratio = im.width / im.height
    if abs(ratio - 16 / 9) > 0.03:
        print(f"Note: the art is {im.width}x{im.height} ({ratio:.2f}:1), not 16:9; it will be stretched to 1920x1080.")
    im.resize((1920, 1080), Image.LANCZOS).save(wide, quality=93)
    W, H = 1440, 1080
    bg = im.resize((int(im.width * H / im.height), H), Image.LANCZOS)
    left = (bg.width - W) // 2
    bg = ImageEnhance.Brightness(bg.crop((left, 0, left + W, H)).filter(ImageFilter.GaussianBlur(40))).enhance(0.7)
    fg = im.resize((W, int(im.height * W / im.width)), Image.LANCZOS)
    bg.paste(fg, (0, (H - fg.height) // 2))
    bg.save(tall, quality=93)
    print(f"Wrote {wide}\nWrote {tall}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
