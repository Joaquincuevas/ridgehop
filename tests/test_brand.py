"""Offline checks that the logo assets exist and every place that shows the brand points at them."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / "docs/site/assets/brand"
sys.path.insert(0, str(ROOT / "scripts"))
import _brand  # noqa: E402


def _png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    return struct.unpack(">II", data[16:24])


def test_brand_files_exist_with_expected_sizes():
    for name in ("mark.svg", "mark-ink.svg", "icon.svg", "favicon.svg", "logo.svg", "logo-ink.svg", "logo-dark.svg"):
        text = (BRAND / name).read_text(encoding="utf-8")
        assert text.startswith("<svg ") and "<title>ridgehop</title>" in text, name
    assert _png_size(BRAND / "icon-512.png") == (512, 512)
    assert _png_size(BRAND / "icon-192.png") == (192, 192)
    assert _png_size(BRAND / "apple-touch-icon.png") == (180, 180)
    assert _png_size(BRAND / "favicon-32.png") == (32, 32)
    assert (BRAND / "favicon.ico").read_bytes()[:4] == b"\x00\x00\x01\x00"


def test_png_decoder_round_trips_brand_layers():
    logo = _brand.read_png_rgba(BRAND / "og-logo.png")
    assert logo.shape[2] == 4 and logo[..., 3].max() == 255
    overlay = _brand.read_png_rgba(ROOT / "docs/assets/social-overlay.png")
    assert overlay.shape == (640, 1280, 4)


def test_site_readmes_and_viewer_use_the_logo():
    cfg = yaml.safe_load((ROOT / "mkdocs.yml").read_text(encoding="utf-8"))
    site = ROOT / cfg["docs_dir"]
    assert (site / cfg["theme"]["logo"]).is_file()
    assert (site / cfg["theme"]["favicon"]).is_file()
    for readme in ("README.md", "README.es.md", "README.pt-BR.md"):
        text = (ROOT / readme).read_text(encoding="utf-8")
        assert "docs/site/assets/brand/logo.svg" in text, readme
    viewer = (ROOT / "src/ridgehop/assets/viewer.html").read_text(encoding="utf-8")
    assert 'class="brand-mark"' in viewer and 'rel="icon"' in viewer
