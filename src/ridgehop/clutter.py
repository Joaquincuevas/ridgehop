"""Experimental terminal clutter loss using ESA WorldCover 10 m (v200, 2021, CC BY 4.0).

Off by default; see docs/decisions.md D6 for dataset, model and limitations.
"""

import functools
import math
import os
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from ridgehop import terrain

BUCKET = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"
ATTRIBUTION = (
    "ESA WorldCover 10 m 2021 v200 © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) "
    "processed by ESA WorldCover consortium (CC BY 4.0)."
)
CLASSES = {
    10: "tree_cover",
    20: "shrubland",
    30: "grassland",
    40: "cropland",
    50: "built_up",
    60: "bare_sparse",
    70: "snow_ice",
    80: "water",
    90: "wetlands",
    95: "mangroves",
    100: "moss_lichen",
}
# (typical clutter height m, base loss dB at 900 MHz, frequency exponent)
# Tree cover follows ITU-R P.833 scaling; built-up follows ITU-R P.2108 terminal clutter scaling.
_MODEL = {
    10: (15.0, 10.0, 0.39),
    95: (15.0, 10.0, 0.39),
    20: (3.0, 4.0, 0.30),
    50: (12.0, 14.0, 0.25),
}


def tile_name(lat: float, lon: float) -> str:
    """ESA WorldCover 3°x3° tile name containing (lat, lon)."""
    la = min(math.floor(lat / 3) * 3, 87)
    lo = -180 if lon >= 180.0 else math.floor(lon / 3) * 3
    ns = f"{'N' if la >= 0 else 'S'}{abs(la):02d}"
    ew = f"{'E' if lo >= 0 else 'W'}{abs(lo):03d}"
    return f"ESA_WorldCover_10m_2021_v200_{ns}{ew}_Map"


def _fetch(name: str) -> Path | None:
    folder = terrain.cache_dir() / "worldcover"
    folder.mkdir(exist_ok=True)
    path = folder / f"{name}.tif"
    missing = folder / f"{name}.missing"
    if path.exists():
        return path
    if missing.exists():
        return None
    url = f"{BUCKET}/{name}.tif"
    tmp_path: str | None = None
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            expected = resp.headers.get("Content-Length")
            expected_len = int(expected) if expected is not None and expected.isdigit() else None
            written = 0
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
                tmp_path = tmp.name
                while chunk := resp.read(1 << 20):
                    tmp.write(chunk)
                    written += len(chunk)
            if expected_len is not None and written != expected_len:
                raise OSError(f"Incomplete download for {name}: got {written} of {expected_len} bytes")
        os.replace(tmp_path, path)
        tmp_path = None
    except urllib.error.HTTPError as e:
        if e.code in (403, 404):
            missing.touch()
            return None
        raise
    finally:
        if tmp_path is not None and os.path.exists(tmp_path):
            os.unlink(tmp_path)
    return path


@functools.lru_cache(maxsize=4)
def _open(name: str):
    import rasterio

    path = _fetch(name)
    return None if path is None else rasterio.open(path)


def land_cover(lat: float, lon: float) -> int:
    """ESA WorldCover class code at (lat, lon); 0 when no tile covers the point."""
    import rasterio.windows

    q_lon = -180.0 if lon >= 180.0 else lon
    ds = _open(tile_name(lat, q_lon))
    if ds is None:
        return 0
    b = ds.bounds
    if not (b.bottom <= lat <= b.top and b.left <= q_lon <= b.right):
        return 0
    row, col = ds.index(q_lon, lat)
    row = min(max(row, 0), ds.height - 1)
    col = min(max(col, 0), ds.width - 1)
    # rasterio's Window is an attrs class with unannotated attr.ib() fields, so pyright sees no __init__ parameters.
    val = ds.read(1, window=rasterio.windows.Window(col, row, 1, 1))  # pyright: ignore[reportCallIssue]
    return int(val[0, 0])


def terminal_loss_db(class_code: int, freq_mhz: float, height_m: float) -> float:
    """Additional terminal clutter loss (dB), tapering to 0 dB above typical canopy/building height."""
    spec = _MODEL.get(class_code)
    if spec is None:
        return 0.0
    clutter_h, base_db, exp = spec
    if height_m >= clutter_h:
        return 0.0
    return float(base_db * ((freq_mhz / 900.0) ** exp) * (1.0 - height_m / clutter_h))


def endpoint_clutter(point: tuple[float, float], freq_mhz: float, height_m: float) -> dict:
    code = land_cover(point[0], point[1])
    loss = terminal_loss_db(code, freq_mhz, height_m)
    return {"class_code": code, "class_name": CLASSES.get(code, "unknown"), "loss_db": round(loss, 2)}
