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
