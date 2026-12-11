"""Reproducible screenshots of self-contained ridgehop HTML maps using Playwright.

Install the optional extra once before running:
    uv sync --extra screenshots
    uv run playwright install chromium

Example:
    uv run python scripts/capture_maps.py docs/site/maps/*.html --out docs/site/assets/maps
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

DEFAULT_WIDTH = 1280
DEFAULT_HEIGHT = 760
MOBILE_WIDTH = 390
MOBILE_HEIGHT = 844


def plan_captures(
    inputs: list[Path], out_dir: Path, *, theme: str = "light", mobile: bool = False
) -> list[tuple[Path, Path]]:
    """Map each input HTML file to its deterministic PNG destination path."""
    suffix = ""
    if theme == "dark":
        suffix += "-dark"
    if mobile:
        suffix += "-mobile"
    plans: list[tuple[Path, Path]] = []
    seen: dict[str, int] = {}
    for src in inputs:
        files = sorted(src.glob("*.html")) if src.is_dir() else [src]
        for child in files:
            base = f"{child.stem}{suffix}"
            n = seen.get(base, 0) + 1
            seen[base] = n
            name = f"{base}.png" if n == 1 else f"{base}-{n}.png"
            plans.append((child, out_dir / name))
    return plans


def _import_playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Playwright is not installed. Install the optional extra first:\n"
            "  uv sync --extra screenshots && uv run playwright install chromium"
        ) from exc
    return sync_playwright


def capture_html(
    html_path: Path,
    png_path: Path,
    *,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    theme: str = "light",
    wait_ms: int = 1500,
    scale: int = 2,
    offline: bool = False,
) -> Path:
    """Render a local ridgehop HTML map in headless Chromium and save a PNG screenshot."""
    sync_playwright = _import_playwright()
    png_path.parent.mkdir(parents=True, exist_ok=True)
    uri = html_path.resolve().as_uri()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=scale,
            color_scheme=theme,
            offline=offline,
        )
        page = context.new_page()
        page.goto(uri, wait_until="domcontentloaded")
        page.wait_for_selector("#map.leaflet-container", state="visible", timeout=10_000)
        if not offline:
            try:
                page.wait_for_load_state("networkidle", timeout=8_000)
            except Exception:
                pass
        if wait_ms > 0:
            page.wait_for_timeout(wait_ms)
        page.screenshot(path=str(png_path), full_page=False)
        browser.close()
    return png_path


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Capture reproducible PNG screenshots of ridgehop HTML maps.")
    p.add_argument("inputs", nargs="+", type=Path, help="HTML file(s) or directory containing *.html maps")
    p.add_argument("--out", type=Path, default=Path("docs/site/assets/maps"), help="Output directory for PNGs")
    p.add_argument("--theme", choices=["light", "dark"], default="light", help="Color scheme (default: light)")
    p.add_argument("--mobile", action="store_true", help=f"Use mobile viewport ({MOBILE_WIDTH}x{MOBILE_HEIGHT})")
    p.add_argument("--width", type=int, default=None, help=f"Viewport width (default: {DEFAULT_WIDTH})")
    p.add_argument("--height", type=int, default=None, help=f"Viewport height (default: {DEFAULT_HEIGHT})")
    p.add_argument("--wait-ms", type=int, default=1500, help="Extra settle delay in ms after load (default: 1500)")
    p.add_argument("--scale", type=int, default=2, help="Device scale factor (default: 2)")
    p.add_argument("--offline", action="store_true", help="Disable network requests (tests plain-background fallback)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    width = args.width or (MOBILE_WIDTH if args.mobile else DEFAULT_WIDTH)
    height = args.height or (MOBILE_HEIGHT if args.mobile else DEFAULT_HEIGHT)
    plans = plan_captures(args.inputs, args.out, theme=args.theme, mobile=args.mobile)
    if not plans:
        print("No HTML files matched.", file=sys.stderr)
        return 1
    for src, dst in plans:
        if not src.exists():
            print(f"Missing input: {src}", file=sys.stderr)
            return 1
        out = capture_html(
            src,
            dst,
            width=width,
            height=height,
            theme=args.theme,
            wait_ms=args.wait_ms,
            scale=args.scale,
            offline=args.offline,
        )
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
