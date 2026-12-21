import pytest

from ridgehop import export


@pytest.mark.parametrize(
    ("name", "lat", "lon", "height_m", "expected_lon", "expected_height"),
    [
        ("Providencia", -33.4261, -70.6106, 2.0, "70.6106", "2.00 meters"),
        ("Zurich", 47.3769, 8.5, 12.5, "351.5", "12.50 meters"),
        ("Greenwich", 51.4769, 0.0, 5.0, "0.0", "5.00 meters"),
        ("Dateline", 0.0, 180.0, 3.25, "180.0", "3.25 meters"),
    ],
)
def test_qth_format_and_longitude_conversion(name, lat, lon, height_m, expected_lon, expected_height):
    content = export.qth(name, lat, lon, height_m)
    assert content.endswith("\n")
    lines = content.splitlines()
    assert lines == [name, str(lat), expected_lon, expected_height]
