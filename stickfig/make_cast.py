"""Make transparent cut-outs from the white-background character images.

Usage: python3 make_cast.py SOURCE_DIR
Expects SOURCE_DIR/<key>.png for each key in CAST_SOURCES (below) and writes
cast/<key>.png with the white background removed and the figure cropped.
"""

import sys
from collections import deque
from pathlib import Path

from PIL import Image, ImageFilter

from cast import CAST_DIR

CAST_SOURCES = ["ponytail", "pigtails", "blue_dress", "green_tee",
                "narrator", "grey_jacket", "afro"]


def cutout(src, dst, thresh=232):
    im = Image.open(src).convert("RGB")
    w, h = im.size
    px = im.load()
    seen = bytearray(w * h)
    q = deque([(x, 0) for x in range(w)] + [(x, h - 1) for x in range(w)]
              + [(0, y) for y in range(h)] + [(w - 1, y) for y in range(h)])
    while q:
        x, y = q.popleft()
        if x < 0 or y < 0 or x >= w or y >= h or seen[y * w + x]:
            continue
        if min(px[x, y]) < thresh:
            continue
        seen[y * w + x] = 1
        q.extend([(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)])
    rgba = im.convert("RGBA")
    alpha = Image.new("L", (w, h))
    alpha.putdata([0 if seen[i] else 255 for i in range(w * h)])
    rgba.putalpha(alpha.filter(ImageFilter.GaussianBlur(0.8)))
    rgba = rgba.crop(rgba.getbbox())
    rgba.save(dst)
    return rgba.size


if __name__ == "__main__":
    src_dir = Path(sys.argv[1])
    CAST_DIR.mkdir(exist_ok=True)
    for key in CAST_SOURCES:
        print(key, cutout(src_dir / f"{key}.png", CAST_DIR / f"{key}.png"))
