"""Tests for the MCPB bundle manifest, builder, and README install buttons."""

import asyncio
import base64
import json
import re
import subprocess
import sys
import urllib.parse
import zipfile
from importlib.metadata import version
from pathlib import Path

from ridgehop import server

ROOT = Path(__file__).resolve().parents[1]


def test_mcpb_manifest_valid_and_in_sync():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))

    assert manifest["manifest_version"] == "0.4"
    assert manifest["name"] == "ridgehop"
    assert manifest["version"] == version("ridgehop")
    assert manifest["server"]["type"] == "uv"
    assert (ROOT / manifest["server"]["entry_point"]).is_file()

    manifest_tools = sorted(t["name"] for t in manifest["tools"])
    server_tools = sorted(t.name for t in asyncio.run(server.mcp.list_tools()))
    assert manifest_tools == server_tools


def test_build_mcpb_archive(tmp_path):
    out = tmp_path / "ridgehop.mcpb"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_mcpb.py"), "--output", str(out)], check=True)
    assert out.is_file()
    with zipfile.ZipFile(out) as zf:
        names = set(zf.namelist())
    expected = {"manifest.json", "pyproject.toml", "icon.png", "src/ridgehop/server.py", "src/ridgehop/presets.yaml"}
    assert expected <= names
    assert not any(n.startswith(("tests/", ".git/", ".venv/")) or "__pycache__" in n for n in names)


def test_readme_install_buttons_decode_cleanly():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    cursor_match = re.search(r"https://cursor\.com/en/install-mcp\?name=ridgehop&config=([A-Za-z0-9%_=-]+)", readme)
    assert cursor_match, "Cursor install button missing from README.md"
    cursor_cfg = json.loads(base64.b64decode(urllib.parse.unquote(cursor_match.group(1))).decode("utf-8"))
    assert cursor_cfg == {"command": "uvx", "args": ["ridgehop"]}

    vscode_match = re.search(
        r"https://vscode\.dev/redirect/mcp/install\?name=ridgehop&config=([A-Za-z0-9%_.-]+)", readme
    )
    assert vscode_match, "VS Code install button missing from README.md"
    vscode_cfg = json.loads(urllib.parse.unquote(vscode_match.group(1)))
    assert vscode_cfg == {"command": "uvx", "args": ["ridgehop"]}
