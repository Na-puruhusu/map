#!/usr/bin/env python3
"""Generate GUI textures: the suppression vignette (dark, slightly warm screen edges).

Usage (repo root): python3 tools/gen_gui_textures.py      Requires numpy and Pillow.
"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "src/main/resources/assets/ww2arms/textures/gui"


def vignette(w=512, h=288):
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx + 0.5) / w * 2 - 1
    ny = (yy + 0.5) / h * 2 - 1
    r = np.sqrt((nx * 0.92) ** 2 + (ny * 1.05) ** 2)
    a = np.clip((r - 0.42) / 0.75, 0, 1) ** 1.7
    img = np.zeros((h, w, 4), dtype=np.uint8)
    img[..., 0] = 24
    img[..., 1] = 12
    img[..., 2] = 10
    img[..., 3] = (a * 235).astype(np.uint8)
    return Image.fromarray(img)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    vignette().save(OUT / "vignette.png", optimize=True)
    print("OK: vignette.png")
