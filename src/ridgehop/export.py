"""Outputs other tools can open: KML (Google Earth), SPLAT! .qth site files, and Meshtastic Site Planner links."""

import io
import math
import zipfile
from urllib.parse import urlencode
from xml.sax.saxutils import escape

SITE_PLANNER = "https://site.meshtastic.org/"
SITE_PLANNER_MAX_RANGE_KM = 150  # the planner's own limit at normal resolution (Simulation.vue)

# KML colours are aabbggrr.
KML_COLORS = {"reachable": "b0509818", "marginal": "b04fc4fe", "unreachable": "b02c2cd7"}


def qth(name: str, lat: float, lon: float, height_m: float) -> str:
    """SPLAT! .qth site file: name, latitude (deg N), longitude (deg W, 0-360), antenna height in meters."""
    west_lon = (-lon) % 360
    return f"{name}\n{lat}\n{west_lon}\n{height_m:.2f} meters\n"


def site_planner_url(point, r: dict, height_m: float, rx_height_m: float, max_range_km: float, name: str = "") -> str:
    """Permalink that opens the Site Planner prefilled with this site and radio and computes coverage.

    Uses the planner's documented query hand-off (src/permalink.ts in meshtastic/meshtastic-site-planner): tx_power is
    in watts, rx_loss is the cable loss, run=1 starts the simulation.
    """
    q = {
        "lat": round(point[0], 6),
        "lon": round(point[1], 6),
        "tx_power": round(10 ** ((r["tx_power_dbm"] - 30) / 10), 4),
        "tx_freq": round(r["frequency_mhz"], 3),
        "tx_height": height_m,
        "tx_gain": r["antenna_gain_a_dbi"],
        "rx_sensitivity": round(r["sensitivity_dbm"], 1),
        "rx_height": rx_height_m,
        "rx_loss": r["cable_loss_db"],
        "max_range": min(max(math.ceil(max_range_km), 1), SITE_PLANNER_MAX_RANGE_KM),
        "run": 1,
    }
    if name:
        q = {"name": name, **q}
    return SITE_PLANNER + "?" + urlencode(q)


def _style(name: str, color: str, width: float = 3) -> str:
    """Named style, or an inline one (no id) when name is empty."""
    sid = f' id="{name}"' if name else ""
    return (
        f"<Style{sid}><LineStyle><color>{color}</color><width>{width}</width></LineStyle>"
        f"<PolyStyle><color>{color}</color><outline>0</outline></PolyStyle></Style>"
    )


def _coords(points) -> str:
    return " ".join(f"{lon},{lat}" for lon, lat in points)


def _document(name: str, body: list[str]) -> str:
    styles = [_style(k, v) for k, v in KML_COLORS.items()]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
        f"<name>{escape(name)}</name>{''.join(styles)}{''.join(body)}</Document></kml>\n"
    )


def geojson_to_kml(fc: dict, name: str) -> str:
    """KML for the GeoJSON ridgehop writes: MultiPolygon bands (coverage) and LineString/Point features (mesh).

    Features are styled by their `band` or `verdict` property.
    """
    body = []
    for f in fc["features"]:
        props, geom = f["properties"], f["geometry"]
        label = props.get("band") or props.get("verdict") or ""
        title = escape(str(props.get("name", label)))
        desc = escape(", ".join(f"{k}: {v}" for k, v in props.items() if v is not None))
        style = f"<styleUrl>#{label}</styleUrl>" if label in KML_COLORS else ""
        if not style and str(props.get("color", "")).startswith("#"):  # custom coverage bands carry "#rrggbb"
            rgb = props["color"][1:7]
            style = _style("", f"b0{rgb[4:6]}{rgb[2:4]}{rgb[0:2]}")
        if geom["type"] == "MultiPolygon":
            shapes = "".join(
                f"<Polygon><outerBoundaryIs><LinearRing><coordinates>{_coords(poly[0])}</coordinates>"
                "</LinearRing></outerBoundaryIs>"
                + "".join(
                    f"<innerBoundaryIs><LinearRing><coordinates>{_coords(hole)}</coordinates>"
                    "</LinearRing></innerBoundaryIs>"
                    for hole in poly[1:]
                )
                + "</Polygon>"
                for poly in geom["coordinates"]
            )
            shape = f"<MultiGeometry>{shapes}</MultiGeometry>"
        elif geom["type"] == "LineString":
            line = _coords(geom["coordinates"])
            shape = f"<LineString><tessellate>1</tessellate><coordinates>{line}</coordinates></LineString>"
        elif geom["type"] == "Point":
            shape = f"<Point><coordinates>{_coords([geom['coordinates']])}</coordinates></Point>"
        else:
            raise ValueError(f"unsupported geometry {geom['type']}")
        body.append(f"<Placemark><name>{title}</name><description>{desc}</description>{style}{shape}</Placemark>")
    return _document(name, body)


def coverage_kmz(fc: dict, png_bytes: bytes, bounds: dict, name: str, image_name: str = "coverage.png") -> bytes:
    """KMZ archive containing doc.kml (ground overlay + clickable GeoJSON bands) and the coverage PNG."""
    kml = geojson_to_kml(fc, name)
    overlay = (
        f"<GroundOverlay><name>{escape(name)}</name>"
        f"<Icon><href>{escape(image_name)}</href></Icon>"
        "<LatLonBox>"
        f"<north>{bounds['north']}</north><south>{bounds['south']}</south>"
        f"<east>{bounds['east']}</east><west>{bounds['west']}</west>"
        "</LatLonBox></GroundOverlay>"
    )
    kml = kml.replace("</Document></kml>", f"{overlay}</Document></kml>", 1)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("doc.kml", kml.encode("utf-8"))
        zf.writestr(image_name, png_bytes)
    return buf.getvalue()
