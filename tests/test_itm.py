import json
from pathlib import Path

import numpy as np
import pytest

from ridgehop import itm

DATA = Path(__file__).parent / "data"
REFERENCE = json.loads((Path(__file__).parent / "reference" / "reference.json").read_text())
TOLERANCE_DB = 6.0  # criterio del Día 1; ver tests/README.md


def test_ntia_official_example():
    # NTIA/itm cmd_examples: i_p2ptls.txt + pfl.txt -> "Basic Transmission Loss 114.5 (dB)".
    raw = [float(v) for v in (DATA / "ntia_pfl.txt").read_text().replace("\n", ",").split(",") if v.strip()]
    n, step, elev = int(raw[0]), raw[1], raw[2:]
    assert len(elev) == n + 1
    r = itm.path_loss(elev, step, 15, 3, 3500, time=0.5, situation=0.5, n0=301)
    assert r["loss_db"] == pytest.approx(114.5, abs=0.1)
    assert r["mode"] == "line of sight"


@pytest.mark.parametrize("link", REFERENCE["links"], ids=lambda link: link["name"])
def test_matches_site_planner_splat_and_ntia(link):
    r = itm.path_loss(
        link["elevation_m"], link["step_m"], link["height_a_m"], link["height_b_m"], link["frequency_mhz"]
    )
    assert abs(r["loss_db"] - link["splat_loss_db"]) <= TOLERANCE_DB
    assert abs(r["loss_db"] - link["ntia_loss_db"]) <= TOLERANCE_DB


def test_flat_short_path_is_near_free_space():
    r = itm.path_loss(np.zeros(101), 10.0, 30, 30, 915)
    assert r["mode"] == "line of sight"
    assert r["loss_db"] == pytest.approx(r["free_space_db"], abs=3)


def test_hill_adds_loss():
    x = np.linspace(0, 1, 401)
    flat = itm.path_loss(np.full(401, 500.0), 25.0, 5, 5, 915)["loss_db"]
    hill = itm.path_loss(500 + 300 * np.exp(-(((x - 0.5) / 0.05) ** 2)), 25.0, 5, 5, 915)["loss_db"]
    assert hill > flat + 10


@pytest.mark.parametrize("kwargs", [{"f_mhz": 10}, {"f_mhz": 30000}])
def test_rejects_out_of_range_frequency(kwargs):
    with pytest.raises(ValueError):
        itm.path_loss(np.zeros(10), 10.0, 2, 2, **kwargs)


@pytest.mark.parametrize("elev", [[], [100.0], [100.0, 100.0]], ids=["0pts", "1pt", "2pts"])
def test_rejects_profile_with_fewer_than_3_points(elev):
    with pytest.raises(ValueError, match="at least 3 points"):
        itm.path_loss(elev, 30.0, 2.0, 2.0, 915.0)


@pytest.mark.parametrize("f_mhz", [19.9, 20001])
def test_rejects_frequency_just_outside_itm_range(f_mhz):
    with pytest.raises(ValueError, match="between 20 MHz and 20 GHz"):
        itm.path_loss([100.0, 100.0, 100.0], 30.0, 2.0, 2.0, f_mhz)


def test_accepts_profile_with_exactly_3_points():
    r = itm.path_loss([100.0, 100.0, 100.0], 30.0, 2.0, 2.0, 915.0)
    assert np.isfinite(r["loss_db"])
