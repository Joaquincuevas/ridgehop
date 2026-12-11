import asyncio
import subprocess
import sys
from importlib.metadata import version

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from ridgehop import server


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
