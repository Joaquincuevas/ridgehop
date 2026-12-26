"""ridgehop MCP server (stdio and Streamable HTTP)."""

import json
import sys
from typing import Annotated, Any

import numpy as np
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

from ridgehop import coverage as cov
from ridgehop import link, mesh, radio, repeater, terrain, viewer

mcp = MCPServer(
    "ridgehop",
    instructions=(
        "LoRa / Meshtastic link planning over real terrain (Copernicus GLO-30) with the ITM / Longley-Rice model. "
        "Use link_check to know whether a radio reaches from A to B, suggest_repeater when it doesn't, coverage "
        "for the area a node covers and mesh_check to analyse a whole mesh of real nodes. "
        "Use list_presets to find a preset name instead of guessing it. "
        "Never estimate radio range from memory."
    ),
)


class Point(BaseModel):
    lat: float = Field(ge=-90, le=90, description="Latitude in decimal degrees (WGS84)")
    lon: float = Field(ge=-180, le=180, description="Longitude in decimal degrees (WGS84)")


Preset = Annotated[
    str | None,
    Field(
        description="Radio preset, e.g. meshtastic/US/LONG_FAST, meshtastic/EU_868/MEDIUM_FAST, "
        "meshtastic/ANZ/LONG_FAST (Chile, Australia, NZ), lorawan/AU915/DR2, meshcore/firmware_default. "
        f"Default: {radio.DEFAULT_PRESET}. list_presets lists every name."
    ),
]
Height = Annotated[float, Field(ge=0, le=3000, description="Antenna height above ground (m)")]


def _tool_errors(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except (ValueError, terrain.OfflineError) as e:
        raise ToolError(str(e)) from e


@mcp.tool()
def elevation_profile(
    a: Point,
    b: Point,
    samples: Annotated[int, Field(ge=3, le=1000, description="Number of profile points")] = 100,
) -> dict[str, Any]:
    """Terrain profile between A and B: distance, elevations and highest point."""
    p = _tool_errors(terrain.profile, (a.lat, a.lon), (b.lat, b.lon), samples)
    z = p["elevation_m"]
    i = int(np.argmax(z))
    fallback = p.get("terrain_fallback", [])
    out: dict[str, Any] = {
        "distance_km": p["distance_m"] / 1000,
        "step_m": p["step_m"],
        "elevations_m": [round(float(v), 1) for v in z],
        "highest_point": {
            "distance_km": i * p["step_m"] / 1000,
            "elevation_m": float(z[i]),
            "lat": float(p["lats"][i]),
            "lon": float(p["lons"][i]),
        },
        "attribution": terrain.attribution(fallback),
    }
    if fallback:
        out["terrain_fallback"] = fallback
    if fw := terrain.fallback_warning(fallback):
        out["warnings"] = [fw]
    return out


@mcp.tool()
def link_check(
    a: Point,
    b: Point,
    preset: Preset = None,
    freq_mhz: Annotated[float | None, Field(description="Override the preset frequency (MHz)")] = None,
    tx_power_dbm: Annotated[float | None, Field(description="Override the preset TX power (dBm)")] = None,
    antenna_gain_a_dbi: Annotated[float | None, Field(description="Antenna gain at A (dBi); default 2")] = None,
    antenna_gain_b_dbi: Annotated[float | None, Field(description="Antenna gain at B (dBi); default 2")] = None,
    cable_loss_db: Annotated[
        float | None, Field(ge=0, le=20, description="Total cable and connector loss (dB); default 2")
    ] = None,
    sensitivity_dbm: Annotated[
        float | None,
        Field(ge=-150, le=-100, description="Override the receiver sensitivity (dBm); default: from the preset modem"),
    ] = None,
    height_a_m: Height = 2.0,
    height_b_m: Height = 2.0,
    clutter: Annotated[
        bool, Field(description="Experimental: apply ESA WorldCover 10 m terminal clutter loss (off by default)")
    ] = False,
    html: Annotated[bool, Field(description="Write a self-contained interactive HTML map and return html_path")] = True,
    svg: Annotated[
        bool,
        Field(
            description="Also write an SVG terrain profile chart (terrain with Earth bulge, line of sight, 60 % of "
            "the first Fresnel zone, main obstruction) and return svg_path"
        ),
    ] = False,
) -> dict[str, Any]:
    """Will a LoRa radio at A reach B? ITM path loss over real terrain, received power, margin over sensitivity,
    first Fresnel zone clearance, obstructions and a verdict: reachable (margin >= 10 dB), marginal (0-10 dB)
    or unreachable. The preset gives defaults; explicit parameters override them.
    Returns initial bearings in both directions, clockwise from true north."""
    res = _tool_errors(
        link.link_check,
        (a.lat, a.lon),
        (b.lat, b.lon),
        preset,
        freq_mhz=freq_mhz,
        tx_power_dbm=tx_power_dbm,
        antenna_gain_a_dbi=antenna_gain_a_dbi,
        antenna_gain_b_dbi=antenna_gain_b_dbi,
        cable_loss_db=cable_loss_db,
        sensitivity_dbm=sensitivity_dbm,
        height_a_m=height_a_m,
        height_b_m=height_b_m,
        clutter=clutter,
        svg=svg,
    )
    if html:
        key = json.dumps(
            {
                "a": (a.lat, a.lon),
                "b": (b.lat, b.lon),
                "preset": res["radio"]["preset"],
                "freq_mhz": freq_mhz,
                "tx_power_dbm": tx_power_dbm,
                "antenna_gain_a_dbi": antenna_gain_a_dbi,
                "antenna_gain_b_dbi": antenna_gain_b_dbi,
                "cable_loss_db": cable_loss_db,
                "sensitivity_dbm": sensitivity_dbm,
                "height_a_m": height_a_m,
                "height_b_m": height_b_m,
                "clutter": clutter,
            },
            sort_keys=True,
        )
        path = viewer.write_html(
            viewer.render_check((a.lat, a.lon), (b.lat, b.lon), res), viewer.default_html_path("check", key)
        )
        res["html_path"] = str(path)
    return res


class Candidate(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    height_m: float | None = Field(
        None, ge=0, le=3000, description="Site antenna height (m); default repeater_height_m"
    )
    name: str | None = Field(None, description="Optional label echoed back in results")


@mcp.tool()
def suggest_repeater(
    a: Point,
    b: Point,
    preset: Preset = None,
    search_radius_km: Annotated[
        float | None,
        Field(
            ge=0.5,
            le=50,
            description="How far from the A-B path to search (km); default ~half the link length, 2-20 km",
        ),
    ] = None,
    height_a_m: Height = 2.0,
    height_b_m: Height = 2.0,
    repeater_height_m: Height = 5.0,
    max_results: Annotated[int, Field(ge=1, le=20)] = 5,
    max_repeaters: Annotated[
        int,
        Field(
            ge=1,
            le=4,
            description="1 = single repeater. 2-4 also plans a relay chain (fewest repeaters that close the link); "
            "slower, use it for long links such as across a mountain range",
        ),
    ] = 1,
    candidates: Annotated[
        list[Candidate] | None,
        Field(description="Optional known candidate sites with per-site height_m; skips grid search when given"),
    ] = None,
    html: Annotated[bool, Field(description="Write a self-contained interactive HTML map and return html_path")] = True,
) -> dict[str, Any]:
    """When A can't reach B: search high points around the path (or evaluate explicit candidate sites with per-site
    antenna heights) and return the best repeater sites, ranked by the weaker of the two hops (A->repeater,
    repeater->B). With max_repeaters > 1 it also returns `chain`."""
    res = _tool_errors(
        repeater.suggest_repeater,
        (a.lat, a.lon),
        (b.lat, b.lon),
        preset,
        search_radius_km=search_radius_km,
        height_a_m=height_a_m,
        height_b_m=height_b_m,
        repeater_height_m=repeater_height_m,
        max_results=max_results,
        max_repeaters=max_repeaters,
        candidates=[c.model_dump() for c in candidates] if candidates is not None else None,
    )
    if html:
        key = json.dumps(
            {
                "a": (a.lat, a.lon),
                "b": (b.lat, b.lon),
                "preset": res["radio"]["preset"],
                "search_radius_km": search_radius_km,
                "height_a_m": height_a_m,
                "height_b_m": height_b_m,
                "repeater_height_m": repeater_height_m,
                "max_results": max_results,
                "max_repeaters": max_repeaters,
                "candidates": [c.model_dump() for c in candidates] if candidates is not None else None,
            },
            sort_keys=True,
        )
        path = viewer.write_html(
            viewer.render_repeater((a.lat, a.lon), (b.lat, b.lon), res), viewer.default_html_path("repeater", key)
        )
        res["html_path"] = str(path)
    return res


@mcp.tool()
def coverage(
    point: Point,
    radius_km: Annotated[float, Field(ge=0.5, le=100, description="Radius to sweep (km)")] = 10.0,
    preset: Preset = None,
    height_m: Height = 2.0,
    rx_height_m: Height = 2.0,
    radials: Annotated[int, Field(ge=8, le=720, description="Number of radial profiles (120 = every 3 degrees)")] = 120,
    png: Annotated[
        bool, Field(description="Also render a transparent PNG overlay and return its path and bounds")
    ] = False,
    include_geojson: Annotated[
        bool,
        Field(
            description="Return the GeoJSON inline too (it is always written to geojson_path; inline output "
            "can be tens of KB)"
        ),
    ] = False,
    kml: Annotated[bool, Field(description="Also write a KML file (Google Earth) and return kml_path")] = False,
    html: Annotated[bool, Field(description="Write a self-contained interactive HTML map and return html_path")] = True,
    bands_db: Annotated[
        list[float] | None,
        Field(
            description="Custom margin bands: up to 8 thresholds in dB, highest first, each between -200 and 200 "
            "with at most one decimal place. [20, 10, 0, -10] gives "
            "bands >= 20, 10-20, 0-10 and -10-0 dB, named ge_20_db, 10_to_20_db, 0_to_10_db and -10_to_0_db. "
            "Default: reachable (>= 10 dB) and marginal (0-10 dB)"
        ),
    ] = None,
) -> dict[str, Any]:
    """Area a node at `point` covers: radial ITM sweep over real terrain. Returns area stats per margin band
    (reachable >= 10 dB, marginal 0-10 dB, or the custom `bands_db`), farthest reachable distance, a GeoJSON file
    with one MultiPolygon per band and an optional PNG overlay with a legend."""
    res = _tool_errors(
        cov.coverage,
        (point.lat, point.lon),
        radius_km,
        preset,
        height_m=height_m,
        rx_height_m=rx_height_m,
        radials=radials,
        png=png,
        include_geojson=include_geojson,
        kml=kml,
        bands_db=bands_db,
    )
    if html:
        key = json.dumps(
            {
                "point": (point.lat, point.lon),
                "radius_km": radius_km,
                "preset": res["radio"]["preset"],
                "height_m": height_m,
                "rx_height_m": rx_height_m,
                "radials": radials,
                # Only custom bands change the key, so the default map keeps its path.
                **({"bands_db": bands_db} if bands_db is not None else {}),
            },
            sort_keys=True,
        )
        path = viewer.write_html(
            viewer.render_coverage((point.lat, point.lon), res), viewer.default_html_path("coverage", key)
        )
        res["html_path"] = str(path)
    return res


@mcp.tool()
def list_presets(
    filter: Annotated[
        str | None,
        Field(description="Case-insensitive substring of the preset name, e.g. EU_868, LONG_FAST, lorawan/AU915"),
    ] = None,
) -> dict[str, Any]:
    """Radio preset names for the `preset` parameter of the other tools. Without a filter: names only, grouped by
    family (meshtastic, lorawan, meshcore). With a filter: every preset whose name contains it (at most
    100), each with frequency_mhz, bandwidth_khz, spreading_factor and sensitivity_dbm."""
    return _tool_errors(radio.list_presets, filter)


class Node(BaseModel):
    name: str = Field(min_length=1, description="Unique node name")
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    height_m: float | None = Field(None, ge=0, le=3000, description="Antenna height above ground (m); default 2")
    preset: str | None = Field(None, description="This node's preset; default: the mesh preset")


@mcp.tool()
def mesh_check(
    nodes: Annotated[list[Node], Field(min_length=2, max_length=mesh.MAX_NODES)],
    preset: Preset = None,
    find_repeaters: Annotated[
        bool, Field(description="For each pair of disconnected groups, search the best repeater that joins them")
    ] = True,
    plan_new: Annotated[
        int, Field(ge=0, le=mesh.MAX_PLAN_NEW, description="Suggest up to N next-node sites to grow the mesh (0 = off)")
    ] = 0,
    explain: Annotated[bool, Field(description="Include reproducible reasons for each planned site")] = False,
    export: Annotated[
        bool, Field(description="Write GeoJSON, KML and PNG files of the links (coloured by verdict) and return paths")
    ] = False,
    html: Annotated[bool, Field(description="Write a self-contained interactive HTML map and return html_path")] = True,
) -> dict[str, Any]:
    """Analyse a real mesh: the link between every pair of nodes (verdict and margin), the connected groups (links
    with margin >= 0 dB), isolated nodes, the single points of failure (critical_nodes: a node whose loss splits the
    mesh, critical_links: a link whose loss does) and, for each pair of groups that can't talk, the best repeater
    site that joins them. With plan_new > 0, suggests where to place the next nodes to maximise connectivity and
    coverage."""
    res = _tool_errors(
        mesh.mesh_check,
        [n.model_dump() for n in nodes],
        preset,
        bridges=find_repeaters,
        plan_new=plan_new,
        explain=explain,
    )
    if export:
        stem = terrain.cache_dir() / "mesh" / f"mesh_{abs(hash(tuple((n.lat, n.lon) for n in nodes))):x}"
        stem.parent.mkdir(exist_ok=True)
        stem.with_suffix(".geojson").write_text(json.dumps(mesh.to_geojson(res)), encoding="utf-8")
        stem.with_suffix(".kml").write_text(mesh.to_kml(res), encoding="utf-8")
        png = stem.with_suffix(".png")
        res["files"] = {
            "geojson_path": str(stem.with_suffix(".geojson")),
            "kml_path": str(stem.with_suffix(".kml")),
            "png": {"path": str(png), "bounds": mesh.render_png(res, png)},
        }
    if html:
        key = json.dumps(
            {
                "nodes": [n.model_dump() for n in nodes],
                "preset": preset,
                "find_repeaters": find_repeaters,
                "plan_new": plan_new,
                "explain": explain,
            },
            sort_keys=True,
        )
        path = viewer.write_html(viewer.render_mesh(res), viewer.default_html_path("mesh", key))
        res["html_path"] = str(path)
    return res


@mcp.prompt()
def plan_network(sites: str, preset: str = "") -> str:
    """Plan a mesh from a list of sites: turn them into nodes, run mesh_check with plan_new, and explain the result."""
    preset_text = f" with preset {preset.strip()}" if preset.strip() else ""
    return (
        "Plan a LoRa mesh from these sites:\n\n"
        f"{sites.strip()}\n\n"
        "Turn each site into a node with name, lat, lon and height_m (2 m when no height is given), "
        f"then call mesh_check{preset_text} with plan_new=3 so it also suggests where new nodes help most. "
        "Explain which links fail, which connected groups exist, which nodes are isolated, and where the "
        "suggested new nodes go. Report what mesh_check returns; do not estimate radio range yourself."
    )


def main() -> None:
    """Kept for `python -m ridgehop.server`; the CLI (ridgehop.cli) owns argument parsing."""
    from ridgehop import cli

    code = cli.main()
    if code:
        sys.exit(code)


if __name__ == "__main__":
    main()
