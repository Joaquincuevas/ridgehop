"""Area coverage: radial ITM sweep around a site, GeoJSON polygons per margin band and an optional PNG."""

import json
import math
import struct
import time
import zlib
from pathlib import Path

import numpy as np

from ridgehop import export, itm, link, radio, terrain

# (name, min margin dB, max margin dB, RGBA for the PNG); the default bands
BANDS = [
    ("reachable", link.MARGIN_OK_DB, math.inf, (26, 152, 80, 170)),
    ("marginal", 0.0, link.MARGIN_OK_DB, (254, 196, 79, 170)),
]
MAX_BANDS = 8
MAX_ABS_DB = 200.0  # thresholds stay within +-200 dB, one decimal, so names and legend labels stay short
# Custom bands are coloured along this ramp, best margin first (green, yellow, red).
RAMP = np.array([(26, 152, 80), (145, 207, 96), (254, 224, 139), (252, 141, 89), (215, 48, 39)], dtype=float)
LEGEND_BG = (255, 255, 255, 200)
LEGEND_TEXT = (33, 33, 33, 255)
# 3x5 bitmap glyphs for the PNG legend, one string per row.
GLYPHS = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "001", "001", "001"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
    "-": ("000", "000", "111", "000", "000"),
    ".": ("000", "000", "000", "000", "010"),
    ">": ("100", "010", "001", "010", "100"),
    "=": ("000", "111", "000", "111", "000"),
    "d": ("001", "001", "111", "101", "111"),
    "B": ("110", "101", "110", "101", "110"),
    " ": ("000", "000", "000", "000", "000"),
}
MAX_POINTS_PER_RADIAL = 200
MIN_STEP_M = 30.0  # GLO-30 resolution


def _num(x: float) -> str:
    return f"{x + 0.0:g}"  # + 0.0 turns -0.0 into 0.0


def make_bands(bands_db) -> list:
    """Bands from margin thresholds in dB, highest first: [20, 10, 0] gives >= 20, 10-20 and 0-10 dB.

    1 to MAX_BANDS thresholds, strictly decreasing, each between -200 and 200 dB with at most one decimal place.
    None (or the default thresholds) gives BANDS. Custom bands are named like "ge_20_db" and "10_to_20_db".
    """
    if bands_db is None:
        return BANDS
    t = [float(x) for x in bands_db]
    if not t:
        raise ValueError("bands_db needs at least one threshold, e.g. [20, 10, 0, -10]")
    if len(t) > MAX_BANDS:
        raise ValueError(f"bands_db takes at most {MAX_BANDS} thresholds, got {len(t)}")
    if not all(math.isfinite(x) for x in t):
        raise ValueError(f"bands_db thresholds must be finite numbers, got {list(bands_db)}")
    if any(abs(x) > MAX_ABS_DB for x in t):
        raise ValueError(f"bands_db thresholds must be between -{MAX_ABS_DB:g} and {MAX_ABS_DB:g} dB, got {t}")
    if any(abs(round(x, 1) - x) > 1e-9 for x in t):
        raise ValueError(f"bands_db thresholds take at most one decimal place (e.g. 12.5), got {t}")
    t = [round(x, 1) for x in t]
    if any(a <= b for a, b in zip(t, t[1:], strict=False)):
        raise ValueError(f"bands_db must be strictly decreasing (highest margin first), e.g. [20, 10, 0, -10], got {t}")
    if t == [lo for _, lo, _, _ in BANDS]:
        return BANDS
    pos = np.linspace(0, len(RAMP) - 1, len(t)) if len(t) > 1 else np.zeros(1)
    bands = []
    for i, lo in enumerate(t):
        hi = math.inf if i == 0 else t[i - 1]
        name = f"ge_{_num(lo)}_db" if i == 0 else f"{_num(lo)}_to_{_num(hi)}_db"
        rgb = [round(float(np.interp(pos[i], range(len(RAMP)), RAMP[:, c]))) for c in range(3)]
        bands.append((name, lo, hi, (*rgb, 170)))
    return bands


def destination(lat: float, lon: float, bearing_deg, dist_m):
    """Great-circle destination from (lat, lon); vectorized over bearings and distances."""
    p1, l1 = math.radians(lat), math.radians(lon)
    th = np.radians(bearing_deg)
    dl = np.asarray(dist_m) / terrain.EARTH_RADIUS_M
    p2 = np.arcsin(np.sin(p1) * np.cos(dl) + np.cos(p1) * np.sin(dl) * np.cos(th))
    l2 = l1 + np.arctan2(np.sin(th) * np.sin(dl) * np.cos(p1), np.cos(dl) - np.sin(p1) * np.sin(p2))
    return np.degrees(p2), (np.degrees(l2) + 540) % 360 - 180


def polar_grid(radius_m: float, radials: int):
    """Bearings (degrees), distances (m) and the step (m) between points of the sweep."""
    step = max(MIN_STEP_M, radius_m / MAX_POINTS_PER_RADIAL)
    return np.arange(radials) * 360.0 / radials, np.arange(1, int(radius_m // step) + 1) * step, step


def grid_elevation(center, bearings, dists) -> np.ndarray:
    """Terrain along every radial: shape (radials, points + 1), with the site itself in the first column."""
    lats, lons = destination(center[0], center[1], bearings[:, None], dists[None, :])
    z = terrain.elevation(lats.ravel(), lons.ravel()).reshape(lats.shape)
    return np.column_stack((np.full(len(z), terrain.elevation(*center)[0]), z))


def point_margin(prof, k: int, step: float, r: dict, height_m: float, rx_height_m: float) -> float:
    """Margin (dB) at point ``k`` of a radial. Like SPLAT!: ITM over the growing profile from the site to the point.

    ITM needs at least 3 points, so point 0 takes the margin of point 1.
    """
    loss = itm.path_loss(prof[: max(k, 1) + 2], step, height_m, rx_height_m, r["frequency_mhz"])["loss_db"]
    return link.margin_db(loss, r)


def sweep(center, radius_m: float, r: dict, height_m: float, rx_height_m: float, radials: int):
    """Margin (dB) on a polar grid: shape (radials, points), plus bearings and distances."""
    bearings, dists, step = polar_grid(radius_m, radials)
    z = grid_elevation(center, bearings, dists)
    margin = np.full((radials, len(dists)), np.nan)
    if itm.native_available() and len(dists) >= 2:
        for i in range(radials):
            losses = itm.path_loss_radial(z[i], step, height_m, rx_height_m, r["frequency_mhz"])
            margin[i] = [link.margin_db(loss, r) for loss in losses]
    else:
        for i in range(radials):
            for k in range(1, len(dists)):
                margin[i, k] = point_margin(z[i], k, step, r, height_m, rx_height_m)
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


def polygons(center, margin, bearings, dists, step, bands=BANDS) -> tuple[dict, dict]:
    """GeoJSON FeatureCollection with one MultiPolygon per margin band, and area stats (km²)."""
    half = 180.0 / len(bearings)
    features, stats = [], {}
    for name, lo, hi, color in bands:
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
                    # Custom bands carry their colour so map tools (KML, the HTML viewer) can style them.
                    **({} if bands is BANDS else {"color": "#{:02x}{:02x}{:02x}".format(*color[:3])}),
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


def _legend_label(lo: float) -> str:
    # ">=" rather than a 3x5 "≥", which reads as a "2" at this size; numbers formatted like the band names.
    return f">={_num(lo)} dB"


def _draw_legend(rgba: np.ndarray, bands) -> None:
    """Swatch and lower threshold per band (">=10 dB") in the bottom-left corner."""
    s = max(1, rgba.shape[0] // 256)  # glyph pixel size
    labels = [_legend_label(lo) for _, lo, _, _ in bands]
    pad, sw, row = 2 * s, 5 * s, 7 * s
    w = pad + sw + 2 * s + max(len(t) for t in labels) * 4 * s + pad
    h = pad + len(bands) * row + pad - 2 * s
    y0 = rgba.shape[0] - h
    rgba[y0:, :w] = LEGEND_BG
    for k, ((_, _, _, color), text) in enumerate(zip(bands, labels, strict=True)):
        y = y0 + pad + k * row
        rgba[y : y + sw, pad : pad + sw] = (*color[:3], 255)
        x = pad + sw + 2 * s
        for ch in text:
            for gy, bits in enumerate(GLYPHS.get(ch, GLYPHS[" "])):
                for gx, bit in enumerate(bits):
                    if bit == "1":
                        rgba[y + gy * s : y + (gy + 1) * s, x + gx * s : x + (gx + 1) * s] = LEGEND_TEXT
            x += 4 * s


def render_png(center, margin, bearings, dists, radius_m: float, path: Path, size: int = 512, bands=BANDS) -> dict:
    """Transparent PNG of the margin bands, with a legend, over the bounding box of the circle; returns the box
    for overlays."""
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
    for _, lo, hi, color in bands:
        rgba[(m >= lo) & (m < hi) & (dist <= radius_m)] = color
    _draw_legend(rgba, bands)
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
    bands_db: list[float] | None = None,
) -> dict:
    if not 0.5 <= radius_km <= 100:
        raise ValueError("radius_km must be between 0.5 and 100")
    if not 8 <= radials <= 720:
        raise ValueError("radials must be between 8 and 720")
    link._check_height(height_m, "height_m")
    link._check_height(rx_height_m, "rx_height_m")
    bands = make_bands(bands_db)
    r = radio.resolve(preset)
    t0 = time.perf_counter()
    with terrain.track_fallback() as fb:
        margin, bearings, dists, step = sweep(point, radius_km * 1000, r, height_m, rx_height_m, radials)
    fallback = sorted(fb)
    warnings = list(r["warnings"])
    if fw := terrain.fallback_warning(fallback):
        warnings.append(fw)
    geojson, stats = polygons(point, margin, bearings, dists, step, bands)
    disk = math.pi * radius_km**2
    if bands is BANDS:
        summary = (
            f"Within {radius_km:g} km: reachable over {stats['reachable']['area_km2']:.1f} km² "
            f"({stats['reachable']['area_km2'] / disk:.0%} of the disk), marginal over "
            f"{stats['marginal']['area_km2']:.1f} km²; farthest reachable point "
            f"{stats['reachable']['max_distance_km']:.1f} km."
        )
    else:
        summary = (
            f"Within {radius_km:g} km: "
            + ", ".join(
                f"{name} over {st['area_km2']:.1f} km² ({st['area_km2'] / disk:.0%} of the disk)"
                for name, st in stats.items()
            )
            + f"; farthest point in any band {max(st['max_distance_km'] for st in stats.values()):.1f} km."
        )
    out = {
        "summary": summary,
        "stats": stats,
        "radio": {k: v for k, v in r.items() if k != "warnings"},
        "warnings": warnings,
        "assumptions": {
            "radials": radials,
            "step_m": step,
            "heights_m": {"site": height_m, "receiver": rx_height_m},
            "itm": itm.DEFAULTS,
            "bands_db": {name: [lo, None if math.isinf(hi) else hi] for name, lo, hi, _ in bands},
        },
        "attribution": terrain.attribution(fallback),
    }
    if fallback:
        out["terrain_fallback"] = fallback
    folder = terrain.cache_dir() / "coverage"
    folder.mkdir(exist_ok=True)
    stem = folder / f"coverage_{point[0]:.5f}_{point[1]:.5f}_{radius_km:g}km_{height_m:g}m"
    geojson_path = stem.with_suffix(".geojson")
    geojson_path.write_text(json.dumps(geojson), encoding="utf-8")
    out["geojson_path"] = str(geojson_path)
    if include_geojson:
        out["geojson"] = geojson
    if kml:
        kml_path = stem.with_suffix(".kml")
        name = f"ridgehop coverage {point[0]:.5f}, {point[1]:.5f}"
        kml_path.write_text(export.geojson_to_kml(geojson, name), encoding="utf-8")
        out["kml_path"] = str(kml_path)
    out["site_planner_url"] = export.site_planner_url(point, r, height_m, rx_height_m, radius_km)
    if png:
        path = stem.with_suffix(".png")
        out["png"] = {
            "path": str(path),
            "bounds": render_png(point, margin, bearings, dists, radius_km * 1000, path, bands=bands),
        }
    out["elapsed_s"] = time.perf_counter() - t0
    return out
