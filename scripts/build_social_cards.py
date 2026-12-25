#!/usr/bin/env python3
"""Generate 1200x630 Open Graph social card PNGs for every Markdown page under docs/site/."""

from __future__ import annotations

import argparse
import re
import textwrap
import unicodedata
from pathlib import Path

import numpy as np
import yaml
from _brand import BG, BONE, BRAND_DIR, MINT, MUTED, paste_rgba, read_png_rgba

from ridgehop import coverage

ROOT = Path(__file__).resolve().parents[1]
LOGO_PATH = BRAND_DIR / "og-logo.png"
WIDTH, HEIGHT = 1200, 630
# Printed on every card; read from mkdocs.yml so it follows the site if the address changes again.
SITE_URL = yaml.safe_load((ROOT / "mkdocs.yml").read_text(encoding="utf-8"))["site_url"]
SITE_ADDRESS = SITE_URL.split("://", 1)[1].rstrip("/")

# Minimal 5x7 uppercase/digit/symbol bitmap font (each row is a 5-bit mask, MSB left).
FONT: dict[str, tuple[int, ...]] = {
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (28, 18, 17, 17, 17, 18, 28),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 14),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 18, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 27, 17),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31),
    "3": (30, 1, 1, 14, 1, 1, 30),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (14, 16, 30, 17, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 28),
    " ": (0, 0, 0, 0, 0, 0, 0),
    "-": (0, 0, 0, 31, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 4, 4, 8),
    ":": (0, 12, 12, 0, 12, 12, 0),
    "/": (1, 2, 2, 4, 8, 8, 16),
    "?": (14, 17, 1, 6, 4, 0, 4),
    "+": (0, 4, 4, 31, 4, 4, 0),
    "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8),
    "!": (4, 4, 4, 4, 4, 0, 4),
}


def _ascii_upper(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", norm).strip().upper()


def _draw_text(img: np.ndarray, text: str, x: int, y: int, scale: int, color: list[int]) -> None:
    cursor = x
    for ch in _ascii_upper(text):
        glyph = FONT.get(ch, FONT[" "])
        for ry, row in enumerate(glyph):
            for rx in range(5):
                if row & (1 << (4 - rx)):
                    y0, x0 = y + ry * scale, cursor + rx * scale
                    if 0 <= y0 < img.shape[0] - scale and 0 <= x0 < img.shape[1] - scale:
                        img[y0 : y0 + scale, x0 : x0 + scale] = color
        cursor += 6 * scale


def page_metadata(md_path: Path) -> tuple[str, str]:
    raw = md_path.read_text(encoding="utf-8")
    title, desc = "", ""
    if raw.startswith("---\n"):
        parts = raw.split("---\n", 2)
        if len(parts) == 3:
            meta = yaml.safe_load(parts[1]) or {}
            title, desc = str(meta.get("title") or ""), str(meta.get("description") or "")
            raw = parts[2]
    if not title:
        m = re.search(r"^#\s+(.+)$", raw, re.MULTILINE)
        title = m.group(1).strip() if m else md_path.stem
    if not desc:
        desc = "Will your LoRa link reach? Real terrain (Copernicus GLO-30) and ITM."
    return title, desc


def page_slug(md_path: Path, site_dir: Path) -> str:
    return md_path.relative_to(site_dir).as_posix().removesuffix(".md").replace("/", "-")


def render_card(title: str, subtitle: str, out_path: Path, *, width: int = WIDTH, height: int = HEIGHT) -> None:
    img = np.full((height, width, 4), BG, dtype=np.uint8)
    img[:8, :] = MINT  # top accent bar

    # Subtle terrain ridge silhouette at the bottom
    xs = np.linspace(0, 1, width)
    ridge = (
        0.16 * np.exp(-(((xs - 0.22) / 0.14) ** 2))
        + 0.24 * np.exp(-(((xs - 0.58) / 0.18) ** 2))
        + 0.14 * np.exp(-(((xs - 0.85) / 0.12) ** 2))
    )
    for x in range(width):
        y = int(height - 30 - ridge[x] * height)
        img[y:height, x] = [17, 17, 15, 255]
        img[max(0, y - 2) : y + 1, x] = [36, 36, 32, 255]

    paste_rgba(img, read_png_rgba(LOGO_PATH), 72, 52)
    for i, line in enumerate(textwrap.wrap(title, width=26)[:3]):
        _draw_text(img, line, 72, 150 + i * 74, 7, list(BONE))
    for i, line in enumerate(textwrap.wrap(subtitle, width=56)[:2]):
        _draw_text(img, line, 72, 405 + i * 38, 3, list(MUTED))
    _draw_text(img, SITE_ADDRESS, 72, 545, 3, list(MINT))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    coverage._write_png(out_path, img)


def build_social_cards(site_dir: Path) -> int:
    out_dir = site_dir / "assets/og"
    count = 0
    for md in sorted(site_dir.rglob("*.md")):
        title, desc = page_metadata(md)
        render_card(title, desc, out_dir / f"{page_slug(md, site_dir)}.png")
        count += 1
    return count


def main() -> None:
    p = argparse.ArgumentParser(description="Build Open Graph social card PNGs for docs/site.")
    p.add_argument("--site-dir", type=Path, default=ROOT / "docs/site")
    args = p.parse_args()
    print(f"Built {build_social_cards(args.site_dir)} social card(s)")


if __name__ == "__main__":
    main()
