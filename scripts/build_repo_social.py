"""Generate the 1280x640 GitHub repository social preview PNG.

The logo and the tagline come from docs/assets/social-overlay.png, a transparent layer exported from the brand
SVGs in docs/site/assets/brand/. This script draws the dark background and a faint ridge, then pastes the layer.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from _brand import BG, ROOT, paste_rgba, read_png_rgba

from ridgehop import coverage

OUT_PATH = ROOT / "docs/assets/social-preview.png"
OVERLAY_PATH = ROOT / "docs/assets/social-overlay.png"
W, H = 1280, 640


def build_social_preview(out_path: Path = OUT_PATH) -> Path:
    img = np.zeros((H, W, 4), dtype=np.uint8)
    img[:, :] = BG

    # Faint ridge along the bottom edge, echoing the mark.
    xs = np.linspace(0.0, 1.0, W)
    ridge = (
        0.30 * np.exp(-(((xs - 0.18) / 0.12) ** 2))
        + 0.55 * np.exp(-(((xs - 0.52) / 0.15) ** 2))
        + 0.32 * np.exp(-(((xs - 0.86) / 0.11) ** 2))
    )
    for col in range(W):
        y = int(H - 70 * ridge[col] - 14)
        img[y:H, col] = (16, 16, 14, 255)
        img[y : y + 2, col] = (30, 30, 27, 255)

    paste_rgba(img, read_png_rgba(OVERLAY_PATH), 0, 0)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    coverage._write_png(out_path, img)
    return out_path


if __name__ == "__main__":
    p = build_social_preview()
    print(f"Wrote {p}")
