"""Compare optional ``ridgehop_native`` Rust ITM against pure-Python ``itmlogic``.

Usage:
    uv run python scripts/compare_itm_native.py
    uv run python scripts/compare_itm_native.py --synthetic 2400 --real-sites
"""

from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import time
from pathlib import Path

import numpy as np

from ridgehop import coverage, itm, link, radio

ROOT = Path(__file__).resolve().parent.parent


def _call_both(elev, step: float, htx: float, hrx: float, f_mhz: float, kwargs: dict | None = None):
    kw = kwargs or {}
    os.environ["RIDGEHOP_NATIVE"] = "0"
    py_res = itm.path_loss(elev, step, htx, hrx, f_mhz, **kw)
    os.environ["RIDGEHOP_NATIVE"] = "1"
    rs_res = itm.path_loss(elev, step, htx, hrx, f_mhz, **kw)
    return py_res, rs_res


def check_reference() -> None:
    ref = json.loads((ROOT / "tests/reference/reference.json").read_text())
    fld = json.loads((ROOT / "tests/reference/field_links.json").read_text())
    diffs: list[float] = []
    mode_diffs = warn_diffs = verdict_diffs = 0

    for item in ref["links"]:
        py_r, rs_r = _call_both(
            item["elevation_m"],
            item["step_m"],
            item["height_a_m"],
            item["height_b_m"],
            item["frequency_mhz"],
        )
        diffs.append(abs(py_r["loss_db"] - rs_r["loss_db"]))
        mode_diffs += int(py_r["mode"] != rs_r["mode"])
        warn_diffs += int(py_r["warning"] != rs_r["warning"])

    for rec in fld["links"]:
        r = rec["radio"] if isinstance(rec["radio"], dict) else radio.resolve(rec["radio"])
        py_r, rs_r = _call_both(rec["elevation_m"], rec["step_m"], rec["height_m"], rec["height_m"], r["frequency_mhz"])
        diffs.append(abs(py_r["loss_db"] - rs_r["loss_db"]))
        mode_diffs += int(py_r["mode"] != rs_r["mode"])
        warn_diffs += int(py_r["warning"] != rs_r["warning"])
        verdict_diffs += int(
            link.verdict(link.margin_db(py_r["loss_db"], r)) != link.verdict(link.margin_db(rs_r["loss_db"], r))
        )

    print(
        f"reference ({len(diffs)} links): max={max(diffs):.3e} dB, p99={np.percentile(diffs, 99):.3e} dB, "
        f"mode={mode_diffs}, warn={warn_diffs}, verdict={verdict_diffs}"
    )


def _gen_profile(rng: random.Random, kind: str):
    n = rng.choice([3, 4, 5, 10, 25, 50, 100, 200, 500, 1000, 2000, 4000])
    f_mhz = rng.uniform(169.0, 2400.0)
    htx, hrx = rng.uniform(1.5, 80.0), rng.uniform(1.5, 80.0)
    base = rng.uniform(0.0, 2500.0)
    xs = np.linspace(0.0, 1.0, n)

    if kind == "los":
        dist_m = rng.uniform(300.0, 25_000.0)
        elev = base + rng.uniform(-50.0, 50.0) * xs - rng.uniform(0.0, 80.0) * np.sin(np.pi * xs)
        noise = 2.0
    elif kind == "single":
        dist_m = rng.uniform(2_000.0, 60_000.0)
        elev = base + rng.uniform(80.0, 900.0) * np.exp(
            -(((xs - rng.uniform(0.2, 0.8)) / rng.uniform(0.04, 0.15)) ** 2)
        )
        noise = 5.0
    elif kind == "double":
        dist_m = rng.uniform(8_000.0, 120_000.0)
        p1, p2 = rng.uniform(0.15, 0.4), rng.uniform(0.6, 0.85)
        elev = (
            base
            + rng.uniform(120.0, 1000.0) * np.exp(-(((xs - p1) / 0.08) ** 2))
            + rng.uniform(120.0, 1000.0) * np.exp(-(((xs - p2) / 0.08) ** 2))
        )
        noise = 8.0
    else:
        dist_m = rng.uniform(100_000.0, 350_000.0)
        elev = base + rng.uniform(50.0, 600.0) * np.sin(np.pi * xs * rng.uniform(1.0, 4.0)) ** 2
        noise = 15.0

    elev = (elev + np.array([rng.uniform(-noise, noise) for _ in range(n)])).tolist()
    kw = {
        "climate": rng.randint(1, 7),
        "vertical": rng.choice([True, False]),
        "time": rng.choice([0.1, 0.5, 0.9, 0.99]),
        "situation": rng.choice([0.1, 0.5, 0.9]),
    }
    return elev, dist_m / (n - 1), htx, hrx, f_mhz, kw


def check_synthetic(n_total: int, seed: int) -> None:
    rng = random.Random(seed)
    kinds = ("los", "single", "double", "tropo")
    diffs: list[float] = []
    mode_diffs = warn_diffs = 0
    modes: dict[str, int] = {}

    for i in range(n_total):
        elev, step, htx, hrx, f_mhz, kw = _gen_profile(rng, kinds[i % len(kinds)])
        py_r, rs_r = _call_both(elev, step, htx, hrx, f_mhz, kw)
        diffs.append(abs(py_r["loss_db"] - rs_r["loss_db"]))
        modes[py_r["mode"]] = modes.get(py_r["mode"], 0) + 1
        mode_diffs += int(py_r["mode"] != rs_r["mode"])
        warn_diffs += int(py_r["warning"] != rs_r["warning"])

    print(
        f"synthetic ({n_total} profiles): max={max(diffs):.3e} dB, p99={np.percentile(diffs, 99):.3e} dB, "
        f"mode={mode_diffs}, warn={warn_diffs}"
    )
    print(f"  modes: {modes}")


def check_real_sites() -> None:
    sites = [
        ("San Cristobal", -33.4253, -70.6334, 15.0),
        ("Cerro Manquehue", -33.3506, -70.5808, 10.0),
        ("San Jose de Maipo", -33.6392, -70.3526, 10.0),
    ]
    r = radio.resolve("meshtastic/US/LONG_FAST")
    all_diffs: list[np.ndarray] = []
    verdict_diffs = 0

    for name, lat, lon, h in sites:
        bearings, dists, step = coverage.polar_grid(10_000.0, 120)
        z = coverage.grid_elevation((lat, lon), bearings, dists)

        os.environ["RIDGEHOP_NATIVE"] = "0"
        t0 = time.perf_counter()
        py_losses = np.array([itm.path_loss_radial(z[i], step, h, 2.0, r["frequency_mhz"]) for i in range(120)])
        t_py = time.perf_counter() - t0

        os.environ["RIDGEHOP_NATIVE"] = "1"
        t0 = time.perf_counter()
        rs_losses = np.array([itm.path_loss_radial(z[i], step, h, 2.0, r["frequency_mhz"]) for i in range(120)])
        t_rs = time.perf_counter() - t0

        diff = np.abs(py_losses - rs_losses)
        all_diffs.append(diff.ravel())
        for py_l, rs_l in zip(py_losses.ravel(), rs_losses.ravel(), strict=True):
            verdict_diffs += int(
                link.verdict(link.margin_db(float(py_l), r)) != link.verdict(link.margin_db(float(rs_l), r))
            )
        print(
            f"  {name}: py={t_py:.3f}s rs={t_rs:.4f}s ({t_py / t_rs:.1f}x) "
            f"max={diff.max():.3e} dB p99={np.percentile(diff, 99):.3e} dB"
        )

    cat = np.concatenate(all_diffs)
    print(
        f"real sites ({cat.size} pts): max={cat.max():.3e} dB, "
        f"p99={np.percentile(cat, 99):.3e} dB, verdict={verdict_diffs}"
    )

    center = (-33.4253, -70.6334)
    bearings, dists, step = coverage.polar_grid(10_000.0, 120)
    prof = coverage.grid_elevation(center, bearings, dists)[0]

    def _med(fn, reps: int) -> float:
        fn()
        return statistics.median(
            [(lambda t0: (fn(), time.perf_counter() - t0)[1])(time.perf_counter()) for _ in range(reps)]
        )

    for label, native in (("python", "0"), ("native", "1")):
        os.environ["RIDGEHOP_NATIVE"] = native
        t_one = _med(lambda: [itm.path_loss(prof, step, 15.0, 2.0, r["frequency_mhz"]) for _ in range(200)], 5) / 200
        t_rad = _med(lambda: itm.path_loss_radial(prof, step, 15.0, 2.0, r["frequency_mhz"]), 5)
        t_e2e = _med(
            lambda: coverage.polygons(center, *coverage.sweep(center, 10_000.0, r, 15.0, 2.0, 120)),
            3,
        )
        print(
            f"  speed ({label}): 1 profile={t_one * 1e6:.1f} us, 1 radial={t_rad * 1e3:.3f} ms, 10 km e2e={t_e2e:.3f} s"
        )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--synthetic", type=int, default=2400, help="number of random synthetic profiles")
    ap.add_argument("--seed", type=int, default=20261229, help="random seed")
    ap.add_argument("--real-sites", action="store_true", help="also compare 3 real 10 km Santiago sweeps")
    args = ap.parse_args()

    os.environ["RIDGEHOP_NATIVE"] = "1"
    if not itm.native_available():
        raise SystemExit("ridgehop_native is not installed in this environment")

    check_reference()
    check_synthetic(args.synthetic, args.seed)
    if args.real_sites:
        check_real_sites()


if __name__ == "__main__":
    main()
