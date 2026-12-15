"""Offline tests for the reproducible map screenshot capture script."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).resolve().parent.parent / "scripts" / "capture_maps.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("capture_maps", SCRIPT_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_plan_captures_single_and_directory(tmp_path):
    mod = _load_module()
    maps_dir = tmp_path / "maps"
    maps_dir.mkdir()
    (maps_dir / "b.html").write_text("<html></html>")
    (maps_dir / "a.html").write_text("<html></html>")
    out_dir = tmp_path / "out"

    plans = mod.plan_captures([maps_dir], out_dir)
    assert plans == [
        (maps_dir / "a.html", out_dir / "a.png"),
        (maps_dir / "b.html", out_dir / "b.png"),
    ]

    dark_mobile = mod.plan_captures([maps_dir / "a.html"], out_dir, theme="dark", mobile=True)
    assert dark_mobile == [(maps_dir / "a.html", out_dir / "a-dark-mobile.png")]


def test_missing_playwright_raises_clear_install_hint(monkeypatch, tmp_path):
    mod = _load_module()

    def _boom():
        raise RuntimeError("Playwright is not installed. uv sync --extra screenshots")

    monkeypatch.setattr(mod, "_import_playwright", _boom)
    html = tmp_path / "m.html"
    html.write_text("<html></html>")
    with pytest.raises(RuntimeError, match="screenshots"):
        mod.capture_html(html, tmp_path / "m.png")


def test_cli_returns_nonzero_when_input_missing(tmp_path):
    mod = _load_module()
    assert mod.main([str(tmp_path / "does-not-exist.html"), "--out", str(tmp_path / "out")]) == 1
