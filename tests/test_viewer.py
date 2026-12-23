import json
import re

import numpy as np
import pytest

from ridgehop import coverage, link, mesh, radio, repeater, terrain, viewer

ANZ = "meshtastic/ANZ/LONG_FAST"


@pytest.fixture
def flat_terrain(monkeypatch):
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(np.atleast_1d(lats)), 500.0))


@pytest.fixture
def ridge_terrain(monkeypatch):
    def elev(lats, lons):
        la = np.atleast_1d(np.asarray(lats, dtype=float))
        return 500.0 + 400.0 * np.exp(-(((la + 33.45) / 0.01) ** 2))

    monkeypatch.setattr(terrain, "elevation", elev)


def extract_payload(doc: str) -> dict:
    match = re.search(r'<script id="ridgehop-data" type="application/json">(.*?)</script>', doc, re.S)
    assert match is not None, "embedded JSON script tag missing"
    return json.loads(match.group(1))


def test_render_check_structure_profile_and_obstruction(ridge_terrain):
    a, b = (-33.40, -70.60), (-33.50, -70.60)
    res = link.link_check(a, b, ANZ)
    doc = viewer.render_check(a, b, res)
    assert doc.startswith("<!doctype html>")
    assert "leaflet" in doc.lower() and "Open in Meshtastic Site Planner" in doc
    assert "prefers-color-scheme:dark" in doc and "uvx ridgehop" in doc
    data = extract_payload(doc)
    assert data["kind"] == "check" and data["verdict"] == res["verdict"]
    assert data["site_planner_url"].startswith("https://site.meshtastic.org/?")
    assert data["tiles"]["url"] == viewer.DEFAULT_TILES
    assert "OpenStreetMap" in data["tiles"]["attribution"]
    assert "Copernicus" in data["attribution"]["terrain"]
    assert data["profile"] is not None and len(data["profile"]["d_km"]) > 10
    assert data["profile"]["obstruction"] is not None
    assert any(m["kind"] == "obstruction" for m in data["markers"])


def test_tile_env_override_and_plain_fallback(flat_terrain, monkeypatch):
    a, b = (-33.40, -70.60), (-33.41, -70.62)
    res = link.link_check(a, b, ANZ)
    monkeypatch.setenv("RIDGEHOP_TILES", "https://tiles.example.org/{z}/{x}/{y}.png")
    assert (
        extract_payload(viewer.render_check(a, b, res))["tiles"]["url"] == "https://tiles.example.org/{z}/{x}/{y}.png"
    )
    monkeypatch.setenv("RIDGEHOP_TILES", "")
    assert extract_payload(viewer.render_check(a, b, res))["tiles"] == {"url": "", "attribution": ""}


def test_render_coverage(flat_terrain, tmp_path, monkeypatch):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    pt = (-33.40, -70.60)
    res = coverage.coverage(pt, 3.0, ANZ, radials=16)
    doc = viewer.render_coverage(pt, res)
    data = extract_payload(doc)
    assert data["kind"] == "coverage"
    assert data["coverage"]["type"] == "FeatureCollection" and len(data["coverage"]["features"]) == 2
    assert data["markers"][0]["label"] == "TX"


def test_render_coverage_custom_bands(flat_terrain, tmp_path, monkeypatch):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    pt = (-33.40, -70.60)
    res = coverage.coverage(pt, 20.0, ANZ, radials=16, bands_db=[20, 10, 0, -10])
    data = extract_payload(viewer.render_coverage(pt, res))
    assert [f["properties"]["band"] for f in data["coverage"]["features"]] == list(res["stats"])
    assert data["verdict"] == "reachable" and data["title"].endswith("km² ge_20_db")
    assert "-10_to_0_db" in data["markers"][0]["popup"]


def test_render_html_inlines_viewer_script():
    script = viewer._asset("viewer.js")
    doc = viewer.render_html({})
    assert "__VIEWER_JS__" not in doc
    assert 'L.map("map",' in script
    assert f"<script>{script}</script>" in doc


def test_render_html_has_a_hidden_note_for_failed_tiles():
    doc = viewer.render_html({})
    assert '.on("tileerror",onTileError)' in doc
    assert "++tileErrors===3" in doc
    note = re.search(r'<div id="tile-note" role="status" hidden>(.*?)</div>', doc)
    assert note is not None and "RIDGEHOP_TILES" in note.group(1)


def test_render_html_escapes_script_tag():
    doc = viewer.render_html(
        {"title": "x", "summary": "</script><b>x</b>", "verdict": "reachable", "tiles": {}, "attribution": {}}
    )
    assert "</script><b>x</b>" not in doc
    assert extract_payload(doc)["summary"] == "</script><b>x</b>"


def test_render_repeater_and_mesh(flat_terrain):
    a, b = (-33.40, -70.60), (-33.50, -70.60)
    rep = repeater.suggest_repeater(a, b, ANZ, search_radius_km=2.0)
    rep_data = extract_payload(viewer.render_repeater(a, b, rep))
    assert rep_data["kind"] == "repeater" and any(m["kind"] == "repeater" for m in rep_data["markers"])
    assert len(rep_data["links"]) >= 3 and rep_data["profile"] is not None

    nodes = [{"name": "A", "lat": -33.40, "lon": -70.60}, {"name": "B", "lat": -33.41, "lon": -70.61}]
    m_data = extract_payload(viewer.render_mesh(mesh.mesh_check(nodes, ANZ, bridges=False)))
    assert m_data["kind"] == "mesh" and len(m_data["markers"]) == 2 and len(m_data["links"]) == 1


def test_mesh_map_shows_planned_nodes():
    from ridgehop import viewer

    result = {
        "summary": "2 nodes",
        "verdict": "unreachable",
        "nodes": [
            {"name": "west", "lat": 0.0, "lon": 0.0, "height_m": 2.0, "preset": None},
            {"name": "east", "lat": 0.0, "lon": 0.1, "height_m": 2.0, "preset": None},
        ],
        "isolated": ["west", "east"],
        "bridges": [],
        "links": [{"a": "west", "b": "east", "verdict": "unreachable", "margin_db": -12.0, "distance_km": 11.1}],
        "radio": {None: radio.resolve("meshtastic/ANZ/LONG_FAST")},
        "plan": [
            {
                "rank": 1,
                "lat": 0.0,
                "lon": 0.05,
                "elevation_m": 450.0,
                "connects_nodes": ["west", "east"],
                "weakest_link_db": 8.4,
                "verdict": "marginal",
                "reason": "merges 2→1 groups",
            }
        ],
        "attribution": "test",
    }
    page = viewer.render_mesh(result)
    assert "Suggested node #1" in page and "merges 2" in page
