"""Terreno Copernicus GLO-30 desde AWS Open Data, con caché local y muestreo bilineal."""

import functools
import logging
import math
import os
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import rasterio

log = logging.getLogger(__name__)

BUCKET = "https://copernicus-dem-30m.s3.amazonaws.com"
EARTH_RADIUS_M = 6371008.8
ATTRIBUTION = (
    "Copernicus DEM GLO-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, "
    "provided under COPERNICUS by the European Union and ESA; all rights reserved."
)


def cache_dir() -> Path:
    path = Path(os.environ.get("RIDGEHOP_CACHE", Path.home() / ".cache" / "ridgehop"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def tile_name(lat: float, lon: float) -> str:
    """Nombre del tile 1°×1° que contiene el punto, p. ej. ..._S34_00_W071_00_DEM."""
    la, lo = math.floor(lat), math.floor(lon)
    ns = f"{'N' if la >= 0 else 'S'}{abs(la):02d}"
    ew = f"{'E' if lo >= 0 else 'W'}{abs(lo):03d}"
    return f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"


def _fetch(name: str) -> Path | None:
    """Ruta local del tile; lo descarga si falta. None si el tile no existe (océano)."""
    path = cache_dir() / f"{name}.tif"
    missing = cache_dir() / f"{name}.missing"
    if path.exists():
        return path
    if missing.exists():
        return None
    url = f"{BUCKET}/{name}/{name}.tif"
    log.info("descargando %s", url)
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            with tempfile.NamedTemporaryFile(dir=cache_dir(), delete=False) as tmp:
                while chunk := resp.read(1 << 20):
                    tmp.write(chunk)
        os.replace(tmp.name, path)
    except urllib.error.HTTPError as e:
        if e.code in (403, 404):  # S3 responde 403 a claves inexistentes en buckets públicos sin listado
            missing.touch()
            return None
        raise
    return path


@functools.lru_cache(
    maxsize=8
)  # ponytail: ~52 MB por tile en RAM; pasar a lectura por ventanas si se cargan muchos tiles
def _load(name: str):
    path = _fetch(name)
    if path is None:
        return None
    with rasterio.open(path) as ds:
        return ds.read(1).astype(np.float64), ds.transform


def elevation(lats, lons) -> np.ndarray:
    """Elevación (m sobre el geoide EGM2008) con interpolación bilineal; 0 en océano."""
    lats = np.atleast_1d(np.asarray(lats, dtype=float))
    lons = np.atleast_1d(np.asarray(lons, dtype=float))
    if np.any(np.abs(lats) > 90) or np.any(np.abs(lons) > 180):
        raise ValueError("coordinates out of range")
    out = np.zeros_like(lats)
    keys = np.array([tile_name(a, o) for a, o in zip(lats, lons, strict=True)])
    for name in np.unique(keys):
        sel = keys == name
        tile = _load(str(name))
        if tile is None:
            continue
        data, transform = tile
        # Índices fraccionarios respecto de los centros de píxel (transform sin rotación).
        cols = (lons[sel] - transform.c) / transform.a
        rows = (lats[sel] - transform.f) / transform.e
        # ponytail: clamps to the last pixel at a tile edge (<=30 m off); stitch the neighbour tile (issue #23)
        x = np.clip(cols - 0.5, 0, data.shape[1] - 1)
        y = np.clip(rows - 0.5, 0, data.shape[0] - 1)
        x0 = np.minimum(np.floor(x).astype(int), data.shape[1] - 2)
        y0 = np.minimum(np.floor(y).astype(int), data.shape[0] - 2)
        fx, fy = x - x0, y - y0
        z00, z01 = data[y0, x0], data[y0, x0 + 1]
        z10, z11 = data[y0 + 1, x0], data[y0 + 1, x0 + 1]
        out[sel] = (z00 * (1 - fx) + z01 * fx) * (1 - fy) + (z10 * (1 - fx) + z11 * fx) * fy
    return out


def great_circle(a, b, samples: int):
    """Puntos equiespaciados sobre el círculo máximo A→B y distancia total (m)."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    d = 2 * math.asin(
        math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    )
    if d == 0:
        raise ValueError("A and B are the same point")
    f = np.linspace(0.0, 1.0, samples)
    s1, s2 = np.sin((1 - f) * d) / math.sin(d), np.sin(f * d) / math.sin(d)
    x = s1 * math.cos(la1) * math.cos(lo1) + s2 * math.cos(la2) * math.cos(lo2)
    y = s1 * math.cos(la1) * math.sin(lo1) + s2 * math.cos(la2) * math.sin(lo2)
    z = s1 * math.sin(la1) + s2 * math.sin(la2)
    lats = np.degrees(np.arctan2(z, np.hypot(x, y)))
    lons = np.degrees(np.arctan2(y, x))
    return lats, lons, d * EARTH_RADIUS_M


def bearing_deg(a, b) -> float:
    """Initial great-circle bearing from A to B, clockwise from true north."""
    lat_a, lon_a, lat_b, lon_b = map(math.radians, (*a, *b))
    delta_lon = lon_b - lon_a
    east = math.sin(delta_lon) * math.cos(lat_b)
    north = math.cos(lat_a) * math.sin(lat_b) - math.sin(lat_a) * math.cos(lat_b) * math.cos(delta_lon)
    return math.degrees(math.atan2(east, north)) % 360


def profile(a, b, samples: int | None = None) -> dict:
    """Perfil de terreno A→B. Por defecto un punto cada ~30 m (resolución de GLO-30)."""
    _, _, dist = great_circle(a, b, 2)
    if samples is None:
        samples = int(min(max(dist / 30.0, 10), 4000)) + 1
    if not 3 <= samples <= 10000:
        raise ValueError("samples must be between 3 and 10000")
    lats, lons, dist = great_circle(a, b, samples)
    return {
        "lats": lats,
        "lons": lons,
        "distance_m": dist,
        "step_m": dist / (samples - 1),
        "elevation_m": elevation(lats, lons),
    }
