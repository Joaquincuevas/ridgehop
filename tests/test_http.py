"""Tests for the Streamable HTTP MCP transport."""

import asyncio
import socket
import subprocess
import sys
import time

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from ridgehop import cli, server


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_for_port(port: int, timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.1)
    raise TimeoutError(f"server did not listen on 127.0.0.1:{port} within {timeout}s")


def test_http_cli_flags(monkeypatch):
    calls = []
    monkeypatch.setattr(server.mcp, "run", lambda transport, **kw: calls.append((transport, kw)))

    assert cli.main(["--transport", "http", "--port", "9123"]) == 0
    assert calls[-1] == ("streamable-http", {"host": "127.0.0.1", "port": 9123})

    assert cli.main(["--http", "--host", "127.0.0.1", "--port", "9124"]) == 0
    assert calls[-1] == ("streamable-http", {"host": "127.0.0.1", "port": 9124})


def test_http_invalid_port(capsys):
    assert cli.main(["--transport", "http", "--port", "70000"]) == cli.EXIT_ERROR
    assert "--port" in capsys.readouterr().err


def test_http_non_loopback_warns(monkeypatch, caplog):
    monkeypatch.setattr(server.mcp, "run", lambda transport, **kw: None)
    with caplog.at_level("WARNING"):
        assert cli.main(["--transport", "http", "--host", "0.0.0.0", "--port", "8000"]) == 0
    assert "without authentication" in caplog.text


def test_streamable_http_lists_tools_and_calls_offline_tool():
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "ridgehop.cli", "--transport", "http", "--port", str(port)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        _wait_for_port(port)

        async def check():
            url = f"http://127.0.0.1:{port}/mcp"
            async with streamable_http_client(url) as (read, write), ClientSession(read, write) as session:
                await session.initialize()
                tools = sorted(t.name for t in (await session.list_tools()).tools)
                res = await session.call_tool("list_presets", {"filter": "ANZ/LONG_FAST"})
                return tools, res

        tools, res = asyncio.run(check())
        assert tools == [
            "coverage",
            "elevation_profile",
            "link_check",
            "list_presets",
            "mesh_check",
            "suggest_repeater",
        ]
        assert not res.is_error
        assert res.structured_content["presets"][0]["name"] == "meshtastic/ANZ/LONG_FAST"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
