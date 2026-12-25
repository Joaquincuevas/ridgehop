from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree

import pytest

from ridgehop import export, radio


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


def test_kml_geometries_and_escaped_name():
    name = "North & South <relay>"
    ring = [[1, 2], [3, 2], [3, 4], [1, 2]]
    fc = {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {"name": name}, "geometry": {"type": kind, "coordinates": coords}}
            for kind, coords in [("Point", ring[0]), ("LineString", ring[:2]), ("MultiPolygon", [[ring]])]
        ],
    }
    root = ElementTree.fromstring(export.geojson_to_kml(fc, "test"))
    ns = {"": "http://www.opengis.net/kml/2.2"}
    point, line, area = root.findall("Document/Placemark", ns)
    assert point.findtext("name", namespaces=ns) == name
    assert point.findtext("Point/coordinates", namespaces=ns) == "1,2"
    assert line.findtext("LineString/coordinates", namespaces=ns) == "1,2 3,2"
    assert area.find("MultiGeometry/Polygon", ns) is not None


def test_kml_rejects_unsupported_geometry():
    feature = {"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": []}}
    with pytest.raises(ValueError, match="Polygon"):
        export.geojson_to_kml({"type": "FeatureCollection", "features": [feature]}, "test")


@pytest.mark.parametrize(("km", "expected"), [(0.2, 1), (500, export.SITE_PLANNER_MAX_RANGE_KM)])
def test_site_planner_power_in_watts_and_range_limits(km, expected):
    preset = radio.resolve("meshtastic/US/LONG_FAST")
    url = export.site_planner_url((2, 1), preset, height_m=3, rx_height_m=2, max_range_km=km)
    query = parse_qs(urlsplit(url).query)
    assert float(query["tx_power"][0]) == pytest.approx(0.1585)
    assert query["max_range"] == [str(expected)]
