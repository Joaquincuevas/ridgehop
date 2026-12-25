"""Offline tests for tile pre-fetching, offline mode, and cache management."""

import json
import os
import time

import numpy as np
import pytest
import rasterio

from ridgehop import cli, terrain


def _write_fake_tile(cdir, name: str, elev: float = 500.0):
    p = cdir / f"{name}.tif"
    tf = rasterio.transform.from_bounds(-71.0, -34.0, -70.0, -33.0, 16, 16)
    with rasterio.open(p, "w", "GTiff", 16, 16, 1, "EPSG:4326", tf, "float32") as ds:
        ds.write(np.full((16, 16), elev, dtype=np.float32), 1)
    return p


def test_tiles_in_radius_single_border_and_antimeridian():
    assert terrain.tiles_in_radius(-33.5, -70.5, 10) == [terrain.tile_name(-33.5, -70.5)]
    border = terrain.tiles_in_radius(-33.01, -70.01, 20)
    assert len(border) == 4
    wrap = terrain.tiles_in_radius(0.0, 179.95, 20)
    assert any("E179" in n for n in wrap) and any("W180" in n for n in wrap)
    with pytest.raises(ValueError):
        terrain.tiles_in_radius(-33.5, -70.5, 0)
    with pytest.raises(ValueError):
        terrain.tiles_in_radius(95.0, 0.0, 10)


@pytest.mark.parametrize("age", [-1, -0.5, float("nan"), float("inf")])
def test_clear_cache_rejects_invalid_age_without_deleting_tiles(monkeypatch, tmp_path, age):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    tile = tmp_path / f"{terrain.tile_name(-33.5, -70.5)}.tif"
    tile.write_bytes(b"cached tile")

    with pytest.raises(ValueError, match="finite number >= 0"):
        terrain.clear_cache(older_than_days=age)

    assert tile.read_bytes() == b"cached tile"


def test_fetch_tiles_and_cache_management(monkeypatch, tmp_path):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    terrain._load.cache_clear()
    existing = terrain.tile_name(-33.5, -70.5)
    _write_fake_tile(tmp_path, existing)

    def fake_fetch(name):
        if name.endswith("W070_00_DEM"):
            (tmp_path / f"{name}.missing").touch()
            return None
        return _write_fake_tile(tmp_path, name)

    monkeypatch.setattr(terrain, "_fetch", fake_fetch)
    res = terrain.fetch_tiles(-33.01, -70.01, 20)
    assert existing in res["cached"]
    assert len(res["downloaded"]) >= 1
    assert len(res["ocean"]) >= 1

    info = terrain.cache_info()
    assert info["tile_count"] == len(res["cached"]) + len(res["downloaded"])
    assert info["total_bytes"] > 0

    old_tile = tmp_path / f"{existing}.tif"
    old_ts = time.time() - 10 * 86400
    os.utime(old_tile, (old_ts, old_ts))
    pruned = terrain.clear_cache(older_than_days=5)
    assert pruned["removed"] == 1 and pruned["remaining"] == info["tile_count"] - 1

    cleared = terrain.clear_cache()
    assert cleared["remaining"] == 0 and terrain.cache_info()["tile_count"] == 0


def test_offline_mode_blocks_downloads_and_uses_cache(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    terrain._load.cache_clear()

    def forbid_network(*a, **kw):
        raise AssertionError("network must not be called in offline mode")

    monkeypatch.setattr(terrain.urllib.request, "urlopen", forbid_network)

    # Missing tile fails cleanly with exit code 3 in offline mode
    code = cli.main(["check", "-33.42,-70.61", "-33.43,-70.60", "--offline"])
    assert code == cli.EXIT_ERROR
    assert "offline mode" in capsys.readouterr().err

    # RIDGEHOP_OFFLINE=1 also blocks _fetch
    monkeypatch.setenv("RIDGEHOP_OFFLINE", "1")
    with pytest.raises(terrain.OfflineError):
        terrain.elevation(-33.5, -70.5)
    with pytest.raises(terrain.OfflineError):
        terrain.fetch_tiles(-33.5, -70.5, 5)

    # Cached tile works offline with zero network calls
    _write_fake_tile(tmp_path, terrain.tile_name(-33.5, -70.5), elev=620.0)
    terrain._load.cache_clear()
    val = float(terrain.elevation(-33.5, -70.5)[0])
    assert val == pytest.approx(620.0)


def test_cli_tiles_subcommands(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    terrain._load.cache_clear()
    monkeypatch.setattr(terrain, "_fetch", lambda name: _write_fake_tile(tmp_path, name))

    assert cli.main(["tiles", "fetch", "--around", "-33.5,-70.5", "--radius", "10", "--json"]) == 0
    fetched = json.loads(capsys.readouterr().out)
    assert len(fetched["downloaded"]) == 1

    assert cli.main(["tiles", "list", "--json"]) == 0
    listed = json.loads(capsys.readouterr().out)
    assert listed["tile_count"] == 1

    assert cli.main(["tiles", "clear", "--json"]) == 0
    cleared = json.loads(capsys.readouterr().out)
    assert cleared["removed"] == 1 and cleared["remaining"] == 0


def test_glo90_fetch_tiles_cache_info_clear_and_offline(monkeypatch, tmp_path):
    import io
    import urllib.error

    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path))
    terrain._load.cache_clear()
    name30 = terrain.tile_name(40.18, 44.51)
    name90 = terrain._glo90_name(name30)
    url90 = f"{terrain.BUCKET_90}/{name90}/{name90}.tif"

    with rasterio.MemoryFile() as mem:
        tf = rasterio.transform.from_bounds(44.0, 40.0, 45.0, 41.0, 4, 4)
        with mem.open(driver="GTiff", width=4, height=4, count=1, crs="EPSG:4326", transform=tf, dtype="float32") as ds:
            ds.write(np.full((4, 4), 1050.0, dtype=np.float32), 1)
        tif90 = bytes(mem.read())

    calls: list[str] = []

    def fake_urlopen(url, timeout=60):
        calls.append(url)
        if url == url90:
            return io.BytesIO(tif90)
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    monkeypatch.setattr(terrain.urllib.request, "urlopen", fake_urlopen)

    # Pre-existing 30 m .missing marker must still lead fetch_tiles to download GLO-90.
    (tmp_path / f"{name30}.missing").touch()
    res = terrain.fetch_tiles(40.18, 44.51, 5)
    assert res["downloaded"] == [name90]
    assert res["ocean"] == []
    assert res["terrain_fallback"] == ["N40_00_E044_00"]
    assert calls == [url90]

    # Second fetch_tiles sees the GLO-90 tile as already cached with zero network calls.
    res2 = terrain.fetch_tiles(40.18, 44.51, 5)
    assert res2["cached"] == [name90]
    assert res2["downloaded"] == []
    assert res2["terrain_fallback"] == ["N40_00_E044_00"]
    assert len(calls) == 1

    # cache_info lists GLO-90 tiles and counts .missing markers.
    info = terrain.cache_info()
    assert info["tile_count"] == 1
    assert info["tiles"][0]["name"] == name90
    assert info["missing_markers"] == 1

    # Offline mode reads cached GLO-90 tile with zero network calls.
    monkeypatch.setenv("RIDGEHOP_OFFLINE", "1")
    terrain._load.cache_clear()
    assert float(terrain.elevation(40.18, 44.51)[0]) == pytest.approx(1050.0)
    assert len(calls) == 1

    # Offline mode with only a pre-existing 30 m .missing marker (no GLO-90 tile or .missing) raises OfflineError.
    ocean30 = terrain.tile_name(41.5, 44.5)
    (tmp_path / f"{ocean30}.missing").touch()
    with pytest.raises(terrain.OfflineError):
        terrain.elevation(41.5, 44.5)

    # Offline mode with both 30 m and 90 m .missing markers returns 0 m (ocean).
    (tmp_path / f"{terrain._glo90_name(ocean30)}.missing").touch()
    terrain._load.cache_clear()
    assert float(terrain.elevation(41.5, 44.5)[0]) == 0.0

    # clear_cache removes GLO-90 tiles and both .missing markers.
    cleared = terrain.clear_cache()
    assert cleared["removed"] == 1 and cleared["remaining"] == 0
    assert terrain.cache_info()["tile_count"] == 0
    assert terrain.cache_info()["missing_markers"] == 0
    terrain._load.cache_clear()
