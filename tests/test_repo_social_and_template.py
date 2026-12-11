"""Offline tests for the 1280x640 repo social preview and Add your region issue template."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_repo_social  # noqa: E402


def _png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


def test_repo_social_preview_is_1280x640(tmp_path):
    committed = ROOT / "docs/assets/social-preview.png"
    assert committed.exists()
    assert _png_size(committed) == (1280, 640)

    out = build_repo_social.build_social_preview(tmp_path / "social.png")
    assert _png_size(out) == (1280, 640)


def test_add_region_issue_template_points_to_atlas_yaml():
    tpl = yaml.safe_load((ROOT / ".github/ISSUE_TEMPLATE/add_region.yml").read_text(encoding="utf-8"))
    assert tpl["name"] == "Add your region"
    raw = (ROOT / ".github/ISSUE_TEMPLATE/add_region.yml").read_text(encoding="utf-8")
    assert "docs/atlas/cases.yaml" in raw
    ids = {item.get("id") for item in tpl["body"] if "id" in item}
    assert {"region", "name", "point_a", "point_b", "preset", "source"}.issubset(ids)
