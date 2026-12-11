import csv
import datetime
from pathlib import Path

from ridgehop import radio

FIELD_DATA = Path(__file__).parents[1] / "docs" / "field-data" / "links.csv"
COLUMNS = (
    "id,date,a_lat,a_lon,a_height_m,b_lat,b_lon,b_height_m,preset,tx_power_dbm,antenna_gain_dbi,"
    "outcome,snr_db,rssi_dbm,hardware,source,license,contributor"
).split(",")
REQUIRED = ["id", "date", "a_lat", "a_lon", "a_height_m", "b_lat", "b_lon", "b_height_m", "preset", "outcome"]
REQUIRED += ["source", "license", "contributor"]


def _rows():
    with FIELD_DATA.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == COLUMNS
        return list(reader)


def test_field_data_rows_are_valid():
    rows = _rows()
    assert len({r["id"] for r in rows}) == len(rows), "duplicate id"
    presets = set(radio.preset_names())
    for r in rows:
        where = f"links.csv row {r['id']!r}"
        assert all(r[c].strip() for c in REQUIRED), f"{where}: missing a required column"
        datetime.date.fromisoformat(r["date"])
        for end in "ab":
            assert -90 <= float(r[f"{end}_lat"]) <= 90, where
            assert -180 <= float(r[f"{end}_lon"]) <= 180, where
            assert 0 < float(r[f"{end}_height_m"]) < 1000, where
        assert r["preset"] in presets, f"{where}: unknown preset {r['preset']}"
        assert r["outcome"] in {"works", "intermittent", "no"}, where
        for c in ("tx_power_dbm", "antenna_gain_dbi", "snr_db", "rssi_dbm"):
            if r[c]:
                float(r[c])
        assert r["contributor"].startswith("@"), where
