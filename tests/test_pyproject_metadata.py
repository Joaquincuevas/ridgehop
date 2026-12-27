"""PyPI metadata in pyproject.toml stays present, so the PyPI page keeps its links and badges (#305)."""

from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 has no tomllib; pytest depends on tomli there
    import tomli as tomllib

ROOT = Path(__file__).resolve().parent.parent
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]


def test_pypi_classifiers_and_keywords_present():
    assert {
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Topic :: Communications :: Ham Radio",
        "Topic :: Scientific/Engineering :: GIS",
    } <= set(PROJECT["classifiers"])
    assert {
        "lora",
        "meshtastic",
        "meshcore",
        "lorawan",
        "longley-rice",
        "itm",
        "propagation",
        "terrain",
        "rf",
        "mcp",
        "mcp-server",
    } <= set(PROJECT["keywords"])


def test_project_urls_present():
    assert {
        "Homepage": "https://ridgehop.org/",
        "Documentation": "https://ridgehop.org/",
        "Repository": "https://github.com/Joaquincuevas/ridgehop",
        "Issues": "https://github.com/Joaquincuevas/ridgehop/issues",
        "Changelog": "https://github.com/Joaquincuevas/ridgehop/blob/main/CHANGELOG.md",
    }.items() <= PROJECT["urls"].items()
