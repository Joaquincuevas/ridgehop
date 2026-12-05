import subprocess
import sys
from importlib.metadata import version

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
