"""Node loading: coordinate aliases and validation messages."""

import csv
import importlib
import json

import pytest

mesh = importlib.import_module("ridgehop.mesh")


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
