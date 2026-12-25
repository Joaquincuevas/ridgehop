"""Copernicus GLO-30 terrain (with GLO-90 fallback) from AWS Open Data, with a local cache and bilinear sampling."""

import contextlib
import contextvars
import functools
import logging
import math
import os
import tempfile
import threading
import time
import urllib.error
import urllib.request
import weakref
from collections.abc import Callable, Collection, Iterator
from pathlib import Path
from typing import ParamSpec

import numpy as np
from numpy.typing import ArrayLike

log = logging.getLogger(__name__)

BUCKET = "https://copernicus-dem-30m.s3.amazonaws.com"
BUCKET_90 = "https://copernicus-dem-90m.s3.amazonaws.com"
EARTH_RADIUS_M = 6371008.8
ATTRIBUTION = (
    "Copernicus DEM GLO-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, "
    "provided under COPERNICUS by the European Union and ESA; all rights reserved."
)
ATTRIBUTION_WITH_GLO90 = (
    "Copernicus DEM GLO-30 and GLO-90 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, "
    "provided under COPERNICUS by the European Union and ESA; all rights reserved."
)
_offline = False
_source: contextvars.ContextVar[Callable[[np.ndarray, np.ndarray], np.ndarray] | None] = contextvars.ContextVar(
    "elevation_source", default=None
)
_fallback_tiles: contextvars.ContextVar[set[str] | None] = contextvars.ContextVar("fallback_tiles", default=None)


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
    """Name of the 1°×1° tile that contains the point, e.g. ..._S34_00_W071_00_DEM."""
    return _tile_name_int(math.floor(lat), math.floor(lon))


def _glo90_name(name: str) -> str:
    return name.replace("_COG_10_", "_COG_30_", 1)


def _is_glo90_name(name: str) -> bool:
    return "_COG_30_" in name


def _tile_id_from_name(name: str) -> str:
    return name.removeprefix("Copernicus_DSM_COG_10_").removeprefix("Copernicus_DSM_COG_30_").removesuffix("_DEM")


def attribution(fallback_tiles: Collection[str] = ()) -> str:
    """Copernicus DEM attribution covering GLO-90 too when fallback tiles were used."""
    return ATTRIBUTION_WITH_GLO90 if fallback_tiles else ATTRIBUTION


def fallback_warning(fallback_tiles: Collection[str]) -> str | None:
    """One-line warning naming the tiles served from GLO-90, or None when only GLO-30 was used."""
    if not fallback_tiles:
        return None
    tiles = ", ".join(sorted(set(fallback_tiles)))
    return f"Copernicus GLO-30 is not public for {tiles}; using GLO-90 (~90 m) terrain."


@contextlib.contextmanager
def track_fallback() -> Iterator[set[str]]:
    """Record tile IDs (e.g. 'N40_00_E044_00') served from GLO-90 inside the ``with`` block."""
    used: set[str] = set()
    parent = _fallback_tiles.get()
    token = _fallback_tiles.set(used)
    try:
        yield used
    finally:
        _fallback_tiles.reset(token)
        if parent is not None:
            parent.update(used)


_P = ParamSpec("_P")


def record_fallback(tiles: Collection[str]) -> None:
    """Add already-known GLO-90 tile IDs (e.g. from a cached profile) to the active tracker."""
    if tiles and (used := _fallback_tiles.get()) is not None:
        used.update(tiles)


def report_fallback(fn: Callable[_P, dict]) -> Callable[_P, dict]:
    """Run ``fn`` inside ``track_fallback()`` and attach GLO-90 fallback metadata to its result dict."""

    @functools.wraps(fn)
    def wrapped(*args: _P.args, **kwargs: _P.kwargs) -> dict:
        with track_fallback() as fb:
            out = fn(*args, **kwargs)
        fallback = sorted(fb)
        if fallback:
            out["terrain_fallback"] = fallback
            out["attribution"] = attribution(fallback)
            if fw := fallback_warning(fallback):
                out.setdefault("warnings", []).append(fw)
        return out

    return wrapped


def _download_tile(bucket: str, name: str) -> Path | None:
    """Download one tile from a Copernicus S3 bucket; return None and touch .missing on 403/404."""
    cdir = cache_dir()
    path = cdir / f"{name}.tif"
    missing = cdir / f"{name}.missing"
    url = f"{bucket}/{name}/{name}.tif"
    log.info("downloading %s", url)
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            with tempfile.NamedTemporaryFile(dir=cdir, delete=False) as tmp:
                tmp_name = tmp.name
                while chunk := resp.read(1 << 20):
                    tmp.write(chunk)
        os.replace(tmp_name, path)
    except urllib.error.HTTPError as e:
        if e.code in (403, 404):  # S3 answers 403 for missing keys in public buckets without listing
            missing.touch()
            return None
        raise
    return path


def _fetch(name: str) -> Path | None:
    """Local path of the tile (GLO-30, falling back to GLO-90); None if neither exists (ocean)."""
    cdir = cache_dir()
    path30 = cdir / f"{name}.tif"
    if path30.exists():
        return path30
    name90 = _glo90_name(name)
    path90 = cdir / f"{name90}.tif"
    missing30 = cdir / f"{name}.missing"
    missing90 = cdir / f"{name90}.missing"
    if not missing30.exists():
        if is_offline():
            if path90.exists():
                return path90
            raise OfflineError(
                f"offline mode: tile {name} is not cached in {cdir}. "
                "Run `ridgehop tiles fetch --around LAT,LON --radius KM` before going offline."
            )
        res = _download_tile(BUCKET, name)
        if res is not None:
            return res
    if path90.exists():
        return path90
    if missing90.exists():
        return None
    if is_offline():
        raise OfflineError(
            f"offline mode: tile {name90} is not cached in {cdir}. "
            "Run `ridgehop tiles fetch --around LAT,LON --radius KM` before going offline."
        )
    return _download_tile(BUCKET_90, name90)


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
    """Pre-download Copernicus GLO-30 (or GLO-90 fallback) tiles within radius_km of (lat, lon)."""
    if is_offline():
        raise OfflineError("cannot fetch tiles while offline mode is enabled")
    names = tiles_in_radius(lat, lon, radius_km)
    cdir = cache_dir()
    downloaded, cached, ocean, fallback = [], [], [], []
    total_bytes = 0
    for name in names:
        tif30 = cdir / f"{name}.tif"
        if tif30.exists():
            cached.append(name)
            total_bytes += tif30.stat().st_size
            continue
        name90 = _glo90_name(name)
        missing30 = cdir / f"{name}.missing"
        tif90 = cdir / f"{name90}.tif"
        if missing30.exists() and tif90.exists():
            cached.append(name90)
            fallback.append(_tile_id_from_name(name90))
            total_bytes += tif90.stat().st_size
            continue
        if missing30.exists() and (cdir / f"{name90}.missing").exists():
            ocean.append(name)
            continue
        res = _fetch(name)
        if res is None:
            ocean.append(name)
        else:
            downloaded.append(res.stem)
            if _is_glo90_name(res.stem):
                fallback.append(_tile_id_from_name(res.stem))
            total_bytes += res.stat().st_size
    out: dict = {
        "tiles": names,
        "downloaded": downloaded,
        "cached": cached,
        "ocean": ocean,
        "cache_dir": str(cdir),
        "total_bytes": total_bytes,
    }
    if fallback:
        out["terrain_fallback"] = sorted(set(fallback))
    return out


_TILE_GLOB = "Copernicus_DSM_COG_[13]0_[NS][0-9][0-9]_00_[EW][0-9][0-9][0-9]_00_DEM"


def cache_info() -> dict:
    """Return metadata for locally cached terrain tiles."""
    cdir = cache_dir()
    tiles, total_bytes = [], 0
    for p in sorted(cdir.glob(f"{_TILE_GLOB}.tif")):
        st = p.stat()
        tiles.append({"name": p.stem, "size_bytes": st.st_size, "mtime": st.st_mtime})
        total_bytes += st.st_size
    missing_markers = len(list(cdir.glob(f"{_TILE_GLOB}.missing")))
    # Coverage outputs (PNG/GeoJSON/KML) live in a subdirectory and were
    # invisible in the report, so nobody could tell what the cache weighed (#64).
    coverage_files = (
        [p for p in sorted((cdir / "coverage").glob("*")) if p.is_file()] if (cdir / "coverage").is_dir() else []
    )
    coverage_bytes = sum(p.stat().st_size for p in coverage_files)
    return {
        "cache_dir": str(cdir),
        "tile_count": len(tiles),
        "missing_markers": missing_markers,
        "coverage_count": len(coverage_files),
        "coverage_bytes": coverage_bytes,
        "total_bytes": total_bytes,
        "tiles": tiles,
    }


def _last_used(st: os.stat_result, now: float) -> float:
    """When a cache file was last used, tolerating a useless atime.

    Many systems mount with `noatime` (Docker, NFS), where the atime never
    moves past the mtime; a restored archive or a clock skew can also leave
    it in the future. In both cases the mtime is the safer signal (#64).
    """
    atime = st.st_atime
    if atime <= st.st_mtime or atime > now:
        return st.st_mtime
    return atime


def clear_cache(*, older_than_days: float | None = None) -> dict:
    """Delete cached terrain tiles (all, or those not used in older_than_days)."""
    if older_than_days is not None and (not math.isfinite(older_than_days) or older_than_days < 0):
        raise ValueError(f"older_than_days must be a finite number >= 0, got {older_than_days}")
    cdir = cache_dir()
    now = time.time()
    cutoff = None if older_than_days is None else now - older_than_days * 86400.0
    removed, freed_bytes, remaining = 0, 0, 0
    # Release cached readers before unlinking their files on Windows.
    _load.cache_clear()
    for p in sorted(list(cdir.glob(f"{_TILE_GLOB}.tif")) + list(cdir.glob(f"{_TILE_GLOB}.missing"))):
        st = p.stat()
        if cutoff is not None and _last_used(st, now) >= cutoff:
            if p.suffix == ".tif":
                remaining += 1
            continue
        freed_bytes += st.st_size
        p.unlink()
        if p.suffix == ".tif":
            removed += 1
    return {"cache_dir": str(cdir), "removed": removed, "freed_bytes": freed_bytes, "remaining": remaining}


class _Tile:
    """Keep the reader warm for overlapping profiles and let GDAL cache raster blocks."""

    def __init__(self, path: Path):
        import rasterio

        self.ds = rasterio.open(path)
        weakref.finalize(self, self.ds.close)
        self.transform = self.ds.transform
        self.width = self.ds.width
        self.height = self.ds.height
        self.is_glo90 = _is_glo90_name(path.stem)
        self.tile_id = _tile_id_from_name(path.stem)
        self.lock = threading.Lock()

    def sample(self, rows, cols):
        """Gather pixels using tile coordinates, reading only their bounding window."""
        from rasterio.windows import Window

        r0, r1 = int(np.min(rows)), int(np.max(rows)) + 1
        c0, c1 = int(np.min(cols)), int(np.max(cols)) + 1
        window = Window.from_slices((r0, r1), (c0, c1))
        # A dataset handle cannot service concurrent reads.
        with self.lock:
            data = self.ds.read(1, window=window)
        return data[rows - r0, cols - c0].astype(np.float64, copy=False)


@functools.lru_cache(maxsize=8)
def _load(name: str) -> _Tile | None:
    path = _fetch(name)
    return None if path is None else _Tile(path)


def _get_tile(name: str) -> _Tile | None:
    tile = _load(name)
    if tile is not None and tile.is_glo90:
        record_fallback((tile.tile_id,))
    return tile


def _pixel_axis(coords, origin, step, size):
    """Allow one sample beyond each end of the tile's pixel centers."""
    pixel = np.clip((coords - origin) / step - 0.5, -1, size)
    first = np.minimum(np.floor(pixel).astype(int), size - 1)
    return first, pixel - first


def _interpolate_rows(tile: _Tile, rows, lons, tile_lat, tile_lon):
    x0, fx = _pixel_axis(lons, tile.transform.c, tile.transform.a, tile.width)
    # Sample left and right columns for both rows in a single read.
    rows, cols = np.broadcast_arrays(rows, x0)
    left, right = tile.sample(rows, np.clip(np.stack((cols, cols + 1)), 0, tile.width - 1))
    # East and west neighbors use their facing column; resample vertically when row grids differ (e.g. 30 m / 90 m).
    for offset, edge, col, values in (
        (-1, (x0 < 0) & (fx < 1), -1, left),
        (1, (x0 + 1 == tile.width) & (fx > 0), 0, right),
    ):
        if np.any(edge):
            neighbor_lon = (tile_lon + offset + 180) % 360 - 180
            neighbor = _get_tile(_tile_name_int(tile_lat, neighbor_lon))
            if neighbor is not None:
                if (
                    neighbor.height == tile.height
                    and neighbor.transform.f == tile.transform.f
                    and neighbor.transform.e == tile.transform.e
                ):
                    values[..., edge] = neighbor.sample(rows[..., edge], col % neighbor.width)
                else:
                    row_lats = tile.transform.f + (rows[..., edge] + 0.5) * tile.transform.e
                    ny0, nfy = _pixel_axis(row_lats, neighbor.transform.f, neighbor.transform.e, neighbor.height)
                    nrows = np.clip(np.stack((ny0, ny0 + 1)), 0, neighbor.height - 1)
                    ntop, nbot = neighbor.sample(nrows, col % neighbor.width)
                    values[..., edge] = ntop * (1 - nfy) + nbot * nfy
    return left * (1 - fx) + right * fx


@contextlib.contextmanager
def elevation_source(sample: Callable[[np.ndarray, np.ndarray], np.ndarray]) -> Iterator[None]:
    """Inside the ``with`` block, elevation() reads from ``sample(lats, lons)`` instead of GLO-30.

    The web map uses it: the browser cannot read the Copernicus bucket (docs/decisions.md D7).
    """
    token = _source.set(sample)
    try:
        yield
    finally:
        _source.reset(token)


def elevation(lats: ArrayLike, lons: ArrayLike) -> np.ndarray:
    """Elevation (m above the EGM2008 geoid) with bilinear interpolation; 0 over the ocean."""
    lats = np.atleast_1d(np.asarray(lats, dtype=float))
    lons = np.atleast_1d(np.asarray(lons, dtype=float))
    if np.any(np.abs(lats) > 90) or np.any(np.abs(lons) > 180):
        raise ValueError("coordinates out of range")
    if (sample := _source.get()) is not None:
        return np.asarray(sample(lats, lons), dtype=float)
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
        tile = _get_tile(_tile_name_int(tile_lat, tile_lon))
        if tile is None:
            continue
        tile_lats, tile_lons = lats[sel], lons[sel]
        y0, fy = _pixel_axis(tile_lats, tile.transform.f, tile.transform.e, tile.height)
        rows = np.clip(np.stack((y0, y0 + 1)), 0, tile.height - 1)
        top, bottom = _interpolate_rows(tile, rows, tile_lons, tile_lat, tile_lon)
        # Longitude spacing can change at latitude seams. Interpolate each row on its own grid.
        for offset, edge, row, values in (
            (1, (y0 < 0) & (fy < 1), -1, top),
            (-1, (y0 + 1 == tile.height) & (fy > 0), 0, bottom),
        ):
            neighbor_lat = tile_lat + offset
            if -90 <= neighbor_lat < 90 and np.any(edge):
                neighbor = _get_tile(_tile_name_int(neighbor_lat, tile_lon))
                if neighbor is not None:
                    values[edge] = _interpolate_rows(
                        neighbor, row % neighbor.height, tile_lons[edge], neighbor_lat, tile_lon
                    )
        out[sel] = top * (1 - fy) + bottom * fy
    return out


def _distance_rad(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * math.asin(math.sqrt(min(h, 1.0)))


def great_circle(a: tuple[float, float], b: tuple[float, float], samples: int) -> tuple[np.ndarray, np.ndarray, float]:
    """Evenly spaced points along the great circle A→B, and the total distance (m)."""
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


def bearing_deg(a: tuple[float, float], b: tuple[float, float]) -> float:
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


def sample_points(a: tuple[float, float], b: tuple[float, float], samples: int | None = None) -> dict:
    """Where profile() samples terrain between A and B, without reading any terrain.

    Lets another elevation source (for example the web map in the browser) sample the
    same points and pass them to ``check_profile()``.
    """
    d = _distance_rad(a, b)
    if d == 0:
        raise ValueError("A and B are the same point")
    n = _sample_count(d * EARTH_RADIUS_M, samples)
    lats, lons, dist = great_circle(a, b, n)
    return {"lats": lats, "lons": lons, "distance_m": dist, "step_m": dist / (n - 1)}


def profile(a: tuple[float, float], b: tuple[float, float], samples: int | None = None) -> dict:
    """Terrain profile A→B. By default one point every ~30 m (the GLO-30 resolution)."""
    pts = sample_points(a, b, samples)
    with track_fallback() as fb:
        elev = elevation(pts["lats"], pts["lons"])
    out: dict = {**pts, "elevation_m": elev}
    if fb:
        out["terrain_fallback"] = sorted(fb)
    return out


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
    with track_fallback() as fb:
        elev = elevation(np.concatenate(lat_parts), np.concatenate(lon_parts))
    fb_bounds: list[tuple[str, int, int]] = []
    if fb:
        for tid in sorted(fb):
            ns_part, _, ew_part, _ = tid.split("_")
            la = int(ns_part[1:]) * (1 if ns_part[0] == "N" else -1)
            lo = int(ew_part[1:]) * (1 if ew_part[0] == "E" else -1)
            fb_bounds.append((tid, la, lo))
    results: list[dict] = []
    for idx, (s, e, dist, step) in enumerate(meta):
        item: dict = {
            "distance_m": dist,
            "step_m": step,
            "elevation_m": elev[s:e].copy(),
        }
        if fb_bounds:
            p_lats, p_lons = lat_parts[idx], lon_parts[idx]
            pair_fb = [
                tid
                for tid, la, lo in fb_bounds
                if bool(
                    np.any(
                        (p_lats >= la - 1e-3)
                        & (p_lats <= la + 1 + 1e-3)
                        & (
                            ((p_lons >= lo - 1e-3) & (p_lons <= lo + 1 + 1e-3))
                            | ((lo == -180) & (p_lons >= 180 - 1e-3))
                            | ((lo == 179) & (p_lons <= -180 + 1e-3))
                        )
                    )
                )
            ]
            if pair_fb:
                item["terrain_fallback"] = pair_fb
        results.append(item)
    return results
