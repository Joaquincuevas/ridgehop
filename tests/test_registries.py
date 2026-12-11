"""Consistency checks across MCP registry manifests (server.json, smithery.yaml, glama.json)."""

import json
from importlib.metadata import version
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def test_server_json_aligned_with_package():
    pkg_ver = version("ridgehop")
    data = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert data["name"] == "io.github.Joaquincuevas/ridgehop"
    assert len(data["description"]) <= 100
    assert data["version"] == pkg_ver
    assert data["repository"]["url"] == "https://github.com/Joaquincuevas/ridgehop"
    assert data["websiteUrl"] == "https://joaquincuevas.github.io/ridgehop/"

    by_type = {p["registryType"]: p for p in data["packages"]}
    assert "pypi" in by_type and "oci" in by_type
    assert by_type["pypi"]["identifier"] == "ridgehop"
    assert by_type["pypi"]["version"] == pkg_ver
    assert by_type["pypi"]["runtimeHint"] == "uvx"
    assert by_type["oci"]["identifier"] == f"ghcr.io/joaquincuevas/ridgehop:{pkg_ver}"
    for pkg in by_type.values():
        env_names = {e["name"] for e in pkg["environmentVariables"]}
        assert {"RIDGEHOP_CACHE", "RIDGEHOP_OFFLINE"} <= env_names


def test_smithery_and_glama_aligned():
    smithery = yaml.safe_load((ROOT / "smithery.yaml").read_text(encoding="utf-8"))
    assert smithery["startCommand"]["type"] == "stdio"
    props = smithery["startCommand"]["configSchema"]["properties"]
    assert "cacheDir" in props and "offline" in props
    fn = smithery["startCommand"]["commandFunction"]
    assert "RIDGEHOP_CACHE" in fn and "RIDGEHOP_OFFLINE" in fn

    glama = json.loads((ROOT / "glama.json").read_text(encoding="utf-8"))
    assert glama["$schema"] == "https://glama.ai/mcp/schemas/server.json"
    assert "Joaquincuevas" in glama["maintainers"]


def test_registries_doc_lists_directories():
    doc = (ROOT / "docs" / "registries.md").read_text(encoding="utf-8")
    for expected in (
        "punkpeye/awesome-mcp-servers",
        "wong2/awesome-mcp-servers",
        "appcypher/awesome-mcp-servers",
        "modelcontextprotocol/servers",
        "server.json",
        "smithery.yaml",
        "glama.json",
    ):
        assert expected in doc
