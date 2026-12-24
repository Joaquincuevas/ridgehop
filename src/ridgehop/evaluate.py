"""Predicted vs observed for the field reports in data/field-reports (see docs/field-reports.md)."""

import math
from importlib.metadata import version
from pathlib import Path

import numpy as np

from ridgehop import link, radio, reports, terrain
from ridgehop.coverage import _write_png

THRESHOLDS_DB = (-10.0, -5.0, 0.0, 5.0, 10.0, 15.0, 20.0)
CALIBRATION_EDGES_DB = (-math.inf, -20.0, -10.0, 0.0, 10.0, 20.0, 30.0, math.inf)
MIN_INDEPENDENT = 30  # below this the results are preliminary and the default thresholds stay as they are
SAME_SITE_M = 500.0
POSITION = {"a.lat", "a.lon", "b.lat", "b.lon"}
DIGITS = 6  # JSON precision; more digits only carry float noise between machines


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for k successes out of n (95% by default)."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def _rate(k: int, n: int) -> dict:
    return {"k": k, "n": n, "rate": k / n if n else None, "ci95": wilson(k, n)}


def predict(rep: dict, profile=terrain.profile) -> dict:
    rd, a, b, o = rep["radio"], rep["a"], rep["b"], rep["observed"]
    r = radio.resolve(
        rd["preset"],
        freq_mhz=rd.get("frequency_mhz"),
        tx_power_dbm=rd.get("tx_power_dbm"),
        antenna_gain_a_dbi=rd.get("antenna_gain_a_dbi"),
        antenna_gain_b_dbi=rd.get("antenna_gain_b_dbi"),
        sensitivity_dbm_override=rd.get("sensitivity_dbm"),
        cable_loss_db=rd.get("cable_loss_db"),
    )
    prof = profile((a["lat"], a["lon"]), (b["lat"], b["lon"]))
    e = link.evaluate(prof, r, a["height_m"], b["height_m"])
    margin = round(e["margin_db"], DIGITS)
    received_power = margin + r["sensitivity_dbm"]
    noise_floor = radio.noise_floor_dbm(r["bandwidth_khz"], radio.data()["defaults"]["noise_figure_db"])
    return {
        "id": rep["id"],
        "campaign": rep.get("campaign"),
        "distance_km": prof["distance_m"] / 1000,
        "margin_db": margin,
        "verdict": link.verdict(margin),
        "received_power_dbm": received_power,
        "predicted_snr_db": received_power - noise_floor,
        "worked": o["worked"],
        "rssi_dbm": o.get("rssi_dbm"),
        "snr_db": o.get("snr_db"),
        "estimated": rep.get("estimated", []),
        "source": rep["source"].get("url"),
    }


def located(x: dict) -> bool:
    """False for a report (or its row) with an estimated position: on a hilltop, a few metres change the result."""
    return POSITION.isdisjoint(x.get("estimated", []))


def independent(reps: list[dict]) -> int:
    """Groups of links that share an endpoint (within SAME_SITE_M); each group counts as one independent case."""
    sites: list[tuple[float, float]] = []
    parent: list[int] = []

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def site(p: dict) -> int:
        q = (p["lat"], p["lon"])
        for i, s in enumerate(sites):
            if s == q or terrain.great_circle(s, q, 2)[2] <= SAME_SITE_M:
                return i
        sites.append(q)
        parent.append(len(parent))
        return len(sites) - 1

    ends = [(site(rep["a"]), site(rep["b"])) for rep in reps]
    for i, j in ends:
        parent[find(i)] = find(j)
    return len({find(i) for i, _ in ends})


def confusion(rows: list[dict], threshold_db: float) -> dict:
    """Predict "works" when margin >= threshold_db and compare with what was observed."""
    tp = sum(r["margin_db"] >= threshold_db and r["worked"] for r in rows)
    fp = sum(r["margin_db"] >= threshold_db and not r["worked"] for r in rows)
    fn = sum(r["margin_db"] < threshold_db and r["worked"] for r in rows)
    tn = len(rows) - tp - fp - fn
    return {
        "threshold_db": threshold_db,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "accuracy": _rate(tp + tn, len(rows)),
        "worked_predicted": _rate(tp, tp + fn),
        "failed_predicted": _rate(tn, tn + fp),
    }


def _finite(x: float) -> float | None:
    return x if math.isfinite(x) else None


def calibration(rows: list[dict]) -> list[dict]:
    """Observed success rate per predicted-margin bin; open ends are None so the result stays valid JSON."""
    out = []
    for lo, hi in zip(CALIBRATION_EDGES_DB[:-1], CALIBRATION_EDGES_DB[1:], strict=True):
        sel = [r for r in rows if lo <= r["margin_db"] < hi]
        if sel:
            mean = sum(r["margin_db"] for r in sel) / len(sel)
            k = sum(r["worked"] for r in sel)
            out.append({"from_db": _finite(lo), "to_db": _finite(hi), "mean_margin_db": mean, **_rate(k, len(sel))})
    return out


def _residual(res: list[float]) -> dict:
    return {
        "n": len(res),
        "mean": sum(res) / len(res) if res else None,
        "median_abs": sorted(abs(x) for x in res)[len(res) // 2] if res else None,
    }


def summarize(all_rows: list[dict], n_independent: int) -> dict:
    """Numbers over the located reports; the others stay in "rows" and are counted in "not_located"."""
    rows = [r for r in all_rows if located(r)]
    worked = sum(r["worked"] for r in rows)
    rssi_res = [r["rssi_dbm"] - r["received_power_dbm"] for r in rows if r.get("rssi_dbm") is not None]
    snr_res = [
        r["snr_db"] - r["predicted_snr_db"]
        for r in rows
        if r.get("snr_db") is not None and r.get("predicted_snr_db") is not None
    ]
    return {
        "preliminary": n_independent < MIN_INDEPENDENT,
        "reports": len(rows),
        "not_located": len(all_rows) - len(rows),
        "independent": n_independent,
        "sources": len({r["source"] or r["id"] for r in rows}),
        "worked": worked,
        "failed": len(rows) - worked,
        "thresholds_db": {"reachable": link.MARGIN_OK_DB, "marginal": 0.0},
        "by_verdict": {
            v: _rate(sum(r["worked"] for r in rows if r["verdict"] == v), sum(r["verdict"] == v for r in rows))
            for v in ("reachable", "marginal", "unreachable")
        },
        "confusion": [confusion(rows, t) for t in THRESHOLDS_DB],
        "calibration": calibration(rows),
        "rssi_residual_db": _residual(rssi_res),
        "snr_residual_db": _residual(snr_res),
        "rows": sorted(all_rows, key=lambda r: r["id"]),
        "ridgehop": version("ridgehop"),
    }


def _round(x, digits: int = DIGITS):
    """Round floats so the committed run does not change with CPU-level float noise."""
    if isinstance(x, float):
        return round(x, digits)
    if isinstance(x, dict):
        return {k: _round(v, digits) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return type(x)(_round(v, digits) for v in x)
    return x


def run(path: str | Path, profile=terrain.profile) -> dict:
    reps, errs = reports.load(path)
    if errs:
        raise ValueError("invalid field reports:\n" + "\n".join(errs))
    if not reps:
        raise ValueError(f"no field reports in {path}")
    out = _round(summarize([predict(rep, profile) for rep in reps], independent([r for r in reps if located(r)])))
    assert isinstance(out, dict)  # _round keeps a dict a dict
    return out


def pct(x: dict) -> str:
    if not x["n"]:
        return "–"
    lo, hi = x["ci95"]
    return f"{x['rate']:.0%} ({lo:.0%}–{hi:.0%}, n={x['n']})"


def _bin(c: dict) -> str:
    lo, hi = c["from_db"], c["to_db"]
    return f"< {hi:+.0f} dB" if lo is None else f"≥ {lo:+.0f} dB" if hi is None else f"{lo:+.0f} to {hi:+.0f} dB"


def _name(x: dict) -> str:
    return f"[{x['id']}]({x['source']})" if x["source"] else x["id"]


def _opt(v: float | None, unit: str) -> str:
    return "" if v is None else f"{v:+.1f} {unit}"


def markdown(s: dict, command: str, png: str | None = None) -> str:
    """The accuracy report as Markdown; the same input gives the same text."""
    t = s["thresholds_db"]
    head = "Accuracy report (preliminary)" if s["preliminary"] else "Accuracy report"
    out = [f"# {head}", ""]
    if s["preliminary"]:
        out += [
            f"> **Preliminary.** {s['reports']} reports from {s['independent']} independent sites; at least "
            f"{MIN_INDEPENDENT} are needed before these numbers say anything firm. The default thresholds "
            f"(reachable ≥ {t['reachable']:+.0f} dB, marginal ≥ {t['marginal']:+.0f} dB) stay unchanged until then.",
            "",
        ]
    out += [
        f"ridgehop {s['ridgehop']} against {s['reports']} [field reports](../data/field-reports) "
        f"({s['worked']} worked, {s['failed']} failed) from {s['sources']} sources. Regenerate with:",
        "",
        f"```bash\n{command}\n```",
        "",
        "Intervals are 95% Wilson score intervals. Links that share an endpoint (within "
        f"{SAME_SITE_M:.0f} m) count as one independent site. Terrain: Copernicus GLO-30.",
        "",
        *(
            [
                f"![Observed success rate against predicted margin, with 95% Wilson intervals](<{png}>)",
                "",
                "Blue: share of links that worked per margin bin, with its 95% interval. Ticks: each report, "
                "at the top if it worked and at the bottom if it failed. Dashed lines: the marginal (0 dB) and "
                "reachable thresholds.",
                "",
            ]
            if png
            else []
        ),
        "## Verdict vs outcome",
        "",
        "| verdict | links that worked |",
        "|---|---|",
    ]
    out += [f"| {v} | {pct(x)} |" for v, x in s["by_verdict"].items()]
    out += [
        "",
        "## Confusion matrix by threshold",
        "",
        "A link is predicted to work when its margin is at least the threshold.",
        "",
        "| threshold | TP | FP | FN | TN | accuracy | worked links predicted | failed links predicted |",
        "|---|---|---|---|---|---|---|---|",
    ]
    out += [
        f"| {c['threshold_db']:+.0f} dB | {c['tp']} | {c['fp']} | {c['fn']} | {c['tn']} | {pct(c['accuracy'])} "
        f"| {pct(c['worked_predicted'])} | {pct(c['failed_predicted'])} |"
        for c in s["confusion"]
    ]
    out += ["", "## Calibration", "", "| predicted margin | links that worked |", "|---|---|"]
    out += [f"| {_bin(c)} | {pct(c)} |" for c in s["calibration"]]
    r = s["rssi_residual_db"]
    if r["n"]:
        out += [
            "",
            "## RSSI",
            "",
            f"Measured RSSI minus predicted received power over {r['n']} reports: mean {r['mean']:+.1f} dB, "
            f"median absolute {r['median_abs']:.1f} dB.",
        ]
    snr = s.get("snr_residual_db")
    if snr and snr["n"]:
        out += [
            "",
            "## SNR",
            "",
            f"Measured SNR minus predicted SNR over {snr['n']} reports: mean {snr['mean']:+.1f} dB, "
            f"median absolute {snr['median_abs']:.1f} dB.",
        ]
    out += [
        "",
        "## Reports",
        "",
        *(
            [
                f"{s['not_located']} report(s) with an estimated position (`lat` or `lon` in the last column) are "
                "listed here but left out of everything above: near a hilltop, a few metres can change the margin by "
                "tens of dB.",
                "",
            ]
            if s["not_located"]
            else []
        ),
        "| report | km | margin | verdict | observed | RSSI | SNR | estimated |",
        "|---|---|---|---|---|---|---|---|",
    ]
    out += [
        f"| {_name(x)} | {x['distance_km']:.1f} | {x['margin_db']:+.1f} dB | {x['verdict']} "
        f"| {'worked' if x['worked'] else 'failed'} | {_opt(x['rssi_dbm'], 'dBm')} | {_opt(x['snr_db'], 'dB')} "
        f"| {', '.join(x['estimated'])} |"
        for x in s["rows"]
    ]
    return "\n".join(out) + "\n"


PNG_W, PNG_H, PAD_L, PAD_R, PAD_T, PAD_B = 640, 360, 44, 16, 16, 30
X_DB = (-40.0, 40.0)
BLUE, GREY, INK = (40, 90, 200, 255), (225, 225, 225, 255), (60, 60, 60, 255)
# 3x5 pixel digits and signs for the axis labels, row by row.
GLYPHS = {
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111",
    "4": "101101111001001", "5": "111100111001111", "6": "111100111101111", "7": "111001001001001",
    "8": "111101111101111", "9": "111101111001111", "-": "000000111000000", "+": "000010111010000",
    "%": "101001010100101",
}  # fmt: skip


def _text(img: np.ndarray, s: str, x: int, y: int, k: int = 2) -> None:
    for i, ch in enumerate(s):
        bits = np.array([int(b) for b in GLYPHS[ch]], dtype=bool).reshape(5, 3)
        block = np.kron(bits, np.ones((k, k), dtype=bool))
        ys, xs = np.nonzero(block)
        img[np.clip(y + ys, 0, PNG_H - 1), np.clip(x + i * 4 * k + xs, 0, PNG_W - 1)] = INK


def render_png(s: dict, path: str | Path) -> None:
    """Calibration chart: observed success rate per margin bin (Wilson 95%) over a strip of every report."""
    img = np.full((PNG_H, PNG_W, 4), 255, dtype=np.uint8)
    x0, x1, y0, y1 = PAD_L, PNG_W - PAD_R, PNG_H - PAD_B, PAD_T

    def px(db: float) -> int:
        f = (min(max(db, X_DB[0]), X_DB[1]) - X_DB[0]) / (X_DB[1] - X_DB[0])
        return round(x0 + f * (x1 - x0))

    def py(p: float) -> int:
        return round(y0 + p * (y1 - y0))

    for db in range(int(X_DB[0]), int(X_DB[1]) + 1, 10):
        img[y1 : y0 + 1, px(db)] = GREY
        label = f"{db:+d}" if db else "0"
        _text(img, label, px(db) - len(label) * 4, y0 + 8)
    for p in (0.0, 0.25, 0.5, 0.75, 1.0):
        img[py(p), x0 : x1 + 1] = GREY
    for p, label in ((0.0, "0%"), (0.5, "50%"), (1.0, "100%")):
        _text(img, label, x0 - 6 - len(label) * 8, py(p) - 5)
    for db, name in ((s["thresholds_db"]["marginal"], "marginal"), (s["thresholds_db"]["reachable"], "reachable")):
        dash = np.arange(y1, y0 + 1)
        img[dash[(dash // 4) % 2 == 0], px(db)] = link_color(name)
    img[y0, x0 : x1 + 1] = INK
    img[y1 : y0 + 1, x0] = INK
    yy, xx = np.mgrid[0:PNG_H, 0:PNG_W]
    for c in s["calibration"]:
        x = px(c["mean_margin_db"])
        lo, hi = c["ci95"]
        img[py(hi) : py(lo) + 1, x - 1 : x + 2] = BLUE
        img[(xx - x) ** 2 + (yy - py(c["rate"])) ** 2 <= 25] = BLUE
    for r in filter(located, s["rows"]):
        y = y1 + 2 if r["worked"] else y0 - 8
        img[y : y + 7, px(r["margin_db"])] = link_color("reachable" if r["worked"] else "unreachable")
    _write_png(Path(path), img)


def link_color(verdict: str) -> tuple[int, int, int, int]:
    return {"reachable": (24, 152, 80, 255), "marginal": (230, 160, 30, 255), "unreachable": (215, 44, 44, 255)}[
        verdict
    ]
