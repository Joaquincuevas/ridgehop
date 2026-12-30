"""Parity and fallback tests for the optional ``ridgehop_native`` Rust ITM accelerator."""

from pathlib import Path

import numpy as np
import pytest

from ridgehop import coverage, itm, radio, terrain, webmap

ROOT = Path(__file__).resolve().parent.parent
RIDGE_A = (-33.4253, -70.6331)
PRESET = "meshtastic/US/LONG_FAST"


def test_native_wheel_carries_current_license_and_notice():
    for name in ("LICENSE", "NOTICE"):
        assert (ROOT / "rust" / "python" / name).read_text() == (ROOT / name).read_text()


def _synthetic_terrain(lats, lons):
    la = np.asarray(lats, dtype=float)
    lo = np.asarray(lons, dtype=float)
    return 600.0 + 180.0 * np.exp(-(((lo - RIDGE_A[1] - 0.015) / 0.008) ** 2)) + 40.0 * np.sin((la - RIDGE_A[0]) * 120)


def test_env_var_disables_native(monkeypatch):
    monkeypatch.setenv("RIDGEHOP_NATIVE", "0")
    assert not itm.native_available()


def test_path_loss_radial_python_fallback_matches_path_loss(monkeypatch):
    monkeypatch.setenv("RIDGEHOP_NATIVE", "0")
    elev = [500.0 + 30.0 * np.sin(i * 0.3) for i in range(25)]
    radial = itm.path_loss_radial(elev, 100.0, 10.0, 2.0, 915.0)
    assert len(radial) == len(elev) - 1
    assert radial[0] == radial[1]
    for k in range(1, len(radial)):
        assert radial[k] == pytest.approx(itm.path_loss(elev[: k + 2], 100.0, 10.0, 2.0, 915.0)["loss_db"], abs=1e-12)


@pytest.mark.skipif(itm._native_mod is None, reason="ridgehop_native not installed")
def test_native_and_python_agree_on_path_loss_and_radial(monkeypatch):
    elev = np.array([500.0 + 120.0 * np.exp(-(((i - 30) / 8.0) ** 2)) + 5.0 * np.sin(i) for i in range(61)])

    monkeypatch.delenv("RIDGEHOP_NATIVE", raising=False)
    assert itm.native_available()
    rs_single = itm.path_loss(elev, 150.0, 12.0, 2.0, 915.0, climate=5, vertical=True)
    rs_radial = itm.path_loss_radial(elev, 150.0, 12.0, 2.0, 915.0)

    monkeypatch.setenv("RIDGEHOP_NATIVE", "0")
    assert not itm.native_available()
    py_single = itm.path_loss(elev, 150.0, 12.0, 2.0, 915.0, climate=5, vertical=True)
    py_radial = itm.path_loss_radial(elev, 150.0, 12.0, 2.0, 915.0)

    assert rs_single["loss_db"] == pytest.approx(py_single["loss_db"], abs=1e-9)
    assert rs_single["free_space_db"] == pytest.approx(py_single["free_space_db"], abs=1e-9)
    assert rs_single["mode"] == py_single["mode"]
    assert rs_single["warning"] == py_single["warning"]
    np.testing.assert_allclose(rs_radial, py_radial, atol=1e-9)


@pytest.mark.skipif(itm._native_mod is None, reason="ridgehop_native not installed")
def test_native_and_python_agree_on_coverage_and_webmap(monkeypatch):
    r = radio.resolve(PRESET)

    with terrain.elevation_source(_synthetic_terrain):
        monkeypatch.delenv("RIDGEHOP_NATIVE", raising=False)
        m_rs, bearings, dists, step = coverage.sweep(RIDGE_A, 3000.0, r, 10.0, 2.0, 12)
        z = coverage.grid_elevation(RIDGE_A, bearings, dists)
        pm_rs = [coverage.point_margin(z[0], k, step, r, 10.0, 2.0) for k in (0, 1, 10, len(dists) - 1)]

        monkeypatch.setenv("RIDGEHOP_NATIVE", "0")
        m_py, _, _, _ = coverage.sweep(RIDGE_A, 3000.0, r, 10.0, 2.0, 12)
        pm_py = [coverage.point_margin(z[0], k, step, r, 10.0, 2.0) for k in (0, 1, 10, len(dists) - 1)]

    np.testing.assert_allclose(m_rs, m_py, atol=1e-9)
    np.testing.assert_allclose(pm_rs, pm_py, atol=1e-9)

    def run_webmap():
        sw = webmap.CoverageSweep(RIDGE_A, 1.5, PRESET, _synthetic_terrain, height_a_m=10.0, height_b_m=2.0)
        p = sw.step()
        while p["done"] < p["total"]:
            p = sw.step(budget_s=10.0)
        return sw.margin.copy(), sw.bands().copy(), sw.result()

    monkeypatch.delenv("RIDGEHOP_NATIVE", raising=False)
    wm_m_rs, wm_b_rs, wm_r_rs = run_webmap()

    monkeypatch.setenv("RIDGEHOP_NATIVE", "0")
    wm_m_py, wm_b_py, wm_r_py = run_webmap()

    np.testing.assert_allclose(wm_m_rs, wm_m_py, atol=1e-9)
    np.testing.assert_array_equal(wm_b_rs, wm_b_py)
    assert wm_r_rs == wm_r_py
