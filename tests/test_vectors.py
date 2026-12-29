"""Verify that Python functions match the shared tests/vectors/*.json files used by Rust."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from ridgehop import coverage, link, radio, repeater, terrain

VECTORS_DIR = Path(__file__).resolve().parent / "vectors"


def _load(name: str) -> dict:
    return json.loads((VECTORS_DIR / f"{name}.json").read_text(encoding="utf-8"))


def _none_to_nan(values: list[float | None]) -> list[float]:
    return [float("nan") if v is None else float(v) for v in values]


def test_distance_m_vectors():
    data = _load("distance_m")
    tol = data["tolerance"]
    for c in data["cases"]:
        got = terrain._distance_rad(tuple(c["a"]), tuple(c["b"])) * terrain.EARTH_RADIUS_M
        assert got == pytest.approx(c["expected"], abs=tol), c["name"]


def test_bearing_deg_vectors():
    data = _load("bearing_deg")
    tol = data["tolerance"]
    for c in data["cases"]:
        got = terrain.bearing_deg(tuple(c["a"]), tuple(c["b"]))
        assert got == pytest.approx(c["expected"], abs=tol), c["name"]


def test_destination_vectors():
    data = _load("destination")
    tol = data["tolerance"]
    for c in data["cases"]:
        lat, lon = coverage.destination(c["lat"], c["lon"], c["bearing_deg"], c["dist_m"])
        assert float(lat) == pytest.approx(c["expected"][0], abs=tol), c["name"]
        assert float(lon) == pytest.approx(c["expected"][1], abs=tol), c["name"]


def test_great_circle_vectors():
    data = _load("great_circle")
    tol = data["tolerance"]
    for c in data["cases"]:
        if c["error"]:
            with pytest.raises(ValueError):
                terrain.great_circle(tuple(c["a"]), tuple(c["b"]), c["samples"])
        else:
            lats, lons, dist = terrain.great_circle(tuple(c["a"]), tuple(c["b"]), c["samples"])
            assert list(lats) == pytest.approx(c["expected_lats"], abs=tol), c["name"]
            assert list(lons) == pytest.approx(c["expected_lons"], abs=tol), c["name"]
            assert dist == pytest.approx(c["expected_distance_m"], abs=tol), c["name"]


def test_sensitivity_dbm_vectors():
    data = _load("sensitivity_dbm")
    tol = data["tolerance"]
    for c in data["cases"]:
        if c["error"]:
            with pytest.raises(ValueError):
                radio.sensitivity_dbm(c["sf"], c["bw_khz"])
        else:
            got = radio.sensitivity_dbm(c["sf"], c["bw_khz"])
            assert got == pytest.approx(c["expected"], abs=tol), c["name"]


def test_verdict_vectors():
    data = _load("verdict")
    for c in data["cases"]:
        assert link.verdict(c["margin_db"]) == c["expected"], c["name"]


def test_margin_db_vectors():
    data = _load("margin_db")
    tol = data["tolerance"]
    for c in data["cases"]:
        got = link.margin_db(c["loss_db"], c["radio"])
        assert got == pytest.approx(c["expected"], abs=tol), c["name"]


def test_fresnel_radius_m_vectors():
    data = _load("fresnel_radius_m")
    tol = data["tolerance"]
    for c in data["cases"]:
        wavelength = link.C_M_S / (c["freq_mhz"] * 1e6)
        got = math.sqrt(wavelength * c["d_m"] * (c["total_m"] - c["d_m"]) / c["total_m"])
        assert got == pytest.approx(c["expected"], abs=tol), c["name"]


def _assert_obstruction(got: dict, exp: dict, tol: float, label: str) -> None:
    for key in ("distance_km", "terrain_m", "above_line_m", "fresnel_clearance_ratio", "fresnel_radius_m"):
        assert got[key] == pytest.approx(exp[key], abs=tol), f"{label}.{key}"


def test_geometry_vectors():
    data = _load("geometry")
    tol = data["tolerance"]
    for c in data["cases"]:
        got = link.geometry(c["elev_m"], c["step_m"], c["h_a_m"], c["h_b_m"], c["freq_mhz"])
        exp = c["expected"]
        assert got["line_of_sight"] == exp["line_of_sight"], c["name"]
        assert got["fresnel_clear"] == exp["fresnel_clear"], c["name"]
        assert got["fresnel_min_clearance_ratio"] == pytest.approx(exp["fresnel_min_clearance_ratio"], abs=tol), c[
            "name"
        ]
        _assert_obstruction(got["main_obstruction"], exp["main_obstruction"], tol, f"{c['name']}.main")
        assert len(got["obstructions"]) == len(exp["obstructions"]), c["name"]
        for i, (go, eo) in enumerate(zip(got["obstructions"], exp["obstructions"], strict=True)):
            _assert_obstruction(go, eo, tol, f"{c['name']}.obstructions[{i}]")


def test_grid_visibility_vectors():
    data = _load("grid_visibility")
    tol = data["tolerance"]
    for c in data["cases"]:
        grid = np.array(_none_to_nan(c["z_grid"]), dtype=float).reshape(c["height"], c["width"])
        got = repeater._grid_visibility(grid, c["reach"]).ravel().tolist()
        assert got == pytest.approx(c["expected"], abs=tol), c["name"]


def test_widest_path_vectors():
    data = _load("widest_path")
    tol = data["tolerance"]
    for c in data["cases"]:
        w = np.array(_none_to_nan(c["weights"]), dtype=float).reshape(c["n"], c["n"])
        got = repeater._widest_path(w, c["src"], c["dst"], c["max_edges"])
        assert len(got) == len(c["expected"]), c["name"]
        for step, (g, e) in enumerate(zip(got, c["expected"], strict=True)):
            if e is None:
                assert g is None, f"{c['name']}[{step}]"
            else:
                assert g is not None, f"{c['name']}[{step}]"
                assert g[0] == pytest.approx(e["margin_db"], abs=tol), f"{c['name']}[{step}]"
                assert g[1] == e["path"], f"{c['name']}[{step}]"
