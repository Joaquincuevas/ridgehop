"""Pruning by access time must fall back to mtime on a noatime mount (#64).

`clear_cache(older_than_days=...)` compared `st_mtime` only, so a tile that was
downloaded long ago and used yesterday is deleted as if unused. On a `noatime`
mount the atime is useless (it stays at the mtime), so the fallback must not
trust an atime that never moved.
"""

import os
import time
from pathlib import Path

import pytest

from ridgehop import terrain


@pytest.fixture(autouse=True)
def isolated_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("RIDGEHOP_CACHE", str(tmp_path / "cache"))
    terrain.cache_dir().mkdir(parents=True, exist_ok=True)
    terrain._load.cache_clear()
    yield
    terrain._load.cache_clear()


def _tile(name: str, *, mtime_days: float, atime_days: float | None) -> Path:
    path = terrain.cache_dir() / f"{name}.tif"
    path.write_bytes(b"x" * 10)
    now = time.time()
    atime = now - atime_days * 86400 if atime_days is not None else now - mtime_days * 86400
    os.utime(path, (atime, now - mtime_days * 86400))
    return path


def test_a_recently_read_old_tile_survives():
    old_but_used = _tile("Copernicus_DSM_COG_10_S32_00_W071_00_DEM", mtime_days=90, atime_days=1)
    really_old = _tile("Copernicus_DSM_COG_10_S33_00_W071_00_DEM", mtime_days=90, atime_days=90)

    result = terrain.clear_cache(older_than_days=30)

    assert result["removed"] == 1
    assert old_but_used.exists() is True
    assert really_old.exists() is False


def test_a_noatime_like_tile_prunes_by_mtime():
    # atime == mtime is what a noatime mount leaves behind: both are old.
    path = _tile("Copernicus_DSM_COG_10_S34_00_W071_00_DEM", mtime_days=90, atime_days=None)

    assert terrain.clear_cache(older_than_days=30)["removed"] == 1
    assert path.exists() is False


def test_an_atime_in_the_future_is_not_trusted():
    # A clock skew or a restored archive can leave atime ahead of now; the
    # mtime is then the safer signal, and the tile is old by mtime.
    path = _tile("Copernicus_DSM_COG_10_S35_00_W071_00_DEM", mtime_days=90, atime_days=-5)

    assert terrain.clear_cache(older_than_days=30)["removed"] == 1
    assert path.exists() is False


def test_a_recent_tile_is_kept():
    path = _tile("Copernicus_DSM_COG_10_S36_00_W071_00_DEM", mtime_days=1, atime_days=1)

    assert terrain.clear_cache(older_than_days=30)["removed"] == 0
    assert path.exists() is True


def test_cache_info_counts_the_coverage_files_too():
    coverage = terrain.cache_dir() / "coverage"
    coverage.mkdir()
    (coverage / "coverage_a.png").write_bytes(b"x" * 5)
    (coverage / "coverage_b.geojson").write_bytes(b"x" * 7)
    _tile("Copernicus_DSM_COG_10_S37_00_W071_00_DEM", mtime_days=1, atime_days=1)

    info = terrain.cache_info()

    assert info["coverage_count"] == 2
    assert info["coverage_bytes"] == 12
    # total_bytes keeps its meaning (tiles) and gains a coverage companion
    assert info["total_bytes"] == 10
