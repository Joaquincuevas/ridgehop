"""Tests for the stable top-level Python library API and Colab notebooks."""

import json
import os
from pathlib import Path

import numpy as np
import pytest

import ridgehop
from ridgehop import terrain

ROOT = Path(__file__).resolve().parent.parent
ANZ = "meshtastic/ANZ/LONG_FAST"


def test_public_exports_and_api(monkeypatch, tmp_path):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(np.atleast_1d(lats)), 500.0))
    for name in ("check_link", "suggest_repeater", "coverage_map", "check_mesh"):
        fn = getattr(ridgehop, name)
        assert callable(fn) and fn.__doc__ and "Args:" in fn.__doc__ and "Returns:" in fn.__doc__
    assert isinstance(ridgehop.__version__, str) and ridgehop.__version__
    assert "margin_db" in ridgehop.check_link((-33.42, -70.61), (-33.43, -70.60), preset=ANZ)
    assert "candidates" in ridgehop.suggest_repeater((-33.42, -70.61), (-33.43, -70.60), preset=ANZ, search_radius_km=1)
    assert "stats" in ridgehop.coverage_map((-33.42, -70.61), radius_km=2, preset=ANZ, radials=12)
    nodes = [{"name": "A", "lat": -33.42, "lon": -70.61}, {"name": "B", "lat": -33.43, "lon": -70.60}]
    assert ridgehop.check_mesh(nodes, preset=ANZ, bridges=False)["verdict"] == "reachable"


def test_api_names_do_not_shadow_submodules():
    import importlib

    for name in ("coverage", "mesh", "link", "repeater", "terrain"):
        assert getattr(ridgehop, name) is importlib.import_module(f"ridgehop.{name}")


@pytest.mark.parametrize("nb_name", ["01_link_and_repeater.ipynb", "02_coverage_map.ipynb", "03_mesh_planning.ipynb"])
def test_notebooks_execute_offline(nb_name):
    path = ROOT / "notebooks" / nb_name
    nb = json.loads(path.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    assert "colab.research.google.com/github/Joaquincuevas/ridgehop/blob/main/notebooks/" in "".join(
        nb["cells"][0]["source"]
    )
    old_cache = os.environ.get("RIDGEHOP_CACHE")
    ns: dict = {}
    try:
        for cell in nb["cells"]:
            if cell["cell_type"] == "code":
                code = "".join(line for line in cell["source"] if not line.lstrip().startswith("!"))
                exec(compile(code, str(path), "exec"), ns)
    finally:
        if old_cache is None:
            os.environ.pop("RIDGEHOP_CACHE", None)
        else:
            os.environ["RIDGEHOP_CACHE"] = old_cache
        terrain._load.cache_clear()
