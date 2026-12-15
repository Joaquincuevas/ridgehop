"""Write field reports from the Funchal LoRa campaign (Azevedo & Mendonça, Universidade da Madeira, CC BY 4.0).

Download DataSet.rar from https://doi.org/10.17632/79vh7wnwhg.2, extract it and run:

    uv run python scripts/import_funchal.py path/to/DataSet

For each gateway it takes the uplink locations at the 10th, 30th, 50th, 70th and 90th percentile of distance, so the
sample is fixed by rule and not picked by hand. Facts come from the dataset's description and CSV files.
"""

import csv
import json
import statistics
import sys
from pathlib import Path

from ridgehop import terrain

OUT = Path(__file__).resolve().parent.parent / "data" / "field-reports"
# Gateway frequency and antenna height above ground, from the dataset's method section.
GATEWAYS = {"A": (868.1, 27), "B": (868.3, 7), "C": (868.5, 20)}
ED_HEIGHT_M = 3
PERCENTILES = (10, 30, 50, 70, 90)
SOURCE = {
    "url": "https://doi.org/10.17632/79vh7wnwhg.2",
    "license": "CC-BY-4.0",
    "attribution": "Joaquim Azevedo and Fábio Mendonça, Universidade da Madeira",
}


def number(v: str) -> float | None:
    return float(v) if v.strip() else None


def report(g: str, row: list[str]) -> dict:
    freq, height = GATEWAYS[g]
    gl, gn, el, en = map(float, row[2:6])
    rssi = [x for x in map(number, row[6:14]) if x is not None]
    snr = [x for x in map(number, row[14:22]) if x is not None]
    d, m, y = row[1][:10].split("/")
    obs = {"worked": bool(rssi), "direction": "both", "packets_sent": 8, "packets_received": len(rssi)}
    if rssi:
        obs |= {"rssi_dbm": statistics.median(rssi), "snr_db": statistics.median(snr)}
    return {
        "id": f"funchal-g{g.lower()}-{row[0]}",
        "date": f"{y}-{m}-{d}",
        "campaign": "funchal-2025",
        "a": {"name": f"Gateway {g}", "lat": gl, "lon": gn, "height_m": height},
        "b": {"name": f"location {row[0]}", "lat": el, "lon": en, "height_m": ED_HEIGHT_M},
        "radio": {
            "preset": "lorawan/AU915/DR0",
            "frequency_mhz": freq,
            "tx_power_dbm": 14,
            "antenna_gain_a_dbi": 1,
            "antenna_gain_b_dbi": 1,
        },
        "observed": obs,
        "source": SOURCE,
        "notes": (
            "SF12, 125 kHz, CR 4/5, 14 dBm, 1 dBi antennas. Each sample is an uplink and the gateway's reply; "
            "both logs have gaps in the same places, so a sample counts only when both arrived. "
            "RSSI and SNR are uplink medians."
        ),
    }


def dump(rep: dict) -> str:
    lines = [f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in rep.items()]
    return "{\n" + ",\n".join(lines) + "\n}\n"


def main(src: str) -> None:
    for g in GATEWAYS:
        rows = list(csv.reader((Path(src) / f"G{g}_Uplink.csv").open(encoding="utf-8")))[1:]
        rows.sort(key=lambda r: terrain.great_circle(tuple(map(float, r[2:4])), tuple(map(float, r[4:6])), 2)[2])
        for p in PERCENTILES:
            rep = report(g, rows[round(p / 100 * (len(rows) - 1))])
            (OUT / f"{rep['id']}.json").write_text(dump(rep), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
