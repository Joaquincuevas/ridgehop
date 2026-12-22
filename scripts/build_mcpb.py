"""Build a Claude Desktop MCP Bundle (.mcpb) archive from this repository.

Usage: uv run python scripts/build_mcpb.py [--output dist/ridgehop.mcpb]
"""

import argparse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP_FILES = ("manifest.json", "pyproject.toml", "uv.lock", "README.md", "LICENSE", "NOTICE")
ICON = ROOT / "docs/site/assets/brand/icon-512.png"  # shipped as icon.png, see "icon" in manifest.json


def build_mcpb(output: Path) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in TOP_FILES:
            zf.write(ROOT / name, name)
        zf.write(ICON, "icon.png")
        for path in sorted((ROOT / "src" / "ridgehop").rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                zf.write(path, path.relative_to(ROOT).as_posix())
    return output


def main() -> None:
    ap = argparse.ArgumentParser(description="Build ridgehop.mcpb for one-click Claude Desktop install.")
    ap.add_argument("--output", type=Path, default=ROOT / "dist" / "ridgehop.mcpb")
    out = build_mcpb(ap.parse_args().output)
    print(f"Built {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
