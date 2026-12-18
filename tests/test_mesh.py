"""Node loading: coordinate aliases and validation messages."""

import csv
import json
import re
import sys
import types
from pathlib import Path

import pytest

from ridgehop import mesh, radio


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


@pytest.mark.parametrize("kind", ["csv", "json"])
@pytest.mark.parametrize("bad", ["abc", "@#$%", "5m"])
def test_non_numeric_height_reports_one_based_node_index(tmp_path, kind, bad):
    rows = [
        {"name": "a", "lat": 0.0, "lon": 0.0, "height_m": 2},
        {"name": "b", "lat": 0.0, "lon": 0.1, "height_m": bad},
    ]
    path = _write_nodes(tmp_path, rows, kind)
    with pytest.raises(ValueError, match=rf"node 2: height_m must be a number, got {re.escape(repr(bad))}"):
        mesh.load(path)


def test_missing_or_empty_height_defaults_to_2m():
    nodes = mesh.normalize([{"lat": 0, "lon": 0, "height_m": ""}, {"lat": 0, "lon": 1}])
    assert [n["height_m"] for n in nodes] == [2.0, 2.0]


def test_numeric_heights_are_accepted():
    nodes = mesh.normalize([{"lat": 0, "lon": i, "height_m": h} for i, h in enumerate(["5", " 7.5 ", 12.5, 0, 3000])])
    assert [n["height_m"] for n in nodes] == [5.0, 7.5, 12.5, 0.0, 3000.0]


@pytest.mark.parametrize("height", [-1, "-5", 3001])
def test_height_range_check_is_kept(height):
    with pytest.raises(ValueError, match=r"node 1 height_m must be between 0 and 3000"):
        mesh.normalize([{"lat": 0, "lon": 0, "height_m": height}])


def test_csv_example_matches_json_example():
    examples = Path(__file__).parent.parent / "examples"
    assert mesh.load(examples / "santiago-mesh.csv") == mesh.load(examples / "santiago-mesh.json")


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


# A fake `meshtastic` library: no device, no serial port, no network. Field names and enum numbers/names are those of
# meshtastic/protobufs meshtastic/config.proto, Config.LoRaConfig (use_preset = 1, modem_preset = 2, region = 7).
REGION_CODES = {0: "UNSET", 1: "US", 6: "ANZ", 15: "UA_868"}  # LoRaConfig.RegionCode (subset)
MODEM_PRESETS = {0: "LONG_FAST", 2: "VERY_LONG_SLOW", 4: "MEDIUM_FAST"}  # LoRaConfig.ModemPreset (subset)
DEVICE_NODES = {
    "!a": {"user": {"longName": "a"}, "position": {"latitude": -33.40, "longitude": -70.60}},
    "!b": {"user": {"longName": "b"}, "position": {"latitude": -33.41, "longitude": -70.61}},
    "!c": {"user": {"longName": "no fix"}},
}


class _Enum:
    def __init__(self, names):
        self._names = names

    def Name(self, number):  # like protobuf's EnumTypeWrapper.Name: ValueError for an unknown number
        if number not in self._names:
            raise ValueError(f"no enum value {number}")
        return self._names[number]


class _LoRaConfig:
    RegionCode = _Enum(REGION_CODES)
    ModemPreset = _Enum(MODEM_PRESETS)

    def __init__(self, region=6, modem_preset=4, use_preset=True):
        self.region, self.modem_preset, self.use_preset = region, modem_preset, use_preset


class _Node:
    def __init__(self, lora):
        self.reads = 0
        self._lora = lora

    @property
    def localConfig(self):
        self.reads += 1
        return types.SimpleNamespace(lora=self._lora)


@pytest.fixture
def device(monkeypatch):
    """Installs a fake meshtastic library whose TCP and serial interfaces return the device built by the test."""

    def make(lora=None, local=True):
        iface = types.SimpleNamespace(nodes=DEVICE_NODES, closed=False)
        iface.localNode = _Node(_LoRaConfig() if lora is None else lora) if local else None
        iface.close = lambda: setattr(iface, "closed", True)
        monkeypatch.setitem(sys.modules, "meshtastic", types.ModuleType("meshtastic"))
        for mod, cls in (("tcp_interface", "TCPInterface"), ("serial_interface", "SerialInterface")):
            m = types.ModuleType(f"meshtastic.{mod}")
            setattr(m, cls, lambda **kw: iface)
            monkeypatch.setitem(sys.modules, f"meshtastic.{mod}", m)
        return iface

    return make


def test_from_meshtastic_uses_the_device_preset(device):
    iface = device(_LoRaConfig(region=6, modem_preset=4))
    nodes, warnings = mesh.from_meshtastic(host="meshtastic.local")
    assert [n["name"] for n in nodes] == ["a", "b"]
    assert {n["preset"] for n in nodes} == {"meshtastic/ANZ/MEDIUM_FAST"} and warnings == []
    assert iface.closed
    nodes, _ = mesh.from_meshtastic(port="/dev/ttyUSB0")  # the serial interface reads the same config
    assert {n["preset"] for n in nodes} == {"meshtastic/ANZ/MEDIUM_FAST"}


def test_from_meshtastic_explicit_preset_wins(device):
    iface = device(_LoRaConfig(region=6, modem_preset=4))
    nodes, warnings = mesh.from_meshtastic(host="meshtastic.local", preset="meshtastic/US/LONG_FAST")
    assert {n["preset"] for n in nodes} == {None} and warnings == []
    assert iface.localNode.reads == 0  # the device's config isn't even read


@pytest.mark.parametrize(
    ("lora", "local", "why"),
    [
        (_LoRaConfig(use_preset=False), True, "use_preset off"),
        (_LoRaConfig(region=0), True, "region is UNSET"),
        (_LoRaConfig(region=15), True, "(UA_868, MEDIUM_FAST) has no ridgehop preset"),
        (_LoRaConfig(modem_preset=2), True, "(ANZ, VERY_LONG_SLOW) has no ridgehop preset"),
        (_LoRaConfig(region=99), True, "region 99 is unknown to the installed meshtastic library, which may be older"),
        (_LoRaConfig(region=99, modem_preset=17), True, "region 99 and modem preset 17 are unknown to the installed"),
        (None, False, "didn't report its LoRa config"),
    ],
)
def test_from_meshtastic_falls_back_to_the_default_and_says_why(device, lora, local, why):
    device(lora, local=local)
    nodes, warnings = mesh.from_meshtastic(host="meshtastic.local")
    assert {n["preset"] for n in nodes} == {None}  # so mesh_check uses its default, as before
    assert len(warnings) == 1 and why in warnings[0] and radio.DEFAULT_PRESET in warnings[0]
    assert "--preset" in warnings[0]


@pytest.mark.parametrize(
    ("region", "modem_preset", "preset"),
    [
        (34, 0, "meshtastic/ITU1_70CM/LONG_FAST"),
        (35, 4, "meshtastic/ITU2_70CM/MEDIUM_FAST"),
        (36, 0, "meshtastic/ITU3_70CM/LONG_FAST"),
        (37, 0, "meshtastic/ITU2_125CM/LONG_FAST"),
        (1, 14, "meshtastic/US/TINY_FAST"),
        (1, 15, "meshtastic/US/TINY_SLOW"),
        (1, 16, "meshtastic/US/MEDIUM_TURBO"),
        (34, 16, "meshtastic/ITU1_70CM/MEDIUM_TURBO"),
    ],
)
def test_from_meshtastic_names_values_newer_than_the_library(device, region, modem_preset, preset):
    # The fake enums, like meshtastic 2.7.11's, raise ValueError for RegionCode 34-37 and ModemPreset 14-16.
    with pytest.raises(ValueError):
        _LoRaConfig.RegionCode.Name(34)
    with pytest.raises(ValueError):
        _LoRaConfig.ModemPreset.Name(16)
    device(_LoRaConfig(region=region, modem_preset=modem_preset))
    nodes, warnings = mesh.from_meshtastic(host="meshtastic.local")
    assert {n["preset"] for n in nodes} == {preset} and warnings == []


def test_device_preset_prefers_the_library_names():
    class _NewerLoRaConfig(_LoRaConfig):  # a library that already names RegionCode 34 (here, made up: as "ANZ")
        RegionCode = _Enum({**REGION_CODES, 34: "ANZ"})

    assert mesh.device_preset(_NewerLoRaConfig(region=34, modem_preset=4)) == ("meshtastic/ANZ/MEDIUM_FAST", None)


def test_cli_mesh_from_device_preset_and_fallback_warning(device, tmp_path, monkeypatch, capsys):
    import numpy as np

    from ridgehop import cli, terrain

    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(np.atleast_1d(lats)), 500.0))
    mesh._profile.cache_clear()
    device(_LoRaConfig(region=6, modem_preset=4))
    cli.main(["mesh", "--host", "meshtastic.local", "--no-repeaters", "--json"])
    d = json.loads(capsys.readouterr().out)
    assert list(d["radio"]) == ["meshtastic/ANZ/MEDIUM_FAST"] and d["warnings"] == []

    cli.main(["mesh", "--host", "meshtastic.local", "--no-repeaters", "--json", "--preset", "meshtastic/US/LONG_FAST"])
    assert list(json.loads(capsys.readouterr().out)["radio"]) == ["meshtastic/US/LONG_FAST"]

    device(_LoRaConfig(use_preset=False))
    cli.main(["mesh", "--host", "meshtastic.local", "--no-repeaters", "--json"])
    d = json.loads(capsys.readouterr().out)
    assert list(d["radio"]) == ["null"] and d["radio"]["null"]["preset"] == radio.DEFAULT_PRESET  # no preset: default
    assert "use_preset off" in d["warnings"][0]
    cli.main(["mesh", "--host", "meshtastic.local", "--no-repeaters", "--no-color"])
    assert "warning: the device's LoRa config has use_preset off" in capsys.readouterr().out

    path = _write_nodes(
        tmp_path, [{"name": "a", "lat": -33.40, "lon": -70.60}, {"name": "b", "lat": -33.41, "lon": -70.61}], "json"
    )
    cli.main(["mesh", str(path), "--no-repeaters", "--json"])
    assert json.loads(capsys.readouterr().out)["warnings"] == []  # always present, also for a nodes file
    mesh._profile.cache_clear()


# --- critical nodes and links (#247) ----------------------------------------


def _line_mesh(monkeypatch):
    """Three nodes forced into a line a−b−c: only a-b and b-c are viable links."""
    import numpy as np

    from ridgehop import terrain

    def flat(lats, lons):
        return np.zeros_like(np.asarray(lats, dtype=float))

    monkeypatch.setattr(terrain, "elevation", flat)
    mesh._profile.cache_clear()
    nodes = [
        {"name": "a", "lat": 0.0, "lon": 0.0, "height_m": 10.0},
        {"name": "b", "lat": 0.0, "lon": 0.01, "height_m": 10.0},
        {"name": "c", "lat": 0.0, "lon": 0.02, "height_m": 10.0},
    ]
    return nodes


def _force_margins(monkeypatch, by_km):
    """Give each pair the margin keyed by its rounded distance in km."""
    real = mesh.link.evaluate

    def evaluate(prof, radio, h_a, h_b):
        out = real(prof, radio, h_a, h_b)
        km = round(prof["distance_m"] / 1000)
        return {**out, "margin_db": by_km.get(km, -50.0)}

    monkeypatch.setattr(mesh.link, "evaluate", evaluate)


def test_cut_nodes_line_has_the_middle_and_a_triangle_has_none():
    assert mesh._cut_nodes(3, [(0, 1), (1, 2)]) == [1]
    assert mesh._cut_nodes(3, [(0, 1), (1, 2), (0, 2)]) == []


def test_cut_nodes_is_sorted_and_ignores_duplicate_edges():
    assert mesh._cut_nodes(3, [(2, 1), (1, 0), (0, 1)]) == [1]


def test_mesh_check_reports_critical_nodes_and_links(monkeypatch):
    nodes = _line_mesh(monkeypatch)
    # a-b at 1 km and b-c at 1 km are viable; a-c (2 km) is not.
    _force_margins(monkeypatch, {1: 10.0, 2: -50.0})
    res = mesh.mesh_check(nodes, "meshtastic/ANZ/LONG_FAST", bridges=False)

    assert res["critical_nodes"] == ["b"]
    assert [(lk["a"], lk["b"]) for lk in res["critical_links"]] == [("a", "b"), ("b", "c")]
    assert all(lk["margin_db"] == 10.0 for lk in res["critical_links"])
    assert "If b goes down, the mesh splits" in res["summary"]


def test_mesh_check_with_a_cycle_has_no_critical_parts(monkeypatch):
    nodes = _line_mesh(monkeypatch)
    # Every pair viable: a triangle, so nothing is a single point of failure.
    _force_margins(monkeypatch, {1: 10.0, 2: 10.0})
    res = mesh.mesh_check(nodes, "meshtastic/ANZ/LONG_FAST", bridges=False)

    assert res["critical_nodes"] == []
    assert res["critical_links"] == []
    assert "splits" not in res["summary"]


def test_geojson_marks_critical_parts_and_keeps_the_flag_always(monkeypatch):
    nodes = _line_mesh(monkeypatch)
    _force_margins(monkeypatch, {1: 10.0, 2: -50.0})
    res = mesh.mesh_check(nodes, "meshtastic/ANZ/LONG_FAST", bridges=False)
    geo = mesh.to_geojson(res)

    points = [f for f in geo["features"] if f["geometry"]["type"] == "Point"]
    lines = [f for f in geo["features"] if f["geometry"]["type"] == "LineString"]
    assert all("critical" in f["properties"] for f in points + lines)
    assert {f["properties"]["name"] for f in points if f["properties"]["critical"]} == {"b"}
    assert sum(1 for f in lines if f["properties"]["critical"]) == 2


# --- GeoJSON node loading (#246) --------------------------------------------


def _write_geojson(tmp_path, features, suffix=".geojson"):
    import json

    path = tmp_path / f"nodes{suffix}"
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features}), encoding="utf-8")
    return path


def test_load_reads_a_geojson_feature_collection(tmp_path):
    path = _write_geojson(
        tmp_path,
        [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-70.6, -33.4]},
                "properties": {"name": "santiago", "height_m": 12, "preset": "meshtastic/ANZ/LONG_FAST"},
            },
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-70.7, -33.5]},
                "properties": {"name": "cerro"},
            },
        ],
    )
    assert mesh.load(path) == [
        {"name": "santiago", "lat": -33.4, "lon": -70.6, "height_m": 12.0, "preset": "meshtastic/ANZ/LONG_FAST"},
        {"name": "cerro", "lat": -33.5, "lon": -70.7, "height_m": 2.0, "preset": None},
    ]


def test_geojson_keeps_longitude_first_and_is_not_swapped(tmp_path):
    # A point in the southern and western hemispheres: swapping would give
    # lat=-120 (out of range) or a wrong-but-valid pair.
    path = _write_geojson(
        tmp_path,
        [
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [-70.6, -33.4]}, "properties": {}},
        ],
    )
    (node,) = mesh.load(path)
    assert (node["lat"], node["lon"]) == (-33.4, -70.6)
    assert node["name"] == "node1"  # missing name gets the default


def test_geojson_works_from_a_json_extension(tmp_path):
    path = _write_geojson(
        tmp_path,
        [
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [10.0, 45.0]}, "properties": {}},
        ],
        suffix=".json",
    )
    assert mesh.load(path)[0]["lat"] == 45.0


def test_a_non_point_feature_names_its_number(tmp_path):
    path = _write_geojson(
        tmp_path,
        [
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [1.0, 2.0]}, "properties": {}},
            {
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": [[1.0, 2.0], [3.0, 4.0]]},
                "properties": {},
            },
        ],
    )
    with pytest.raises(ValueError, match=r"feature 2: only Point geometries are supported"):
        mesh.load(path)


def test_a_plain_json_list_still_loads(tmp_path):
    import json

    path = tmp_path / "nodes.json"
    path.write_text(json.dumps([{"name": "a", "lat": 1.0, "lon": 2.0}]), encoding="utf-8")
    assert mesh.load(path) == [{"name": "a", "lat": 1.0, "lon": 2.0, "height_m": 2.0, "preset": None}]
