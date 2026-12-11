import importlib
import json
import math
import time

import numpy as np
import pytest

from ridgehop import radio, terrain

coverage = importlib.import_module("ridgehop.coverage")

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
    assert json.loads(open(out["geojson_path"]).read()) == fc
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
