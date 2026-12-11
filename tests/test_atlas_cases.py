"""Offline validation for docs/atlas/cases.yaml and its saved measured runs."""

import json
from pathlib import Path

import yaml

from ridgehop import radio

ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = ROOT / "docs/atlas/cases.yaml"
RUNS_DIR = ROOT / "docs/launch/runs/atlas"
REQUIRED_REGIONS = {"CL", "US", "EU", "ANZ", "BR", "IN"}


def test_atlas_cases_schema_presets_and_runs():
    cases = (yaml.safe_load(CASES_PATH.read_text(encoding="utf-8")) or {}).get("cases") or []
    assert 15 <= len(cases) <= 20
    slugs = [c["slug"] for c in cases]
    assert len(slugs) == len(set(slugs))
    regions = {c["region"] for c in cases}
    assert REQUIRED_REGIONS.issubset(regions)

    for c in cases:
        for field in ("slug", "name", "region", "a", "b", "preset", "source"):
            assert c.get(field), f"missing {field} in {c}"
        assert len(c["a"]) == 2 and len(c["b"]) == 2
        radio.resolve(c["preset"])
        run_path = RUNS_DIR / f"{c['slug']}.json"
        assert run_path.exists(), f"missing saved run for {c['slug']}"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        assert run["verdict"] in {"reachable", "marginal", "unreachable"}
        assert run["radio"]["preset"] == c["preset"]
