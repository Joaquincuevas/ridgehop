"""Offline checks for the field report validation script."""

import json
import shutil
import sys
from pathlib import Path

import pytest

from ridgehop import reports

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate_reports  # noqa: E402

DATA = ROOT / "data" / "field-reports"
EXAMPLE = "meshtastic-254km-hailstone-west-butte"


@pytest.fixture
def broken_report(tmp_path):
    shutil.copy(DATA / reports.SCHEMA, tmp_path)
    report = json.loads((DATA / f"{EXAMPLE}.json").read_text(encoding="utf-8"))
    report["a"]["lat"] = 91
    (tmp_path / f"{EXAMPLE}.json").write_text(json.dumps(report), encoding="utf-8")
    return tmp_path


def test_default_reports_succeed(capsys):
    valid, errors = reports.load(DATA)
    assert valid
    assert not errors
    assert validate_reports.main([]) == 0
    output = capsys.readouterr()
    assert output.out == f"{len(valid)} valid report(s), 0 error(s)\n"
    assert output.err == ""


def test_invalid_report_returns_failure(broken_report, capsys):
    assert validate_reports.main([str(broken_report)]) == 1
    output = capsys.readouterr()
    assert output.out == "0 valid report(s), 1 error(s)\n"
    assert output.err.startswith("error: ")
    assert "a/lat" in output.err


def test_multiple_paths_accumulate_counts(broken_report, capsys):
    valid, errors = reports.load(DATA)
    assert valid
    assert not errors
    assert validate_reports.main([str(DATA), str(broken_report)]) == 1
    output = capsys.readouterr()
    assert output.out == f"{len(valid)} valid report(s), 1 error(s)\n"
    assert output.err.startswith("error: ")
    assert "a/lat" in output.err
