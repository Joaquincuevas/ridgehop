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

from ridgehop import export, link, terrain

DEFAULT_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
DEFAULT_TILES_ATTRIBUTION = "© OpenStreetMap contributors"
INSTALL_CMD = "uvx ridgehop"
MAX_PROFILE_POINTS = 240


@functools.lru_cache(maxsize=4)
def _asset(name: str) -> str:
    return (resources.files("ridgehop") / "assets" / name).read_text(encoding="utf-8")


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
        if "lats" in prof and "lons" in prof:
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
    return {"lat": pt[0], "lon": pt[1], "label": html.escape(label), "kind": kind, "popup": _popup(title, rows)}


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
        .replace("__VIEWER_JS__", _asset("viewer.js"))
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
    prof = terrain.profile(a, b, None) if prof is None else prof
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
    los = "yes" if result["line_of_sight"] else f"blocked by {result['main_obstruction']['above_line_m']:.0f} m"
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
    # Default bands are "reachable" and "marginal"; custom ones (bands_db) have other names, best margin first.
    covered = [lo for b, (lo, _) in result["assumptions"]["bands_db"].items() if st[b]["area_km2"] > 0]
    v = link.verdict(max(covered)) if covered else "unreachable"
    rows = {
        "Coords": _coord(point),
        "Antenna": f"{h['site']:g} m (RX {h['receiver']:g} m)",
        **{
            {"reachable": "Reachable", "marginal": "Marginal"}.get(b, b): (
                f"{s['area_km2']:.1f} km² (max {s['max_distance_km']:.1f} km)"
            )
            for b, s in st.items()
        },
    }
    markers = [_mk(point, "TX", "endpoint", "Transmitter site", rows)]
    top = next(iter(st))
    title = f"ridgehop coverage · {st[top]['area_km2']:.1f} km² {top}"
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


def render_repeater(a, b, result: dict, prof: dict | None = None, *, tiles: str | None = None) -> str:
    """Build an interactive HTML map for a suggest_repeater result."""
    h, direct = result["assumptions"]["heights_m"], result["direct_link"]
    prof = terrain.profile(a, b, None) if prof is None else prof
    profile_data, _ = build_profile_data(prof, result["radio"], h["a"], h["b"])
    dist_km = prof["distance_m"] / 1000
    sp_url = export.site_planner_url(a, result["radio"], h["a"], h["b"], dist_km + 1)
    markers = [
        _mk(a, "A", "endpoint", "Point A", {"Coords": _coord(a), "Antenna": f"{h['a']:g} m"}),
        _mk(b, "B", "endpoint", "Point B", {"Coords": _coord(b), "Antenna": f"{h['b']:g} m"}),
    ]
    drows = {"Verdict": direct["verdict"], "Margin": f"{direct['margin_db']:+.1f} dB"}
    links = [_ln(a, b, direct["verdict"], direct["margin_db"], dist_km, True, "Direct A ↔ B", drows)]
    for i, c in enumerate(result["candidates"], 1):
        h1, h2, rp = c["hop_a_to_repeater"], c["hop_repeater_to_b"], (c["lat"], c["lon"])
        crows = {
            "Coords": _coord(rp),
            "Elevation": f"{c['elevation_m']:.0f} m",
            "Weakest hop": f"{c['min_margin_db']:+.1f} dB ({c['verdict']})",
            "A → R / R → B": f"{h1['margin_db']:+.1f} / {h2['margin_db']:+.1f} dB",
        }
        markers.append(_mk(rp, f"R{i}", "repeater", f"Candidate R{i}", crows))
        if i == 1:
            for p0, p1, hop, nm in ((a, rp, h1, "A → R1"), (rp, b, h2, "R1 → B")):
                hrows = {"Verdict": hop["verdict"], "Margin": f"{hop['margin_db']:+.1f} dB"}
                links.append(_ln(p0, p1, hop["verdict"], hop["margin_db"], hop["distance_km"], False, nm, hrows))
    if chain := result.get("chain"):
        pts = [a, *((p["lat"], p["lon"]) for p in chain["repeaters"]), b]
        for k, rp in enumerate(chain["repeaters"], 1):
            markers.append(
                _mk((rp["lat"], rp["lon"]), f"C{k}", "repeater", f"Relay #{k}", {"Elev": f"{rp['elevation_m']:.0f} m"})
            )
        for k, hop in enumerate(chain["hops"]):
            hrows = {"Verdict": hop["verdict"], "Margin": f"{hop['margin_db']:+.1f} dB"}
            links.append(
                _ln(
                    pts[k],
                    pts[k + 1],
                    hop["verdict"],
                    hop["margin_db"],
                    hop["distance_km"],
                    False,
                    f"Hop {k + 1}",
                    hrows,
                )
            )
    best = [c["min_margin_db"] for c in result["candidates"]] + ([chain["min_margin_db"]] if chain else [])
    best_v = link.verdict(max(best)) if best else "unreachable"
    return _build(
        "repeater",
        f"ridgehop repeater · {best_v}",
        result,
        best_v,
        result["radio"],
        sp_url,
        tiles,
        markers=markers,
        links=links,
        profile=profile_data,
    )


def render_mesh(result: dict, *, coverage_fc: dict | None = None, tiles: str | None = None) -> str:
    """Build an interactive HTML map for a mesh_check result, over the polygons of mesh_coverage if given."""
    pos = {nd["name"]: (nd["lat"], nd["lon"]) for nd in result["nodes"]}
    n0 = result["nodes"][0]
    r0 = result["radio"].get(n0.get("preset"), next(iter(result["radio"].values())))
    sp_url = export.site_planner_url((n0["lat"], n0["lon"]), r0, n0["height_m"], 2.0, 25, n0["name"])
    markers = [
        _mk(
            (nd["lat"], nd["lon"]),
            nd["name"],
            "node",
            nd["name"],
            {
                "Coords": _coord((nd["lat"], nd["lon"])),
                "Ant": f"{nd['height_m']:g} m",
                "Status": "isolated" if nd["name"] in result["isolated"] else "connected",
            },
        )
        for nd in result["nodes"]
    ]
    for b in result["bridges"]:
        if rp := b["repeater"]:
            rrows = {
                "Elevation": f"{rp['elevation_m']:.0f} m",
                "Weakest hop": f"{rp['min_margin_db']:+.1f} dB ({rp['verdict']})",
            }
            markers.append(
                _mk((rp["lat"], rp["lon"]), "R", "repeater", f"Repeater ({b['between'][0]} ↔ {b['between'][1]})", rrows)
            )
    for pl in result.get("plan", []):  # next-node suggestions from mesh_check(plan_new=...)
        prows = {
            "Coords": _coord((pl["lat"], pl["lon"])),
            "Elevation": f"{pl['elevation_m']:.0f} m",
            "Reaches": ", ".join(pl["connects_nodes"]) or "none",
            "Weakest link": f"{pl['weakest_link_db']:+.1f} dB ({pl['verdict']})",
        }
        if pl.get("reason"):
            prows["Why"] = pl["reason"]
        markers.append(
            _mk((pl["lat"], pl["lon"]), f"N{pl['rank']}", "repeater", f"Suggested node #{pl['rank']}", prows)
        )
    links = [
        _ln(
            pos[lk["a"]],
            pos[lk["b"]],
            lk["verdict"],
            lk["margin_db"],
            lk["distance_km"],
            lk["verdict"] in ("unreachable", "incompatible"),
            f"{lk['a']} ↔ {lk['b']}",
            {"Verdict": lk["verdict"], "Margin": "n/a" if lk["margin_db"] is None else f"{lk['margin_db']:+.1f} dB"},
        )
        for lk in result["links"]
    ]
    layers: dict = {"markers": markers, "links": links}
    if coverage_fc:
        feats = []
        for f in coverage_fc["features"]:
            p = f["properties"]
            rows = {"Best node": p["best_node"], "Band": p["band"], "Area": f"{p['area_km2']:.1f} km²"}
            feats.append({**f, "properties": {"band": p["band"], "popup": _popup("Mesh coverage", rows)}})
        layers["coverage"] = {**coverage_fc, "features": feats}
    title = f"ridgehop mesh · {len(result['nodes'])} nodes ({result['verdict']})"
    return _build("mesh", title, result, result["verdict"], r0, sp_url, tiles, **layers)
