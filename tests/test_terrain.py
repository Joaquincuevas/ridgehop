import math
from unittest.mock import Mock

import numpy as np
import pytest
import rasterio
from rasterio.transform import Affine, from_bounds
from rasterio.windows import Window

from ridgehop import terrain


@pytest.mark.parametrize(
    "a,b,expected",
    [
        ((0, 0), (1, 0), 0.0),
        ((0, 0), (0, 1), 90.0),
        # Cambridge to Paris: chrisveness/geodesy, test/latlon-spherical-tests.js.
        ((52.205, 0.119), (48.857, 2.351), 156.2),
    ],
)
def test_initial_bearing(a, b, expected):
    assert round(terrain.bearing_deg(a, b), 1) == expected


def test_tile_name():
    assert terrain.tile_name(-33.4, -70.6) == "Copernicus_DSM_COG_10_S34_00_W071_00_DEM"
    assert terrain.tile_name(51.5, 0.1) == "Copernicus_DSM_COG_10_N51_00_E000_00_DEM"
    assert terrain.tile_name(-33.0, -71.0) == "Copernicus_DSM_COG_10_S33_00_W071_00_DEM"


def test_great_circle_distance():
    # Plaza de Armas de Santiago -> Plaza Sotomayor de Valparaíso, contra la ley de cosenos esférica.
    a, b = (-33.4378, -70.6505), (-33.0389, -71.6267)
    _, _, d = terrain.great_circle(a, b, 2)
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    expected = terrain.EARTH_RADIUS_M * math.acos(
        math.sin(la1) * math.sin(la2) + math.cos(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    )
    assert d == pytest.approx(expected, rel=1e-9)
    assert 95_000 < d < 105_000


def test_great_circle_endpoints():
    lats, lons, _ = terrain.great_circle((-33.0, -70.0), (-34.0, -71.0), 11)
    assert (lats[0], lons[0]) == pytest.approx((-33.0, -70.0))
    assert (lats[-1], lons[-1]) == pytest.approx((-34.0, -71.0))


def test_same_point_rejected():
    with pytest.raises(ValueError):
        terrain.great_circle((-33.0, -70.0), (-33.0, -70.0), 10)


@pytest.fixture
def write_tiles(monkeypatch, tmp_path):
    paths = {}
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    monkeypatch.setattr(terrain, "_fetch", paths.get)
    terrain._load.cache_clear()

    def write(tiles):
        for name, (data, transform) in tiles.items():
            paths[name] = tmp_path / f"{name}.tif"
            height, width = data.shape
            with rasterio.open(paths[name], "w", "GTiff", width, height, 1, "EPSG:4326", transform, "float32") as ds:
                ds.write(data, 1)

    yield write
    terrain._load.cache_clear()


@pytest.fixture
def readers(monkeypatch):
    opened = {}
    open_tile = rasterio.open

    def track_reads(path, *args, **kwargs):
        ds = open_tile(path, *args, **kwargs)
        if ds.mode == "r":
            ds.read = Mock(wraps=ds.read)
            opened[path.stem] = ds
        return ds

    monkeypatch.setattr(rasterio, "open", track_reads)
    return opened


def test_reads_one_window_including_bilinear_neighbors(write_tiles, readers):
    data = np.arange(256).reshape(16, 16)
    name = terrain.tile_name(0, 0)
    write_tiles({name: (data, from_bounds(0, 0, 1, 1, 16, 16))})

    np.testing.assert_allclose(terrain.elevation([0.75, 0.625], [0.25, 0.4375]), [59.5, 94.5])
    readers[name].read.assert_called_once_with(1, window=Window(3, 3, 5, 4))


def test_clear_cache_releases_reader_before_removing_tile(write_tiles, readers):
    name = terrain.tile_name(0, 0)
    write_tiles({name: (np.ones((4, 4)), from_bounds(0, 0, 1, 1, 4, 4))})
    terrain.elevation(0.5, 0.5)
    reader = readers[name]
    terrain.elevation(0.6, 0.6)
    assert readers[name] is reader
    assert terrain.clear_cache()["removed"] == 1
    assert reader.closed


@pytest.mark.parametrize(
    ("lat", "lon"), [([0.375] * 5, [0.875, 0.9375, 1, 1.0625, 1.125]), ([0.875, 0.9375, 1, 1.0625, 1.125], [0.375] * 5)]
)
@pytest.mark.parametrize("present", [True, False])
def test_bilinear_tile_edge(write_tiles, lat, lon, present):
    north, east = math.floor(lat[-1]), math.floor(lon[-1])
    tiles = {terrain.tile_name(0, 0): (np.full((4, 4), 100.0), from_bounds(0, 0, 1, 1, 4, 4))}
    if present:
        tiles[terrain.tile_name(north, east)] = (
            np.full((4, 4), 200.0),
            from_bounds(east, north, east + 1, north + 1, 4, 4),
        )
    write_tiles(tiles)

    expected = [100, 125, 150, 175, 200] if present else [100, 100, 0, 0, 0]
    np.testing.assert_allclose(terrain.elevation(lat, lon), expected)


def test_bilinear_tile_corner(write_tiles, readers):
    tiles = {
        terrain.tile_name(lat, lon): (
            np.full((4, 4), 100.0 * (2 * lat + lon)),
            from_bounds(lon, lat, lon + 1, lat + 1, 4, 4),
        )
        for lat in (0, 1)
        for lon in (0, 1)
    }
    write_tiles(tiles)

    assert terrain.elevation(1, 1)[0] == pytest.approx(150)
    for lat in (0, 1):
        for lon in (0, 1):
            reader = readers[terrain.tile_name(lat, lon)]
            reader.read.assert_called_once_with(1, window=Window(3 * (1 - lon), 3 * lat, 1, 1))


def test_point_registered_tile_uses_south_neighbor_at_boundary(write_tiles):
    tiles = {
        terrain.tile_name(0, 0): (np.full((4, 4), 100.0), Affine(0.25, 0, -0.125, 0, -0.25, 1.125)),
        terrain.tile_name(-1, 0): (np.full((4, 4), 200.0), Affine(0.25, 0, -0.125, 0, -0.25, 0.125)),
    }
    write_tiles(tiles)

    np.testing.assert_allclose(terrain.elevation([0.25, 0.125, 0, -0.125], [0.5] * 4), [100, 150, 200, 200])


def test_bilinear_seam_with_different_column_spacing(write_tiles):
    tiles = {
        terrain.tile_name(49, 0): (np.tile([0.0, 4.0, 40.0, 80.0], (4, 1)), from_bounds(0, 49, 1, 50, 4, 4)),
        terrain.tile_name(50, 0): (np.tile([100.0, 200.0], (4, 1)), from_bounds(0, 50, 1, 51, 2, 4)),
    }
    write_tiles(tiles)

    assert terrain.elevation(50, 0.375)[0] == pytest.approx(64.5)


def test_bilinear_antimeridian(write_tiles):
    tiles = {
        terrain.tile_name(0, lon): (np.full((4, 4), value), from_bounds(lon, 0, lon + 1, 1, 4, 4))
        for lon, value in [(179, 100.0), (-180, 200.0)]
    }
    write_tiles(tiles)

    np.testing.assert_allclose(
        terrain.elevation([0.375] * 4, [179.9375, 180, -180, -179.9375]),
        [125, 150, 150, 175],
    )


@pytest.mark.network
def test_known_elevations():
    # Referencias: cumbre del San Cristóbal ~860 m, Plaza de Armas ~567 m. GLO-30 es un DSM.
    z = terrain.elevation([-33.4253, -33.4378], [-70.6331, -70.6505])
    assert z[0] == pytest.approx(860, abs=20)
    assert z[1] == pytest.approx(567, abs=20)


@pytest.mark.network
def test_ocean_is_zero():
    assert terrain.elevation(-33.4, -72.5)[0] == 0.0


@pytest.mark.network
def test_bilinear_is_between_neighbors():
    # Medio píxel entre dos centros vecinos: el valor queda entre ambos.
    d = 1 / 3600
    a, b = terrain.elevation([-33.4, -33.4], [-70.6, -70.6 + d])
    mid = terrain.elevation(-33.4, -70.6 + d / 2)[0]
    assert min(a, b) - 1e-6 <= mid <= max(a, b) + 1e-6


@pytest.mark.network
def test_profile_default_spacing_matches_dem():
    p = terrain.profile((-33.4253, -70.6331), (-33.35082, -70.58222))
    assert 25 <= p["step_m"] <= 35
    assert len(p["elevation_m"]) == len(p["lats"])
    assert np.argmax(p["elevation_m"]) >= len(p["elevation_m"]) - 3  # el Manquehue es el extremo más alto


def test_profiles_batch_matches_single_profile(monkeypatch):
    def hill(lats, lons):
        return 100.0 + 50.0 * np.sin(np.asarray(lats) * 10.0) + 30.0 * np.cos(np.asarray(lons) * 10.0)

    monkeypatch.setattr(terrain, "elevation", hill)
    pairs = [((0.0, 0.0), (0.05, 0.03)), ((0.02, -0.04), (-0.01, 0.02))]
    batched = terrain.profiles_batch(pairs)
    assert terrain.profiles_batch([]) == []
    assert len(batched) == len(pairs)
    for (a, b), bp in zip(pairs, batched, strict=True):
        sp = terrain.profile(a, b)
        assert bp["distance_m"] == pytest.approx(sp["distance_m"])
        assert bp["step_m"] == pytest.approx(sp["step_m"])
        np.testing.assert_allclose(bp["elevation_m"], sp["elevation_m"])


def test_profiles_batch_rejects_same_point():
    with pytest.raises(ValueError, match="same point"):
        terrain.profiles_batch([((0, 0), (0, 0))])


@pytest.mark.parametrize("samples", [2, 10001])
def test_profile_rejects_out_of_range_samples(samples):
    with pytest.raises(ValueError, match="samples must be between 3 and 10000"):
        terrain.profile((0, 0), (0, 0.1), samples=samples)


def test_elevation_empty_input_returns_empty_array(monkeypatch):
    monkeypatch.setattr(terrain, "_load", lambda *a, **k: pytest.fail("no tile should be read"))
    out = terrain.elevation([], [])
    assert out.shape == (0,)


@pytest.mark.parametrize("lat,lon", [(91, 0), (-91, 0), (0, 181), (0, -181)])
def test_elevation_rejects_out_of_range_coordinates_before_reading_a_tile(monkeypatch, lat, lon):
    monkeypatch.setattr(terrain, "_load", lambda *a, **k: pytest.fail("no tile should be read"))
    with pytest.raises(ValueError, match="coordinates out of range"):
        terrain.elevation([lat], [lon])


def test_elevation_accepts_the_exact_bounds(monkeypatch):
    # 90/-90 and 180/-180 are valid: only |lat| > 90 or |lon| > 180 is rejected.
    monkeypatch.setattr(terrain, "_load", lambda *a, **k: None)
    out = terrain.elevation([90, -90, 0, 0], [0, 0, 180, -180])
    assert out.shape == (4,)
