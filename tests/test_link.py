import asyncio

import numpy as np
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from ridgehop import link, radio, server, terrain

SAN_CRISTOBAL = (-33.4253, -70.6331)  # summit, Virgin statue
MANQUEHUE = (-33.35082, -70.58222)  # summit in GLO-30
PROVIDENCIA = (-33.4261, -70.6106)  # Pedro de Valdivia / Providencia
LO_BARNECHEA = (-33.3497, -70.5178)  # Lo Barnechea village
ANZ = "meshtastic/ANZ/LONG_FAST"  # Chile uses Meshtastic's ANZ region


def flat_profile(a, b, samples):
    return {"elevation_m": np.zeros(101), "step_m": 100.0, "distance_m": 10_000.0}


def test_link_check_reports_bearings_in_both_directions(monkeypatch):
    monkeypatch.setattr(terrain, "profile", flat_profile)
    result = link.link_check((60, 0), (60, 90), ANZ)
    assert result["bearing_a_to_b_deg"] == 49.1
    assert result["bearing_b_to_a_deg"] == 310.9


@pytest.mark.network
def test_clear_line_of_sight_san_cristobal_manquehue():
    r = link.link_check(SAN_CRISTOBAL, MANQUEHUE, ANZ, height_a_m=10, height_b_m=2)
    assert r["verdict"] == "reachable"
    assert r["line_of_sight"] and r["fresnel_clear"]
    assert r["obstructions"] == []
    assert r["propagation_mode"] == "line of sight"
    assert 9 < r["distance_km"] < 10
    assert r["itm_loss_db"] == pytest.approx(r["free_space_loss_db"], abs=3)


@pytest.mark.network
def test_blocked_providencia_lo_barnechea():
    r = link.link_check(PROVIDENCIA, LO_BARNECHEA, ANZ)
    assert r["verdict"] == "unreachable"
    assert not r["line_of_sight"]
    main = r["main_obstruction"]
    assert main["above_line_m"] > 100  # a hill, not a house
    assert 0 < main["distance_km"] < r["distance_km"]
    assert r["obstructions"] and r["obstructions"][0]["fresnel_clearance_ratio"] < 0
    assert r["itm_loss_db"] > r["free_space_loss_db"] + 30
    assert "blocks" in r["summary"]


@pytest.mark.network
def test_budget_arithmetic_and_overrides():
    base = link.link_check(SAN_CRISTOBAL, MANQUEHUE, ANZ, height_a_m=10)
    r = radio.resolve(ANZ)
    expected = (
        r["tx_power_dbm"] + r["antenna_gain_a_dbi"] + r["antenna_gain_b_dbi"] - r["cable_loss_db"] - base["itm_loss_db"]
    )
    assert base["received_power_dbm"] == pytest.approx(expected)
    assert base["margin_db"] == pytest.approx(expected - r["sensitivity_dbm"])

    louder = link.link_check(
        SAN_CRISTOBAL,
        MANQUEHUE,
        ANZ,
        height_a_m=10,
        tx_power_dbm=r["tx_power_dbm"] + 3,
        antenna_gain_a_dbi=r["antenna_gain_a_dbi"] + 4,
    )
    assert louder["margin_db"] == pytest.approx(base["margin_db"] + 7)
    assert louder["radio"]["tx_power_dbm"] == r["tx_power_dbm"] + 3


def test_cable_loss_and_sensitivity_overrides(monkeypatch):
    monkeypatch.setattr(terrain, "profile", flat_profile)
    r = radio.resolve(ANZ)
    base = link.link_check((60, 0), (60, 0.2), ANZ)
    assert base["radio"]["cable_loss_db"] == r["cable_loss_db"]

    lossier = link.link_check((60, 0), (60, 0.2), ANZ, cable_loss_db=r["cable_loss_db"] + 3)
    assert lossier["margin_db"] == pytest.approx(base["margin_db"] - 3, abs=1e-9)
    assert lossier["received_power_dbm"] == pytest.approx(base["received_power_dbm"] - 3, abs=1e-9)
    assert lossier["radio"]["cable_loss_db"] == r["cable_loss_db"] + 3

    better = link.link_check((60, 0), (60, 0.2), ANZ, sensitivity_dbm=-140)
    assert better["margin_db"] == pytest.approx(base["margin_db"] + r["sensitivity_dbm"] + 140, abs=1e-9)
    assert better["received_power_dbm"] == pytest.approx(base["received_power_dbm"], abs=1e-9)
    assert better["radio"]["sensitivity_dbm"] == -140

    no_cable = link.link_check((60, 0), (60, 0.2), ANZ, cable_loss_db=0)
    assert no_cable["radio"]["cable_loss_db"] == 0
    assert no_cable["margin_db"] == pytest.approx(base["margin_db"] + r["cable_loss_db"], abs=1e-9)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"cable_loss_db": -1},
        {"cable_loss_db": 20.1},
        {"cable_loss_db": float("nan")},
        {"sensitivity_dbm": -150.1},
        {"sensitivity_dbm": -99},
        {"sensitivity_dbm": float("nan")},
    ],
)
def test_cable_loss_and_sensitivity_out_of_range(kwargs):
    with pytest.raises(ValueError, match=next(iter(kwargs))):
        link.link_check(SAN_CRISTOBAL, MANQUEHUE, ANZ, **kwargs)


def _call_tool(**args):
    return asyncio.run(
        server.mcp.call_tool("link_check", {"a": {"lat": 60, "lon": 0}, "b": {"lat": 60, "lon": 0.2}, **args})
    )


@pytest.mark.parametrize(
    "args", [{"cable_loss_db": 0, "sensitivity_dbm": -150}, {"cable_loss_db": 20, "sensitivity_dbm": -100}]
)
def test_link_check_tool_accepts_cable_loss_and_sensitivity(monkeypatch, args):
    monkeypatch.setattr(terrain, "profile", flat_profile)
    res = _call_tool(preset=ANZ, **args)
    assert not res.is_error
    assert res.structured_content["radio"]["cable_loss_db"] == args["cable_loss_db"]
    assert res.structured_content["radio"]["sensitivity_dbm"] == args["sensitivity_dbm"]


@pytest.mark.parametrize(
    "args",
    [
        {"cable_loss_db": -0.5},
        {"cable_loss_db": 21},
        {"cable_loss_db": float("nan")},
        {"sensitivity_dbm": -151},
        {"sensitivity_dbm": -90},
    ],
)
def test_link_check_tool_rejects_out_of_range_cable_loss_and_sensitivity(monkeypatch, args):
    monkeypatch.setattr(terrain, "profile", flat_profile)
    with pytest.raises(ToolError, match=next(iter(args))):
        _call_tool(preset=ANZ, **args)


@pytest.mark.network
def test_freq_override_without_preset_uses_default_modem():
    r = link.link_check(SAN_CRISTOBAL, MANQUEHUE, freq_mhz=868.0, height_a_m=10)
    assert r["radio"]["frequency_mhz"] == 868.0
    assert r["radio"]["preset"] == radio.DEFAULT_PRESET
    assert any("outside the region band" in w for w in r["warnings"])


def test_geometry_earth_curvature_blocks_long_low_link():
    # 60 km over flat ground with 2 m antennas: Earth's bulge blocks the line.
    g = link.geometry(np.zeros(601), 100.0, 2, 2, 915)
    assert not g["line_of_sight"]
    assert g["main_obstruction"]["distance_km"] == pytest.approx(30, abs=1)


def test_geometry_fresnel_partially_blocked():
    # Clear line grazing an obstacle: line of sight, but the Fresnel zone is not clear.
    z = np.zeros(201)
    z[100] = 18.0  # obstacle at 1 km; line at 20 m; first Fresnel radius at 915 MHz ~9 m
    g = link.geometry(z, 10.0, 20, 20, 915)
    assert g["line_of_sight"]
    assert not g["fresnel_clear"]
    assert g["main_obstruction"]["distance_km"] == pytest.approx(1.0)
    assert len(g["obstructions"]) == 1


def test_geometry_lists_each_obstruction_once():
    z = np.zeros(401)
    z[100], z[300] = 25.0, 40.0  # two separate ridges
    g = link.geometry(z, 10.0, 20, 20, 915)
    assert [o["distance_km"] for o in g["obstructions"]] == pytest.approx([3.0, 1.0])  # worst first


@pytest.mark.parametrize(
    "margin,expected", [(25, "reachable"), (10, "reachable"), (5, "marginal"), (0, "marginal"), (-0.1, "unreachable")]
)
def test_verdict_thresholds(margin, expected):
    assert link.verdict(margin) == expected


def test_unknown_preset():
    with pytest.raises(ValueError, match="unknown preset"):
        link.link_check(SAN_CRISTOBAL, MANQUEHUE, "no_such_preset")


def test_negative_height_rejected():
    with pytest.raises(ValueError):
        link.link_check(SAN_CRISTOBAL, MANQUEHUE, ANZ, height_a_m=-1)


def bump_profile(index, height_m):
    """2 km of flat ground sampled every 10 m, with one terrain bump at `index`."""

    def profile(a, b, samples):
        z = np.zeros(201)
        z[index] = height_m
        return {"elevation_m": z, "step_m": 10.0, "distance_m": 2_000.0}

    return profile


def _endpoint_warnings(result):
    return [w for w in result["warnings"] if "check the coordinates or raise the antenna" in w]


@pytest.mark.parametrize("index,end", [(8, "A"), (192, "B")])
def test_link_check_warns_when_obstruction_blocks_next_to_an_endpoint(monkeypatch, index, end):
    # A 14 m bump 80 m from one antenna (2 m masts): 12 m above the A-B line, right next to the endpoint.
    monkeypatch.setattr(terrain, "profile", bump_profile(index, 14.0))
    r = link.link_check((60, 0), (60, 0.036), ANZ)
    assert not r["line_of_sight"]
    assert _endpoint_warnings(r) == [
        f"terrain 80 m from {end} is 12 m above the antenna line; check the coordinates or raise the antenna"
    ]


def test_link_check_warns_when_obstruction_intrudes_fresnel_next_to_an_endpoint(monkeypatch):
    # 30 m masts; a 28 m bump 80 m from A stays below the line but fills most of the first Fresnel zone there.
    monkeypatch.setattr(terrain, "profile", bump_profile(8, 28.0))
    r = link.link_check((60, 0), (60, 0.036), ANZ, height_a_m=30, height_b_m=30)
    assert r["line_of_sight"] and not r["fresnel_clear"]
    assert _endpoint_warnings(r) == [
        "terrain 80 m from A is 2 m below the antenna line, inside the first Fresnel zone; "
        "check the coordinates or raise the antenna"
    ]


def test_link_check_no_endpoint_warning_for_mid_path_obstruction(monkeypatch):
    monkeypatch.setattr(terrain, "profile", bump_profile(100, 14.0))  # same bump, 1 km from both ends
    r = link.link_check((60, 0), (60, 0.036), ANZ)
    assert not r["line_of_sight"]
    assert r["main_obstruction"]["distance_km"] == pytest.approx(1.0)
    assert _endpoint_warnings(r) == []


def test_link_check_no_endpoint_warning_when_nearby_terrain_is_clear(monkeypatch):
    # The bump is 80 m from A but well under the 30 m line and outside 60 % of the Fresnel zone.
    monkeypatch.setattr(terrain, "profile", bump_profile(8, 5.0))
    r = link.link_check((60, 0), (60, 0.036), ANZ, height_a_m=30, height_b_m=30)
    assert r["fresnel_clear"]
    assert _endpoint_warnings(r) == []


def ridge_profile(height_m: float = 35.0):
    """5 km flat ground with a ridge near B (4.0-4.5 km from A)."""

    def profile(a, b, samples):
        z = np.zeros(201)
        z[160:180] = height_m
        return {"elevation_m": z, "step_m": 25.0, "distance_m": 5_000.0}

    return profile


def test_find_min_height_ridge_needs_taller_mast():
    prof = ridge_profile(35.0)(None, None, None)
    r = radio.resolve(ANZ)
    assert link.evaluate(prof, r, 2.0, 2.0)["verdict"] == "unreachable"

    res_b = link.find_min_height(prof, r, "b", height_a_m=2.0, height_b_m=2.0, max_height_m=30.0)
    assert res_b["end"] == "b"
    assert res_b["start_height_m"] == 2.0
    assert res_b["marginal_height_m"] is not None and 2.0 < res_b["marginal_height_m"] <= 30.0
    assert res_b["reachable_height_m"] is not None and res_b["marginal_height_m"] <= res_b["reachable_height_m"] <= 30.0
    assert link.evaluate(prof, r, 2.0, res_b["reachable_height_m"])["verdict"] == "reachable"
    assert link.evaluate(prof, r, 2.0, res_b["reachable_height_m"] - 0.5)["verdict"] != "reachable"

    res_both = link.find_min_height(prof, r, "both", height_a_m=2.0, height_b_m=2.0, max_height_m=30.0)
    h_both = res_both["reachable_height_m"]
    assert h_both is not None
    assert link.evaluate(prof, r, h_both, h_both)["verdict"] == "reachable"

    # Raising only A (far from the ridge) reaches marginal within 30 m but not reachable.
    res_a = link.find_min_height(prof, r, "a", height_a_m=2.0, height_b_m=2.0, max_height_m=30.0)
    assert res_a["reachable_height_m"] is None and res_a["reachable_margin_db"] is None
    assert res_a["marginal_height_m"] is not None
    assert link.evaluate(prof, r, res_a["marginal_height_m"], 2.0)["verdict"] == "marginal"


def test_find_min_height_flat_link_needs_no_taller_mast():
    prof = {"elevation_m": np.zeros(101), "step_m": 20.0, "distance_m": 2_000.0}
    r = radio.resolve(ANZ)
    res = link.find_min_height(prof, r, "b", height_a_m=2.0, height_b_m=2.0, max_height_m=30.0)
    assert res["reachable_height_m"] == 2.0
    assert res["marginal_height_m"] == 2.0
    assert res["reachable_margin_db"] is not None and res["reachable_margin_db"] >= link.MARGIN_OK_DB


def test_find_min_height_not_found_above_max():
    prof = ridge_profile(300.0)(None, None, None)
    r = radio.resolve(ANZ)
    res = link.find_min_height(prof, r, "both", height_a_m=2.0, height_b_m=2.0, max_height_m=30.0)
    assert res["reachable_height_m"] is None
    assert res["reachable_margin_db"] is None
    assert res["marginal_height_m"] is None
    assert res["marginal_margin_db"] is None


def test_find_min_height_never_below_user_height():
    prof = flat_profile(None, None, None)
    r = radio.resolve(ANZ)
    res_a = link.find_min_height(prof, r, "a", height_a_m=8.0, height_b_m=2.0, max_height_m=30.0)
    assert res_a["start_height_m"] == 8.0 and res_a["reachable_height_m"] == 8.0
    res_both = link.find_min_height(prof, r, "both", height_a_m=8.0, height_b_m=2.0, max_height_m=30.0)
    assert res_both["start_height_m"] == 8.0 and res_both["reachable_height_m"] == 8.0


def test_find_min_height_validation():
    prof = flat_profile(None, None, None)
    r = radio.resolve(ANZ)
    with pytest.raises(ValueError, match="min_height"):
        link.find_min_height(prof, r, "c")
    with pytest.raises(ValueError, match="max_height_m"):
        link.find_min_height(prof, r, "a", height_a_m=15.0, max_height_m=10.0)
    with pytest.raises(ValueError, match="step_m"):
        link.find_min_height(prof, r, "a", step_m=0)


def test_link_check_min_height_reuses_sampled_profile(monkeypatch):
    calls = 0

    def counting_profile(a, b, samples):
        nonlocal calls
        calls += 1
        return ridge_profile(35.0)(a, b, samples)

    monkeypatch.setattr(terrain, "profile", counting_profile)
    plain = link.link_check((60, 0), (60, 0.09), ANZ)
    assert "min_height" not in plain
    assert calls == 1

    with_mh = link.link_check((60, 0), (60, 0.09), ANZ, min_height="b", max_height_m=30.0)
    assert calls == 2  # one profile call per link_check, none extra for the height sweep
    assert with_mh["min_height"]["end"] == "b"
    assert with_mh["min_height"]["reachable_height_m"] is not None


def test_link_check_min_height_clutter_raises_answer(monkeypatch):
    from ridgehop import clutter

    monkeypatch.setattr(terrain, "profile", ridge_profile(35.0))
    # Built-up clutter (12 m typical height) at both ends; raising both clears the ridge and the clutter.
    monkeypatch.setattr(clutter, "land_cover", lambda lat, lon: 50)
    plain = link.link_check((60, 0), (60, 0.09), ANZ, min_height="both", max_height_m=30.0)
    with_clutter = link.link_check((60, 0), (60, 0.09), ANZ, clutter=True, min_height="both", max_height_m=30.0)
    assert plain["min_height"]["marginal_height_m"] is not None
    assert with_clutter["min_height"]["marginal_height_m"] is not None
    assert with_clutter["min_height"]["marginal_height_m"] > plain["min_height"]["marginal_height_m"]
    h = with_clutter["min_height"]["reachable_height_m"]
    assert h is not None
    rerun = link.link_check((60, 0), (60, 0.09), ANZ, clutter=True, height_a_m=h, height_b_m=h)
    assert rerun["verdict"] == "reachable"
    assert rerun["margin_db"] == pytest.approx(with_clutter["min_height"]["reachable_margin_db"])


def test_link_check_min_height_clutter_start_margin_matches_link_check(monkeypatch):
    from ridgehop import clutter

    def short_flat(a, b, samples):
        return {"elevation_m": np.zeros(101), "step_m": 20.0, "distance_m": 2_000.0}

    monkeypatch.setattr(terrain, "profile", short_flat)
    monkeypatch.setattr(clutter, "land_cover", lambda lat, lon: 50)  # built-up
    res = link.link_check((60, 0), (60, 0.036), ANZ, clutter=True, min_height="b", max_height_m=30.0)
    assert res["verdict"] == "reachable"
    assert res["min_height"]["reachable_height_m"] == 2.0
    assert res["min_height"]["reachable_margin_db"] == pytest.approx(res["margin_db"])


def test_find_min_height_exact_bounds_with_high_precision_float():
    prof = {"elevation_m": np.zeros(101), "step_m": 20.0, "distance_m": 2_000.0}
    r = radio.resolve(ANZ)
    h = 2.0000006
    res = link.find_min_height(prof, r, "a", height_a_m=h, height_b_m=2.0, max_height_m=h)
    assert res["reachable_height_m"] == h


def test_glo90_fallback_reported_across_commands(monkeypatch, tmp_path, capsys):
    import json

    import rasterio
    from rasterio.transform import from_bounds

    from ridgehop import cli, coverage, mesh, repeater, server

    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    terrain._load.cache_clear()
    mesh._profile.cache_clear()

    name30 = terrain.tile_name(40.18, 44.51)
    name90 = terrain._glo90_name(name30)
    (tmp_path / f"{name30}.missing").touch()
    p90 = tmp_path / f"{name90}.tif"
    tf = from_bounds(44.0, 40.0, 45.0, 41.0, 8, 8)
    with rasterio.open(p90, "w", "GTiff", 8, 8, 1, "EPSG:4326", tf, "float32") as ds:
        ds.write(np.full((8, 8), 1000.0, dtype=np.float32), 1)

    a, b = (40.18, 44.51), (40.22, 44.55)

    def assert_fallback(res):
        assert res["terrain_fallback"] == ["N40_00_E044_00"]
        assert "GLO-90" in res["attribution"]
        assert any("N40_00_E044_00" in w and "GLO-90" in w for w in res["warnings"])

    assert_fallback(link.link_check(a, b, ANZ))
    assert_fallback(coverage.coverage(a, 1.0, ANZ, radials=8))
    assert_fallback(repeater.suggest_repeater(a, b, ANZ, search_radius_km=1.0, max_results=2))
    nodes = [{"name": "A", "lat": a[0], "lon": a[1]}, {"name": "B", "lat": b[0], "lon": b[1]}]
    assert_fallback(mesh.mesh_check(nodes, ANZ, bridges=False))
    # Cached mesh profile must still report the GLO-90 fallback.
    assert_fallback(mesh.mesh_check(nodes, ANZ, bridges=False))
    assert_fallback(server.elevation_profile(server.Point(lat=a[0], lon=a[1]), server.Point(lat=b[0], lon=b[1]), 10))

    # CLI text output shows the one-line warning for check, profile, and mesh.
    assert cli.main(["check", "40.18,44.51", "40.22,44.55", "--preset", ANZ]) in (0, 1, 2)
    out = capsys.readouterr().out
    assert "warning:" in out and "N40_00_E044_00" in out and "GLO-90" in out

    assert cli.main(["profile", "40.18,44.51", "40.22,44.55", "--samples", "10"]) == 0
    out = capsys.readouterr().out
    assert "warning:" in out and "N40_00_E044_00" in out and "GLO-90" in out

    nodes_file = tmp_path / "nodes.json"
    nodes_file.write_text(json.dumps(nodes), encoding="utf-8")
    assert cli.main(["mesh", str(nodes_file), "--preset", ANZ, "--no-repeaters"]) in (0, 1, 2)
    out = capsys.readouterr().out
    assert "warning:" in out and "N40_00_E044_00" in out and "GLO-90" in out

    terrain._load.cache_clear()
    mesh._profile.cache_clear()
