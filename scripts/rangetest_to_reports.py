"""Convert your ESP32 Meshtastic Range Test CSV to field reports (see docs/field-reports.md)."""

import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from ridgehop import evaluate, reports, terrain

Point = tuple[float, float]
REQUIRED = {"from", "sender lat", "sender long", "rx lat", "rx long", "rx snr", "rx rssi"}


def same_site(a: Point, b: Point) -> bool:
    return a == b or terrain.great_circle(a, b, 2)[2] <= evaluate.SAME_SITE_M


def position(row: dict, prefix: str) -> Point:
    lat, lon = float(row[f"{prefix} lat"]), float(row[f"{prefix} long"])
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError(f"invalid {prefix} coordinates")
    return lat, lon


@dataclass
class Link:
    sender: Point
    receiver: Point
    rssi: list[float] = field(default_factory=list)
    snr: list[float] = field(default_factory=list)
    sent: int | None = 0

    def report(self, args: argparse.Namespace, index: int) -> dict:
        obs = {
            "worked": True,
            "direction": "a_to_b",
            "packets_received": len(self.rssi),
            "rssi_dbm": median(self.rssi),
            "snr_db": median(self.snr),
        }
        if self.sent is not None:
            obs["packets_sent"] = self.sent
        return {
            "id": f"{args.campaign}-{index}",
            "campaign": args.campaign,
            "a": {"lat": self.sender[0], "lon": self.sender[1], "height_m": args.sender_height},
            "b": {"lat": self.receiver[0], "lon": self.receiver[1], "height_m": args.rx_height},
            "radio": {"preset": args.preset},
            "observed": obs,
            "source": {"license": "own-measurement"},
            "notes": "Meshtastic Range Test. RSSI and SNR are medians; sent counts span observed sequences per visit.",
        }


def read_links(path: Path) -> list[Link]:
    links: list[Link] = []
    previous: dict[str, tuple[Link, int]] = {}
    receiver_site = None
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f, strict=True)
        missing = REQUIRED.difference(rows.fieldnames or [])
        if missing:
            raise ValueError(f"missing columns: {', '.join(sorted(missing))}")
        for row in rows:
            try:
                if None in row or None in row.values():
                    raise ValueError("wrong number of columns")
                node = row["from"].strip()
                sender, rx = position(row, "sender"), position(row, "rx")
                if (0, 0) in (sender, rx):
                    print(f"line {rows.line_num}: skipping missing position (0, 0)", file=sys.stderr)
                    if rx == (0, 0):
                        previous.clear()
                    else:
                        previous.pop(node, None)
                    continue
                rssi, snr = float(row["rx rssi"]), float(row["rx snr"])
                if not (-160 <= rssi <= 0 and -40 <= snr <= 30):
                    raise ValueError("invalid RSSI or SNR")
            except ValueError as e:
                raise ValueError(f"line {rows.line_num}: {e}") from e

            # The receiver is shared: movement logged by any sender ends all visits.
            if receiver_site is None or not same_site(receiver_site, rx):
                previous.clear()
                receiver_site = rx
            for link in links:
                if same_site(sender, link.sender) and same_site(rx, link.receiver):
                    break
            else:
                link = Link(sender, rx)
                links.append(link)
            link.rssi.append(rssi)
            link.snr.append(snr)

            # Co-located senders share a report, not a sequence counter. Never charge
            # a gap between two different stops to either of them.
            match = re.fullmatch(r"seq (\d+)", row.get("payload", "").strip())
            if not node or not match:
                link.sent = None
                previous.pop(node, None)
                continue
            seq = int(match[1])
            last = previous.get(node)
            delta = seq - last[1] if last and last[0] is link else 1
            if link.sent is not None:
                link.sent = link.sent + delta if delta > 0 else None
            previous[node] = link, seq
    if not links:
        raise ValueError("no packets with positions")
    return links


def convert(args: argparse.Namespace) -> None:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,77}", args.campaign):
        raise ValueError("use 3 to 78 lowercase letters, digits and dashes for the campaign slug")
    if args.out.exists():
        raise ValueError(f"{args.out} already exists; choose a new output directory")
    links = read_links(args.csv)
    # Check the whole batch (including duplicate links) before publishing any files.
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        for i, link in enumerate(links, 1):
            report = link.report(args, i)
            path = Path(tmp) / f"{report['id']}.json"
            path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        _, errors = reports.load(tmp)
        if errors:
            raise ValueError("\n".join(errors))
        Path(tmp).rename(args.out)
    print(f"Wrote {len(links)} report(s) to {args.out}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--out", required=True, type=Path, help="new output directory")
    parser.add_argument("--campaign", required=True, help="unique lowercase slug for this test")
    parser.add_argument("--preset", required=True, help="name from ridgehop presets")
    parser.add_argument("--sender-height", required=True, type=float, help="antenna metres above ground")
    parser.add_argument("--rx-height", required=True, type=float, help="antenna metres above ground")
    try:
        convert(parser.parse_args())
    except (OSError, ValueError, csv.Error) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
