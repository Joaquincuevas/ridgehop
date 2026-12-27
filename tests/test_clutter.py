"""Offline tests for experimental ESA WorldCover clutter loss (#16)."""

import urllib.error
from email.message import Message
from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_bounds

from ridgehop import clutter, link, terrain


@pytest.fixture(autouse=True)
def _clear_clutter_cache():
    clutter._open.cache_clear()
    yield
    clutter._open.cache_clear()


def _write_worldcover_tile(
    cache_root: Path,
    name: str,
    bounds: tuple[float, float, float, float],
    grid: np.ndarray,
) -> Path:
    folder = cache_root / "worldcover"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.tif"
    height, width = grid.shape
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=height,
        width=width,
        count=1,
        dtype="uint8",
        crs="EPSG:4326",
        transform=from_bounds(*bounds, width, height),
    ) as ds:
        ds.write(grid.astype(np.uint8), 1)
    return path


def test_worldcover_tile_name():
    assert clutter.tile_name(-33.42, -70.63) == "ESA_WorldCover_10m_2021_v200_S36W072_Map"
    assert clutter.tile_name(47.2, 8.5) == "ESA_WorldCover_10m_2021_v200_N45E006_Map"
    assert clutter.tile_name(0.0, 180.0) == "ESA_WorldCover_10m_2021_v200_N00W180_Map"


def test_fetch_downloads_and_reuses_cached_tile(tmp_path, monkeypatch):
    payload = b"fake-geotiff-bytes"
    calls = 0

    class FakeResp:
        headers = {"Content-Length": str(len(payload))}

        def __init__(self):
            self._done = False

        def read(self, _n):
            if self._done:
                return b""
            self._done = True
            return payload

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(*_args, **_kwargs):
        nonlocal calls
        calls += 1
        return FakeResp()

    monkeypatch.setattr(terrain, "cache_dir", lambda: tmp_path)
    monkeypatch.setattr(clutter.urllib.request, "urlopen", fake_urlopen)

    name = "ESA_WorldCover_10m_2021_v200_N00E000_Map"
    first = clutter._fetch(name)
    second = clutter._fetch(name)

    assert first == tmp_path / "worldcover" / f"{name}.tif"
    assert second == first
    assert first is not None and first.read_bytes() == payload
    assert calls == 1
    assert [p.name for p in (tmp_path / "worldcover").iterdir()] == [f"{name}.tif"]


@pytest.mark.parametrize("code", [404, 403])
def test_fetch_caches_missing_marker_on_not_found(tmp_path, monkeypatch, code):
    calls = 0

    def fake_urlopen(url, **_kwargs):
        nonlocal calls
        calls += 1
        raise urllib.error.HTTPError(url, code, "Not Found", Message(), None)

    monkeypatch.setattr(terrain, "cache_dir", lambda: tmp_path)
    monkeypatch.setattr(clutter.urllib.request, "urlopen", fake_urlopen)

    name = f"ESA_WorldCover_10m_2021_v200_N00E00{code % 10}_Map"
    assert clutter._fetch(name) is None
    assert (tmp_path / "worldcover" / f"{name}.missing").exists()
    assert not (tmp_path / "worldcover" / f"{name}.tif").exists()
    assert clutter._fetch(name) is None
    assert calls == 1


def test_fetch_reraises_server_http_errors(tmp_path, monkeypatch):
    def fake_urlopen(url, **_kwargs):
        raise urllib.error.HTTPError(url, 500, "Internal Server Error", Message(), None)

    monkeypatch.setattr(terrain, "cache_dir", lambda: tmp_path)
    monkeypatch.setattr(clutter.urllib.request, "urlopen", fake_urlopen)

    name = "ESA_WorldCover_10m_2021_v200_N03E003_Map"
    with pytest.raises(urllib.error.HTTPError) as exc_info:
        clutter._fetch(name)
    assert exc_info.value.code == 500
    assert not (tmp_path / "worldcover" / f"{name}.missing").exists()
    assert not (tmp_path / "worldcover" / f"{name}.tif").exists()


def test_fetch_rejects_truncated_download(tmp_path, monkeypatch):
    class FakeResp:
        headers = {"Content-Length": "100"}

        def __init__(self):
            self._done = False

        def read(self, _n):
            if self._done:
                return b""
            self._done = True
            return b"short"

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(terrain, "cache_dir", lambda: tmp_path)
    monkeypatch.setattr(clutter.urllib.request, "urlopen", lambda *a, **k: FakeResp())
    with pytest.raises(OSError, match="Incomplete download"):
        clutter._fetch("ESA_WorldCover_10m_2021_v200_N00E000_Map")
    assert not (tmp_path / "worldcover" / "ESA_WorldCover_10m_2021_v200_N00E000_Map.tif").exists()


def test_terminal_loss_scales_with_class_and_clears_above_height():
    assert clutter.terminal_loss_db(80, 915.0, 2.0) == 0.0  # water
    assert clutter.terminal_loss_db(30, 915.0, 2.0) == 0.0  # grassland
    tree_low = clutter.terminal_loss_db(10, 915.0, 2.0)
    tree_mid = clutter.terminal_loss_db(10, 915.0, 8.0)
    tree_high = clutter.terminal_loss_db(10, 915.0, 20.0)
    assert tree_low > tree_mid > 0.0
    assert tree_high == 0.0
    assert clutter.terminal_loss_db(50, 915.0, 2.0) > tree_low  # built-up > tree cover at 2 m


def test_link_check_clutter_off_by_default_and_opt_in(monkeypatch):
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(lats), 100.0))
    monkeypatch.setattr(clutter, "land_cover", lambda lat, lon: 50 if lat < 0.01 else 10)
    a, b = (0.0, 0.0), (0.05, 0.0)
    base = link.link_check(a, b, "meshtastic/ANZ/LONG_FAST", height_a_m=2.0, height_b_m=2.0)
    assert "clutter" not in base
    assert "WorldCover" not in base["attribution"]

    with_clutter = link.link_check(a, b, "meshtastic/ANZ/LONG_FAST", height_a_m=2.0, height_b_m=2.0, clutter=True)
    assert with_clutter["clutter"]["a"]["class_name"] == "built_up"
    assert with_clutter["clutter"]["b"]["class_name"] == "tree_cover"
    assert with_clutter["clutter"]["total_loss_db"] > 0
    assert with_clutter["margin_db"] == pytest.approx(base["margin_db"] - with_clutter["clutter"]["total_loss_db"])
    assert "CC BY 4.0" in with_clutter["attribution"]


def test_land_cover_samples_geotiff_out_of_bounds_and_antimeridian(tmp_path, monkeypatch):
    monkeypatch.setattr(terrain, "cache_dir", lambda: tmp_path)

    # Partial raster inside the N00E000 3°x3° tile so points at [2.5, 2.5] exercise the bounds guard.
    grid = np.array([[10, 50], [80, 30]], dtype=np.uint8)
    _write_worldcover_tile(
        tmp_path,
        clutter.tile_name(0.5, 0.5),
        bounds=(0.0, 0.0, 2.0, 2.0),
        grid=grid,
    )

    assert clutter.land_cover(1.5, 0.5) == 10  # top-left: tree_cover
    assert clutter.land_cover(1.5, 1.5) == 50  # top-right: built_up
    assert clutter.land_cover(0.5, 0.5) == 80  # bottom-left: water
    assert clutter.land_cover(0.5, 1.5) == 30  # bottom-right: grassland
    assert clutter.land_cover(2.5, 2.5) == 0  # inside N00E000 tile name, outside raster bounds

    # Antimeridian lon=180.0 wraps to -180.0 and samples the N00W180 tile.
    _write_worldcover_tile(
        tmp_path,
        clutter.tile_name(0.5, 180.0),
        bounds=(-180.0, 0.0, -177.0, 3.0),
        grid=np.full((2, 2), 20, dtype=np.uint8),
    )
    assert clutter.land_cover(1.0, 180.0) == 20


def test_land_cover_and_endpoint_clutter_missing_and_present(tmp_path, monkeypatch):
    monkeypatch.setattr(terrain, "cache_dir", lambda: tmp_path)

    def fake_urlopen(url, **_kwargs):
        raise urllib.error.HTTPError(url, 404, "Not Found", Message(), None)

    monkeypatch.setattr(clutter.urllib.request, "urlopen", fake_urlopen)

    assert clutter.land_cover(10.0, 10.0) == 0
    assert clutter.endpoint_clutter((10.0, 10.0), 915.0, 2.0) == {
        "class_code": 0,
        "class_name": "unknown",
        "loss_db": 0.0,
    }

    _write_worldcover_tile(
        tmp_path,
        clutter.tile_name(1.0, 1.0),
        bounds=(0.0, 0.0, 3.0, 3.0),
        grid=np.array([[50, 30], [10, 80]], dtype=np.uint8),
    )
    built = clutter.endpoint_clutter((2.0, 0.5), 915.0, 2.0)
    assert built == {
        "class_code": 50,
        "class_name": "built_up",
        "loss_db": round(clutter.terminal_loss_db(50, 915.0, 2.0), 2),
    }
    assert built["loss_db"] > 0.0
    assert clutter.endpoint_clutter((2.0, 2.5), 915.0, 2.0) == {
        "class_code": 30,
        "class_name": "grassland",
        "loss_db": 0.0,
    }
