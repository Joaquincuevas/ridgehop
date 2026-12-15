"""Field reports: load and check the JSON files in data/field-reports (format in docs/field-reports.md)."""

import json
from datetime import date
from pathlib import Path

import jsonschema

from ridgehop import radio

SCHEMA = "schema.json"
DATASET = Path(__file__).resolve().parent.parent.parent / "data" / "field-reports"


def files(path: str | Path) -> list[Path]:
    p = Path(path)
    if p.is_file():
        return [p]
    if not p.is_dir():
        raise ValueError(f"{p} is not a file or directory")
    return sorted(f for f in p.glob("*.json") if f.name != SCHEMA)


def validator(path: str | Path) -> jsonschema.Draft202012Validator:
    p = Path(path)
    here = (p if p.is_dir() else p.parent) / SCHEMA
    schema = json.loads((here if here.is_file() else DATASET / SCHEMA).read_text(encoding="utf-8"))
    return jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())


def check(rep: dict, name: str, v: jsonschema.Draft202012Validator) -> list[str]:
    """Schema errors first; the cross-field rules only run on a report that matches the schema."""
    errs = [f"{name}: {'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message}" for e in v.iter_errors(rep)]
    if errs:
        return errs
    if rep["id"] != name:
        errs.append(f"{name}: id {rep['id']!r} must equal the file name")
    a, b, o = rep["a"], rep["b"], rep["observed"]
    if (a["lat"], a["lon"]) == (b["lat"], b["lon"]):
        errs.append(f"{name}: a and b are the same point")
    if o.get("packets_received", 0) > o.get("packets_sent", float("inf")):
        errs.append(f"{name}: packets_received is larger than packets_sent")
    if "packets_received" in o and o["worked"] != (o["packets_received"] > 0):
        errs.append(f"{name}: worked must be true exactly when packets_received > 0")
    if not o["worked"] and ("rssi_dbm" in o or "snr_db" in o):
        errs.append(f"{name}: a link that failed cannot have RSSI or SNR")
    try:
        radio.resolve(rep["radio"]["preset"])
    except ValueError as e:
        errs.append(f"{name}: radio.preset: {e}")
    if "date" in rep and rep["date"] > date.today().isoformat():
        errs.append(f"{name}: date {rep['date']} is in the future")
    return errs


def _reject(name: str):
    raise ValueError(f"{name} is not valid JSON")


def load(path: str | Path) -> tuple[list[dict], list[str]]:
    """Valid reports and the error messages for the invalid ones, from a directory or a single file."""
    v = validator(path)
    reps, names, errs = [], [], []
    for f in files(path):
        try:
            rep = json.loads(f.read_text(encoding="utf-8"), parse_constant=_reject)
        except (json.JSONDecodeError, ValueError) as e:
            errs.append(f"{f.stem}: invalid JSON: {e}")
            continue
        found = check(rep, f.stem, v)
        errs += found
        if not found:
            reps.append(rep)
            names.append(f.stem)
    seen: dict[tuple, list[str]] = {}
    for name, rep in zip(names, reps, strict=True):
        a, b = rep["a"], rep["b"]
        points = tuple(sorted(((round(a["lat"], 5), round(a["lon"], 5)), (round(b["lat"], 5), round(b["lon"], 5)))))
        key = (points, rep.get("date"), rep["radio"]["preset"])
        seen.setdefault(key, []).append(name)
    dupes = set()
    for dup in seen.values():
        if len(dup) > 1:
            errs.append(f"duplicate link: {', '.join(dup)}")
            dupes.update(dup)
    if dupes:
        reps = [rep for name, rep in zip(names, reps, strict=True) if name not in dupes]
    return reps, errs
