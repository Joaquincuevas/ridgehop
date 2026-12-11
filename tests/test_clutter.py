"""Offline tests for experimental ESA WorldCover clutter loss (#16)."""

import numpy as np
import pytest

from ridgehop import clutter, link, terrain


def test_worldcover_tile_name():
    assert clutter.tile_name(-33.42, -70.63) == "ESA_WorldCover_10m_2021_v200_S36W072_Map"
    assert clutter.tile_name(47.2, 8.5) == "ESA_WorldCover_10m_2021_v200_N45E006_Map"
    assert clutter.tile_name(0.0, 180.0) == "ESA_WorldCover_10m_2021_v200_N00W180_Map"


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
