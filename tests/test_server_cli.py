import asyncio
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from ridgehop import mesh, server, terrain


def test_version():
    result = subprocess.run(
        [sys.executable, "-m", "ridgehop.server", "--version"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == f"ridgehop {version('ridgehop')}"


def test_help():
    result = subprocess.run(
        [sys.executable, "-m", "ridgehop.server", "--help"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "usage: ridgehop" in result.stdout
    assert "LoRa link planning" in result.stdout


def test_no_arguments_starts_server(monkeypatch):
    called = []
    monkeypatch.setattr(server.mcp, "run", lambda transport: called.append(transport))
    monkeypatch.setattr(sys, "argv", ["ridgehop"])

    server.main()

    assert called == ["stdio"]


def test_list_presets_tool():
    tools = {t.name for t in asyncio.run(server.mcp.list_tools())}
    assert "list_presets" in tools
    assert "meshtastic" in server.list_presets()["families"]
    assert server.list_presets("ANZ/LONG_FAST")["presets"][0]["name"] == "meshtastic/ANZ/LONG_FAST"
    with pytest.raises(ToolError, match="no preset"):
        server.list_presets("no_such")


def test_mcp_tools_return_html_path(monkeypatch, tmp_path):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(np.atleast_1d(lats)), 500.0))
    mesh._profile.cache_clear()
    a, b = server.Point(lat=-33.40, lon=-70.60), server.Point(lat=-33.41, lon=-70.62)
    r = server.link_check(a, b)
    s = server.suggest_repeater(a, server.Point(lat=-33.50, lon=-70.60), search_radius_km=2.0)
    c = server.coverage(a, radius_km=3.0, radials=16)
    m = server.mesh_check(
        [server.Node(name="a", lat=-33.40, lon=-70.60), server.Node(name="b", lat=-33.41, lon=-70.61)],
        find_repeaters=False,
    )
    for out in (r, s, c, m):
        p = Path(out["html_path"])
        assert p.exists() and "ridgehop-data" in p.read_text(encoding="utf-8")
