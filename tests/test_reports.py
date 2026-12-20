import json
import shutil
from datetime import date
from pathlib import Path

import pytest

from ridgehop import reports

DATA = Path(__file__).parent.parent / "data" / "field-reports"
EXAMPLE = "meshtastic-254km-hailstone-west-butte"


def test_files_rejects_missing_path(tmp_path):
    with pytest.raises(ValueError, match="is not a file or directory"):
        reports.files(tmp_path / "missing")


def test_files_accepts_a_single_report(tmp_path):
    report = tmp_path / "one.json"
    report.touch()
    assert reports.files(report) == [report]


def test_files_lists_only_reports_in_sorted_order(tmp_path):
    for name in ("b.json", "a.json", reports.SCHEMA, "notes.txt"):
        (tmp_path / name).touch()

    assert reports.files(tmp_path) == [tmp_path / "a.json", tmp_path / "b.json"]


def test_dataset_is_valid():
    ok, errs = reports.load(DATA)
    assert errs == []
    assert ok


def _broken(tmp_path, change) -> list[str]:
    shutil.copy(DATA / reports.SCHEMA, tmp_path)
    rep = json.loads((DATA / f"{EXAMPLE}.json").read_text())
    change(rep)
    (tmp_path / f"{EXAMPLE}.json").write_text(json.dumps(rep))
    ok, errs = reports.load(tmp_path)
    assert not ok
    return errs


@pytest.mark.parametrize(
    "change, msg",
    [
        (lambda r: r["source"].pop("license"), "'license' is a required property"),
        (lambda r: r["a"].update(lat=91), "a/lat"),
        (lambda r: r.update(id="other-name"), "must equal the file name"),
        (lambda r: r["b"].update(lat=r["a"]["lat"], lon=r["a"]["lon"]), "same point"),
        (lambda r: r["observed"].update(packets_sent=3, packets_received=4), "larger than packets_sent"),
        (lambda r: r["observed"].update(packets_sent=8, packets_received=0), "worked must be true"),
        (lambda r: r["observed"].update(worked=False, snr_db=-5), "cannot have RSSI or SNR"),
        (lambda r: r["radio"].update(preset="nope/XX/FAST"), "radio.preset"),
        (lambda r: r.update(date="2023-13-01"), "date"),
        (lambda r: r.update(date="2999-01-01"), "in the future"),
        (lambda r: r.update(comment="copied text"), "Additional properties"),
        (lambda r: r["source"].pop("url"), "'url' is a required property"),
    ],
)
def test_rejects(tmp_path, change, msg):
    assert any(msg in e for e in _broken(tmp_path, change))


@pytest.mark.parametrize("swap", [False, True])
def test_rejects_duplicate_link(tmp_path, swap):
    shutil.copy(DATA / reports.SCHEMA, tmp_path)
    rep = json.loads((DATA / f"{EXAMPLE}.json").read_text())
    (tmp_path / f"{EXAMPLE}.json").write_text(json.dumps(rep))
    dup = json.loads((DATA / f"{EXAMPLE}.json").read_text())
    if swap:
        dup["a"], dup["b"] = dup["b"], dup["a"]
    dup["id"] = f"{EXAMPLE}-copy"
    (tmp_path / f"{EXAMPLE}-copy.json").write_text(json.dumps(dup))
    ok, errs = reports.load(tmp_path)
    assert not ok
    assert any("duplicate link:" in e and EXAMPLE in e and f"{EXAMPLE}-copy" in e for e in errs)


@pytest.mark.parametrize("text", ["{", (DATA / f"{EXAMPLE}.json").read_text().replace("50.21014", "NaN")])
def test_invalid_json(tmp_path, text):
    shutil.copy(DATA / reports.SCHEMA, tmp_path)
    (tmp_path / f"{EXAMPLE}.json").write_text(text)
    assert "invalid JSON" in reports.load(tmp_path)[1][0]


def test_today_date_is_accepted(tmp_path):
    shutil.copy(DATA / reports.SCHEMA, tmp_path)
    rep = json.loads((DATA / f"{EXAMPLE}.json").read_text())
    rep["date"] = date.today().isoformat()
    (tmp_path / f"{EXAMPLE}.json").write_text(json.dumps(rep))
    ok, errs = reports.load(tmp_path)
    assert errs == [] and len(ok) == 1


def test_own_measurement_needs_no_url_and_no_schema_copy(tmp_path):
    rep = json.loads((DATA / f"{EXAMPLE}.json").read_text())
    rep["source"] = {"license": "own-measurement"}
    (tmp_path / f"{EXAMPLE}.json").write_text(json.dumps(rep))
    ok, errs = reports.load(tmp_path / f"{EXAMPLE}.json")
    assert errs == [] and len(ok) == 1
