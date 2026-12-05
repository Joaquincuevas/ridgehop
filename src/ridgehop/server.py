"""ridgehop MCP server (stdio)."""

import logging
import sys
from typing import Annotated, Any

import numpy as np
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

from ridgehop import coverage as cov
from ridgehop import link, radio, repeater, terrain

mcp = MCPServer(
    "ridgehop",
    instructions=(
        "LoRa / Meshtastic link planning over real terrain (Copernicus GLO-30) with the ITM / Longley-Rice model. "
        "Use link_check to know whether a radio reaches from A to B, suggest_repeater when it doesn't, and coverage "
        "for the area a node covers. Never estimate radio range from memory."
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
        f"Default: {radio.DEFAULT_PRESET}."
    ),
]
Height = Annotated[float, Field(ge=0, le=3000, description="Antenna height above ground (m)")]


def _tool_errors(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ValueError as e:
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
    return {
        "distance_km": p["distance_m"] / 1000,
        "step_m": p["step_m"],
        "elevations_m": [round(float(v), 1) for v in z],
        "highest_point": {
            "distance_km": i * p["step_m"] / 1000,
            "elevation_m": float(z[i]),
            "lat": float(p["lats"][i]),
            "lon": float(p["lons"][i]),
        },
        "attribution": terrain.ATTRIBUTION,
    }


@mcp.tool()
def link_check(
    a: Point,
    b: Point,
    preset: Preset = None,
    freq_mhz: Annotated[float | None, Field(description="Override the preset frequency (MHz)")] = None,
    tx_power_dbm: Annotated[float | None, Field(description="Override the preset TX power (dBm)")] = None,
    antenna_gain_a_dbi: Annotated[float | None, Field(description="Antenna gain at A (dBi); default 2")] = None,
    antenna_gain_b_dbi: Annotated[float | None, Field(description="Antenna gain at B (dBi); default 2")] = None,
    height_a_m: Height = 2.0,
    height_b_m: Height = 2.0,
) -> dict[str, Any]:
    """Will a LoRa radio at A reach B? ITM path loss over real terrain, received power, margin over sensitivity,
    first Fresnel zone clearance, obstructions and a verdict: reachable (margin >= 10 dB), marginal (0-10 dB)
    or unreachable. The preset gives defaults; explicit parameters override them.
    Returns initial bearings in both directions, clockwise from true north."""
    return _tool_errors(
        link.link_check,
        (a.lat, a.lon),
        (b.lat, b.lon),
        preset,
        freq_mhz=freq_mhz,
        tx_power_dbm=tx_power_dbm,
        antenna_gain_a_dbi=antenna_gain_a_dbi,
        antenna_gain_b_dbi=antenna_gain_b_dbi,
        height_a_m=height_a_m,
        height_b_m=height_b_m,
    )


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
) -> dict[str, Any]:
    """When A can't reach B: search high points around the path and return the best repeater sites, ranked by the
    weaker of the two hops (A->repeater, repeater->B), each with its margin and verdict. With max_repeaters > 1 it
    also returns `chain`: the relay chain with the fewest repeaters that closes the link, hop by hop."""
    return _tool_errors(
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
    )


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
) -> dict[str, Any]:
    """Area a node at `point` covers: radial ITM sweep over real terrain. Returns area stats per margin band
    (reachable >= 10 dB, marginal 0-10 dB), farthest reachable distance, a GeoJSON file with one MultiPolygon per
    band and an optional PNG overlay."""
    return _tool_errors(
        cov.coverage,
        (point.lat, point.lon),
        radius_km,
        preset,
        height_m=height_m,
        rx_height_m=rx_height_m,
        radials=radials,
        png=png,
        include_geojson=include_geojson,
    )


def main() -> None:
    import argparse
    from importlib.metadata import version

    parser = argparse.ArgumentParser(
        prog="ridgehop",
        description="LoRa link planning over real terrain using the MCP server.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"ridgehop {version('ridgehop')}",
    )
    parser.parse_args()

    logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="ridgehop: %(message)s")
    mcp.run("stdio")


if __name__ == "__main__":
    main()
