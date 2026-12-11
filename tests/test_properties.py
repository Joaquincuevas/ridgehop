"""Offline property tests: symmetry (reciprocity) and monotonicity with antenna height."""

import importlib
import json
from pathlib import Path

import numpy as np
import pytest

from ridgehop import link, radio, terrain

mesh = importlib.import_module("ridgehop.mesh")

FIELD = json.loads((Path(__file__).parent / "reference" / "field_links.json").read_text())["links"]
ANZ = radio.resolve("meshtastic/ANZ/LONG_FAST")


def _synthetic_profiles():
    n = 151
    x = np.linspace(0.0, 1.0, n)
    return [
        ("flat", np.full(n, 100.0), 50.0),
        ("single_ridge", 100.0 + 180.0 * np.exp(-(((x - 0.5) / 0.12) ** 2)), 60.0),
        ("asymmetric_ridge", 50.0 + 220.0 * np.exp(-(((x - 0.3) / 0.10) ** 2)) + 60.0 * x, 70.0),
        (
            "twin_peaks",
            80.0 + 150.0 * np.exp(-(((x - 0.3) / 0.08) ** 2)) + 190.0 * np.exp(-(((x - 0.72) / 0.09) ** 2)),
            80.0,
        ),
        ("valley", 300.0 - 200.0 * np.exp(-(((x - 0.5) / 0.25) ** 2)), 50.0),
    ]


@pytest.mark.parametrize("name,elev,step_m", _synthetic_profiles(), ids=lambda v: v if isinstance(v, str) else "")
@pytest.mark.parametrize("ha,hb", [(2.0, 2.0), (2.0, 25.0), (15.0, 3.0)])
def test_evaluate_is_symmetric_on_synthetic_terrain(name, elev, step_m, ha, hb):
    fwd = link.evaluate({"elevation_m": elev, "step_m": step_m}, ANZ, ha, hb)
    rev = link.evaluate({"elevation_m": elev[::-1], "step_m": step_m}, ANZ, hb, ha)
    assert fwd["loss"]["loss_db"] == pytest.approx(rev["loss"]["loss_db"], abs=0.25)
    assert fwd["margin_db"] == pytest.approx(rev["margin_db"], abs=0.25)
    assert fwd["line_of_sight"] == rev["line_of_sight"]
    assert fwd["fresnel_min_clearance_ratio"] == pytest.approx(rev["fresnel_min_clearance_ratio"], abs=1e-6)


@pytest.mark.parametrize("rec", FIELD, ids=lambda r: r["name"])
def test_evaluate_is_symmetric_on_accuracy_records(rec):
    elev = np.asarray(rec["elevation_m"], dtype=float)
    fwd = link.evaluate({"elevation_m": elev, "step_m": rec["step_m"]}, rec["radio"], rec["height_m"], rec["height_m"])
    rev = link.evaluate(
        {"elevation_m": elev[::-1], "step_m": rec["step_m"]}, rec["radio"], rec["height_m"], rec["height_m"]
    )
    # ITM's directional effective-height fit (qlrpfl) can differ by up to ~0.7 dB on long asymmetric paths.
    assert fwd["loss"]["loss_db"] == pytest.approx(rev["loss"]["loss_db"], abs=1.0)
    assert fwd["margin_db"] == pytest.approx(rev["margin_db"], abs=1.0)
    assert fwd["verdict"] == rev["verdict"]
    assert fwd["line_of_sight"] == rev["line_of_sight"]
    assert fwd["fresnel_min_clearance_ratio"] == pytest.approx(rev["fresnel_min_clearance_ratio"], abs=1e-6)


def test_great_circle_distance_is_symmetric():
    pairs = [
        ((-33.4253, -70.6331), (-33.35082, -70.58222)),
        ((44.19, 10.70), (45.59, 14.45)),
        ((0.0, 179.5), (0.0, -179.5)),
    ]
    for a, b in pairs:
        _, _, d_ab = terrain.great_circle(a, b, 10)
        _, _, d_ba = terrain.great_circle(b, a, 10)
        assert d_ab == pytest.approx(d_ba, rel=1e-12)


@pytest.mark.parametrize("name,elev,step_m", _synthetic_profiles(), ids=lambda v: v if isinstance(v, str) else "")
def test_fresnel_clearance_is_monotonic_with_height(name, elev, step_m):
    heights = [1.0, 3.0, 10.0, 30.0, 80.0]
    results = [link.evaluate({"elevation_m": elev, "step_m": step_m}, ANZ, h, h) for h in heights]
    clearances = [r["fresnel_min_clearance_ratio"] for r in results]
    for prev, nxt in zip(clearances, clearances[1:], strict=False):
        assert nxt >= prev - 1e-9
    assert clearances[-1] > clearances[0]


def test_margin_is_strictly_monotonic_with_height_on_flat_and_clears_ridge():
    n = 151
    flat = np.full(n, 100.0)
    heights = [1.0, 3.0, 10.0, 30.0, 80.0]
    margins = [link.evaluate({"elevation_m": flat, "step_m": 50.0}, ANZ, h, h)["margin_db"] for h in heights]
    for prev, nxt in zip(margins, margins[1:], strict=False):
        assert nxt > prev

    # Clearing an obstructing ridge with taller masts strictly improves margin.
    x = np.linspace(0.0, 1.0, n)
    ridge = 100.0 + 180.0 * np.exp(-(((x - 0.5) / 0.12) ** 2))
    low = link.evaluate({"elevation_m": ridge, "step_m": 60.0}, ANZ, 2.0, 2.0)["margin_db"]
    high = link.evaluate({"elevation_m": ridge, "step_m": 60.0}, ANZ, 200.0, 200.0)["margin_db"]
    assert high > low + 10.0


@pytest.mark.parametrize("rec", FIELD, ids=lambda r: r["name"])
def test_accuracy_records_clearance_is_monotonic_with_height(rec):
    prof = {"elevation_m": rec["elevation_m"], "step_m": rec["step_m"]}
    heights = [2.0, 5.0, 15.0, 40.0]
    clearances = [link.evaluate(prof, rec["radio"], h, h)["fresnel_min_clearance_ratio"] for h in heights]
    for prev, nxt in zip(clearances, clearances[1:], strict=False):
        assert nxt >= prev - 1e-9
    assert clearances[-1] > clearances[0]


def test_margin_and_verdict_monotonicity_with_radio_budget():
    elev = np.full(51, 100.0)
    prof = {"elevation_m": elev, "step_m": 100.0}
    base = link.evaluate(prof, ANZ, 2.0, 2.0)["margin_db"]
    plus_tx = link.evaluate(prof, {**ANZ, "tx_power_dbm": ANZ["tx_power_dbm"] + 5.0}, 2.0, 2.0)["margin_db"]
    plus_gain = link.evaluate(prof, {**ANZ, "antenna_gain_a_dbi": ANZ["antenna_gain_a_dbi"] + 3.0}, 2.0, 2.0)[
        "margin_db"
    ]
    plus_cable = link.evaluate(prof, {**ANZ, "cable_loss_db": ANZ["cable_loss_db"] + 2.0}, 2.0, 2.0)["margin_db"]
    assert plus_tx == pytest.approx(base + 5.0, abs=1e-9)
    assert plus_gain == pytest.approx(base + 3.0, abs=1e-9)
    assert plus_cable == pytest.approx(base - 2.0, abs=1e-9)

    rank = {"unreachable": 0, "marginal": 1, "reachable": 2}
    verdicts = [rank[link.verdict(m)] for m in (-20.0, -0.1, 0.0, 5.0, 9.9, 10.0, 25.0)]
    assert verdicts == sorted(verdicts)


def test_mesh_margin_matrix_is_symmetric(monkeypatch):
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: 100.0 + 40.0 * np.sin(np.asarray(lons) * 20.0))
    mesh._profile.cache_clear()
    nodes = [
        {"name": "a", "lat": 0.0, "lon": 0.0, "height_m": 2.0},
        {"name": "b", "lat": 0.01, "lon": 0.03, "height_m": 10.0},
        {"name": "c", "lat": -0.02, "lon": 0.05, "height_m": 4.0},
    ]
    res = mesh.mesh_check(nodes, "meshtastic/ANZ/LONG_FAST", bridges=False)
    m = res["matrix"]["margin_db"]
    for i in range(len(nodes)):
        assert m[i][i] is None
        for j in range(len(nodes)):
            assert m[i][j] == m[j][i]
