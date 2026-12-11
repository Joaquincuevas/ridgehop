"""Self-contained interactive HTML map viewer for check, repeater, coverage and mesh results."""

from __future__ import annotations

import functools
import hashlib
import html
import json
import os
from importlib import resources
from pathlib import Path

import numpy as np

from ridgehop import link, terrain

DEFAULT_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
DEFAULT_TILES_ATTRIBUTION = "© OpenStreetMap contributors"
INSTALL_CMD = "uvx ridgehop"
MAX_PROFILE_POINTS = 240


@functools.lru_cache(maxsize=4)
def _asset(name: str) -> str:
    return resources.files("ridgehop").joinpath("assets", name).read_text(encoding="utf-8")


def tile_config(tiles: str | None = None) -> dict[str, str]:
    """Resolve tile URL template and attribution from argument or RIDGEHOP_TILES."""
    url = (os.environ.get("RIDGEHOP_TILES", DEFAULT_TILES) if tiles is None else tiles).strip()
    if not url:
        return {"url": "", "attribution": ""}
    default_attr = DEFAULT_TILES_ATTRIBUTION if "openstreetmap.org" in url else "Map tiles"
    return {"url": url, "attribution": os.environ.get("RIDGEHOP_TILES_ATTRIBUTION", default_attr)}


def default_html_path(kind: str, key: str) -> Path:
    """Deterministic path under ~/.cache/ridgehop/maps/ for an HTML map."""
    folder = terrain.cache_dir() / "maps"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{kind}_{hashlib.sha256(key.encode('utf-8')).hexdigest()[:12]}.html"


def build_profile_data(
    prof: dict, r: dict, height_a_m: float, height_b_m: float, main_obstruction: dict | None = None
) -> tuple[dict, tuple[float, float] | None]:
    """Compact elevation, LOS, Earth bulge and 1st Fresnel radius series for the SVG chart."""
    z, step = np.asarray(prof["elevation_m"], dtype=float), float(prof["step_m"])
    n = len(z)
    d = np.arange(n) * step
    total = float(d[-1])
    line = (z[0] + height_a_m) + ((z[-1] + height_b_m) - (z[0] + height_a_m)) * d / total
    bulge = d * (total - d) / (2 * link.K_FACTOR * terrain.EARTH_RADIUS_M)
    r1 = np.sqrt(np.maximum((link.C_M_S / (r["frequency_mhz"] * 1e6)) * d * (total - d) / total, 0.0))
    idx = np.unique(np.round(np.linspace(0, n - 1, min(n, MAX_PROFILE_POINTS))).astype(int))
    obs_pos = None
    if main_obstruction is not None:
        oi = int(np.clip(round(main_obstruction["distance_km"] * 1000 / step), 0, n - 1))
        idx = np.unique(np.append(idx, oi))
        obs_pos = (float(prof["lats"][oi]), float(prof["lons"][oi]))
    return {
        "distance_km": round(total / 1000, 3),
        "d_km": [round(float(d[i] / 1000), 3) for i in idx],
        "terrain_m": [round(float(z[i]), 1) for i in idx],
        "bulge_m": [round(float(bulge[i]), 1) for i in idx],
        "line_m": [round(float(line[i]), 1) for i in idx],
        "fresnel_m": [round(float(r1[i]), 1) for i in idx],
        "obstruction": main_obstruction,
    }, obs_pos


def _popup(title: str, rows: dict[str, str]) -> str:
    body = "".join(f"<tr><th>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>" for k, v in rows.items())
    return f"<div class='rh-pop'><strong>{html.escape(title)}</strong><table>{body}</table></div>"


def _mk(pt, label: str, kind: str, title: str, rows: dict[str, str]) -> dict:
    return {"lat": pt[0], "lon": pt[1], "label": label, "kind": kind, "popup": _popup(title, rows)}


def _ln(a, b, verdict: str, margin, dist, dashed: bool, title: str, rows: dict[str, str]) -> dict:
    return {
        "coords": [[a[0], a[1]], [b[0], b[1]]],
        "verdict": verdict,
        "margin_db": None if margin is None else round(margin, 1),
        "distance_km": None if dist is None else round(dist, 2),
        "dashed": dashed,
        "popup": _popup(title, rows),
    }


def _coord(pt) -> str:
    return f"{pt[0]:.5f}, {pt[1]:.5f}"


def _build(kind: str, title: str, result: dict, verdict: str, radio: dict, sp_url: str, tiles, **layers) -> str:
    data = {
        "version": "1",
        "kind": kind,
        "title": title,
        "summary": result["summary"],
        "verdict": verdict,
        "radio": radio,
        "site_planner_url": sp_url,
        "tiles": tile_config(tiles),
        "markers": layers.get("markers", []),
        "links": layers.get("links", []),
        "coverage": layers.get("coverage"),
        "profile": layers.get("profile"),
        "attribution": {"terrain": result["attribution"], "model": "ITM (Longley-Rice / itmlogic)"},
        "install_cmd": INSTALL_CMD,
    }
    return render_html(data)


def render_html(data: dict) -> str:
    """Render a self-contained HTML map document with embedded Leaflet and JSON payload."""
    encoded = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    return (
        _asset("viewer.html")
        .replace("__TITLE__", html.escape(data.get("title", "ridgehop map")))
        .replace("__LEAFLET_CSS__", _asset("leaflet.min.css"))
        .replace("__LEAFLET_JS__", _asset("leaflet.min.js"))
        .replace("__DATA_JSON__", encoded)
    )


def write_html(document: str, path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(document, encoding="utf-8")
    return out


def render_check(a, b, result: dict, prof: dict | None = None, *, tiles: str | None = None) -> str:
    """Build an interactive HTML map for a link_check result."""
    h = result["assumptions"]["heights_m"]
    prof = terrain.profile(a, b) if prof is None else prof
    obs = result["main_obstruction"] if not result["fresnel_clear"] else None
    profile_data, obs_pos = build_profile_data(prof, result["radio"], h["a"], h["b"], obs)
    markers = [
        _mk(
            a,
            "A",
            "endpoint",
            "Point A",
            {"Coords": _coord(a), "Elev": f"{result['elevation_a_m']:.0f} m", "Ant": f"{h['a']:g} m"},
        ),
        _mk(
            b,
            "B",
            "endpoint",
            "Point B",
            {"Coords": _coord(b), "Elev": f"{result['elevation_b_m']:.0f} m", "Ant": f"{h['b']:g} m"},
        ),
    ]
    if obs and obs_pos:
        rows = {
            "Dist": f"{obs['distance_km']:.2f} km",
            "Terrain": f"{obs['terrain_m']:.0f} m",
            "Above LOS": f"{obs['above_line_m']:+.0f} m",
            "Fresnel": f"{obs['fresnel_clearance_ratio']:.0%}",
        }
        markers.append(_mk(obs_pos, "!", "obstruction", "Main obstruction", rows))
    los = "yes" if result["line_of_sight"] else f"blocked by {obs['above_line_m']:.0f} m"
    lrows = {
        "Verdict": result["verdict"],
        "Margin": f"{result['margin_db']:+.1f} dB",
        "Distance": f"{result['distance_km']:.2f} km",
        "ITM loss": f"{result['itm_loss_db']:.1f} dB ({result['propagation_mode']})",
        "Line of sight": los,
    }
    links = [
        _ln(
            a,
            b,
            result["verdict"],
            result["margin_db"],
            result["distance_km"],
            not result["line_of_sight"],
            "Link A ↔ B",
            lrows,
        )
    ]
    title = f"ridgehop link check · {result['verdict']} ({result['margin_db']:+.1f} dB)"
    sp_url = result.get("site_planner_url", "")
    return _build(
        "check",
        title,
        result,
        result["verdict"],
        result["radio"],
        sp_url,
        tiles,
        markers=markers,
        links=links,
        profile=profile_data,
    )


def render_coverage(point, result: dict, geojson: dict | None = None, *, tiles: str | None = None) -> str:
    """Build an interactive HTML map for a coverage result."""
    fc = geojson or result.get("geojson") or json.loads(Path(result["geojson_path"]).read_text(encoding="utf-8"))
    st, h = result["stats"], result["assumptions"]["heights_m"]
    v = (
        "reachable"
        if st["reachable"]["area_km2"] > 0
        else ("marginal" if st["marginal"]["area_km2"] > 0 else "unreachable")
    )
    rows = {
        "Coords": _coord(point),
        "Antenna": f"{h['site']:g} m (RX {h['receiver']:g} m)",
        "Reachable": f"{st['reachable']['area_km2']:.1f} km² (max {st['reachable']['max_distance_km']:.1f} km)",
        "Marginal": f"{st['marginal']['area_km2']:.1f} km² (max {st['marginal']['max_distance_km']:.1f} km)",
    }
    markers = [_mk(point, "TX", "endpoint", "Transmitter site", rows)]
    title = f"ridgehop coverage · {st['reachable']['area_km2']:.1f} km² reachable"
    return _build(
        "coverage",
        title,
        result,
        v,
        result["radio"],
        result.get("site_planner_url", ""),
        tiles,
        markers=markers,
        coverage=fc,
    )
