"""SVG terrain profile chart for link_check (#63): no network, synthetic terrain."""

import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest

from ridgehop import link, server, terrain

ANZ = "meshtastic/ANZ/LONG_FAST"
NS = {"s": "http://www.w3.org/2000/svg"}
A, B = (-33.40, -70.60), (-33.40, -70.49)


def hill_profile(a, b, samples):
    """10 km over flat ground at 500 m with a 60 m hill 3 km from A: blocks 10 m antennas."""
    d = np.arange(101) * 100.0
    return {"elevation_m": 500 + 60 * np.exp(-(((d - 3000) / 400) ** 2)), "step_m": 100.0, "distance_m": 10_000.0}


@pytest.fixture
def cache(monkeypatch, tmp_path):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    return tmp_path


def points(el) -> list[tuple[float, float]]:
    return [tuple(map(float, p.split(","))) for p in el.get("points").split()]


def by_id(root, id_: str):
    el = root.find(f".//*[@id='{id_}']")
    assert el is not None, f"no element with id={id_}"
    return el


def test_svg_written_next_to_coverage_outputs_and_parses(monkeypatch, cache):
    monkeypatch.setattr(terrain, "profile", hill_profile)
    out = link.link_check(A, B, ANZ, height_a_m=10, height_b_m=10, svg=True)
    path = Path(out["svg_path"])
    assert path.exists() and path.parent == cache / "coverage" and path.suffix == ".svg"
    assert "<svg" not in str(out)  # only the path is returned, not the chart

    root = ET.parse(path).getroot()
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    _, _, width, height = map(float, root.get("viewBox").split())

    ground = points(by_id(root, "terrain"))
    los = points(by_id(root, "los"))
    fresnel = points(by_id(root, "fresnel60"))
    assert by_id(root, "terrain").tag.endswith("polygon") and by_id(root, "fresnel60").tag.endswith("polygon")
    for x, y in ground + los + fresnel:
        assert 0 <= x <= width and 0 <= y <= height

    # A is on the left, B on the right, and the line of sight spans the whole plot.
    x0, x1 = los[0][0], los[-1][0]
    assert x0 < x1 and min(x for x, _ in ground) == pytest.approx(x0) and max(x for x, _ in ground) == pytest.approx(x1)
    # Up is higher: the hill top (3 km of 10 km) is the highest terrain point and pokes above the line of sight.
    top_x, top_y = min(ground, key=lambda p: p[1])
    assert (top_x - x0) / (x1 - x0) == pytest.approx(0.3, abs=0.02)
    assert top_y < los[0][1]
    # The 60 % Fresnel ellipse closes on the antennas and is widest mid-path.
    assert fresnel[0] == pytest.approx(los[0], abs=0.2)
    mid = [y for x, y in fresnel if abs((x - x0) / (x1 - x0) - 0.5) < 0.02]
    assert max(mid) - min(mid) > 10

    obstruction = by_id(root, "obstruction")
    ox = float(obstruction.get("cx"))
    assert (ox - x0) / (x1 - x0) == pytest.approx(out["main_obstruction"]["distance_km"] / 10, abs=0.02)

    texts = " ".join("".join(t.itertext()) for t in root.iter("{http://www.w3.org/2000/svg}text"))
    assert "Distance from A (km)" in texts and "Elevation (m)" in texts
    for axis in ("x-axis", "y-axis"):
        assert len(by_id(root, axis).findall(".//s:text", NS)) >= 3  # tick labels


def test_no_obstruction_marker_when_fresnel_zone_is_clear(monkeypatch, cache):
    monkeypatch.setattr(terrain, "profile", hill_profile)
    out = link.link_check(A, B, ANZ, height_a_m=200, height_b_m=200, svg=True)
    assert out["fresnel_clear"]
    root = ET.parse(out["svg_path"]).getroot()
    assert root.find(".//*[@id='obstruction']") is None
    by_id(root, "fresnel60")


def test_svg_off_by_default_leaves_output_unchanged(monkeypatch, cache):
    monkeypatch.setattr(terrain, "profile", hill_profile)
    default = link.link_check(A, B, ANZ, height_a_m=10)
    off = link.link_check(A, B, ANZ, height_a_m=10, svg=False)
    assert off == default and "svg_path" not in default
    assert not (cache / "coverage").exists()


def test_mcp_tool_svg_flag(monkeypatch, cache):
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(np.atleast_1d(lats)), 500.0))
    a, b = server.Point(lat=A[0], lon=A[1]), server.Point(lat=B[0], lon=B[1])
    assert "svg_path" not in server.link_check(a, b, html=False)
    res = server.link_check(a, b, html=False, svg=True)
    assert ET.parse(res["svg_path"]).getroot().find(".//*[@id='los']") is not None


def test_presets_sharing_a_frequency_get_their_own_svg(monkeypatch, cache):
    # All Meshtastic presets of a region share one frequency: comparing them must not overwrite the earlier chart.
    monkeypatch.setattr(terrain, "profile", hill_profile)
    long_fast = link.link_check(A, B, "meshtastic/US/LONG_FAST", height_a_m=10, height_b_m=10, svg=True)
    short_fast = link.link_check(A, B, "meshtastic/US/SHORT_FAST", height_a_m=10, height_b_m=10, svg=True)
    quieter = link.link_check(A, B, "meshtastic/US/LONG_FAST", height_a_m=10, height_b_m=10, tx_power_dbm=0, svg=True)
    runs = (long_fast, short_fast, quieter)
    assert len({r["radio"]["frequency_mhz"] for r in runs}) == 1
    assert len({r["margin_db"] for r in runs}) == 3
    assert len({r["svg_path"] for r in runs}) == 3
    for r in runs:  # each file still shows its own result
        title = ET.parse(r["svg_path"]).getroot().find("s:title", NS).text
        assert f"{r['verdict']} ({r['margin_db']:+.1f} dB)" in title
    # The same inputs give the same file.
    again = link.link_check(A, B, "meshtastic/US/LONG_FAST", height_a_m=10, height_b_m=10, svg=True)
    assert again["svg_path"] == long_fast["svg_path"]
