"""Node loading: coordinate aliases and validation messages."""

import csv
import json

import pytest

from ridgehop import mesh


def _write_nodes(tmp_path, rows, kind):
    if kind == "json":
        path = tmp_path / "nodes.json"
        path.write_text(json.dumps({"nodes": rows}), encoding="utf-8")
    else:
        path = tmp_path / "nodes.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    return path


@pytest.mark.parametrize("kind", ["csv", "json"])
@pytest.mark.parametrize(
    ("lat_key", "lon_key"),
    [
        ("latitude", "longitude"),
        ("lat", "lng"),
        ("LATITUDE", "LONGITUDE"),
        ("Latitude", "Lng"),
        (" latitude ", " longitude "),
    ],
)
def test_load_accepts_coordinate_aliases(tmp_path, kind, lat_key, lon_key):
    row = {"name": "a", lat_key: -33.4, lon_key: -70.6, "height_m": 5}
    path = _write_nodes(tmp_path, [row], kind)
    assert mesh.load(path) == [{"name": "a", "lat": -33.4, "lon": -70.6, "height_m": 5.0, "preset": None}]


@pytest.mark.parametrize("kind", ["csv", "json"])
def test_lat_and_lon_win_over_aliases(tmp_path, kind):
    row = {"name": "a", "lat": -33.40, "latitude": 1.0, "lon": -70.60, "longitude": 2.0, "lng": 3.0}
    path = _write_nodes(tmp_path, [row], kind)
    node = mesh.load(path)[0]
    assert (node["lat"], node["lon"]) == (-33.40, -70.60)


@pytest.mark.parametrize("kind", ["csv", "json"])
def test_missing_coordinate_reports_one_based_node_index(tmp_path, kind):
    rows = [
        {"name": "a", "lat": -33.40, "lon": -70.60},
        {"name": "b", "lat": -33.41},
    ]
    path = _write_nodes(tmp_path, rows, kind)
    with pytest.raises(ValueError, match=r"node 2: needs numeric lat and lon"):
        mesh.load(path)


def test_profile_cache_is_symmetric_and_batched(monkeypatch):
    import numpy as np

    from ridgehop import terrain

    calls = 0

    def fake_elev(lats, lons):
        nonlocal calls
        calls += 1
        return 50.0 + 200.0 * np.asarray(lons, dtype=float)

    monkeypatch.setattr(terrain, "elevation", fake_elev)
    mesh._profile.cache_clear()
    a, b = (0.0, 0.0), (0.0, 0.05)
    p_ab = mesh._profile(a, b)
    p_ba = mesh._profile(b, a)
    assert calls == 1  # reverse direction hits symmetric cache
    np.testing.assert_allclose(p_ab["elevation_m"], p_ba["elevation_m"][::-1])

    mesh._profile.cache_clear()
    calls = 0
    nodes = [{"name": f"n{i}", "lat": 0.0, "lon": 0.02 * i, "height_m": 2.0} for i in range(4)]
    mesh.mesh_check(nodes, "meshtastic/ANZ/LONG_FAST", bridges=False)
    assert calls == 1  # all 6 pairs sampled in a single vectorized batch
