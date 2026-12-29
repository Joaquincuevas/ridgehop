"""Generate shared Python/Rust test vectors in tests/vectors/*.json.

Run from the repository root:
    uv run python scripts/make_vectors.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

import numpy as np

from ridgehop import coverage, link, radio, repeater, terrain

ROOT = Path(__file__).resolve().parents[1]
VECTORS_DIR = ROOT / "tests" / "vectors"
SEED = 20261229


def _nan_to_none(val: float) -> float | None:
    return None if math.isnan(val) else float(val)


def _write(name: str, payload: dict) -> None:
    VECTORS_DIR.mkdir(parents=True, exist_ok=True)
    path = VECTORS_DIR / f"{name}.json"
    path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _make_distance_m(rng: random.Random) -> dict:
    pairs = [
        ("santiago_link", (-33.4254, -70.6331), (-33.4489, -70.6693)),
        ("coincident_origin", (0.0, 0.0), (0.0, 0.0)),
        ("coincident_santiago", (-33.45, -70.66), (-33.45, -70.66)),
        ("antimeridian_equator", (0.0, 179.9), (0.0, -179.9)),
        ("antimeridian_south", (-16.5, 179.5), (-16.5, -179.5)),
        ("north_pole_to_equator", (90.0, 0.0), (0.0, 0.0)),
        ("poles_antipodal", (-90.0, 0.0), (90.0, 0.0)),
        ("near_north_pole_across", (89.9, 0.0), (89.9, 180.0)),
        ("short_100m", (37.7749, -122.4194), (37.7758, -122.4194)),
        ("long_transatlantic", (40.7128, -74.0060), (51.5074, -0.1278)),
    ]
    for i in range(6):
        a = (round(rng.uniform(-89.0, 89.0), 6), round(rng.uniform(-180.0, 180.0), 6))
        b = (round(rng.uniform(-89.0, 89.0), 6), round(rng.uniform(-180.0, 180.0), 6))
        pairs.append((f"random_{i}", a, b))
    cases = []
    for name, a, b in pairs:
        dist = terrain._distance_rad(a, b) * terrain.EARTH_RADIUS_M
        cases.append({"name": name, "a": list(a), "b": list(b), "expected": dist})
    return {
        "function": "geo::distance_m",
        "python": "terrain._distance_rad(a, b) * terrain.EARTH_RADIUS_M",
        "tolerance": 1e-6,
        "cases": cases,
    }


def _make_bearing_deg(rng: random.Random) -> dict:
    pairs = [
        ("due_north", (0.0, 0.0), (1.0, 0.0)),
        ("due_east", (0.0, 0.0), (0.0, 1.0)),
        ("due_south", (0.0, 0.0), (-1.0, 0.0)),
        ("due_west", (0.0, 0.0), (0.0, -1.0)),
        ("coincident", (-33.45, -70.66), (-33.45, -70.66)),
        ("antimeridian_east", (0.0, 179.5), (0.0, -179.5)),
        ("antimeridian_west", (0.0, -179.5), (0.0, 179.5)),
        ("to_north_pole", (45.0, 10.0), (90.0, 0.0)),
        ("to_south_pole", (-45.0, 10.0), (-90.0, 0.0)),
        ("near_north_pole", (89.0, 0.0), (89.0, 90.0)),
        ("santiago_link", (-33.4254, -70.6331), (-33.4489, -70.6693)),
    ]
    for i in range(6):
        a = (round(rng.uniform(-85.0, 85.0), 6), round(rng.uniform(-180.0, 180.0), 6))
        b = (round(rng.uniform(-85.0, 85.0), 6), round(rng.uniform(-180.0, 180.0), 6))
        pairs.append((f"random_{i}", a, b))
    cases = []
    for name, a, b in pairs:
        cases.append({"name": name, "a": list(a), "b": list(b), "expected": terrain.bearing_deg(a, b)})
    return {
        "function": "geo::bearing_deg",
        "python": "terrain.bearing_deg(a, b)",
        "tolerance": 1e-9,
        "cases": cases,
    }


def _make_destination(rng: random.Random) -> dict:
    inputs = [
        ("zero_distance", -33.45, -70.66, 45.0, 0.0),
        ("due_north_10km", 0.0, 0.0, 0.0, 10_000.0),
        ("due_east_10km", 0.0, 0.0, 90.0, 10_000.0),
        ("due_south_10km", 0.0, 0.0, 180.0, 10_000.0),
        ("due_west_10km", 0.0, 0.0, 270.0, 10_000.0),
        ("antimeridian_east", 0.0, 179.9, 90.0, 50_000.0),
        ("antimeridian_west", 0.0, -179.9, 270.0, 50_000.0),
        ("across_north_pole", 89.5, 0.0, 0.0, 100_000.0),
        ("across_south_pole", -89.5, 10.0, 180.0, 100_000.0),
        ("santiago_30km_ne", -33.4254, -70.6331, 37.5, 30_000.0),
    ]
    for i in range(6):
        inputs.append(
            (
                f"random_{i}",
                round(rng.uniform(-80.0, 80.0), 6),
                round(rng.uniform(-180.0, 180.0), 6),
                round(rng.uniform(0.0, 360.0), 4),
                round(rng.uniform(100.0, 200_000.0), 2),
            )
        )
    cases = []
    for name, lat, lon, brg, dist in inputs:
        la, lo = coverage.destination(lat, lon, brg, dist)
        cases.append(
            {
                "name": name,
                "lat": lat,
                "lon": lon,
                "bearing_deg": brg,
                "dist_m": dist,
                "expected": [float(la), float(lo)],
            }
        )
    return {
        "function": "geo::destination",
        "python": "coverage.destination(lat, lon, bearing_deg, dist_m)",
        "tolerance": 1e-9,
        "cases": cases,
    }


def _make_great_circle(rng: random.Random) -> dict:
    inputs = [
        ("santiago_3pts", (-33.4254, -70.6331), (-33.4489, -70.6693), 3),
        ("santiago_11pts", (-33.4254, -70.6331), (-33.4489, -70.6693), 11),
        ("endpoints_2pts", (10.0, 20.0), (11.0, 21.0), 2),
        ("antimeridian_5pts", (0.0, 179.5), (0.0, -179.5), 5),
        ("antimeridian_south_7pts", (-16.5, 179.8), (-16.5, -179.8), 7),
        ("near_north_pole_5pts", (89.0, -45.0), (89.0, 135.0), 5),
        ("near_south_pole_5pts", (-89.0, 30.0), (-89.0, -120.0), 5),
        ("coincident_error", (-33.45, -70.66), (-33.45, -70.66), 5),
    ]
    for i in range(4):
        a = (round(rng.uniform(-80.0, 80.0), 6), round(rng.uniform(-179.0, 179.0), 6))
        b = (round(rng.uniform(-80.0, 80.0), 6), round(rng.uniform(-179.0, 179.0), 6))
        inputs.append((f"random_{i}", a, b, rng.choice([3, 5, 9])))
    cases = []
    for name, a, b, samples in inputs:
        try:
            lats, lons, dist = terrain.great_circle(a, b, samples)
            cases.append(
                {
                    "name": name,
                    "a": list(a),
                    "b": list(b),
                    "samples": samples,
                    "error": False,
                    "expected_lats": [float(v) for v in lats],
                    "expected_lons": [float(v) for v in lons],
                    "expected_distance_m": float(dist),
                }
            )
        except ValueError:
            cases.append({"name": name, "a": list(a), "b": list(b), "samples": samples, "error": True})
    return {
        "function": "geo::great_circle",
        "python": "terrain.great_circle(a, b, samples)",
        "tolerance": 1e-6,
        "cases": cases,
    }


def _make_sensitivity_dbm() -> dict:
    inputs = [
        ("sf6_125khz", 6, 125.0),
        ("sf7_125khz", 7, 125.0),
        ("sf7_250khz", 7, 250.0),
        ("sf8_250khz", 8, 250.0),
        ("sf8_500khz", 8, 500.0),
        ("sf9_125khz", 9, 125.0),
        ("sf10_250khz", 10, 250.0),
        ("sf11_250khz", 11, 250.0),
        ("sf12_62_5khz", 12, 62.5),
        ("sf12_31_25khz", 12, 31.25),
        ("sf11_812_5khz_wide", 11, 812.5),
        ("sf7_1625khz_wide", 7, 1625.0),
        ("invalid_sf5", 5, 125.0),
        ("invalid_sf13", 13, 125.0),
        ("invalid_sf0", 0, 125.0),
    ]
    cases = []
    for name, sf, bw in inputs:
        try:
            val = radio.sensitivity_dbm(sf, bw)
            cases.append({"name": name, "sf": sf, "bw_khz": bw, "error": False, "expected": float(val)})
        except ValueError:
            cases.append({"name": name, "sf": sf, "bw_khz": bw, "error": True})
    return {
        "function": "radio::sensitivity_dbm",
        "python": "radio.sensitivity_dbm(sf, bw_khz)",
        "tolerance": 1e-9,
        "cases": cases,
    }


def _make_verdict() -> dict:
    margins = [
        ("well_reachable", 25.5),
        ("exact_reachable_boundary", 10.0),
        ("just_below_reachable", 9.9999),
        ("mid_marginal", 4.2),
        ("exact_zero", 0.0),
        ("negative_zero", -0.0),
        ("just_below_zero", -0.0001),
        ("deep_unreachable", -45.0),
    ]
    cases = [{"name": name, "margin_db": m, "expected": link.verdict(m)} for name, m in margins]
    return {
        "function": "link::verdict",
        "python": "link.verdict(margin_db)",
        "tolerance": 0.0,
        "cases": cases,
    }


def _make_margin_db() -> dict:
    inputs = [
        (
            "us_long_fast_nominal",
            120.5,
            {
                "tx_power_dbm": 22.0,
                "antenna_gain_a_dbi": 2.0,
                "antenna_gain_b_dbi": 2.0,
                "cable_loss_db": 2.0,
                "sensitivity_dbm": -131.0,
            },
        ),
        (
            "eu868_asymmetric_gain",
            135.25,
            {
                "tx_power_dbm": 14.0,
                "antenna_gain_a_dbi": 5.8,
                "antenna_gain_b_dbi": 2.0,
                "cable_loss_db": 1.5,
                "sensitivity_dbm": -128.5,
            },
        ),
        (
            "zero_cable_loss_high_loss",
            180.0,
            {
                "tx_power_dbm": 20.0,
                "antenna_gain_a_dbi": 0.0,
                "antenna_gain_b_dbi": 0.0,
                "cable_loss_db": 0.0,
                "sensitivity_dbm": -137.0,
            },
        ),
        (
            "negative_antenna_gain",
            95.0,
            {
                "tx_power_dbm": 10.0,
                "antenna_gain_a_dbi": -1.5,
                "antenna_gain_b_dbi": 2.0,
                "cable_loss_db": 3.0,
                "sensitivity_dbm": -123.5,
            },
        ),
    ]
    cases = [
        {"name": name, "loss_db": loss, "radio": r, "expected": float(link.margin_db(loss, r))}
        for name, loss, r in inputs
    ]
    return {
        "function": "link::margin_db",
        "python": "link.margin_db(loss_db, r)",
        "tolerance": 1e-12,
        "cases": cases,
    }


def _make_fresnel_radius_m() -> dict:
    inputs = [
        ("midpoint_915mhz_10km", 5000.0, 10_000.0, 915.0),
        ("asymmetric_915mhz_10km", 2000.0, 10_000.0, 915.0),
        ("midpoint_868mhz_1km", 500.0, 1000.0, 868.0),
        ("midpoint_433mhz_20km", 10_000.0, 20_000.0, 433.0),
        ("midpoint_2400mhz_5km", 2500.0, 5000.0, 2400.0),
        ("midpoint_169mhz_50km", 25_000.0, 50_000.0, 169.0),
        ("endpoint_start", 0.0, 10_000.0, 915.0),
        ("endpoint_end", 10_000.0, 10_000.0, 915.0),
        ("short_100m", 30.0, 100.0, 915.0),
    ]
    cases = []
    for name, d_m, total_m, freq_mhz in inputs:
        wavelength = link.C_M_S / (freq_mhz * 1e6)
        r1 = math.sqrt(wavelength * d_m * (total_m - d_m) / total_m)
        cases.append(
            {
                "name": name,
                "d_m": d_m,
                "total_m": total_m,
                "freq_mhz": freq_mhz,
                "expected": r1,
            }
        )
    return {
        "function": "link::fresnel_radius_m",
        "python": "math.sqrt((link.C_M_S / (freq_mhz * 1e6)) * d_m * (total_m - d_m) / total_m)",
        "tolerance": 1e-9,
        "cases": cases,
    }


def _make_geometry(rng: random.Random) -> dict:
    # Build a profile with 7 distinct obstructions (> MAX_OBSTRUCTIONS = 5) to test sorting & truncation.
    multi = [100.0] * 31
    for idx, peak in [(3, 145.0), (7, 130.0), (11, 160.0), (15, 125.0), (19, 150.0), (23, 135.0), (27, 140.0)]:
        multi[idx] = peak

    profiles = [
        ("three_point_clear", [100.0, 80.0, 100.0], 500.0, 10.0, 10.0, 915.0),
        ("three_point_fresnel_intrusion", [100.0, 98.0, 100.0], 500.0, 5.0, 5.0, 915.0),
        ("three_point_blocked", [100.0, 120.0, 100.0], 500.0, 2.0, 2.0, 915.0),
        ("flat_10km_bulge", [500.0] * 21, 500.0, 2.0, 2.0, 915.0),
        ("clear_valley_868mhz", [500.0, 420.0, 350.0, 300.0, 340.0, 410.0, 520.0], 1000.0, 5.0, 5.0, 868.0),
        ("single_ridge_blocked", [100.0, 110.0, 130.0, 180.0, 140.0, 115.0, 100.0], 400.0, 3.0, 3.0, 915.0),
        ("seven_obstructions_top5", multi, 200.0, 2.0, 2.0, 915.0),
        ("asymmetric_heights_2400mhz", [10.0, 12.0, 18.0, 25.0, 15.0, 10.0], 300.0, 30.0, 2.0, 2400.0),
    ]
    for i in range(4):
        n = rng.choice([5, 12, 25])
        elev = [round(rng.uniform(0.0, 800.0), 2) for _ in range(n)]
        step = round(rng.uniform(30.0, 500.0), 1)
        ha = round(rng.uniform(1.0, 30.0), 1)
        hb = round(rng.uniform(1.0, 30.0), 1)
        freq = rng.choice([433.0, 868.0, 915.0, 2400.0])
        profiles.append((f"random_{i}", elev, step, ha, hb, freq))

    cases = []
    for name, elev, step, ha, hb, freq in profiles:
        g = link.geometry(elev, step, ha, hb, freq)
        cases.append(
            {
                "name": name,
                "elev_m": elev,
                "step_m": step,
                "h_a_m": ha,
                "h_b_m": hb,
                "freq_mhz": freq,
                "expected": g,
            }
        )
    return {
        "function": "link::geometry",
        "python": "link.geometry(elev_m, step_m, h_a_m, h_b_m, freq_mhz)",
        "tolerance": 1e-9,
        "cases": cases,
    }


def _make_grid_visibility(rng: random.Random) -> dict:
    nan = float("nan")
    grids = [
        ("flat_3x3", np.full((3, 3), 100.0), 8),
        (
            "central_peak_3x3",
            np.array([[10.0, 10.0, 10.0], [10.0, 50.0, 10.0], [10.0, 10.0, 10.0]]),
            8,
        ),
        ("single_cell_1x1", np.array([[42.0]]), 8),
        ("all_nan_3x3", np.full((3, 3), nan), 4),
        (
            "nan_border_5x5",
            np.array(
                [
                    [nan, nan, 10.0, nan, nan],
                    [nan, 20.0, 30.0, 20.0, nan],
                    [10.0, 30.0, 60.0, 30.0, 10.0],
                    [nan, 20.0, 30.0, 20.0, nan],
                    [nan, nan, 10.0, nan, nan],
                ]
            ),
            8,
        ),
        (
            "isolated_valid_cell",
            np.array([[nan, nan, nan], [nan, 100.0, nan], [nan, nan, nan]]),
            8,
        ),
        (
            "reach_1_slope_4x4",
            np.array(
                [
                    [10.0, 20.0, 30.0, 40.0],
                    [10.0, 20.0, 30.0, 40.0],
                    [10.0, 20.0, 30.0, 40.0],
                    [10.0, 20.0, 30.0, 40.0],
                ]
            ),
            1,
        ),
    ]
    for i in range(4):
        h, w = rng.choice([(4, 5), (6, 6), (7, 4)])
        reach = rng.choice([2, 4, 8])
        arr = np.empty((h, w), dtype=float)
        for r in range(h):
            for c in range(w):
                arr[r, c] = nan if rng.random() < 0.25 else round(rng.uniform(0.0, 1000.0), 1)
        grids.append((f"random_{i}", arr, reach))

    cases = []
    for name, grid, reach in grids:
        out = repeater._grid_visibility(grid, reach)
        h, w = grid.shape
        cases.append(
            {
                "name": name,
                "height": h,
                "width": w,
                "reach": reach,
                "z_grid": [_nan_to_none(v) for v in grid.ravel()],
                "expected": [float(v) for v in out.ravel()],
            }
        )
    return {
        "function": "repeater::grid_visibility",
        "python": "repeater._grid_visibility(z_grid, reach)",
        "tolerance": 1e-12,
        "cases": cases,
    }


def _make_widest_path(rng: random.Random) -> dict:
    nan = float("nan")
    graphs = [
        (
            "direct_and_two_hop",
            np.array(
                [
                    [nan, 5.0, 20.0],
                    [5.0, nan, 18.0],
                    [20.0, 18.0, nan],
                ]
            ),
            0,
            1,
            3,
        ),
        (
            "disconnected_all_nan",
            np.full((4, 4), nan),
            0,
            1,
            3,
        ),
        (
            "negative_margins_valid",
            np.array(
                [
                    [nan, -25.0, -5.0, nan],
                    [-25.0, nan, nan, -8.0],
                    [-5.0, nan, nan, -3.0],
                    [nan, -8.0, -3.0, nan],
                ]
            ),
            0,
            1,
            4,
        ),
        (
            "no_revisit_dst",
            np.array(
                [
                    [nan, 10.0, 30.0],
                    [10.0, nan, 25.0],
                    [30.0, 25.0, nan],
                ]
            ),
            0,
            1,
            3,
        ),
        (
            "chain_only_3_edges",
            np.array(
                [
                    [nan, nan, 15.0, nan],
                    [nan, nan, nan, 12.0],
                    [15.0, nan, nan, 18.0],
                    [nan, 12.0, 18.0, nan],
                ]
            ),
            0,
            1,
            4,
        ),
    ]
    for i in range(4):
        n = rng.choice([5, 7, 8])
        max_edges = rng.choice([3, 4, 5])
        w = np.full((n, n), nan)
        for u in range(n):
            for v in range(u + 1, n):
                if rng.random() < 0.65:
                    val = round(rng.uniform(-30.0, 40.0), 3)
                    w[u, v] = w[v, u] = val
        graphs.append((f"random_{i}", w, 0, 1, max_edges))

    cases = []
    for name, w, src, dst, max_edges in graphs:
        res = repeater._widest_path(w, src, dst, max_edges)
        n = len(w)
        cases.append(
            {
                "name": name,
                "n": n,
                "src": src,
                "dst": dst,
                "max_edges": max_edges,
                "weights": [_nan_to_none(v) for v in w.ravel()],
                "expected": [None if item is None else {"margin_db": float(item[0]), "path": item[1]} for item in res],
            }
        )
    return {
        "function": "repeater::widest_path",
        "python": "repeater._widest_path(weights, src, dst, max_edges)",
        "tolerance": 1e-12,
        "cases": cases,
    }


def main() -> None:
    rng = random.Random(SEED)
    generators = {
        "distance_m": _make_distance_m(rng),
        "bearing_deg": _make_bearing_deg(rng),
        "destination": _make_destination(rng),
        "great_circle": _make_great_circle(rng),
        "sensitivity_dbm": _make_sensitivity_dbm(),
        "verdict": _make_verdict(),
        "margin_db": _make_margin_db(),
        "fresnel_radius_m": _make_fresnel_radius_m(),
        "geometry": _make_geometry(rng),
        "grid_visibility": _make_grid_visibility(rng),
        "widest_path": _make_widest_path(rng),
    }
    for name, payload in generators.items():
        _write(name, payload)


if __name__ == "__main__":
    main()
