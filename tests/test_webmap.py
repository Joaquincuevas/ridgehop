"""The web map's Python side (src/ridgehop/webmap.py), which the browser runs through Pyodide. Offline."""

import json
import subprocess
import sys

import numpy as np
import pytest

from ridgehop import check_profile, cli, coverage, link, repeater, terrain, webmap

A, B = (-33.4253, -70.6331), (-33.3934, -70.5853)
PRESET = "meshtastic/US/LONG_FAST"


def test_sample_points_are_the_points_profile_reads(monkeypatch):
    seen = {}

    def fake_elevation(lats, lons):
        seen["lats"], seen["lons"] = np.asarray(lats), np.asarray(lons)
        return np.zeros(len(lats))

    monkeypatch.setattr(terrain, "elevation", fake_elevation)
    prof = terrain.profile(A, B)
    pts = terrain.sample_points(A, B)
    assert np.array_equal(pts["lats"], seen["lats"]) and np.array_equal(pts["lons"], seen["lons"])
    assert pts["step_m"] == prof["step_m"] and pts["distance_m"] == prof["distance_m"]


def test_plan_matches_terrain_spacing_and_is_json():
    p = webmap.plan(list(A), list(B))
    pts = terrain.sample_points(A, B)
    assert len(p["lats"]) == len(pts["lats"])
    assert p["step_m"] == pytest.approx(pts["step_m"])
    json.dumps(p)


@pytest.mark.parametrize(
    ("a", "b", "message"),
    [((0, 0), (0, 0), "same point"), ((91, 0), (0, 1), "out of range"), ((0, 0), (0, 30), "2000 km")],
)
def test_plan_rejects_bad_links(a, b, message):
    with pytest.raises(ValueError, match=message):
        webmap.plan(a, b)


def test_check_matches_check_profile_and_draws_the_obstruction():
    p = webmap.plan(A, B)
    n = len(p["lats"])
    hill = (300 * np.exp(-(((np.arange(n) - n / 2) / (n / 10)) ** 2)) + 600).tolist()
    r = webmap.check(A, B, hill, p["step_m"], PRESET, 2, 10, p["lats"], p["lons"])
    ref = check_profile(hill, p["step_m"], PRESET, height_a_m=2, height_b_m=10)
    assert r["verdict"] == ref["verdict"]
    assert r["margin_db"] == pytest.approx(ref["margin_db"])
    assert r["line_of_sight"] is False and r["fresnel_clear"] is False
    assert r["obstruction_at"] is not None and r["profile"]["obstruction"] == r["main_obstruction"]
    assert len(r["profile"]["d_km"]) == len(r["profile"]["terrain_m"])
    assert r["command"] == (
        "uvx ridgehop check -33.42530,-70.63310 -33.39340,-70.58530 "
        "--preset meshtastic/US/LONG_FAST --height-a 2 --height-b 10"
    )
    json.dumps(r, default=float)


def test_check_on_a_clear_path_has_no_obstruction_marker():
    p = webmap.plan(A, B)
    flat = [500.0] * len(p["lats"])
    r = webmap.check(A, B, flat, p["step_m"], PRESET, 30, 30, p["lats"], p["lons"])
    assert r["fresnel_clear"] is True
    assert r["obstruction_at"] is None and r["profile"]["obstruction"] is None


def test_unknown_preset_is_a_value_error():
    p = webmap.plan(A, B)
    with pytest.raises(ValueError):
        webmap.check(A, B, [0.0] * len(p["lats"]), p["step_m"], "meshtastic/XX/NOPE")


def test_webmap_imports_without_what_pyodide_lacks():
    # The web map installs the ridgehop wheel without its dependencies (docs/site/playground/app.js).
    code = "import sys\nfor m in ('rasterio', 'mcp', 'jsonschema'): sys.modules[m] = None\nimport ridgehop.webmap\n"
    subprocess.run([sys.executable, "-c", code], check=True)


# --- Find a spot (SpotSearch) ---

RIDGE_A, RIDGE_B = (0.0, 0.0), (0.0, 0.09)  # 10 km apart


def _ridge(lats, lons):
    """A 300 m ridge across the middle of the link, with its highest point a little to the north."""
    lats, lons = np.asarray(lats), np.asarray(lons)
    return 300 * np.exp(-(((lons - 0.045) / 0.008) ** 2)) * np.exp(-(((lats - 0.004) / 0.02) ** 2))


def _run(search):
    p = search.step()
    while p["done"] < p["total"]:
        p = search.step()
    return search.result()


def test_find_a_spot_agrees_with_ridgehop_repeater(monkeypatch):
    r = _run(webmap.SpotSearch(RIDGE_A, RIDGE_B, PRESET, _ridge, spot_height_m=5))
    monkeypatch.setattr(terrain, "elevation", _ridge)
    ref = repeater.suggest_repeater(RIDGE_A, RIDGE_B, PRESET, repeater_height_m=5)
    assert ref["direct_link"]["verdict"] == r["direct"]["verdict"] == "unreachable"
    assert r["evaluated"] == ref["candidates_evaluated"]
    assert r["radius_km"] == ref["assumptions"]["search_radius_km"]
    assert r["spots"][0]["verdict"] == "reachable"
    # The same five spots; the page may list them in a different order.
    mine = sorted(r["spots"], key=lambda s: -s["margin_db"])
    for s, c in zip(mine, ref["candidates"], strict=True):
        assert s["margin_db"] == pytest.approx(c["min_margin_db"], abs=0.1)
        assert s["at"] == pytest.approx([c["lat"], c["lon"]], abs=1e-5)
        assert s["margin_db"] == min(s["a"]["margin_db"], s["b"]["margin_db"])
    json.dumps(r)


def test_checking_a_listed_hop_gives_the_listed_margin():
    spot = _run(webmap.SpotSearch(RIDGE_A, RIDGE_B, PRESET, _ridge, spot_height_m=3))["spots"][0]
    p = webmap.plan(RIDGE_A, spot["at"])
    hop = webmap.check(RIDGE_A, spot["at"], _ridge(p["lats"], p["lons"]).tolist(), p["step_m"], PRESET, 2, 3)
    assert hop["margin_db"] == pytest.approx(spot["a"]["margin_db"], abs=1e-6)


def test_a_spot_that_only_works_on_one_pixel_is_not_first(monkeypatch):
    def fake_hop(p, q, r, h_p, h_q):
        spot = q if p == RIDGE_A else p
        sharp = abs(spot[1] - 0.03) < 0.001  # the best margin, but only exactly there
        margin = (50.0 if spot == (0.0, 0.03) else -5.0) if sharp else 20.0
        return {"distance_km": 1.0, "margin_db": margin, "verdict": link.verdict(margin), "line_of_sight": True}

    sites = [(0.0, 0.03, 300.0), (0.0, 0.05, 290.0)] + [(0.01 * i, 0.06, 200.0) for i in range(1, 5)]
    monkeypatch.setattr(repeater, "_high_points", lambda *a: sites)
    monkeypatch.setattr(repeater, "_hop", fake_hop)
    spots = _run(webmap.SpotSearch(RIDGE_A, RIDGE_B, PRESET, _ridge))["spots"]
    assert (spots[-1]["at"], spots[-1]["margin_db"], spots[-1]["nearby_ok"]) == ([0.0, 0.03], 50.0, 0)
    assert spots[0]["nearby_ok"] == 4


def test_find_a_spot_waits_for_terrain_and_resumes():
    ready = False

    def sample(lats, lons):
        if not ready:
            raise webmap.TerrainMissing
        return _ridge(lats, lons)

    search = webmap.SpotSearch(RIDGE_A, RIDGE_B, PRESET, sample)
    assert search.step() == {"needs_terrain": True, "done": 0, "total": 1}
    with pytest.raises(RuntimeError):
        search.result()
    ready = True
    p = search.step()
    assert not p["needs_terrain"] and p["done"] == 0 and p["total"] > 0
    ready = False
    assert search.step()["done"] == 0  # the same candidate is scored again, not skipped
    ready = True
    assert search.step()["done"] == 1


def test_find_a_spot_command_repeats_the_search(monkeypatch):
    search = webmap.SpotSearch(A, B, PRESET, lambda la, lo: np.zeros(len(la)), height_b_m=10, spot_height_m=2.5)
    search.step()
    cmd = search.result()["command"]
    assert cmd == (
        "uvx ridgehop repeater -33.42530,-70.63310 -33.39340,-70.58530 "
        "--preset meshtastic/US/LONG_FAST --height-a 2 --height-b 10 --repeater-height 2.5"
    )
    seen = {}
    monkeypatch.setattr(repeater, "suggest_repeater", lambda a, b, preset, **kw: seen.update(kw, a=a, b=b) or {})
    with pytest.raises(KeyError):  # the fake result has nothing to print
        cli.main(cmd.split()[2:])
    assert (seen["a"], seen["b"]) == (A, B)
    assert (seen["height_a_m"], seen["height_b_m"], seen["repeater_height_m"]) == (2, 10, 2.5)


def test_find_a_spot_with_few_or_no_candidates_ends(monkeypatch):
    flat = webmap.SpotSearch(A, B, PRESET, lambda la, lo: np.zeros(len(la)))
    monkeypatch.setattr(repeater, "_high_points", lambda *a: [])
    assert flat.step() == {"needs_terrain": False, "done": 0, "total": 0}
    assert flat.result()["spots"] == []
    monkeypatch.setattr(repeater, "_high_points", lambda *a: [(-33.41, -70.61, 0.0)])
    assert len(_run(webmap.SpotSearch(A, B, PRESET, lambda la, lo: np.zeros(len(la))))["spots"]) == 1


def test_elevation_source_is_only_used_inside_the_block(monkeypatch):
    monkeypatch.setattr(terrain, "_load", lambda name: None)  # every tile is sea
    with terrain.elevation_source(lambda la, lo: np.full(len(la), 7.0)):
        assert terrain.elevation(10, 20).tolist() == [7.0]
        with pytest.raises(ValueError, match="out of range"):
            terrain.elevation(91, 0)
    assert terrain.elevation(10, 20).tolist() == [0.0]


# --- How far A reaches (CoverageSweep) ---


def test_coverage_agrees_with_ridgehop_coverage(monkeypatch, tmp_path):
    sweep = webmap.CoverageSweep(RIDGE_A, 10, PRESET, _ridge, height_a_m=8, height_b_m=3)
    r = _run(sweep)
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    monkeypatch.setattr(terrain, "elevation", lambda la, lo: _ridge(np.atleast_1d(la), np.atleast_1d(lo)))
    seen, cli_sweep = [], coverage.sweep
    monkeypatch.setattr(coverage, "sweep", lambda *a: seen.append(cli_sweep(*a)) or seen[-1])
    ref = coverage.coverage(RIDGE_A, 10, PRESET, height_m=8, rx_height_m=3)
    margin = seen[0][0]
    assert np.array_equal(sweep.margin, margin)
    for band in ("reachable", "marginal"):
        assert r[band]["area_km2"] == pytest.approx(ref["stats"][band]["area_km2"])
        assert r[band]["max_distance_km"] == ref["stats"][band]["max_distance_km"]
        assert 0 < r[band]["share"] <= 1
    grid = sweep.bands().reshape(sweep.grid()["radials"], sweep.grid()["points"])
    assert np.array_equal(grid == 3, margin >= link.MARGIN_OK_DB) and np.array_equal(grid >= 2, margin >= 0)
    assert set(np.unique(grid)) == {1, 2, 3}  # the ridge leaves part of the circle in shadow
    json.dumps(r)


def test_coverage_shows_whole_directions_far_apart_first():
    sweep = webmap.CoverageSweep(RIDGE_A, 1, PRESET, _ridge)
    n = sweep.grid()["points"]
    with pytest.raises(RuntimeError):
        sweep.result()
    assert sweep.step()["done"] == 0  # the first step reads the terrain
    assert not sweep.bands().any()
    p = sweep.step(budget_s=0)
    while p["done"] < 15 * n + 1:  # one point per step
        assert p["directions"] == p["done"] // n
        p = sweep.step(budget_s=0)
    shown = np.flatnonzero(sweep.bands().reshape(-1, n).any(axis=1))
    assert shown.tolist() == list(range(0, 120, 8))  # the direction in progress does not show yet
    with pytest.raises(RuntimeError):
        sweep.result()
    _run(sweep)
    assert sweep.bands().all()


def test_coverage_waits_for_terrain_and_resumes():
    ready = False

    def sample(lats, lons):
        if not ready:
            raise webmap.TerrainMissing
        return _ridge(lats, lons)

    sweep = webmap.CoverageSweep(RIDGE_A, 1, PRESET, sample)
    assert sweep.step()["needs_terrain"] and sweep.step()["needs_terrain"]
    ready = True
    assert not sweep.step()["needs_terrain"]
    assert _run(sweep)["elevation_a_m"] == pytest.approx(_ridge(0.0, 0.0))


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"radius_km": 0.5}, "radius must be between 1 and 30"),
        ({"radius_km": 31}, "radius must be between 1 and 30"),
        ({"radius_km": float("nan")}, "radius must be between"),
        ({"a": (91, 0)}, "out of range"),
        ({"height_b_m": -1}, "height_b_m"),
        ({"preset": "meshtastic/XX/NOPE"}, "preset"),
    ],
)
def test_coverage_rejects_bad_input(kwargs, message):
    with pytest.raises(ValueError, match=message):
        webmap.CoverageSweep(**{"a": A, "radius_km": 5, "preset": PRESET, "elevation": _ridge} | kwargs)


def test_coverage_command_repeats_the_sweep(monkeypatch):
    cmd = _run(webmap.CoverageSweep(A, 1, PRESET, _ridge, height_a_m=8, height_b_m=1.5))["command"]
    assert cmd == (
        "uvx ridgehop coverage -33.42530,-70.63310 --radius 1 --preset meshtastic/US/LONG_FAST "
        "--height 8 --rx-height 1.5 --html coverage.html"
    )
    seen = {}
    monkeypatch.setattr(coverage, "coverage", lambda *a, **kw: seen.update(kw, args=a) or {})
    with pytest.raises(KeyError):  # the fake result has nothing to print
        cli.main(cmd.split()[2:])
    assert seen["args"] == (A, 1, PRESET)
    assert (seen["height_m"], seen["rx_height_m"], seen["radials"]) == (8, 1.5, webmap.RADIALS)
