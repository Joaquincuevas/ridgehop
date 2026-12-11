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


def test_plan_next_nodes_merges_groups_and_is_reproducible(monkeypatch):
    """A central ridge separates west and east nodes; the first planned site should sit on the ridge and merge them."""
    import numpy as np

    from ridgehop import terrain

    def ridge(lats, lons):
        lats, lons = np.asarray(lats, dtype=float), np.asarray(lons, dtype=float)
        return 450.0 * np.exp(-(((lons - 0.05) / 0.012) ** 2)) * np.exp(-(((lats - 0.0) / 0.05) ** 2))

    monkeypatch.setattr(terrain, "elevation", ridge)
    mesh._profile.cache_clear()
    nodes = [
        {"name": "west", "lat": 0.0, "lon": 0.0, "height_m": 2.0},
        {"name": "east", "lat": 0.0, "lon": 0.10, "height_m": 2.0},
    ]
    r1 = mesh.mesh_check(nodes, "meshtastic/ANZ/LONG_FAST", bridges=False, plan_new=3, explain=True)
    r2 = mesh.mesh_check(nodes, "meshtastic/ANZ/LONG_FAST", bridges=False, plan_new=3, explain=True)
    assert len(r1["plan"]) == 3
    assert r1["plan"] == r2["plan"]  # strictly reproducible
    first = r1["plan"][0]
    assert first["components_before"] == 2 and first["components_after"] == 1
    assert set(first["connects_nodes"]) == {"west", "east"}
    assert "reason" in first and "merges 2→1 groups" in first["reason"]
    assert len(first["explanation"]["links"]) == 2


def test_cli_mesh_plan_max_new_explain(tmp_path, monkeypatch, capsys):
    import numpy as np

    from ridgehop import cli, terrain

    def ridge(lats, lons):
        lats, lons = np.asarray(lats, dtype=float), np.asarray(lons, dtype=float)
        return 400.0 * np.exp(-(((lons - 0.05) / 0.015) ** 2))

    monkeypatch.setattr(terrain, "elevation", ridge)
    mesh._profile.cache_clear()
    path = _write_nodes(
        tmp_path,
        [
            {"name": "west", "lat": 0.0, "lon": 0.0, "height_m": 2.0},
            {"name": "east", "lat": 0.0, "lon": 0.10, "height_m": 2.0},
        ],
        "json",
    )
    code = cli.main(["mesh", str(path), "--no-repeaters", "--plan", "--max-new", "3", "--explain", "--json"])
    assert code in (0, 1, 2)
    data = json.loads(capsys.readouterr().out)
    assert len(data["plan"]) == 3
    assert all("reason" in s and "explanation" in s for s in data["plan"])

    cli.main(["mesh", str(path), "--no-repeaters", "--plan", "--max-new", "2", "--explain", "--no-color"])
    text = capsys.readouterr().out
    assert "suggested next nodes" in text and "#1:" in text and "#2:" in text


def test_plan_next_nodes_respects_incompatible_presets_and_coincident_probes(monkeypatch):
    import numpy as np

    from ridgehop import radio, terrain

    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.zeros(np.shape(lats)))
    mesh._profile.cache_clear()
    # Coincident probe must not crash great_circle
    mask = mesh._probe_mask((0.0, 0.0), 5.0, [(0.0, 0.0), (0.0, 0.02)], radio.resolve("meshtastic/ANZ/LONG_FAST"))
    assert mask[0]

    # Mixed presets: planned node uses nodes[0]'s preset and must not claim to connect EU_868 node
    nodes = [
        {"name": "anz", "lat": 0.0, "lon": 0.0, "height_m": 2.0, "preset": "meshtastic/ANZ/LONG_FAST"},
        {"name": "eu", "lat": 0.0, "lon": 0.05, "height_m": 2.0, "preset": "meshtastic/EU_868/LONG_FAST"},
    ]
    res = mesh.mesh_check(nodes, "meshtastic/ANZ/LONG_FAST", bridges=False, plan_new=1, explain=True)
    assert res["plan"]
    assert "eu" not in res["plan"][0]["connects_nodes"]
