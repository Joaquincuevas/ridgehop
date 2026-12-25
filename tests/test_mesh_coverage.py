import json
import math
import re
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from ridgehop import cli, coverage, mesh, mesh_coverage, radio, terrain, viewer

ANZ = "meshtastic/ANZ/LONG_FAST"
SHORT = "meshtastic/ANZ/SHORT_FAST"


@pytest.fixture(autouse=True)
def cache(monkeypatch, tmp_path):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path / "cache"))
    mesh._profile.cache_clear()
    yield
    mesh._profile.cache_clear()


@pytest.fixture
def flat_terrain(monkeypatch):
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(np.atleast_1d(lats)), 500.0))


@pytest.fixture
def hilly_terrain(monkeypatch):
    """Ridges 60 m high every ~2 km, so coverage has shadows and both bands."""

    def elevation(lats, lons):
        la, lo = np.atleast_1d(lats), np.atleast_1d(lons)
        return 500 + 60 * np.sin(la * 340) * np.sin(lo * 290)

    monkeypatch.setattr(terrain, "elevation", elevation)


def node(name, lat, lon, height_m=2.0, preset=None):
    return {"name": name, "lat": lat, "lon": lon, "height_m": height_m, "preset": preset}


def merge(nodes, radius_km=2.0, **kw):
    return mesh_coverage.mesh_coverage(mesh.normalize(nodes), ANZ, radius_km=radius_km, workers=1, **kw)


def contains(feature, lat, lon):
    """Even-odd test over every ring, so holes count."""
    inside = False
    for poly in feature["geometry"]["coordinates"]:
        for ring in poly:
            for (x0, y0), (x1, y1) in zip(ring, ring[1:], strict=False):
                if (y0 > lat) != (y1 > lat) and lon < x0 + (lat - y0) * (x1 - x0) / (y1 - y0):
                    inside = not inside
    return inside


def best_nodes(out, lat, lon):
    return {f["properties"]["best_node"] for f in out["geojson"]["features"] if contains(f, lat, lon)}


@pytest.mark.parametrize("lat", [-33.4, 0.0, 65.0])
def test_one_node_matches_coverage(hilly_terrain, lat):
    out = merge([node("a", lat, -70.6)], 5.0)
    one = coverage.coverage((lat, -70.6), 5.0, ANZ)["stats"]
    assert one["marginal"]["area_km2"] > 1 and one["reachable"]["area_km2"] < 0.9 * math.pi * 25
    for band in ("reachable", "marginal"):
        assert out[f"{band}_km2"] == pytest.approx(one[band]["area_km2"], rel=0.03)
    assert out["area_km2"] == out["nodes"][0]["only_this_node_km2"] and out["overlap_km2"] == 0


def test_smallest_radius_matches_coverage(flat_terrain):
    out = merge([node("a", -33.4, -70.6)], 0.5)
    assert out["area_km2"] == pytest.approx(
        coverage.coverage((-33.4, -70.6), 0.5, ANZ)["stats"]["reachable"]["area_km2"], rel=0.03
    )


def test_two_far_nodes_add_up(flat_terrain):
    a, b = node("a", -33.4, -70.6), node("b", -20.0, -60.0)
    out = merge([a, b])
    apart = merge([a])["area_km2"] + merge([b])["area_km2"]
    assert out["area_km2"] == pytest.approx(apart, rel=0.01)
    assert out["overlap_km2"] == 0
    assert sum(n["only_this_node_km2"] for n in out["nodes"]) == pytest.approx(out["area_km2"], abs=0.02)


def test_two_nodes_in_the_same_place_cover_once(flat_terrain):
    a, b = node("a", -33.4, -70.6), node("b", -33.4, -70.6)
    out = merge([a, b])
    assert out["area_km2"] == merge([a])["area_km2"] == out["overlap_km2"]
    assert [n["only_this_node_km2"] for n in out["nodes"]] == [0, 0]


def test_partial_overlap(flat_terrain):
    r, d = 2.02, 2.0  # km; the sweep reaches half a step beyond the last point
    lon = -70.6 + math.degrees(d * 1000 / (terrain.EARTH_RADIUS_M * math.cos(math.radians(-33.4))))
    out = merge([node("a", -33.4, -70.6), node("b", -33.4, lon)])
    lens = 2 * r**2 * math.acos(d / (2 * r)) - d / 2 * math.sqrt(4 * r**2 - d**2)
    assert out["overlap_km2"] == pytest.approx(lens, rel=0.05)
    assert sum(n["area_km2"] for n in out["nodes"]) - out["overlap_km2"] == pytest.approx(out["area_km2"], abs=0.03)


def test_best_node_per_area(flat_terrain):
    # On flat ground with equal antennas, the best node is the closest one.
    out = merge([node("west", -33.4, -70.61), node("east", -33.4, -70.59)])
    for name, lon in (("west", -70.6123), ("west", -70.6023), ("east", -70.5977), ("east", -70.5877)):
        assert best_nodes(out, -33.4012, lon) == {name}
    assert best_nodes(out, -33.45, -70.6) == set()


def test_best_node_uses_its_own_height(hilly_terrain):
    low, high = node("low", -33.4, -70.6, 2.0), node("high", -33.4, -70.6, 60.0)
    out = merge([low, high])
    area = {n["name"]: n["area_km2"] for n in out["nodes"]}
    assert area["high"] > area["low"]
    assert out["nodes"][0]["name"] == "high" and out["nodes"][0]["only_this_node_km2"] > 0


def test_polygons_match_the_areas_and_do_not_overlap(hilly_terrain):
    out = merge([node("a", -33.4, -70.6), node("b", -33.41, -70.59)], 3.0)
    k = math.radians(1) * terrain.EARTH_RADIUS_M / 1000
    for f in out["geojson"]["features"]:
        area = 0.0
        for poly in f["geometry"]["coordinates"]:
            for ring in poly:
                assert ring[0] == ring[-1]
                p = (np.array(ring) - [-70.6, -33.4]) * [k * math.cos(math.radians(-33.405)), k]
                area += (p[:-1, 0] * p[1:, 1] - p[1:, 0] * p[:-1, 1]).sum() / 2
        assert area == pytest.approx(f["properties"]["area_km2"], rel=0.02)  # holes run the other way
    drawn = sum(f["properties"]["area_km2"] for f in out["geojson"]["features"])
    assert drawn == pytest.approx(out["area_km2"], abs=0.05)


def test_nodes_across_the_antimeridian_overlap(flat_terrain):
    out = merge([node("a", -17.0, 179.999), node("b", -17.0, -179.999)])
    assert out["overlap_km2"] > 0.8 * out["area_km2"]


def test_node_on_another_preset_is_reported(flat_terrain):
    a, b, c = node("a", -33.4, -70.6), node("b", -33.41, -70.6), node("c", -33.4, -70.6, preset=SHORT)
    out = merge([c, a, b])
    assert out["preset"] == ANZ and out["not_merged"] == [{"name": "c", "preset": SHORT}]
    assert {n["name"] for n in out["nodes"]} == {"a", "b"}
    assert out["area_km2"] == merge([a, b])["area_km2"]


@pytest.mark.parametrize("radius", [0.4, 101, math.nan])
def test_radius_limits(radius):
    with pytest.raises(ValueError, match="between 0.5 and 100"):
        merge([node("a", -33.4, -70.6)], radius)


@pytest.fixture
def nodes_file(tmp_path):
    path = tmp_path / "nodes.json"
    rows = [node("Ñuñoa", -33.4, -70.6), node("b", -33.405, -70.6), node("c", -33.4, -70.61, preset=SHORT)]
    path.write_text(json.dumps(rows), encoding="utf-8")
    return str(path)


def run_mesh(capsys, *args):
    code = cli.main(["mesh", *args, "--preset", ANZ, "--no-repeaters", "--no-color"])
    out, err = capsys.readouterr()
    assert code in (0, 1, 2), err
    return out


def test_cli_outputs(flat_terrain, capsys, nodes_file, tmp_path):
    files = {k: tmp_path / f"m.{k}" for k in ("html", "geojson", "kml")}
    flags = [x for k, p in files.items() for x in (f"--{k}", str(p))]
    text = run_mesh(capsys, nodes_file, "--coverage", "--coverage-radius", "1", *flags)
    assert "Within 1 km of each node, 2 nodes cover" in text and "only this node km²" in text
    assert f"not merged: c uses {SHORT}, not {ANZ}" in text

    fc = json.loads(files["geojson"].read_text(encoding="utf-8"))
    kinds = [f["geometry"]["type"] for f in fc["features"]]
    assert kinds[:2] == ["MultiPolygon", "MultiPolygon"] and "MultiPolygon" not in kinds[2:]

    ns = {"k": "http://www.opengis.net/kml/2.2"}
    names = [e.text for e in ET.fromstring(files["kml"].read_bytes()).findall(".//k:Placemark/k:name", ns)]
    assert "Ñuñoa (reachable)" in names

    doc = files["html"].read_text(encoding="utf-8")
    data = json.loads(re.search(r'<script id="ridgehop-data"[^>]*>(.*?)</script>', doc, re.S).group(1))
    popups = [f["properties"]["popup"] for f in data["coverage"]["features"]]
    assert len(popups) == 2 and "<th>Best node</th><td>Ñuñoa</td>" in popups[0]
    assert "bindPopup(f.properties.popup)" in viewer._asset("viewer.js")


def test_cli_json_has_the_figures_but_not_the_polygons(flat_terrain, capsys, nodes_file):
    d = json.loads(run_mesh(capsys, nodes_file, "--coverage", "--coverage-radius", "1", "--json"))
    c = d["coverage"]
    assert c["area_km2"] == pytest.approx(c["reachable_km2"] + c["marginal_km2"], abs=0.02)
    assert c["assumptions"]["radius_km"] == 1 and len(c["nodes"]) == 2 and "geojson" not in c


def test_kml_keeps_holes():
    square = [[0, 0], [3, 0], [3, 3], [0, 0]]
    props = {"name": "a", "band": "reachable"}
    geom = {"type": "MultiPolygon", "coordinates": [[square, [[1, 1], [2, 1], [2, 2], [1, 1]]]]}
    fc = {"features": [{"type": "Feature", "properties": props, "geometry": geom}]}
    kml = mesh.to_kml({"nodes": [], "links": [], "bridges": []}, fc)
    assert kml.count("<outerBoundaryIs>") == kml.count("<innerBoundaryIs>") == 1


def test_without_the_flag_nothing_changes(flat_terrain, capsys, nodes_file, monkeypatch):
    def fail(*a, **k):
        raise AssertionError("coverage ran without --coverage")

    with_flag = json.loads(run_mesh(capsys, nodes_file, "--coverage", "--coverage-radius", "1", "--json"))
    text_with = run_mesh(capsys, nodes_file, "--coverage", "--coverage-radius", "1")
    monkeypatch.setattr(mesh_coverage, "mesh_coverage", fail)
    monkeypatch.setattr(coverage, "sweep", fail)
    without = json.loads(run_mesh(capsys, nodes_file, "--json"))
    assert "coverage" not in without
    del with_flag["coverage"], with_flag["elapsed_s"], without["elapsed_s"]
    assert with_flag == without and list(with_flag) == list(without)
    text = run_mesh(capsys, nodes_file)
    assert "km²" not in text and text_with.startswith(text.rstrip("\n") + "\n\ncoverage\n")


def test_glo90_fallback_reaches_the_result(monkeypatch):
    def elevation(lats, lons):
        terrain.record_fallback({"N40_00_E044_00"})
        return np.full(np.shape(np.atleast_1d(lats)), 500.0)

    monkeypatch.setattr(terrain, "elevation", elevation)
    nodes = mesh.normalize([node("a", 40.2, 44.5)])
    res = {"nodes": nodes, "warnings": [], "attribution": terrain.ATTRIBUTION}
    mesh_coverage.add_to(res, ANZ, 1.0)
    assert res["terrain_fallback"] == ["N40_00_E044_00"] and "GLO-90" in res["warnings"][0]
    assert res["attribution"] == terrain.ATTRIBUTION_WITH_GLO90
    assert "warnings" not in res["coverage"] and "attribution" not in res["coverage"]


@pytest.mark.network
def test_worker_processes_give_the_same_margins():
    r = radio.resolve(ANZ)
    jobs = [((-33.4253, -70.6331), 1000, r, 10, 2, 16), ((-33.3508, -70.5822), 1000, r, 3, 2, 16)]
    for a, b in zip(mesh_coverage._sweep_all(jobs, 1), mesh_coverage._sweep_all(jobs, 2), strict=True):
        assert np.array_equal(a, b)
