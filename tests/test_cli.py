import argparse
import csv
import json
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from ridgehop import cli, export, mesh, radio, terrain

PROVIDENCIA = "-33.4261,-70.6106"
LO_BARNECHEA = "-33.3497,-70.5178"
ANZ = "meshtastic/ANZ/LONG_FAST"


@pytest.fixture
def flat_terrain(monkeypatch):
    """Flat ground at 500 m everywhere: no network, predictable geometry."""
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(np.atleast_1d(lats)), 500.0))
    mesh._profile.cache_clear()
    yield
    mesh._profile.cache_clear()


def run(capsys, *argv):
    code = cli.main(list(argv))
    out = capsys.readouterr()
    return code, out.out, out.err


def test_coords_accepts_negative_lat_lon():
    assert cli.coords(" -33.4253, -70.6331") == (-33.4253, -70.6331)
    for bad in ("x", "-33.4", "-95,10", "10,200"):
        with pytest.raises(argparse.ArgumentTypeError):
            cli.coords(bad)


@pytest.mark.parametrize(
    ("locator", "centre"),
    [
        ("ff46", (-33.5, -71.0)),
        ("JJ00aa", (0.0208333333, 0.0416666667)),
        ("Ff46Ql37", (-33.5104166667, -70.6375)),
        ("RR99xx99", (89.9979166667, 179.9958333333)),
    ],
)
def test_coords_returns_maidenhead_centre(locator, centre):
    assert cli.coords(locator) == pytest.approx(centre, abs=1e-9)


@pytest.mark.parametrize(
    ("a", "b"),
    [("FF46", "FF47"), ("FF46ql", "FF46rm"), ("ff46QL37", "FF46rm12"), ("FF46ql", PROVIDENCIA)],
)
def test_check_accepts_maidenhead(flat_terrain, capsys, a, b):
    code, out, _ = run(capsys, "check", a, b, "--json")
    assert code == cli.EXIT[json.loads(out)["verdict"]]


@pytest.mark.parametrize("bad", ["ZZ99", "AS00", "FF4", "FF46q", "FF46ay", "FF46ql1", "FF46ql12a", "FF4612"])
def test_check_rejects_invalid_maidenhead(bad, capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["check", bad, "FF46rm"])
    assert exc.value.code == 2
    assert "expected lat,lon" in capsys.readouterr().err


@pytest.mark.parametrize("cmd", ["check", "repeater", "profile", "coverage"])
def test_help_shows_coordinate_format_for_each_point(cmd, capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main([cmd, "--help"])
    assert exc.value.code == 0
    help_text = " ".join(capsys.readouterr().out.split())
    assert "Maidenhead locator" in help_text
    if cmd == "coverage":
        assert "point site as lat,lon" in help_text
    else:
        assert "a point A as lat,lon" in help_text
        assert "b point B as lat,lon" in help_text


@pytest.mark.parametrize(
    ("cmd", "descriptions"),
    [
        (
            "repeater",
            (
                "antenna height at A above ground (m, default 2)",
                "antenna height at B above ground (m, default 2)",
                "antenna height for suggested sites (m, default 5)",
            ),
        ),
        ("coverage", ("number of radial lines, 8-720 (default 120)",)),
        ("mesh", (f"maximum number of nodes (default {mesh.MAX_NODES})",)),
    ],
)
def test_help_describes_height_and_count_options(cmd, descriptions, capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main([cmd, "--help"])
    assert exc.value.code == 0
    help_text = " ".join(capsys.readouterr().out.split())
    for description in descriptions:
        assert description in help_text


def test_check_exit_code_follows_verdict(flat_terrain, capsys):
    # Flat ground: 2 km is reachable, 60 km with 2 m antennas is not.
    code, out, _ = run(capsys, "check", "-33.40,-70.60", "-33.41,-70.62", "--preset", ANZ)
    assert code == cli.EXIT["reachable"] and "REACHABLE" in out and "bearings" in out
    code, _, _ = run(capsys, "check", "-33.40,-70.60", "-33.95,-70.60", "--preset", ANZ)
    assert code == cli.EXIT["unreachable"]


def test_check_json_and_overrides(flat_terrain, capsys):
    code, out, _ = run(
        capsys, "check", "-33.40,-70.60", "-33.41,-70.62", "--json", "--power", "10", "--gain-a", "5", "--height-a", "8"
    )
    d = json.loads(out)
    assert d["radio"]["tx_power_dbm"] == 10 and d["radio"]["antenna_gain_a_dbi"] == 5
    assert d["assumptions"]["heights_m"]["a"] == 8
    assert d["site_planner_url"].startswith("https://site.meshtastic.org/?lat=-33.4&")
    assert code == cli.EXIT[d["verdict"]]


def test_check_imperial_units_only_change_text_output(flat_terrain, capsys):
    a, b = "-33.40,-70.60", "-33.95,-70.60"
    code, metric_json, _ = run(capsys, "check", a, b, "--json")
    json_code, imperial_json, _ = run(capsys, "check", a, b, "--json", "--units", "imperial")
    assert code == json_code == cli.EXIT["unreachable"]
    assert imperial_json == metric_json
    d = json.loads(metric_json)
    m = d["main_obstruction"]

    code, metric, _ = run(capsys, "check", a, b)
    imperial_code, imperial, _ = run(capsys, "check", a, b, "--units", "imperial")
    assert code == imperial_code
    assert f"{d['distance_km']:.2f} km" in metric and f"{d['distance_km'] / 1.609344:.2f} mi" in imperial
    assert f"{m['above_line_m']:.0f} m" in metric and f"{m['above_line_m'] / 0.3048:.0f} ft" in imperial
    assert f"{m['terrain_m']:.0f} m" in metric and f"{m['terrain_m'] / 0.3048:.0f} ft" in imperial
    assert f"{m['distance_km']:.2f} km" in metric and f"{m['distance_km'] / 1.609344:.2f} mi" in imperial


def test_errors_exit_3(flat_terrain, capsys):
    assert run(capsys, "check", "-33.40,-70.60", "-33.40,-70.60")[0] == cli.EXIT_ERROR  # same point
    assert run(capsys, "check", "-33.40,-70.60", "-33.41,-70.62", "--preset", "nope")[0] == cli.EXIT_ERROR
    assert run(capsys, "presets", "--region", "ATLANTIS")[0] == cli.EXIT_ERROR


def test_mesh_without_input_is_an_error(capsys):
    code, out, err = run(capsys, "mesh")
    assert code == 3
    assert out == ""
    assert "give a nodes file (JSON or CSV), --port or --host" in err


def test_bad_arguments_exit_3(monkeypatch):
    monkeypatch.setattr("sys.argv", ["ridgehop", "check", "1,2", "x"])
    with pytest.raises(SystemExit) as e:
        cli.run()
    assert e.value.code == cli.EXIT_ERROR


def test_presets_region_typo_suggests(capsys):
    code, _, err = run(capsys, "presets", "--region", "anx")
    assert code == cli.EXIT_ERROR and "Did you mean: ANZ?" in err
    code, _, err = run(capsys, "presets", "--region", "ATLANTIS")
    assert code == cli.EXIT_ERROR and "no presets for region 'ATLANTIS'" in err and "Did you mean" not in err


def test_presets_region(capsys):
    code, out, _ = run(capsys, "presets", "--region", "anz")
    names = out.split()
    assert code == 0 and ANZ in names and all(n.startswith("meshtastic/ANZ/") for n in names)
    code, out, _ = run(capsys, "presets", "--json")
    assert len(json.loads(out)["presets"]) > 500


def test_presets_search(capsys):
    code, out, _ = run(capsys, "presets", "--search", "long_fast")
    names = out.split()
    assert code == 0
    assert "meshtastic/ANZ/LONG_FAST" in names
    assert all("long_fast" in n.lower() for n in names)


def test_presets_search_region(capsys):
    code, out, _ = run(capsys, "presets", "--region", "anz", "--search", "fast")
    names = out.split()
    assert code == 0
    assert "meshtastic/ANZ/LONG_FAST" in names
    assert all(n.startswith("meshtastic/ANZ/") for n in names)
    assert all("fast" in n.lower() for n in names)


def test_presets_search_no_match(capsys):
    code, _, err = run(capsys, "presets", "--search", "ABCxyz123")
    assert code == cli.EXIT_ERROR
    assert "no presets match 'ABCxyz123'" in err


def test_presets_details(capsys):
    names = [n for n in radio.preset_names() if n.startswith("meshtastic/ANZ/")]
    assert run(capsys, "presets", "--region", "ANZ") == (0, "\n".join(names) + "\n", "")  # names only, as before
    code, out, _ = run(capsys, "presets", "--region", "ANZ", "--details")
    header, *rows = out.splitlines()
    table = {r.split()[0]: r.split()[1:] for r in rows}
    assert code == 0 and list(table) == names
    assert all(h in header for h in ("preset", "MHz", "SF", "BW kHz", "TX dBm", "sensitivity dBm"))
    assert table[ANZ] == ["921.500", "11", "250", "22", "-131.0"]


def test_presets_details_json(capsys):
    code, out, _ = run(capsys, "presets", "--region", "ANZ", "--details", "--json")
    presets = json.loads(out)["presets"]
    plain = json.loads(run(capsys, "presets", "--region", "ANZ", "--json")[1])["presets"]
    assert code == 0 and [p["name"] for p in presets] == plain
    assert next(p for p in presets if p["name"] == ANZ) == {
        "name": ANZ,
        "frequency_mhz": 921.5,
        "spreading_factor": 11,
        "bandwidth_khz": 250,
        "tx_power_dbm": 22,
        "sensitivity_dbm": -131.0,
    }


def test_profile(flat_terrain, capsys):
    code, out, _ = run(capsys, "profile", "-33.40,-70.60", "-33.41,-70.62", "--samples", "50", "--json")
    d = json.loads(out)
    assert code == 0 and len(d["elevations_m"]) == 50 and d["max_m"] == 500


def test_profile_csv(flat_terrain, capsys, tmp_path):
    path = tmp_path / "terrain profile.csv"
    args = ("profile", "-33.40,-70.60", "-33.41,-70.62", "--samples", "5")
    code, out, _ = run(capsys, *args, "--csv", str(path))
    assert code == 0 and str(path) in out
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == ["index", "distance_m", "lat", "lon", "elevation_m"]
        rows = list(reader)
    assert len(rows) == 5
    points = terrain.sample_points((-33.40, -70.60), (-33.41, -70.62), 5)
    for i, row in enumerate(rows):
        assert int(row["index"]) == i
        assert float(row["distance_m"]) == round(i * points["step_m"], 1)
        assert float(row["lat"]) == pytest.approx(points["lats"][i])
        assert float(row["lon"]) == pytest.approx(points["lons"][i])
        assert float(row["elevation_m"]) == 500


def test_profile_imperial_units_only_change_text_output(monkeypatch, capsys, tmp_path):
    def varied_profile(a, b, samples):
        return {
            "distance_m": 4_828.032,
            "step_m": 1_207.008,
            "lats": np.linspace(-33.40, -33.41, 5),
            "lons": np.linspace(-70.60, -70.62, 5),
            "elevation_m": np.array([100.0, 40.0, 620.0, 250.0, 310.0]),
        }

    monkeypatch.setattr(terrain, "profile", varied_profile)
    base_args = ("profile", "-33.40,-70.60", "-33.41,-70.62", "--samples", "5")

    code_json, metric_json, _ = run(capsys, *base_args, "--json")
    code_json_imp, imperial_json, _ = run(capsys, *base_args, "--json", "--units", "imperial")
    assert code_json == code_json_imp == 0
    assert imperial_json == metric_json

    metric_csv = tmp_path / "metric.csv"
    imperial_csv = tmp_path / "imperial.csv"
    code_default, default_out, _ = run(capsys, *base_args, "--csv", str(metric_csv))
    code_metric, metric_out, _ = run(capsys, *base_args, "--units", "metric", "--csv", str(metric_csv))
    code_imperial, imperial_out, _ = run(capsys, *base_args, "--units", "imperial", "--csv", str(imperial_csv))
    assert code_default == code_metric == code_imperial == 0
    assert default_out == metric_out
    assert imperial_csv.read_text(encoding="utf-8") == metric_csv.read_text(encoding="utf-8")
    assert "4.83 km, 5 points every 1207 m" in metric_out
    assert "A 100 m, B 310 m, min 40 m, max 620 m" in metric_out
    assert "3.00 mi, 5 points every 1207 m" in imperial_out
    assert "A 328 ft, B 1017 ft, min 131 ft, max 2034 ft" in imperial_out


def test_coverage_writes_files(flat_terrain, capsys, tmp_path):
    files = {k: tmp_path / f"c.{k}" for k in ("png", "geojson", "kml")}
    code, out, _ = run(
        capsys,
        "coverage",
        "-33.40,-70.60",
        "--radius",
        "3",
        "--radials",
        "16",
        "--site-planner-url",
        *[x for k, p in files.items() for x in (f"--{k}", str(p))],
    )
    assert code == 0 and "Site Planner: https://site.meshtastic.org/?" in out
    assert files["png"].read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert json.loads(files["geojson"].read_text(encoding="utf-8"))["type"] == "FeatureCollection"
    kml = files["kml"].read_text(encoding="utf-8")
    assert kml.startswith("<?xml") and "<Polygon>" in kml and "#reachable" in kml


KML_NS = {"k": "http://www.opengis.net/kml/2.2"}


def test_check_kml_line_and_obstruction(flat_terrain, capsys, tmp_path):
    # 60 km over flat ground with 2 m antennas: the Earth bulge blocks the line near the middle.
    kml = tmp_path / "link.kml"
    a, b = (-33.40, -70.60), (-33.95, -70.60)
    code, out, _ = run(capsys, "check", "-33.40,-70.60", "-33.95,-70.60", "--kml", str(kml), "--json")
    d = json.loads(out)
    assert code == cli.EXIT["unreachable"] and d["kml_path"] == str(kml)
    doc = ET.parse(kml).getroot()
    lines = doc.findall(".//k:LineString", KML_NS)
    assert len(lines) == 1
    assert [
        tuple(map(float, c.split(",")))[::-1] for c in lines[0].findtext("k:coordinates", namespaces=KML_NS).split()
    ] == [a, b]
    placemarks = doc.findall(".//k:Placemark", KML_NS)
    assert placemarks[0].findtext("k:styleUrl", namespaces=KML_NS) == "#unreachable"
    points = doc.findall(".//k:Point", KML_NS)
    assert len(points) == 1
    m = d["main_obstruction"]
    desc = placemarks[1].findtext("k:description", namespaces=KML_NS)
    assert f"{m['distance_km']:.2f} km" in desc and f"{m['above_line_m']:+.0f} m" in desc
    lon, lat = map(float, points[0].findtext("k:coordinates", namespaces=KML_NS).split(","))
    # On the A-B path, at the obstruction's distance from A.
    from_a = terrain._distance_rad(a, (lat, lon)) * terrain.EARTH_RADIUS_M / 1000
    from_b = terrain._distance_rad((lat, lon), b) * terrain.EARTH_RADIUS_M / 1000
    assert from_a == pytest.approx(m["distance_km"], abs=1e-3)
    assert from_a + from_b == pytest.approx(d["distance_km"], abs=1e-3)


def test_check_kml_clear_link_has_no_obstruction_point(flat_terrain, capsys, tmp_path):
    # 100 m masts over 2 km of flat ground: the first Fresnel zone is clear, so there is nothing to mark.
    kml = tmp_path / "link.kml"
    args = ("check", "-33.40,-70.60", "-33.41,-70.62", "--height-a", "100", "--height-b", "100")
    code, out, _ = run(capsys, *args, "--kml", str(kml))
    assert code == cli.EXIT["reachable"] and f"KML  {kml}" in out
    doc = ET.parse(kml).getroot()
    assert len(doc.findall(".//k:LineString", KML_NS)) == 1 and not doc.findall(".//k:Point", KML_NS)
    assert doc.find(".//k:Placemark/k:styleUrl", KML_NS).text == "#reachable"


def test_check_geojson_line_and_obstruction(flat_terrain, capsys, tmp_path):
    path = tmp_path / "link.geojson"
    code, out, _ = run(
        capsys,
        "check",
        "-33.40,-70.60",
        "-33.95,-70.60",
        "--geojson",
        str(path),
        "--json",
    )
    d = json.loads(out)
    assert code == cli.EXIT["unreachable"]
    assert d["geojson_path"] == str(path)

    with path.open(encoding="utf-8") as stream:
        fc = json.load(stream)

    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) == 2

    line, obstruction = fc["features"]

    assert line["type"] == "Feature"
    assert line["geometry"]["type"] == "LineString"
    assert line["geometry"]["coordinates"] == [
        [-70.60, -33.40],
        [-70.60, -33.95],
    ]
    assert line["properties"]["verdict"] == "unreachable"

    assert obstruction["type"] == "Feature"
    assert obstruction["geometry"]["type"] == "Point"
    assert obstruction["properties"]["name"] == "main obstruction"


def test_check_geojson_clear_link(flat_terrain, capsys, tmp_path):
    path = tmp_path / "link.geojson"
    args = (
        "check",
        "-33.40,-70.60",
        "-33.41,-70.62",
        "--height-a",
        "100",
        "--height-b",
        "100",
    )
    code, out, _ = run(capsys, *args, "--geojson", str(path))

    assert code == cli.EXIT["reachable"]
    assert "GeoJSON" in out and str(path) in out

    with path.open(encoding="utf-8") as stream:
        fc = json.load(stream)

    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) == 1
    assert fc["features"][0]["geometry"]["type"] == "LineString"
    assert fc["features"][0]["properties"]["verdict"] == "reachable"


GPX_NS = {"g": "http://www.topografix.com/GPX/1/1"}


def test_check_gpx_waypoints_and_elevation(flat_terrain, capsys, tmp_path):
    base_code, base_out, _ = run(capsys, "check", "-33.40,-70.60", "-33.41,-70.62")
    assert base_code == cli.EXIT["reachable"]
    assert "GPX" not in base_out

    gpx = tmp_path / "link.gpx"
    a, b = (-33.40, -70.60), (-33.41, -70.62)
    code, out, _ = run(capsys, "check", "-33.40,-70.60", "-33.41,-70.62", "--gpx", str(gpx))
    assert code == cli.EXIT["reachable"]
    assert f"GPX  {gpx}" in out

    root = ET.parse(gpx).getroot()
    assert root.tag == "{http://www.topografix.com/GPX/1/1}gpx"
    assert root.attrib["version"] == "1.1"

    wpts = root.findall("g:wpt", GPX_NS)
    assert [w.findtext("g:name", namespaces=GPX_NS) for w in wpts] == ["A", "B"]
    assert [(float(w.attrib["lat"]), float(w.attrib["lon"])) for w in wpts] == [pytest.approx(a), pytest.approx(b)]
    for w in wpts:
        ele = w.findtext("g:ele", namespaces=GPX_NS)
        assert ele is not None
        assert float(ele) == 500.0


def test_check_qth_writes_site_files(flat_terrain, capsys, tmp_path):
    qth_dir = tmp_path / "nested" / "qth"
    code, out, _ = run(
        capsys,
        "check",
        "-33.4261,-70.6106",
        "47.3769,8.5",
        "--height-a",
        "3.5",
        "--height-b",
        "10",
        "--qth",
        str(qth_dir),
    )
    qth_a = qth_dir / "A.qth"
    qth_b = qth_dir / "B.qth"
    assert qth_a.exists() and qth_b.exists()
    assert qth_a.read_text(encoding="utf-8").splitlines() == ["A", "-33.4261", "70.6106", "3.50 meters"]
    assert qth_b.read_text(encoding="utf-8").splitlines() == ["B", "47.3769", "351.5", "10.00 meters"]
    assert f"QTH  {qth_a}, {qth_b}" in out
    assert code in cli.EXIT.values()


def test_check_qth_json_includes_paths(flat_terrain, capsys, tmp_path):
    qth_dir = tmp_path / "out"
    code, out, _ = run(capsys, "check", "-33.40,-70.60", "-33.41,-70.62", "--qth", str(qth_dir), "--json")
    d = json.loads(out)
    assert code == cli.EXIT["reachable"]
    assert d["qth_paths"] == [str(qth_dir / "A.qth"), str(qth_dir / "B.qth")]


def test_repeater(flat_terrain, capsys):
    code, out, _ = run(capsys, "repeater", "-33.40,-70.60", "-33.50,-70.60", "--radius", "2", "--json")
    d = json.loads(out)
    assert d["candidates"] and code == cli.EXIT[d["candidates"][0]["verdict"]]


@pytest.mark.parametrize("max_repeaters", [1, 2])
def test_repeater_geojson(flat_terrain, capsys, tmp_path, max_repeaters):
    path = tmp_path / "sites.geojson"
    argv = ("repeater", "-33.40,-70.60", "-33.50,-70.60", "--radius", "2", "--max-repeaters", str(max_repeaters))
    _, plain, _ = run(capsys, *argv)
    _, out, _ = run(capsys, *argv, "--geojson", str(path))
    assert out.startswith(plain.rstrip("\n")) and "GeoJSON" not in plain and str(path) in out
    _, out, _ = run(capsys, *argv, "--geojson", str(path), "--json")
    s = json.loads(out)
    fc = json.loads(path.read_text(encoding="utf-8"))
    assert fc["type"] == "FeatureCollection"
    by_role = {}
    for f in fc["features"]:
        by_role.setdefault(f["properties"]["role"], []).append(f)

    a, b = [-70.60, -33.40], [-70.60, -33.50]  # GeoJSON order: lon, lat
    assert [f["geometry"]["coordinates"] for f in by_role["endpoint"]] == [a, b]
    sites = by_role["candidate"]
    assert [f["geometry"]["coordinates"] for f in sites] == [[c["lon"], c["lat"]] for c in s["candidates"]]
    best = sites[0]["geometry"]["coordinates"]
    assert set(sites[0]["properties"]) == {"role", "elevation_m", "min_margin_db", "verdict"}
    assert [f["geometry"]["coordinates"] for f in by_role["hop"]] == [[a, best], [best, b]]
    assert min(f["properties"]["margin_db"] for f in by_role["hop"]) == s["candidates"][0]["min_margin_db"]

    assert ("chain" in s) == ("chain_hop" in by_role) == (max_repeaters > 1)
    if max_repeaters > 1:
        stops = [a, *(f["geometry"]["coordinates"] for f in by_role["chain_repeater"]), b]
        assert [f["geometry"]["coordinates"] for f in by_role["chain_hop"]] == [
            list(hop) for hop in zip(stops[:-1], stops[1:], strict=True)
        ]


def _write_nodes(tmp_path, nodes, kind):
    if kind == "json":
        p = tmp_path / "nodes.json"
        p.write_text(json.dumps({"nodes": nodes}))
    else:
        p = tmp_path / "nodes.csv"
        with p.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["name", "lat", "lon", "height_m"])
            w.writeheader()
            w.writerows(nodes)
    return p


@pytest.mark.parametrize("kind", ["json", "csv"])
def test_mesh_groups_and_isolated(flat_terrain, capsys, tmp_path, kind):
    nodes = [
        {"name": "a", "lat": -33.40, "lon": -70.60, "height_m": 5},
        {"name": "b", "lat": -33.41, "lon": -70.61, "height_m": ""},
        {"name": "c", "lat": -33.42, "lon": -70.60, "height_m": 3},
        {"name": "far", "lat": -34.40, "lon": -70.60, "height_m": 2},  # ~110 km away on flat ground
    ]
    p = _write_nodes(tmp_path, nodes, kind)
    out_files = {k: tmp_path / f"m.{k}" for k in ("geojson", "kml", "png")}
    code, out, _ = run(
        capsys,
        "mesh",
        str(p),
        "--no-repeaters",
        "--json",
        *[x for k, v in out_files.items() for x in (f"--{k}", str(v))],
    )
    d = json.loads(out)
    assert d["components"] == [["a", "b", "c"], ["far"]] and d["isolated"] == ["far"]
    assert code == cli.EXIT["unreachable"] and len(d["links"]) == 6
    assert d["matrix"]["margin_db"][0][0] is None and d["matrix"]["margin_db"][0][1] == d["matrix"]["margin_db"][1][0]
    assert d["nodes"][1]["height_m"] == 2.0
    fc = json.loads(out_files["geojson"].read_text(encoding="utf-8"))
    assert sum(f["geometry"]["type"] == "LineString" for f in fc["features"]) == 6
    assert "<LineString>" in out_files["kml"].read_text(encoding="utf-8")
    assert out_files["png"].read_bytes()[:4] == b"\x89PNG"


def test_mesh_bridges_and_presets(flat_terrain):
    nodes = [
        {"name": "a", "lat": -33.40, "lon": -70.60},
        {"name": "b", "lat": -33.41, "lon": -70.61},
        {"name": "c", "lat": -33.45, "lon": -70.60, "preset": "meshtastic/ANZ/SHORT_FAST"},
    ]
    d = mesh.mesh_check(nodes, ANZ)
    assert {lk["verdict"] for lk in d["links"] if "c" in (lk["a"], lk["b"])} == {"incompatible"}
    assert d["components"] == [["a", "b"], ["c"]] and len(d["bridges"]) == 1
    assert d["bridges"][0]["between"][1] == "c"


def test_mesh_site_planner_url_per_node(flat_terrain):
    nodes = [
        {"name": "a", "lat": -33.40, "lon": -70.60, "height_m": 8},
        {"name": "b", "lat": -33.41, "lon": -70.61},
        {"name": "c", "lat": -33.45, "lon": -70.60, "preset": "meshtastic/ANZ/SHORT_FAST"},
    ]
    d = mesh.mesh_check(nodes, ANZ, bridges=False)
    for nd in d["nodes"]:
        assert nd["site_planner_url"].startswith("https://site.meshtastic.org/?lat=")
        r = radio.resolve(nd["preset"] or ANZ)
        far_km = max(
            terrain._distance_rad((nd["lat"], nd["lon"]), (o["lat"], o["lon"])) * terrain.EARTH_RADIUS_M / 1000
            for o in d["nodes"]
            if o is not nd
        )
        assert nd["site_planner_url"] == export.site_planner_url((nd["lat"], nd["lon"]), r, nd["height_m"], 2.0, far_km)
    a, c = d["nodes"][0], d["nodes"][2]
    assert "tx_height=8.0" in a["site_planner_url"] and "max_range=6&" in a["site_planner_url"]  # c is ~5.6 km away
    assert "rx_sensitivity=-121.0" in c["site_planner_url"]  # SHORT_FAST, not the mesh preset
    with pytest.raises(ValueError, match="at least 2"):  # a single node has no farthest neighbour
        mesh.mesh_check(nodes[:1], ANZ)


def test_mesh_site_planner_url_flag_prints_one_link_per_node(flat_terrain, capsys, tmp_path):
    nodes = [
        {"name": "a", "lat": -33.40, "lon": -70.60, "height_m": 5},
        {"name": "b", "lat": -33.41, "lon": -70.61, "height_m": 2},
        {"name": "c", "lat": -33.42, "lon": -70.60, "height_m": 3},
    ]
    p = _write_nodes(tmp_path, nodes, "json")
    _, out, _ = run(capsys, "mesh", str(p), "--no-repeaters", "--site-planner-url")
    links = [ln for ln in out.splitlines() if "https://site.meshtastic.org/?lat=" in ln]
    assert len(links) == 3 and [ln.split(":")[0].strip() for ln in links] == ["a", "b", "c"]
    _, out, _ = run(capsys, "mesh", str(p), "--no-repeaters")
    assert "site.meshtastic.org" not in out


def test_mesh_validation():
    with pytest.raises(ValueError, match="unique"):
        mesh.mesh_check([{"name": "x", "lat": 0, "lon": 0}, {"name": "x", "lat": 0, "lon": 1}])
    with pytest.raises(ValueError, match="limit"):
        mesh.mesh_check([{"lat": 0, "lon": i / 100} for i in range(5)], max_nodes=4)
    with pytest.raises(ValueError, match="numeric"):
        mesh.normalize([{"name": "x", "lat": "north"}])


def test_mesh_benchmark_50_nodes(flat_terrain):
    """50 nodes = 1225 links; prints the time (the README quotes it)."""
    rng = np.random.default_rng(0)
    nodes = [{"name": f"n{i}", "lat": -33.6 + rng.random() * 0.4, "lon": -70.8 + rng.random() * 0.4} for i in range(50)]
    d = mesh.mesh_check(nodes, ANZ, bridges=False)
    print(f"\nmesh benchmark: 50 nodes, {len(d['links'])} links in {d['elapsed_s']:.2f} s")
    assert len(d["links"]) == 1225 and d["elapsed_s"] < 60


@pytest.mark.network
def test_cli_check_santiago(capsys):
    code, out, _ = run(capsys, "check", PROVIDENCIA, LO_BARNECHEA, "--preset", ANZ)
    assert code == cli.EXIT["unreachable"] and "157 m" in out


@pytest.mark.network
def test_santiago_mesh_example(capsys):
    code, out, _ = run(capsys, "mesh", "examples/santiago-mesh.json", "--preset", ANZ, "--json")
    d = json.loads(out)
    assert d["isolated"] == ["San José de Maipo"] and len(d["components"]) == 2
    assert d["bridges"][0]["repeater"]["verdict"] != "unreachable"


@pytest.mark.parametrize(
    "argv",
    [
        ["check", " -33.40,-70.60", " -33.41,-70.62"],
        ["repeater", " -33.40,-70.60", " -33.41,-70.62"],
        ["coverage", " -33.40,-70.60"],
        ["profile", " -33.40,-70.60", " -33.41,-70.62"],
        ["presets"],
        ["mesh", "nodes.json"],
    ],
)
def test_every_subcommand_accepts_no_color(argv):
    assert cli.parser().parse_args([*argv, "--no-color"]).no_color is True
    assert cli.parser().parse_args(argv).no_color is False


def test_no_color_on_a_terminal(flat_terrain, capsys, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr("sys.stdout.isatty", lambda: True)
    args = ("check", "-33.40,-70.60", "-33.41,-70.62", "--preset", ANZ)
    assert "\033[" in run(capsys, *args)[1]
    code, out, _ = run(capsys, *args, "--no-color")
    assert code == cli.EXIT["reachable"] and "REACHABLE" in out and "\033[" not in out
    assert "\033[" in run(capsys, *args)[1]  # the flag does not stick to the next call


def test_html_flag_on_check_repeater_coverage_mesh(flat_terrain, capsys, tmp_path, monkeypatch):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    h_check = tmp_path / "check.html"
    code, out, _ = run(capsys, "check", "-33.40,-70.60", "-33.41,-70.62", "--html", str(h_check), "--json")
    assert (
        code == 0
        and json.loads(out)["html_path"] == str(h_check)
        and "ridgehop-data" in h_check.read_text(encoding="utf-8")
    )

    h_rep = tmp_path / "rep.html"
    run(capsys, "repeater", "-33.40,-70.60", "-33.50,-70.60", "--radius", "2", "--html", str(h_rep))
    assert "ridgehop-data" in h_rep.read_text(encoding="utf-8")

    h_cov = tmp_path / "cov.html"
    run(capsys, "coverage", "-33.40,-70.60", "--radius", "3", "--radials", "16", "--html", str(h_cov))
    assert "ridgehop-data" in h_cov.read_text(encoding="utf-8")

    nodes = _write_nodes(
        tmp_path, [{"name": "a", "lat": -33.40, "lon": -70.60}, {"name": "b", "lat": -33.41, "lon": -70.61}], "json"
    )
    h_mesh = tmp_path / "mesh.html"
    run(capsys, "mesh", str(nodes), "--no-repeaters", "--html", str(h_mesh))
    assert "ridgehop-data" in h_mesh.read_text(encoding="utf-8")


def test_check_help_shows_example(capsys):
    with pytest.raises(SystemExit):
        cli.main(["check", "--help"])
    assert "ridgehop check -33.4261,-70.6106 -33.3497,-70.5178" in capsys.readouterr().out


def test_check_min_height_ridge_and_unchanged_default(monkeypatch, capsys):
    def ridge(a, b, samples):
        z = np.zeros(201)
        z[160:180] = 35.0
        return {"elevation_m": z, "step_m": 25.0, "distance_m": 5_000.0}

    monkeypatch.setattr(terrain, "profile", ridge)
    base_args = ("check", "-33.40,-70.60", "-33.44,-70.60", "--preset", ANZ)

    code_plain, out_plain, _ = run(capsys, *base_args)
    code_json, out_json, _ = run(capsys, *base_args, "--json")
    assert code_plain == code_json == cli.EXIT["unreachable"]
    assert "needs an antenna" not in out_plain and "No height" not in out_plain
    assert "min_height" not in json.loads(out_json)

    code_b, out_b, _ = run(capsys, *base_args, "--min-height", "b")
    assert code_b == cli.EXIT["unreachable"]
    assert out_b.startswith(out_plain.rstrip("\n"))
    assert "B needs an antenna at 18 m to be reachable (marginal from 8 m)." in out_b

    code_b_json, out_b_json, _ = run(capsys, *base_args, "--min-height", "b", "--json")
    assert code_b_json == cli.EXIT["unreachable"]
    d = json.loads(out_b_json)
    assert d["min_height"]["end"] == "b"
    assert d["min_height"]["reachable_height_m"] == 18.0
    assert d["min_height"]["marginal_height_m"] == 8.0
    # Removing min_height leaves the JSON payload identical to the default run.
    d_without = {k: v for k, v in d.items() if k != "min_height"}
    assert d_without == json.loads(out_json)

    # Raising only A reaches marginal within 30 m but not reachable.
    _, out_a, _ = run(capsys, *base_args, "--min-height", "a")
    assert "No height for A up to 30 m is reachable (marginal from 26 m)." in out_a


def test_check_min_height_flat_link_needs_none(flat_terrain, capsys):
    code, out, _ = run(capsys, "check", "-33.40,-70.60", "-33.41,-70.62", "--preset", ANZ, "--min-height", "both")
    assert code == cli.EXIT["reachable"]
    assert "A and B are already reachable at 2 m." in out


def test_check_min_height_not_found(monkeypatch, capsys):
    def wall(a, b, samples):
        z = np.zeros(201)
        z[160:180] = 300.0
        return {"elevation_m": z, "step_m": 25.0, "distance_m": 5_000.0}

    monkeypatch.setattr(terrain, "profile", wall)
    code, out, _ = run(
        capsys, "check", "-33.40,-70.60", "-33.44,-70.60", "--preset", ANZ, "--min-height", "both", "--max-height", "20"
    )
    assert code == cli.EXIT["unreachable"]
    assert "No height for A and B up to 20 m makes the link reachable or marginal." in out


def test_check_oneline_prints_one_line_with_same_exit_code(flat_terrain, capsys):
    a, b = "-33.40,-70.60", "-33.41,-70.62"
    code, out, _ = run(capsys, "check", a, b, "--preset", ANZ, "--oneline")
    json_code, data, _ = run(capsys, "check", a, b, "--preset", ANZ, "--json")
    d = json.loads(data)
    lines = out.splitlines()
    assert code == json_code == cli.EXIT[d["verdict"]]
    assert len(lines) == 1
    assert lines[0] == (
        f"{d['verdict']} {d['margin_db']:+.1f} dB {d['distance_km']:.1f} km -33.40000,-70.60000 -> -33.41000,-70.62000"
    )
    assert lines[0].startswith(d["verdict"])


def test_check_oneline_json_wins(flat_terrain, capsys):
    code, out, _ = run(capsys, "check", "-33.40,-70.60", "-33.41,-70.62", "--preset", ANZ, "--oneline", "--json")
    d = json.loads(out)
    assert code == cli.EXIT[d["verdict"]]


def test_check_oneline_keeps_unreachable_exit_code(flat_terrain, capsys):
    code, out, _ = run(capsys, "check", "-33.40,-70.60", "-33.95,-70.60", "--preset", ANZ, "--oneline")
    assert code == cli.EXIT["unreachable"]
    lines = out.splitlines()
    assert len(lines) == 1 and lines[0].startswith("unreachable ")
