#!/usr/bin/env python3
"""Build reproducible link-atlas pages (Markdown, PNG profile, GeoJSON) from docs/atlas/cases.yaml."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from ridgehop import coverage, link, terrain

ROOT = Path(__file__).resolve().parents[1]
VERDICT_RGBA = {
    "reachable": np.array([24, 152, 80, 255], dtype=np.uint8),
    "marginal": np.array([217, 138, 12, 255], dtype=np.uint8),
    "unreachable": np.array([204, 44, 44, 255], dtype=np.uint8),
}
REGION_NAMES = {
    "CL": ("Chile",) * 3,
    "US": ("US & Canada", "EE. UU. y Canadá", "EUA e Canadá"),
    "EU": ("Europe", "Europa", "Europa"),
    "ANZ": ("Australia & NZ", "Australia y NZ", "Austrália e NZ"),
    "BR": ("Brazil", "Brasil", "Brasil"),
    "IN": ("India", "India", "Índia"),
}
INDEX_COPY = {
    "en": (
        "Link Atlas",
        "Reproducible LoRa and Meshtastic link checks over Copernicus GLO-30 terrain.",
        "Generated from `docs/atlas/cases.yaml` with `ridgehop check` commands, saved JSON runs, PNGs, and GeoJSON.",
        ("Case", "Preset", "Distance", "Margin", "Verdict"),
        "No cases configured yet. Add an entry to `docs/atlas/cases.yaml`.",
        "",
    ),
    "es": (
        "Atlas de enlaces",
        "Evaluaciones reproducibles de enlaces LoRa y Meshtastic sobre terreno Copernicus GLO-30.",
        "Generado desde `docs/atlas/cases.yaml` con comandos `ridgehop check`, JSON guardados, PNG y GeoJSON.",
        ("Caso", "Preset", "Distancia", "Margen", "Veredicto"),
        "Aún no hay casos configurados. Agrega una entrada en `docs/atlas/cases.yaml`.",
        "../",
    ),
    "pt-BR": (
        "Atlas de enlaces",
        "Verificações reproduzíveis de enlaces LoRa e Meshtastic sobre terreno Copernicus GLO-30.",
        "Gerado de `docs/atlas/cases.yaml` com comandos `ridgehop check`, JSON salvos, PNG e GeoJSON.",
        ("Caso", "Preset", "Distância", "Margem", "Veredito"),
        "Nenhum caso configurado ainda. Adicione uma entrada em `docs/atlas/cases.yaml`.",
        "../",
    ),
}
OPT_FLAGS = (
    ("height_a_m", "--height-a", 2.0),
    ("height_b_m", "--height-b", 2.0),
    ("freq_mhz", "--freq", None),
    ("tx_power_dbm", "--power", None),
    ("antenna_gain_a_dbi", "--gain-a", None),
    ("antenna_gain_b_dbi", "--gain-b", None),
)
LINK_KEYS = (
    "freq_mhz",
    "tx_power_dbm",
    "antenna_gain_a_dbi",
    "antenna_gain_b_dbi",
    "cable_loss_db",
    "sensitivity_dbm",
    "height_a_m",
    "height_b_m",
)


def load_cases(yaml_path: Path) -> list[dict[str, Any]]:
    data = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or {}
    return list(data.get("cases") or [])


def cli_command(case: dict[str, Any]) -> str:
    a, b = case["a"], case["b"]
    parts = ["ridgehop", "check", f"{a[0]},{a[1]}", f"{b[0]},{b[1]}", "--preset", case["preset"]]
    for key, flag, default in OPT_FLAGS:
        val = case.get(key)
        if val is not None and val != default:
            parts += [flag, f"{val:g}" if isinstance(val, float) else str(val)]
    return " ".join(parts + ["--json"])


def _run_matches_case(case: dict[str, Any], run: dict[str, Any]) -> bool:
    r, a = run.get("radio", {}), run.get("assumptions", {})
    heights = a.get("heights_m", {})
    if r.get("preset") != case["preset"]:
        return False
    if heights and (
        abs(heights.get("a", 2.0) - case.get("height_a_m", 2.0)) > 1e-6
        or abs(heights.get("b", 2.0) - case.get("height_b_m", 2.0)) > 1e-6
    ):
        return False
    dist_km = terrain.great_circle(tuple(case["a"]), tuple(case["b"]), 2)[2] / 1000.0
    bearing = terrain.bearing_deg(tuple(case["a"]), tuple(case["b"]))
    if (
        abs(float(run.get("distance_km", -1.0)) - dist_km) > 0.2
        or abs(float(run.get("bearing_a_to_b_deg", -999.0)) - bearing) > 0.5
    ):
        return False
    for k, rk in (
        ("freq_mhz", "frequency_mhz"),
        ("tx_power_dbm", "tx_power_dbm"),
        ("sensitivity_dbm", "sensitivity_dbm"),
    ):
        if case.get(k) is not None and abs(float(r.get(rk, 0.0)) - float(case[k])) > 0.05:
            return False
    return True


def resolve_run(case: dict[str, Any], runs_dir: Path, *, refresh: bool = False) -> tuple[dict[str, Any], Path]:
    run_path = runs_dir / f"{case['slug']}.json"
    if run_path.exists() and not refresh:
        cached = json.loads(run_path.read_text(encoding="utf-8"))
        if _run_matches_case(case, cached):
            return cached, run_path
    kwargs = {k: case[k] for k in LINK_KEYS if case.get(k) is not None}
    res = link.link_check(tuple(case["a"]), tuple(case["b"]), case["preset"], **kwargs)
    runs_dir.mkdir(parents=True, exist_ok=True)
    run_path.write_text(json.dumps(res, separators=(",", ":"), default=float) + "\n", encoding="utf-8")
    return res, run_path


def write_geojson(case: dict[str, Any], run: dict[str, Any], path: Path) -> None:
    a, b = case["a"], case["b"]
    props = {k: case[k] for k in ("name", "region", "preset")}
    props |= {
        "verdict": run["verdict"],
        "margin_db": round(run["margin_db"], 2),
        "distance_km": round(run["distance_km"], 2),
    }
    pts = [("Site A", a, run["elevation_a_m"]), ("Site B", b, run["elevation_b_m"])]
    feats = [
        {
            "type": "Feature",
            "properties": props,
            "geometry": {"type": "LineString", "coordinates": [[a[1], a[0]], [b[1], b[0]]]},
        }
    ]
    feats += [
        {
            "type": "Feature",
            "properties": {"name": n, "elevation_m": round(z, 1)},
            "geometry": {"type": "Point", "coordinates": [p[1], p[0]]},
        }
        for n, p, z in pts
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, indent=2) + "\n", encoding="utf-8")


def render_profile_png(run: dict[str, Any], path: Path, width: int = 720, height: int = 260) -> None:
    """Render a deterministic terrain-clearance PNG from a saved link_check result."""
    img = np.full((height, width, 4), [248, 250, 252, 255], dtype=np.uint8)
    pad_x, pad_y = 36, 28
    plot_w, plot_h = width - 2 * pad_x, height - 2 * pad_y
    dist = max(float(run["distance_km"]), 0.01)
    pts = [(0.0, float(run["elevation_a_m"])), (dist, float(run["elevation_b_m"]))]
    for o in run.get("obstructions") or ([run["main_obstruction"]] if run.get("main_obstruction") else []):
        pts.append((float(o["distance_km"]), float(o["terrain_m"])))
    pts.sort(key=lambda p: p[0])

    xs_km, zs = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    z_min, z_max = min(zs.min(), 0.0), max(zs.max() + 40.0, zs.min() + 50.0)

    def to_xy(d_km: float, elev_m: float) -> tuple[int, int]:
        x = int(round(pad_x + (d_km / dist) * (plot_w - 1)))
        y = int(round(pad_y + (1.0 - (elev_m - z_min) / (z_max - z_min)) * (plot_h - 1)))
        return max(pad_x, min(width - pad_x - 1, x)), max(pad_y, min(height - pad_y - 1, y))

    grid_km = np.linspace(0.0, dist, plot_w)
    for i, z_val in enumerate(np.interp(grid_km, xs_km, zs)):
        x = pad_x + i
        _, y = to_xy(float(grid_km[i]), float(z_val))
        img[y : height - pad_y, x] = [203, 213, 225, 255]
        img[max(pad_y, y - 1) : min(height - pad_y, y + 2), x] = [71, 85, 105, 255]

    color = VERDICT_RGBA.get(run["verdict"], VERDICT_RGBA["marginal"])
    heights = run.get("assumptions", {}).get("heights_m", {})
    x0, y0 = to_xy(0.0, float(run["elevation_a_m"]) + float(heights.get("a", 2.0)))
    x1, y1 = to_xy(dist, float(run["elevation_b_m"]) + float(heights.get("b", 2.0)))
    for i in range(plot_w):
        t = i / max(plot_w - 1, 1)
        x, y = int(round(x0 + t * (x1 - x0))), int(round(y0 + t * (y1 - y0)))
        img[max(0, y - 1) : min(height, y + 2), max(0, x - 1) : min(width, x + 2)] = color

    for px, py in ((x0, y0), (x1, y1)):
        img[max(0, py - 4) : min(height, py + 5), max(0, px - 4) : min(width, px + 5)] = [15, 118, 110, 255]
    main = run.get("main_obstruction")
    if main and not run.get("line_of_sight", True):
        ox, oy = to_xy(float(main["distance_km"]), float(main["terrain_m"]))
        img[max(0, oy - 5) : min(height, oy + 6), max(0, ox - 5) : min(width, ox + 6)] = VERDICT_RGBA["unreachable"]

    path.parent.mkdir(parents=True, exist_ok=True)
    coverage._write_png(path, img)


def render_case_md(case: dict[str, Any], run: dict[str, Any], run_rel: str) -> str:
    verdict = run["verdict"]
    admon = {"reachable": "success", "marginal": "warning", "unreachable": "failure"}.get(verdict, "info")
    los = "Yes" if run["line_of_sight"] else f"No (blocked by {run['main_obstruction']['above_line_m']:.0f} m)"
    fresnel = "Blocked" if not run["line_of_sight"] else f"{run['fresnel_min_clearance_ratio']:.0%} clear"
    desc = (
        f"Will {case['preset']} reach across {case['name']}? "
        f"{verdict.title()} ({run['margin_db']:+.1f} dB, {run['distance_km']:.1f} km)."
    )
    src = f"[{case['source']}]({case['source_url']})" if case.get("source_url") else case["source"]
    reality = f"| Field reality | {case['reality']} |\n" if case.get("reality") else ""
    notes = f"\n{case['notes']}\n" if case.get("notes") else ""
    r = run["radio"]
    return (
        f'---\ntitle: "Will it reach? {case["name"]}"\ndescription: "{desc}"\n---\n\n'
        f"# Will it reach? {case['name']}\n\n"
        f'!!! {admon} "Verdict: {verdict.upper()} ({run["margin_db"]:+.1f} dB)"\n    {run["summary"]}\n\n'
        f"## Exact command\n\n```bash\n{cli_command(case)}\n```\n\n"
        f"Saved JSON run: [`{case['slug']}.json`](assets/{case['slug']}.json) (`{run_rel}`)\n\n"
        f"## Measured result\n\n| Metric | Value |\n|---|---|\n"
        f"| Region | `{case['region']}` |\n"
        f"| Preset | `{r['preset']}` ({r['frequency_mhz']:.3f} MHz, {r['tx_power_dbm']:g} dBm) |\n"
        f"| Distance | {run['distance_km']:.2f} km |\n"
        f"| Bearings | A→B {run['bearing_a_to_b_deg']:.1f}°, B→A {run['bearing_b_to_a_deg']:.1f}° |\n"
        f"| Path loss (ITM / free space) | {run['itm_loss_db']:.1f} dB / {run['free_space_loss_db']:.1f} dB |\n"
        f"| Received vs sensitivity | {run['received_power_dbm']:.1f} dBm vs {r['sensitivity_dbm']:.1f} dBm |\n"
        f"| Line of sight / Fresnel | {los} / {fresnel} |\n"
        f"| Site Planner | [Open in Meshtastic Site Planner]({run['site_planner_url']}) |\n{reality}"
        f"\n## Profile and map data\n\n"
        f"![Clearance summary (endpoints and obstructions) for {case['name']}](assets/{case['slug']}.png)\n\n"
        f"Download GeoJSON: [`{case['slug']}.geojson`](assets/{case['slug']}.geojson)\n{notes}\n"
        f"## Source and honesty notes\n\n"
        f"- **Source:** {src}\n"
        f"- **Terrain:** Copernicus GLO-30 (30 m DSM); buildings, foliage, and interference are not modeled.\n"
        f"- **Threshold:** 10 dB `reachable` is a rule of thumb, not a field calibration.\n"
        f"- **Coordinates:** short-antenna ITM is sensitive to endpoint placement; confirm with a range test.\n"
    )


def render_index_md(lang: str, entries: list[tuple[dict[str, Any], dict[str, Any]]]) -> str:
    title, desc, intro, headers, empty_msg, rel = INDEX_COPY[lang]
    lang_idx = {"en": 0, "es": 1, "pt-BR": 2}[lang]
    lines = [f'---\ntitle: "{title}"\ndescription: "{desc}"\n---\n', f"# {title}\n", f"{intro}\n"]
    if not entries:
        return "\n".join(lines + [f"{empty_msg}\n"])
    by_region: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {}
    for case, run in entries:
        by_region.setdefault(case["region"], []).append((case, run))
    for region, group in by_region.items():
        rlabel = REGION_NAMES.get(region, (region, region, region))[lang_idx]
        lines += [f"## {rlabel} (`{region}`)\n", f"| {' | '.join(headers)} |", "|---|---|---|---|---|"]
        for case, run in group:
            target = f"{rel}../atlas/{case['slug']}.md" if rel else f"{case['slug']}.md"
            lines.append(
                f"| [{case['name']}]({target}) | `{case['preset']}` | "
                f"{run['distance_km']:.1f} km | {run['margin_db']:+.1f} dB | **{run['verdict']}** |"
            )
        lines.append("")
    return "\n".join(lines)


def build_atlas(cases_yaml: Path, runs_dir: Path, site_dir: Path, *, refresh: bool = False) -> int:
    atlas_dir, assets_dir = site_dir / "atlas", site_dir / "atlas" / "assets"
    atlas_dir.mkdir(parents=True, exist_ok=True)
    entries: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for case in load_cases(cases_yaml):
        run, run_path = resolve_run(case, runs_dir, refresh=refresh)
        run_rel = run_path.relative_to(ROOT).as_posix() if run_path.is_relative_to(ROOT) else run_path.as_posix()
        render_profile_png(run, assets_dir / f"{case['slug']}.png")
        write_geojson(case, run, assets_dir / f"{case['slug']}.geojson")
        (assets_dir / f"{case['slug']}.json").write_text(
            json.dumps(run, indent=2, default=float) + "\n", encoding="utf-8"
        )
        (atlas_dir / f"{case['slug']}.md").write_text(render_case_md(case, run, run_rel), encoding="utf-8")
        entries.append((case, run))
    for lang, out in (
        ("en", atlas_dir / "index.md"),
        ("es", site_dir / "es/atlas/index.md"),
        ("pt-BR", site_dir / "pt-BR/atlas/index.md"),
    ):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_index_md(lang, entries), encoding="utf-8")
    return len(entries)


def main() -> None:
    p = argparse.ArgumentParser(description="Generate ridgehop link-atlas pages from YAML.")
    p.add_argument("--cases", type=Path, default=ROOT / "docs/atlas/cases.yaml")
    p.add_argument("--runs-dir", type=Path, default=ROOT / "docs/launch/runs/atlas")
    p.add_argument("--site-dir", type=Path, default=ROOT / "docs/site")
    p.add_argument("--refresh", action="store_true", help="Recompute all runs instead of reusing saved JSON.")
    args = p.parse_args()
    print(f"Built {build_atlas(args.cases, args.runs_dir, args.site_dir, refresh=args.refresh)} atlas page(s)")


if __name__ == "__main__":
    main()
