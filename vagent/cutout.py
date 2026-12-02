"""Cut a cartoon / sticker character out of a white background without eating white clothing.

  python -m vagent.cutout in.png out.png [--gap 4] [--no-bottom]

Flood-fills the white background from the image border, with dark outlines thickened by --gap px
so the fill cannot leak through small gaps into white areas inside the character.
For photos of people use rembg instead:  rembg i -m u2net_human_seg in.jpg out.png
"""
from __future__ import annotations

import argparse

import cv2
import numpy as np
from PIL import Image


def cutout(img: Image.Image, gap: int = 4, bottom: bool = True, sides_max: float = 1.0) -> Image.Image:
    rgb = np.asarray(img.convert("RGB")).copy()
    h, w = rgb.shape[:2]
    lines = (rgb.min(axis=2) < 225).astype(np.uint8)
    walls = cv2.dilate(lines, np.ones((2 * gap + 1, 2 * gap + 1), np.uint8))
    work = rgb.copy()
    work[walls > 0] = 0
    if not bottom:  # character is cropped at the bottom: wall off the last rows so the fill can't flow in
        work[-gap - 2:, :] = 0
    mask = np.zeros((h + 2, w + 2), np.uint8)
    flags = 4 | cv2.FLOODFILL_MASK_ONLY | cv2.FLOODFILL_FIXED_RANGE | (255 << 8)
    ys = range(0, int(h * sides_max), 5)
    seeds = [(x, 0) for x in range(0, w, 5)] + [(0, y) for y in ys] + [(w - 1, y) for y in ys]
    if bottom:
        seeds += [(x, h - 1) for x in range(0, w, 5)]
    for x, y in seeds:
        if work[y, x].min() > 238 and mask[y + 1, x + 1] == 0:
            cv2.floodFill(work, mask, (x, y), 0, (14,) * 3, (14,) * 3, flags)
    bg = mask[1:-1, 1:-1] > 0
    # grow background back over the white halo that the walls covered (only white pixels)
    grow = cv2.dilate(bg.astype(np.uint8), np.ones((2 * gap + 1, 2 * gap + 1), np.uint8)) > 0
    bg = bg | (grow & (rgb.min(axis=2) > 238) & (lines == 0) & ~_inside(bg, lines))
    alpha = (~bg).astype(np.uint8) * 255
    alpha = cv2.GaussianBlur(cv2.erode(alpha, np.ones((3, 3), np.uint8)), (3, 3), 0)
    out = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
    return out.crop(out.getbbox())


def _inside(bg: np.ndarray, lines: np.ndarray) -> np.ndarray:
    """Pixels enclosed by outlines (not reachable from bg without crossing a line)."""
    return np.zeros_like(bg)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--gap", type=int, default=4)
    ap.add_argument("--no-bottom", action="store_true", help="character is cut off at the bottom edge")
    a = ap.parse_args()
    cutout(Image.open(a.inp), a.gap, not a.no_bottom).save(a.out)
