import json
import shlex
import shutil
from pathlib import Path

import numpy as np
import pytest

from ridgehop import cli, radio, terrain
from ridgehop import evaluate as ev

DATA = Path(__file__).resolve().parent.parent / "data" / "field-reports"
EXAMPLE = json.loads((DATA / "meshtastic-254km-hailstone-west-butte.json").read_text())


@pytest.fixture
def flat_terrain(monkeypatch):
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(np.atleast_1d(lats)), 500.0))


def row(margin, worked, rid="r"):
    return {"id": rid, "margin_db": margin, "worked": worked, "verdict": "x", "rssi_dbm": None, "source": rid}


def report(rid, a, b, worked=True):
    rep = json.loads(json.dumps(EXAMPLE))
    rep.update(id=rid, observed={"worked": worked})
    rep["a"].update(lat=a[0], lon=a[1], height_m=10)
    rep["b"].update(lat=b[0], lon=b[1], height_m=10)
    rep.pop("estimated")
    return rep


def test_wilson_matches_known_values():
    assert ev.wilson(0, 0) == (0.0, 1.0)
    lo, hi = ev.wilson(5, 10)
    assert lo == pytest.approx(0.2366, abs=1e-4) and hi == pytest.approx(0.7634, abs=1e-4)
    lo, hi = ev.wilson(10, 10)
    assert lo == pytest.approx(0.7225, abs=1e-4) and hi == 1.0


def test_confusion_counts_against_threshold():
    rows = [row(15, True), row(5, True), row(5, False), row(-5, False), row(-5, True)]
    c = ev.confusion(rows, 0.0)
    assert (c["tp"], c["fp"], c["fn"], c["tn"]) == (2, 1, 1, 1)
    assert c["accuracy"]["k"] == 3 and c["accuracy"]["n"] == 5
    assert c["worked_predicted"]["n"] == 3 and c["failed_predicted"]["n"] == 2
    assert ev.confusion(rows, 10.0)["tp"] == 1


def test_calibration_bins_by_margin():
    rows = [row(-25, False), row(-15, False), row(-12, True), row(25, True), row(40, True)]
    bins = {(c["from_db"], c["to_db"]): (c["k"], c["n"]) for c in ev.calibration(rows)}
    assert bins == {(None, -20.0): (0, 1), (-20.0, -10.0): (1, 2), (20.0, 30.0): (1, 1), (30.0, None): (1, 1)}


def test_links_sharing_an_endpoint_count_once():
    gw = (32.65, -16.90)
    reps = [
        report("a", gw, (32.70, -16.80)),
        report("b", (32.6501, -16.9001), (32.60, -16.95)),  # ~15 m from gw: same site
        report("c", (40.0, -3.0), (40.1, -3.1)),
        report("d", gw, (32.55, -16.85)),  # exactly the same gateway
    ]
    assert ev.independent(reps) == 2


def test_run_on_fixture_terrain_is_preliminary_and_deterministic(flat_terrain, tmp_path):
    for rep in (report("near", (40.0, -3.0), (40.01, -3.0)), report("far", (41.0, -3.0), (41.9, -3.0), False)):
        (tmp_path / f"{rep['id']}.json").write_text(json.dumps(rep))
    shutil.copy(DATA / "schema.json", tmp_path)
    s = ev.run(tmp_path)
    assert s["preliminary"] and s["reports"] == 2 and s["independent"] == 2 and s["worked"] == 1
    near, far = sorted(s["rows"], key=lambda r: r["distance_km"])
    assert near["verdict"] == "reachable" and far["verdict"] == "unreachable"
    assert s["by_verdict"]["reachable"]["k"] == 1 and s["confusion"][2]["accuracy"]["k"] == 2
    md = ev.markdown(s, "ridgehop evaluate x")
    assert md == ev.markdown(ev.run(tmp_path), "ridgehop evaluate x")
    assert "# Accuracy report (preliminary)" in md and "| [near](" in md and "Wilson" in md


def test_estimated_position_is_listed_but_not_counted(flat_terrain, tmp_path):
    reps = [report("known", (40.0, -3.0), (40.01, -3.0)), report("height", (41.0, -3.0), (41.01, -3.0))]
    reps.append(report("guessed", (45.0, -3.0), (45.9, -3.0)))
    reps[1]["estimated"] = ["a.height_m", "radio.preset"]
    reps[2]["estimated"] = ["b.lat", "b.lon"]
    for rep in reps:
        (tmp_path / f"{rep['id']}.json").write_text(json.dumps(rep))
    shutil.copy(DATA / "schema.json", tmp_path)
    s = ev.run(tmp_path)
    assert (s["reports"], s["not_located"], s["independent"], s["worked"]) == (2, 1, 2, 2)
    assert s["by_verdict"]["unreachable"]["n"] == 0 and len(s["rows"]) == 3
    md = ev.markdown(s, "ridgehop evaluate x")
    assert "1 report(s) with an estimated position" in md and "| [guessed](" in md
    ev.render_png(s, tmp_path / "all.png")
    ev.render_png(s | {"rows": [r for r in s["rows"] if r["id"] != "guessed"]}, tmp_path / "counted.png")
    assert (tmp_path / "all.png").read_bytes() == (tmp_path / "counted.png").read_bytes()


def test_run_rounds_away_float_noise():
    assert ev._round({"a": [1.0000000001, (2.1234564999, 3)], "b": "x"}) == {"a": [1.0, (2.123456, 3)], "b": "x"}


def test_rounded_margin_drives_verdict_and_confusion(flat_terrain, monkeypatch):
    monkeypatch.setattr(ev.link, "evaluate", lambda *a: {"margin_db": 9.9999996, "verdict": "marginal"})
    p = ev.predict(report("edge", (40.0, -3.0), (40.01, -3.0)))
    assert p["margin_db"] == 10.0 and p["verdict"] == "reachable"
    assert ev.confusion([p], 10.0)["tp"] == 1


def test_run_rejects_invalid_reports(tmp_path):
    shutil.copy(DATA / "schema.json", tmp_path)
    with pytest.raises(ValueError, match="no field reports"):
        ev.run(tmp_path)
    (tmp_path / "bad.json").write_text("{}")
    with pytest.raises(ValueError, match="invalid field reports"):
        ev.run(tmp_path)


def test_png_is_deterministic(tmp_path):
    rows = [row(m, m > 0, f"r{m}") | {"source": None} for m in (-30, -5, 2, 12, 35)]
    s = ev.summarize(rows, 5)
    ev.render_png(s, tmp_path / "a.png")
    ev.render_png(s, tmp_path / "b.png")
    data = (tmp_path / "a.png").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and data == (tmp_path / "b.png").read_bytes()
    assert int.from_bytes(data[16:20], "big") == ev.PNG_W and int.from_bytes(data[20:24], "big") == ev.PNG_H


def test_cli_evaluate_writes_report(flat_terrain, tmp_path, capsys):
    out = tmp_path / "report.md"
    png = tmp_path / "img" / "my chart.png"
    png.parent.mkdir()
    assert cli.main(["evaluate", str(DATA), "--report", str(out), "--png", str(png)]) == 0
    text = out.read_text()
    assert png.read_bytes()[:4] == b"\x89PNG" and "](<img/my chart.png>)" in text
    assert f"--png {shlex.quote(str(png))}" in text
    assert "independent sites (preliminary)" in capsys.readouterr().out
    assert out.read_text().startswith("# Accuracy report (preliminary)")
    assert cli.main(["evaluate", str(DATA), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["reports"] >= 1


def test_predict_includes_predicted_snr_db(flat_terrain):
    rep = report("snr", (40.0, -3.0), (40.01, -3.0))
    p = ev.predict(rep)
    r = radio.resolve(rep["radio"]["preset"])
    assert p["predicted_snr_db"] == pytest.approx(p["received_power_dbm"] - radio.noise_floor_dbm(r["bandwidth_khz"]))


def test_snr_residual_in_summarize_and_markdown():
    base = {"distance_km": 1.0, "estimated": []}
    rows = [
        row(10, True, "a") | base | {"predicted_snr_db": 5.0, "snr_db": 7.0},
        row(8, True, "b") | base | {"predicted_snr_db": 4.0, "snr_db": 1.0},
        row(-5, False, "c") | base | {"predicted_snr_db": -12.0, "snr_db": None},
    ]
    s = ev.summarize(rows, 3)
    assert s["snr_residual_db"] == {"n": 2, "mean": pytest.approx(-0.5), "median_abs": pytest.approx(3.0)}
    md = ev.markdown(s, "ridgehop evaluate x")
    assert "## SNR\n\nMeasured SNR minus predicted SNR over 2 reports: mean -0.5 dB, median absolute 3.0 dB." in md

    none_s = ev.summarize([row(10, True, "d") | base | {"predicted_snr_db": 5.0, "snr_db": None}], 1)
    assert none_s["snr_residual_db"] == {"n": 0, "mean": None, "median_abs": None}
    assert "## SNR" not in ev.markdown(none_s, "ridgehop evaluate x")
