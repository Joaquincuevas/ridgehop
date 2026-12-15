import subprocess
import sys
from pathlib import Path

from ridgehop import reports

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "tests/data/rangetest.csv"


def run_import(src, out):
    return subprocess.run(
        [
            sys.executable,
            ROOT / "scripts/rangetest_to_reports.py",
            src,
            "--out",
            out,
            "--campaign",
            "hill-test",
            "--preset",
            "meshtastic/US/LONG_FAST",
            "--sender-height",
            "3",
            "--rx-height",
            "1.5",
        ],
        text=True,
        capture_output=True,
    )


def test_range_test(tmp_path):
    out = tmp_path / "reports"
    result = run_import(CSV, out)
    assert result.returncode == 0, result.stderr
    assert "line 8: skipping missing position" in result.stderr
    batch, errors = reports.load(out)
    assert not errors
    first, moved_sender, moved_receiver = batch
    assert first["a"] == {"lat": 45, "lon": -120, "height_m": 3}
    assert first["b"] == {"lat": 45.1, "lon": -120, "height_m": 1.5}
    assert first["radio"] == {"preset": "meshtastic/US/LONG_FAST"}
    assert first["source"] == {"license": "own-measurement"}
    # 10..12, one from a different node, and one on the return visit.
    assert first["observed"] == {
        "worked": True,
        "direction": "a_to_b",
        "packets_received": 4,
        "packets_sent": 5,
        "rssi_dbm": -111,
        "snr_db": -4,
    }
    assert moved_sender["a"]["lat"] == 45.006
    assert moved_sender["observed"]["packets_sent"] == 1
    assert moved_receiver["b"]["lat"] == 45.11
    assert "packets_sent" not in moved_receiver["observed"]


def test_bad_reading_does_not_publish_partial_reports(tmp_path):
    src, out = tmp_path / "bad.csv", tmp_path / "reports"
    src.write_text(CSV.read_text().replace("-107", "nan"))
    result = run_import(src, out)
    assert result.returncode != 0
    assert "line 7: invalid RSSI or SNR" in result.stderr
    assert not out.exists()


def test_receiver_moves_between_packets_from_another_node(tmp_path):
    src, out = tmp_path / "route.csv", tmp_path / "reports"
    header, first, other, back, *_ = CSV.read_text().splitlines()
    away = other.replace("45.1,", "45.11,")
    src.write_text("\n".join([header, first, away, back, away]))
    result = run_import(src, out)
    assert result.returncode == 0, result.stderr
    batch, errors = reports.load(out)
    assert not errors
    assert batch[0]["observed"]["packets_sent"] == 2
    assert batch[1]["observed"]["packets_sent"] == 2


def test_receiver_move_counts_even_without_sender_position(tmp_path):
    src, out = tmp_path / "route.csv", tmp_path / "reports"
    header, first, other, back, *_ = CSV.read_text().splitlines()
    away = other.replace("45.001,-120,45.1,", "0,0,45.11,")
    src.write_text("\n".join([header, first, away, back]))
    result = run_import(src, out)
    assert result.returncode == 0, result.stderr
    assert "line 3: skipping missing position" in result.stderr
    batch, errors = reports.load(out)
    assert not errors
    (home,) = batch
    # The receiver left between seq 10 and 12, so 11 isn't a loss at home.
    assert home["observed"]["packets_sent"] == 2
