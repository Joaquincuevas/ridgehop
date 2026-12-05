import math

import numpy as np
import pytest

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
