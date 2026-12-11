"""Offline tests for scripts/build_atlas.py."""

import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_atlas  # noqa: E402

SAMPLE_RUN = {
    "verdict": "unreachable",
    "margin_db": -20.1,
    "summary": "unreachable: margin -20.1 dB (terrain blocks the line by 157 m at 8.95 km from A).",
    "distance_km": 12.1,
    "bearing_a_to_b_deg": 45.4,
    "bearing_b_to_a_deg": 225.4,
    "elevation_a_m": 610.3,
    "elevation_b_m": 841.5,
    "itm_loss_db": 175.2,
    "free_space_loss_db": 113.4,
    "received_power_dbm": -151.2,
    "line_of_sight": False,
    "fresnel_min_clearance_ratio": -5.7,
    "main_obstruction": {"distance_km": 8.95, "terrain_m": 938.5, "above_line_m": 156.9},
    "obstructions": [{"distance_km": 8.95, "terrain_m": 938.5, "above_line_m": 156.9}],
    "radio": {
        "preset": "meshtastic/ANZ/LONG_FAST",
        "frequency_mhz": 921.5,
        "tx_power_dbm": 22,
        "sensitivity_dbm": -131.0,
    },
    "site_planner_url": "https://site.meshtastic.org/?lat=-33.4261&lon=-70.6106",
}
SAMPLE_CASE = {
    "slug": "cl-sample",
    "name": "Providencia to Lo Barnechea",
    "region": "CL",
    "a": [-33.4261, -70.6106],
    "b": [-33.3497, -70.5178],
    "preset": "meshtastic/ANZ/LONG_FAST",
    "source": "OpenStreetMap coordinates",
    "reality": "untested",
}


def test_cli_command_formats_overrides():
    cmd = build_atlas.cli_command({**SAMPLE_CASE, "height_a_m": 10.0, "freq_mhz": 868.0})
    assert cmd == (
        "ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 "
        "--preset meshtastic/ANZ/LONG_FAST --height-a 10 --freq 868 --json"
    )


def test_build_atlas_generates_pages_assets_and_indices(tmp_path: Path):
    cases_yaml, runs_dir, site_dir = tmp_path / "cases.yaml", tmp_path / "runs", tmp_path / "site"
    cases_yaml.write_text(yaml.safe_dump({"cases": [SAMPLE_CASE]}), encoding="utf-8")
    runs_dir.mkdir()
    (runs_dir / "cl-sample.json").write_text(json.dumps(SAMPLE_RUN), encoding="utf-8")
    assert build_atlas.build_atlas(cases_yaml, runs_dir, site_dir) == 1
    page = (site_dir / "atlas/cl-sample.md").read_text(encoding="utf-8")
    assert "# Will it reach? Providencia to Lo Barnechea" in page and "UNREACHABLE (-20.1 dB)" in page
    assert (site_dir / "atlas/assets/cl-sample.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert (site_dir / "atlas/assets/cl-sample.json").exists()
    assert not build_atlas._run_matches_case({**SAMPLE_CASE, "preset": "meshtastic/US/LONG_FAST"}, SAMPLE_RUN)
    geojson = json.loads((site_dir / "atlas/assets/cl-sample.geojson").read_text(encoding="utf-8"))
    assert geojson["features"][0]["properties"]["verdict"] == "unreachable"
    for p in ("atlas/index.md", "es/atlas/index.md", "pt-BR/atlas/index.md"):
        assert "Providencia to Lo Barnechea" in (site_dir / p).read_text(encoding="utf-8")


def test_build_atlas_handles_empty_yaml(tmp_path: Path):
    cases_yaml, site_dir = tmp_path / "cases.yaml", tmp_path / "site"
    cases_yaml.write_text("cases: []\n", encoding="utf-8")
    assert build_atlas.build_atlas(cases_yaml, tmp_path / "runs", site_dir) == 0
    assert all((site_dir / p).exists() for p in ("atlas/index.md", "es/atlas/index.md", "pt-BR/atlas/index.md"))
