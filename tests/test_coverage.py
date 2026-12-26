import io
import json
import math
import time
import xml.etree.ElementTree as ET
import zipfile
import zlib

import numpy as np
import pytest

from ridgehop import cli, coverage, export, radio, terrain

SAN_CRISTOBAL = (-33.4253, -70.6331)
ANZ = "meshtastic/ANZ/LONG_FAST"


@pytest.fixture
def flat_terrain(monkeypatch):
    """Flat ground at 500 m everywhere: no network, predictable geometry."""
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(np.atleast_1d(lats)), 500.0))


def test_destination_matches_great_circle():
    lat, lon = coverage.destination(-33.4, -70.6, 45.0, 10_000.0)
    _, _, d = terrain.great_circle((-33.4, -70.6), (float(lat), float(lon)), 2)
    assert d == pytest.approx(10_000.0, rel=1e-6)


def test_flat_ground_margin_falls_with_distance(flat_terrain):
    r = radio.resolve(ANZ)
    margin, bearings, dists, step = coverage.sweep((-33.4, -70.6), 5_000, r, 2.0, 2.0, 8)
    assert margin.shape == (8, len(dists)) and not np.isnan(margin).any()
    assert np.all(np.diff(margin[0, 5:]) <= 0.5)  # monotonic, give or take ITM's two-ray ripple
    assert np.allclose(margin, margin[0])  # flat ground looks the same in every direction


def test_geojson_shape_and_areas(flat_terrain):
    out = coverage.coverage((-33.4, -70.6), 5, ANZ, radials=36, include_geojson=True)
    fc = out["geojson"]
    assert json.loads(open(out["geojson_path"], encoding="utf-8").read()) == fc
    assert fc["type"] == "FeatureCollection"
    assert [f["properties"]["band"] for f in fc["features"]] == ["reachable", "marginal"]
    for f in fc["features"]:
        for poly in f["geometry"]["coordinates"]:
            ring = poly[0]
            assert ring[0] == ring[-1] and len(ring) >= 4
            for lon, lat in ring:
                assert abs(lat + 33.4) < 0.06 and abs(lon + 70.6) < 0.07
    total = out["stats"]["reachable"]["area_km2"] + out["stats"]["marginal"]["area_km2"]
    assert total <= math.pi * 5.02**2


def test_geojson_not_inline_by_default(flat_terrain):
    assert "geojson" not in coverage.coverage((-33.4, -70.6), 2, ANZ, radials=8)


def test_png(flat_terrain):
    out = coverage.coverage((-33.4, -70.6), 2, ANZ, radials=36, png=True)
    data = open(out["png"]["path"], "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    b = out["png"]["bounds"]
    assert b["south"] < -33.4 < b["north"] and b["west"] < -70.6 < b["east"]


def test_rejects_bad_radius():
    with pytest.raises(ValueError):
        coverage.coverage((-33.4, -70.6), 500)


@pytest.mark.network
def test_san_cristobal_has_a_shadow_behind_tupahue():
    out = coverage.coverage(SAN_CRISTOBAL, 10, ANZ, height_m=10)
    assert 0.5 < out["stats"]["reachable"]["area_km2"] / (math.pi * 100) < 0.99  # mostly covered, not everything


@pytest.mark.network
def test_benchmark_10km(record_property):
    coverage.coverage(SAN_CRISTOBAL, 1, ANZ)  # warm the tile cache
    t0 = time.perf_counter()
    out = coverage.coverage(SAN_CRISTOBAL, 10, ANZ, height_m=10, radials=120, png=True)
    elapsed = time.perf_counter() - t0
    record_property("coverage_10km_120radials_s", round(elapsed, 2))
    print(f"\ncoverage 10 km, 120 radials x {out['assumptions']['step_m']:.0f} m steps: {elapsed:.2f} s")
    assert elapsed < 20  # ~1.5 s on a laptop; generous for CI runners


def _read_png(path) -> np.ndarray:
    """Decode the 8-bit RGBA, filter-0 PNGs that coverage._write_png writes."""
    data, i, idat = open(path, "rb").read(), 8, b""
    while i < len(data):
        n = int.from_bytes(data[i : i + 4], "big")
        tag, body = data[i + 4 : i + 8], data[i + 8 : i + 8 + n]
        if tag == b"IHDR":
            w, h = int.from_bytes(body[:4], "big"), int.from_bytes(body[4:8], "big")
        elif tag == b"IDAT":
            idat += body
        i += 12 + n
    rows = np.frombuffer(zlib.decompress(idat), np.uint8).reshape(h, 1 + 4 * w)
    assert not rows[:, 0].any()
    return rows[:, 1:].reshape(h, w, 4)


def test_custom_bands_one_multipolygon_each(flat_terrain):
    pt = (-33.4, -70.6)
    out = coverage.coverage(pt, 40, ANZ, radials=16, include_geojson=True, bands_db=[20, 10, 0, -10])
    feats = out["geojson"]["features"]
    names = ["ge_20_db", "10_to_20_db", "0_to_10_db", "-10_to_0_db"]
    assert [f["properties"]["band"] for f in feats] == names
    assert all(f["geometry"]["type"] == "MultiPolygon" and f["geometry"]["coordinates"] for f in feats)
    assert [(f["properties"]["min_margin_db"], f["properties"]["max_margin_db"]) for f in feats] == [
        (20, None),
        (10, 20),
        (0, 10),
        (-10, 0),
    ]
    assert len({f["properties"]["color"] for f in feats}) == 4
    assert list(out["stats"]) == names
    assert out["assumptions"]["bands_db"] == {
        "ge_20_db": [20, None],
        "10_to_20_db": [10, 20],
        "0_to_10_db": [0, 10],
        "-10_to_0_db": [-10, 0],
    }
    assert "ge_20_db over" in out["summary"] and "-10_to_0_db over" in out["summary"]
    # The custom bands split the default ones: >= 10 dB is reachable, 0-10 dB is marginal.
    default = coverage.coverage(pt, 40, ANZ, radials=16)["stats"]
    st = out["stats"]
    assert st["ge_20_db"]["area_km2"] + st["10_to_20_db"]["area_km2"] == pytest.approx(default["reachable"]["area_km2"])
    assert st["0_to_10_db"] == default["marginal"]


def test_default_bands_unchanged(flat_terrain):
    pt = (-33.4, -70.6)
    out = coverage.coverage(pt, 40, ANZ, radials=16, include_geojson=True)
    assert out["assumptions"]["bands_db"] == {"reachable": [10.0, None], "marginal": [0.0, 10.0]}
    assert [f["properties"]["band"] for f in out["geojson"]["features"]] == ["reachable", "marginal"]
    assert all("color" not in f["properties"] for f in out["geojson"]["features"])
    assert out["summary"].startswith("Within 40 km: reachable over ")
    same = coverage.coverage(pt, 40, ANZ, radials=16, include_geojson=True, bands_db=[10, 0])
    for k in ("summary", "stats", "geojson", "assumptions"):
        assert same[k] == out[k]


@pytest.mark.parametrize(
    "bands, match",
    [
        ([], "at least one"),
        ([0, 10], "strictly decreasing"),
        ([10, 10, 0], "strictly decreasing"),
        ([10, math.nan], "finite"),
        ([10, math.inf], "finite"),
        (list(range(9, 0, -1)), "at most 8"),
        ([300, 0], "between -200 and 200 dB"),
        ([1e6], "between -200 and 200 dB"),
        ([10, 0, -200.5], "between -200 and 200 dB"),
        ([10.05, 0], "one decimal place"),
    ],
)
def test_rejects_bad_bands(bands, match):
    with pytest.raises(ValueError, match=match):
        coverage.coverage((-33.4, -70.6), 2, ANZ, bands_db=bands)


@pytest.mark.parametrize("bands_db", [None, [20, 10, 0, -10]])
def test_png_has_a_legend(flat_terrain, bands_db):
    out = coverage.coverage((-33.4, -70.6), 40, ANZ, radials=16, png=True, bands_db=bands_db)
    img = _read_png(out["png"]["path"])
    n = 2 if bands_db is None else 4
    legend = img[-200:, :200]  # bottom-left corner
    colours = {tuple(int(c) for c in px[:3]) for px in legend.reshape(-1, 4) if px[3] == 255}
    band_colours = [
        tuple(int(c) for c in rgb)
        for _, _, _, (*rgb, _) in (coverage.BANDS if bands_db is None else coverage.make_bands(bands_db))
    ]
    assert len(band_colours) == n and set(band_colours) <= colours  # one opaque swatch per band
    assert coverage.LEGEND_TEXT[:3] in colours  # and labels
    # Away from the legend the overlay is still just the bands.
    assert not img[:40, -40:].any()


def test_legend_labels_match_band_names():
    bands = coverage.make_bands([200, 12.5, 0.1, 0, -0.5, -10, -199.9])
    assert [b[0] for b in bands][:3] == ["ge_200_db", "12.5_to_200_db", "0.1_to_12.5_db"]
    labels = [coverage._legend_label(lo) for _, lo, _, _ in bands]
    assert labels == [">=200 dB", ">=12.5 dB", ">=0.1 dB", ">=0 dB", ">=-0.5 dB", ">=-10 dB", ">=-199.9 dB"]
    assert all(ch in coverage.GLYPHS for label in labels for ch in label)  # nothing drawn as a blank
    assert [coverage._legend_label(lo) for _, lo, _, _ in coverage.BANDS] == [">=10 dB", ">=0 dB"]


def _check_kmz(kmz_bytes: bytes, expected_bounds: dict, expected_bands: list[str]) -> None:
    ns = {"kml": "http://www.opengis.net/kml/2.2"}
    with zipfile.ZipFile(io.BytesIO(kmz_bytes)) as zf:
        names = zf.namelist()
        assert len(names) == 2
        assert names[0] == "doc.kml"
        png_name = names[1]
        assert zf.read(png_name)[:8] == b"\x89PNG\r\n\x1a\n"
        root = ET.fromstring(zf.read("doc.kml"))

    overlay = root.find("kml:Document/kml:GroundOverlay", ns)
    assert overlay is not None
    href = overlay.findtext("kml:Icon/kml:href", namespaces=ns)
    assert href == png_name

    box = overlay.find("kml:LatLonBox", ns)
    assert box is not None
    for edge in ("north", "south", "east", "west"):
        assert float(box.findtext(f"kml:{edge}", namespaces=ns)) == pytest.approx(expected_bounds[edge])

    placemark_names = [p.findtext("kml:name", namespaces=ns) for p in root.findall("kml:Document/kml:Placemark", ns)]
    assert placemark_names == expected_bands


def test_coverage_kmz(flat_terrain):
    out = coverage.coverage((-33.4, -70.6), 2, ANZ, radials=16, png=True, include_geojson=True)
    with open(out["png"]["path"], "rb") as f:
        png_bytes = f.read()
    kmz_bytes = export.coverage_kmz(out["geojson"], png_bytes, out["png"]["bounds"], "ridgehop test")
    _check_kmz(kmz_bytes, out["png"]["bounds"], ["reachable", "marginal"])


def test_cli_coverage_kmz(flat_terrain, tmp_path, capsys):
    kmz_path = tmp_path / "cov.kmz"
    code = cli.main(["coverage", "-33.4,-70.6", "--radius", "2", "--radials", "16", "--kmz", str(kmz_path), "--json"])
    assert code in (0, 1, 2)
    payload = json.loads(capsys.readouterr().out)
    assert payload["kmz_path"] == str(kmz_path)
    _check_kmz(kmz_path.read_bytes(), payload["png"]["bounds"], ["reachable", "marginal"])
