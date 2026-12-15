"""Tests for the stable top-level Python library API and Colab notebooks."""

import json
import os
from pathlib import Path

import numpy as np
import pytest

import ridgehop
from ridgehop import link, radio, terrain

ROOT = Path(__file__).resolve().parent.parent
ANZ = "meshtastic/ANZ/LONG_FAST"


def test_public_exports_and_api(monkeypatch, tmp_path):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(np.atleast_1d(lats)), 500.0))
    for name in ("check_link", "check_profile", "suggest_repeater", "coverage_map", "check_mesh"):
        fn = getattr(ridgehop, name)
        assert callable(fn) and fn.__doc__ and "Args:" in fn.__doc__ and "Returns:" in fn.__doc__
    assert isinstance(ridgehop.__version__, str) and ridgehop.__version__
    assert "margin_db" in ridgehop.check_link((-33.42, -70.61), (-33.43, -70.60), preset=ANZ)
    assert "candidates" in ridgehop.suggest_repeater((-33.42, -70.61), (-33.43, -70.60), preset=ANZ, search_radius_km=1)
    assert "stats" in ridgehop.coverage_map((-33.42, -70.61), radius_km=2, preset=ANZ, radials=12)
    nodes = [{"name": "A", "lat": -33.42, "lon": -70.61}, {"name": "B", "lat": -33.43, "lon": -70.60}]
    assert ridgehop.check_mesh(nodes, preset=ANZ, bridges=False)["verdict"] == "reachable"


def test_check_profile_flat_profile_matches_evaluate():
    flat = [500.0] * 101  # 10 km at 100 m steps
    out = ridgehop.check_profile(flat, 100.0, preset=ANZ)
    expected = link.evaluate({"elevation_m": np.asarray(flat, float), "step_m": 100.0}, radio.resolve(ANZ), 2.0, 2.0)
    assert out["verdict"] == expected["verdict"]
    assert out["margin_db"] == pytest.approx(expected["margin_db"])
    assert out["itm_loss_db"] == pytest.approx(expected["loss"]["loss_db"])
    assert out["distance_km"] == 10.0
    assert out["line_of_sight"] == expected["line_of_sight"]
    assert out["main_obstruction"] == expected["main_obstruction"]
    assert out["radio"]["preset"] == ANZ


def test_check_profile_ridge_is_unreachable():
    profile = [500.0] * 50 + [1000.0] + [500.0] * 50
    out = ridgehop.check_profile(profile, 100.0, preset=ANZ)
    assert out["verdict"] == "unreachable"
    assert out["line_of_sight"] is False
    assert out["main_obstruction"]["distance_km"] == 5.0


@pytest.mark.parametrize(
    ("elevation_m", "step_m", "message"),
    [
        ([500.0, 500.0], 100.0, "at least 3 samples"),
        ([500.0, float("nan"), 500.0], 100.0, "finite"),
        ([500.0, float("inf"), 500.0], 100.0, "finite"),
        ([500.0, 500.0, 500.0], 0.0, "step_m"),
        ([500.0, 500.0, 500.0], -100.0, "step_m"),
    ],
)
def test_check_profile_rejects_invalid_input(elevation_m, step_m, message):
    with pytest.raises(ValueError, match=message):
        ridgehop.check_profile(elevation_m, step_m, preset=ANZ)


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
