"""Terreno Copernicus GLO-30 desde AWS Open Data, con caché local y muestreo bilineal."""

import functools
import logging
import math
import os
import tempfile
import time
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
_offline = False


class OfflineError(OSError):
    """Raised when a required terrain tile is missing from the local cache in offline mode."""


def set_offline(enabled: bool) -> None:
    global _offline
    _offline = bool(enabled)


def is_offline() -> bool:
    return _offline or os.environ.get("RIDGEHOP_OFFLINE", "").strip().lower() in ("1", "true", "yes", "on")


def cache_dir() -> Path:
    path = Path(os.environ.get("RIDGEHOP_CACHE", Path.home() / ".cache" / "ridgehop"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def _tile_name_int(la: int, lo: int) -> str:
    ns = f"{'N' if la >= 0 else 'S'}{abs(la):02d}"
    ew = f"{'E' if lo >= 0 else 'W'}{abs(lo):03d}"
    return f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"


def tile_name(lat: float, lon: float) -> str:
    """Nombre del tile 1°×1° que contiene el punto, p. ej. ..._S34_00_W071_00_DEM."""
    return _tile_name_int(math.floor(lat), math.floor(lon))


def _fetch(name: str) -> Path | None:
    """Ruta local del tile; lo descarga si falta. None si el tile no existe (océano)."""
    path = cache_dir() / f"{name}.tif"
    missing = cache_dir() / f"{name}.missing"
    if path.exists():
        return path
    if missing.exists():
        return None
    if is_offline():
        raise OfflineError(
            f"offline mode: tile {name} is not cached in {cache_dir()}. "
            "Run `ridgehop tiles fetch --around LAT,LON --radius KM` before going offline."
        )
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


def tiles_in_radius(lat: float, lon: float, radius_km: float) -> list[str]:
    """Return sorted 1°×1° Copernicus tile names intersecting the radius around (lat, lon)."""
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        raise ValueError(f"invalid coordinates: ({lat}, {lon})")
    if not (0 < radius_km <= 500):
        raise ValueError(f"radius_km must be in (0, 500], got {radius_km}")
    dlat = radius_km / 111.32
    lat_min = max(-90, math.floor(lat - dlat))
    lat_max = min(89, math.floor(lat + dlat))
    cos_lat = max(math.cos(math.radians(min(abs(lat) + dlat, 89.9))), 1e-6)
    dlon = min(180.0, radius_km / (111.32 * cos_lat))
    lon_start, lon_end = math.floor(lon - dlon), math.floor(lon + dlon)
    names: set[str] = set()
    for la in range(lat_min, lat_max + 1):
        for lo in range(lon_start, lon_end + 1):
            names.add(tile_name(la, ((lo + 180) % 360) - 180))
    return sorted(names)


def fetch_tiles(lat: float, lon: float, radius_km: float) -> dict:
    """Pre-download all Copernicus GLO-30 tiles within radius_km of (lat, lon)."""
    if is_offline():
        raise OfflineError("cannot fetch tiles while offline mode is enabled")
    names = tiles_in_radius(lat, lon, radius_km)
    cdir = cache_dir()
    downloaded, cached, ocean = [], [], []
    total_bytes = 0
    for name in names:
        tif = cdir / f"{name}.tif"
        if tif.exists():
            cached.append(name)
            total_bytes += tif.stat().st_size
            continue
        if (cdir / f"{name}.missing").exists():
            ocean.append(name)
            continue
        res = _fetch(name)
        if res is None:
            ocean.append(name)
        else:
            downloaded.append(name)
            total_bytes += res.stat().st_size
    return {
        "tiles": names,
        "downloaded": downloaded,
        "cached": cached,
        "ocean": ocean,
        "cache_dir": str(cdir),
        "total_bytes": total_bytes,
    }


_TILE_GLOB = "Copernicus_DSM_COG_10_[NS][0-9][0-9]_00_[EW][0-9][0-9][0-9]_00_DEM"


def cache_info() -> dict:
    """Return metadata for locally cached terrain tiles."""
    cdir = cache_dir()
    tiles, total_bytes = [], 0
    for p in sorted(cdir.glob(f"{_TILE_GLOB}.tif")):
        st = p.stat()
        tiles.append({"name": p.stem, "size_bytes": st.st_size, "mtime": st.st_mtime})
        total_bytes += st.st_size
    missing_markers = len(list(cdir.glob(f"{_TILE_GLOB}.missing")))
    return {
        "cache_dir": str(cdir),
        "tile_count": len(tiles),
        "missing_markers": missing_markers,
        "total_bytes": total_bytes,
        "tiles": tiles,
    }


def clear_cache(*, older_than_days: float | None = None) -> dict:
    """Delete cached terrain tiles (all, or those older than older_than_days)."""
    if older_than_days is not None and (not math.isfinite(older_than_days) or older_than_days < 0):
        raise ValueError(f"older_than_days must be a finite number >= 0, got {older_than_days}")
    cdir = cache_dir()
    cutoff = None if older_than_days is None else time.time() - older_than_days * 86400.0
    removed, freed_bytes, remaining = 0, 0, 0
    for p in sorted(list(cdir.glob(f"{_TILE_GLOB}.tif")) + list(cdir.glob(f"{_TILE_GLOB}.missing"))):
        st = p.stat()
        if cutoff is not None and st.st_mtime >= cutoff:
            if p.suffix == ".tif":
                remaining += 1
            continue
        freed_bytes += st.st_size
        p.unlink()
        if p.suffix == ".tif":
            removed += 1
    _load.cache_clear()
    return {"cache_dir": str(cdir), "removed": removed, "freed_bytes": freed_bytes, "remaining": remaining}


@functools.lru_cache(
    maxsize=8
)  # ponytail: ~52 MB por tile en RAM; pasar a lectura por ventanas si se cargan muchos tiles
def _load(name: str):
    path = _fetch(name)
    if path is None:
        return None
    with rasterio.open(path) as ds:
        return ds.read(1).astype(np.float64), ds.transform


def _pixel_axis(coords, origin, step, size):
    """Allow one sample beyond each end of the tile's pixel centers."""
    pixel = np.clip((coords - origin) / step - 0.5, -1, size)
    first = np.minimum(np.floor(pixel).astype(int), size - 1)
    return first, pixel - first


def _interpolate_rows(tile, rows, lons, tile_lat, tile_lon):
    data, transform = tile
    width = data.shape[1]
    x0, fx = _pixel_axis(lons, transform.c, transform.a, width)
    rows = np.broadcast_to(rows, x0.shape)
    left = data[rows, np.clip(x0, 0, width - 1)]
    right = data[rows, np.clip(x0 + 1, 0, width - 1)]
    # East and west neighbors share the row grid. Use their facing columns.
    for offset, edge, col, values in (
        (-1, (x0 < 0) & (fx < 1), -1, left),
        (1, (x0 + 1 == width) & (fx > 0), 0, right),
    ):
        if np.any(edge):
            neighbor_lon = (tile_lon + offset + 180) % 360 - 180
            neighbor = _load(tile_name(tile_lat, neighbor_lon))
            if neighbor is not None:
                values[edge] = neighbor[0][rows[edge], col]
    return left * (1 - fx) + right * fx


def elevation(lats, lons) -> np.ndarray:
    """Elevación (m sobre el geoide EGM2008) con interpolación bilineal; 0 en océano."""
    lats = np.atleast_1d(np.asarray(lats, dtype=float))
    lons = np.atleast_1d(np.asarray(lons, dtype=float))
    if np.any(np.abs(lats) > 90) or np.any(np.abs(lons) > 180):
        raise ValueError("coordinates out of range")
    lons = np.where(lons == 180, -180, lons)
    out = np.zeros_like(lats)
    if lats.size == 0:
        return out
    tile_la = np.floor(lats).astype(int)
    tile_lo = np.floor(lons).astype(int)
    if int(tile_la.min()) == int(tile_la.max()) and int(tile_lo.min()) == int(tile_lo.max()):
        groups = [(int(tile_la[0]), int(tile_lo[0]), slice(None))]
    else:
        uniq, inv = np.unique(np.column_stack((tile_la, tile_lo)), axis=0, return_inverse=True)
        order = np.argsort(inv, kind="mergesort")
        counts = np.bincount(inv, minlength=len(uniq))
        offsets = np.concatenate(([0], np.cumsum(counts)))
        groups = [
            (int(uniq[idx, 0]), int(uniq[idx, 1]), order[offsets[idx] : offsets[idx + 1]]) for idx in range(len(uniq))
        ]
    for tile_lat, tile_lon, sel in groups:
        tile = _load(_tile_name_int(tile_lat, tile_lon))
        if tile is None:
            continue
        data, transform = tile
        tile_lats, tile_lons = lats[sel], lons[sel]
        height = data.shape[0]
        y0, fy = _pixel_axis(tile_lats, transform.f, transform.e, height)
        top = _interpolate_rows(tile, np.clip(y0, 0, height - 1), tile_lons, tile_lat, tile_lon)
        bottom = _interpolate_rows(tile, np.clip(y0 + 1, 0, height - 1), tile_lons, tile_lat, tile_lon)
        # Longitude spacing can change at latitude seams. Interpolate each row on its own grid.
        for offset, edge, row, values in (
            (1, (y0 < 0) & (fy < 1), -1, top),
            (-1, (y0 + 1 == height) & (fy > 0), 0, bottom),
        ):
            neighbor_lat = tile_lat + offset
            if -90 <= neighbor_lat < 90 and np.any(edge):
                neighbor = _load(_tile_name_int(neighbor_lat, tile_lon))
                if neighbor is not None:
                    values[edge] = _interpolate_rows(neighbor, row, tile_lons[edge], neighbor_lat, tile_lon)
        out[sel] = top * (1 - fy) + bottom * fy
    return out


def _distance_rad(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * math.asin(math.sqrt(min(h, 1.0)))


def great_circle(a, b, samples: int):
    """Puntos equiespaciados sobre el círculo máximo A→B y distancia total (m)."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    d = _distance_rad(a, b)
    if d == 0:
        raise ValueError("A and B are the same point")
    f = np.linspace(0.0, 1.0, samples)
    sin_d = math.sin(d)
    s1, s2 = np.sin((1 - f) * d) / sin_d, np.sin(f * d) / sin_d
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


def _sample_count(dist_m: float, samples: int | None) -> int:
    if samples is None:
        samples = int(min(max(dist_m / 30.0, 10), 4000)) + 1
    if not 3 <= samples <= 10000:
        raise ValueError("samples must be between 3 and 10000")
    return samples


def profile(a, b, samples: int | None = None) -> dict:
    """Perfil de terreno A→B. Por defecto un punto cada ~30 m (resolución de GLO-30)."""
    d = _distance_rad(a, b)
    if d == 0:
        raise ValueError("A and B are the same point")
    n = _sample_count(d * EARTH_RADIUS_M, samples)
    lats, lons, dist = great_circle(a, b, n)
    return {
        "lats": lats,
        "lons": lons,
        "distance_m": dist,
        "step_m": dist / (n - 1),
        "elevation_m": elevation(lats, lons),
    }


def profiles_batch(
    pairs: list[tuple[tuple[float, float], tuple[float, float]]], samples: int | None = None
) -> list[dict]:
    """Sample elevation profiles for many (a, b) pairs in a single vectorized DEM pass."""
    if not pairs:
        return []
    lat_parts, lon_parts, meta = [], [], []
    offset = 0
    for a, b in pairs:
        d = _distance_rad(a, b)
        if d == 0:
            raise ValueError("A and B are the same point")
        n = _sample_count(d * EARTH_RADIUS_M, samples)
        lats, lons, dist = great_circle(a, b, n)
        lat_parts.append(lats)
        lon_parts.append(lons)
        meta.append((offset, offset + n, dist, dist / (n - 1)))
        offset += n
    elev = elevation(np.concatenate(lat_parts), np.concatenate(lon_parts))
    return [
        {
            "distance_m": dist,
            "step_m": step,
            "elevation_m": elev[s:e].copy(),
        }
        for s, e, dist, step in meta
    ]
