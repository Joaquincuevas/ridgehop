"""Area coverage: radial ITM sweep around a site, GeoJSON polygons per margin band and an optional PNG."""

import json
import math
import struct
import time
import zlib
from pathlib import Path

import numpy as np

from ridgehop import export, itm, link, radio, terrain

# (name, min margin dB, max margin dB, RGBA for the PNG)
BANDS = [
    ("reachable", link.MARGIN_OK_DB, math.inf, (26, 152, 80, 170)),
    ("marginal", 0.0, link.MARGIN_OK_DB, (254, 196, 79, 170)),
]
MAX_POINTS_PER_RADIAL = 200
MIN_STEP_M = 30.0  # GLO-30 resolution


def destination(lat: float, lon: float, bearing_deg, dist_m):
    """Great-circle destination from (lat, lon); vectorized over bearings and distances."""
    p1, l1 = math.radians(lat), math.radians(lon)
    th = np.radians(bearing_deg)
    dl = np.asarray(dist_m) / terrain.EARTH_RADIUS_M
    p2 = np.arcsin(np.sin(p1) * np.cos(dl) + np.cos(p1) * np.sin(dl) * np.cos(th))
    l2 = l1 + np.arctan2(np.sin(th) * np.sin(dl) * np.cos(p1), np.cos(dl) - np.sin(p1) * np.sin(p2))
    return np.degrees(p2), (np.degrees(l2) + 540) % 360 - 180


def sweep(center, radius_m: float, r: dict, height_m: float, rx_height_m: float, radials: int):
    """Margin (dB) on a polar grid: shape (radials, points), plus bearings and distances."""
    step = max(MIN_STEP_M, radius_m / MAX_POINTS_PER_RADIAL)
    dists = np.arange(1, int(radius_m // step) + 1) * step
    bearings = np.arange(radials) * 360.0 / radials
    lats, lons = destination(center[0], center[1], bearings[:, None], dists[None, :])
    z = terrain.elevation(lats.ravel(), lons.ravel()).reshape(lats.shape)
    z0 = terrain.elevation(*center)[0]
    margin = np.full(z.shape, np.nan)
    for i in range(radials):
        prof = np.concatenate(([z0], z[i]))
        # Like SPLAT!: ITM over the growing profile from the site to each point (needs >= 3 points).
        for k in range(1, len(dists)):
            loss = itm.path_loss(prof[: k + 2], step, height_m, rx_height_m, r["frequency_mhz"])["loss_db"]
            margin[i, k] = link.margin_db(loss, r)
        margin[i, 0] = margin[i, 1]
    return margin, bearings, dists, step


def _ring(center, b0, b1, d0, d1):
    """Closed ring for the annular sector [b0, b1] x [d0, d1] (bearings in degrees, distances in m)."""
    bs = np.linspace(b0, b1, 3)
    la_o, lo_o = destination(center[0], center[1], bs, np.full(3, d1))
    if d0 <= 0:
        pts = [(center[1], center[0])] + list(zip(lo_o, la_o, strict=True))
    else:
        la_i, lo_i = destination(center[0], center[1], bs[::-1], np.full(3, d0))
        pts = list(zip(lo_o, la_o, strict=True)) + list(zip(lo_i, la_i, strict=True))
    pts = [[round(float(x), 6), round(float(y), 6)] for x, y in pts]
    return pts + [pts[0]]


def polygons(center, margin, bearings, dists, step) -> tuple[dict, dict]:
    """GeoJSON FeatureCollection with one MultiPolygon per margin band, and area stats (km²)."""
    half = 180.0 / len(bearings)
    features, stats = [], {}
    for name, lo, hi, _ in BANDS:
        inside = (margin >= lo) & (margin < hi)
        polys, area = [], 0.0
        for i, row in enumerate(inside):
            edges = np.flatnonzero(np.diff(np.concatenate(([0], row.astype(int), [0]))))
            for s, e in zip(edges[::2], edges[1::2], strict=True):
                d0 = 0.0 if s == 0 else dists[s] - step / 2
                d1 = dists[e - 1] + step / 2
                polys.append([_ring(center, bearings[i] - half, bearings[i] + half, d0, d1)])
                area += math.radians(2 * half) / 2 * (d1**2 - d0**2)
        max_d = float(dists[np.any(inside, axis=0)].max()) / 1000 if inside.any() else 0.0
        stats[name] = {"area_km2": area / 1e6, "max_distance_km": max_d}
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "band": name,
                    "min_margin_db": lo,
                    "max_margin_db": None if math.isinf(hi) else hi,
                    **stats[name],
                },
                "geometry": {"type": "MultiPolygon", "coordinates": polys},
            }
        )
    return {"type": "FeatureCollection", "features": features}, stats


def _write_png(path: Path, rgba: np.ndarray) -> None:
    h, w, _ = rgba.shape
    raw = b"".join(b"\x00" + rgba[y].tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    path.write_bytes(png)


def render_png(center, margin, bearings, dists, radius_m: float, path: Path, size: int = 512) -> dict:
    """Transparent PNG of the margin bands over the bounding box of the circle; returns the box for overlays."""
    lat0, lon0 = center
    k = math.radians(1) * terrain.EARTH_RADIUS_M
    dlat = radius_m / k
    dlon = radius_m / (k * math.cos(math.radians(lat0)))
    ys, xs = np.mgrid[0:size, 0:size]
    # Pixel centres in local metres (north up), equirectangular around the site.
    x = ((xs + 0.5) / size * 2 - 1) * radius_m
    y = (1 - (ys + 0.5) / size * 2) * radius_m
    dist = np.hypot(x, y)
    bi = np.round((np.degrees(np.arctan2(x, y)) % 360) / (360 / len(bearings))).astype(int) % len(bearings)
    di = np.clip(np.round(dist / (dists[1] - dists[0])).astype(int) - 1, 0, len(dists) - 1)
    m = margin[bi, di]
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    for _, lo, hi, color in BANDS:
        rgba[(m >= lo) & (m < hi) & (dist <= radius_m)] = color
    _write_png(path, rgba)
    return {"south": lat0 - dlat, "north": lat0 + dlat, "west": lon0 - dlon, "east": lon0 + dlon}


def coverage(
    point,
    radius_km: float = 10.0,
    preset: str | None = None,
    *,
    height_m: float = 2.0,
    rx_height_m: float = 2.0,
    radials: int = 120,
    png: bool = False,
    include_geojson: bool = False,
    kml: bool = False,
) -> dict:
    if not 0.5 <= radius_km <= 100:
        raise ValueError("radius_km must be between 0.5 and 100")
    if not 8 <= radials <= 720:
        raise ValueError("radials must be between 8 and 720")
    link._check_height(height_m, "height_m")
    link._check_height(rx_height_m, "rx_height_m")
    r = radio.resolve(preset)
    t0 = time.perf_counter()
    margin, bearings, dists, step = sweep(point, radius_km * 1000, r, height_m, rx_height_m, radials)
    geojson, stats = polygons(point, margin, bearings, dists, step)
    disk = math.pi * radius_km**2
    out = {
        "summary": (
            f"Within {radius_km:g} km: reachable over {stats['reachable']['area_km2']:.1f} km² "
            f"({stats['reachable']['area_km2'] / disk:.0%} of the disk), marginal over "
            f"{stats['marginal']['area_km2']:.1f} km²; farthest reachable point "
            f"{stats['reachable']['max_distance_km']:.1f} km."
        ),
        "stats": stats,
        "radio": {k: v for k, v in r.items() if k != "warnings"},
        "warnings": r["warnings"],
        "assumptions": {
            "radials": radials,
            "step_m": step,
            "heights_m": {"site": height_m, "receiver": rx_height_m},
            "itm": itm.DEFAULTS,
            "bands_db": {name: [lo, None if math.isinf(hi) else hi] for name, lo, hi, _ in BANDS},
        },
        "attribution": terrain.ATTRIBUTION,
    }
    folder = terrain.cache_dir() / "coverage"
    folder.mkdir(exist_ok=True)
    stem = folder / f"coverage_{point[0]:.5f}_{point[1]:.5f}_{radius_km:g}km_{height_m:g}m"
    geojson_path = stem.with_suffix(".geojson")
    geojson_path.write_text(json.dumps(geojson))
    out["geojson_path"] = str(geojson_path)
    if include_geojson:
        out["geojson"] = geojson
    if kml:
        kml_path = stem.with_suffix(".kml")
        kml_path.write_text(export.geojson_to_kml(geojson, f"ridgehop coverage {point[0]:.5f}, {point[1]:.5f}"))
        out["kml_path"] = str(kml_path)
    out["site_planner_url"] = export.site_planner_url(point, r, height_m, rx_height_m, radius_km)
    if png:
        path = stem.with_suffix(".png")
        out["png"] = {"path": str(path), "bounds": render_png(point, margin, bearings, dists, radius_km * 1000, path)}
    out["elapsed_s"] = time.perf_counter() - t0
    return out
