"""Stable Python library API for ridgehop."""

import numpy as np

from ridgehop import radio as _radio
from ridgehop.coverage import coverage as _coverage
from ridgehop.link import evaluate as _evaluate
from ridgehop.link import link_check as _link_check
from ridgehop.mesh import MAX_BRIDGES, MAX_NODES
from ridgehop.mesh import mesh_check as _mesh_check
from ridgehop.repeater import suggest_repeater as _suggest_repeater

__all__ = ["check_link", "check_mesh", "check_profile", "coverage_map", "suggest_repeater"]


# fmt: off
def check_link(
    a: tuple[float, float], b: tuple[float, float], preset: str | None = None, *,
    freq_mhz: float | None = None, tx_power_dbm: float | None = None,
    antenna_gain_a_dbi: float | None = None, antenna_gain_b_dbi: float | None = None,
    cable_loss_db: float | None = None, sensitivity_dbm: float | None = None,
    height_a_m: float = 2.0, height_b_m: float = 2.0, samples: int | None = None, clutter: bool = False,
) -> dict:
    """Evaluate a point-to-point LoRa link over terrain using ITM.

    Args:
        a: Transmitter ``(lat, lon)`` in WGS84 degrees.
        b: Receiver ``(lat, lon)`` in WGS84 degrees.
        preset: Radio preset name (e.g. ``"meshtastic/ANZ/LONG_FAST"``).
        freq_mhz: Carrier frequency override in MHz.
        tx_power_dbm: Transmit power override in dBm.
        antenna_gain_a_dbi: Antenna gain at ``a`` in dBi.
        antenna_gain_b_dbi: Antenna gain at ``b`` in dBi.
        cable_loss_db: Cable/connector loss in dB (0 to 20).
        sensitivity_dbm: Receiver sensitivity override in dBm (-150 to -100).
        height_a_m: Antenna height at ``a`` in metres.
        height_b_m: Antenna height at ``b`` in metres.
        samples: Terrain profile sample count.
        clutter: Apply the experimental ESA WorldCover terminal clutter loss (off by default).

    Returns:
        Dict with ``verdict``, ``margin_db``, ``itm_loss_db``, ``line_of_sight``, and ``radio``.
    """
    return _link_check(a, b, preset, freq_mhz=freq_mhz, tx_power_dbm=tx_power_dbm,
                       antenna_gain_a_dbi=antenna_gain_a_dbi, antenna_gain_b_dbi=antenna_gain_b_dbi,
                       cable_loss_db=cable_loss_db, sensitivity_dbm=sensitivity_dbm,
                       height_a_m=height_a_m, height_b_m=height_b_m, samples=samples, clutter=clutter)


def check_profile(
    elevation_m: list[float], step_m: float, preset: str | None = None, *,
    height_a_m: float = 2.0, height_b_m: float = 2.0, freq_mhz: float | None = None,
    tx_power_dbm: float | None = None, antenna_gain_a_dbi: float | None = None,
    antenna_gain_b_dbi: float | None = None, cable_loss_db: float | None = None,
    sensitivity_dbm: float | None = None,
) -> dict:
    """Evaluate a LoRa link from an elevation profile you already have, with no terrain download.

    Args:
        elevation_m: Terrain elevation samples in metres, evenly spaced from A to B.
        step_m: Distance between consecutive samples in metres.
        preset: Radio preset name (e.g. ``"meshtastic/ANZ/LONG_FAST"``).
        height_a_m: Antenna height at A in metres.
        height_b_m: Antenna height at B in metres.
        freq_mhz: Carrier frequency override in MHz.
        tx_power_dbm: Transmit power override in dBm.
        antenna_gain_a_dbi: Antenna gain at A in dBi.
        antenna_gain_b_dbi: Antenna gain at B in dBi.
        cable_loss_db: Cable/connector loss in dB (0 to 20).
        sensitivity_dbm: Receiver sensitivity override in dBm (-150 to -100).

    Returns:
        Dict with ``verdict``, ``margin_db``, ``itm_loss_db``, ``distance_km``,
        ``line_of_sight``, ``main_obstruction`` and ``radio``, using the same key
        names as ``check_link()``.
    """
    try:
        z = np.asarray(elevation_m, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("elevation_m must be a list of numbers") from exc
    if z.ndim != 1 or len(z) < 3:
        raise ValueError("elevation_m must contain at least 3 samples")
    if not np.all(np.isfinite(z)):
        raise ValueError("elevation_m values must all be finite")
    if not np.isfinite(step_m) or step_m <= 0:
        raise ValueError("step_m must be a positive number of metres")
    for name, height in (("height_a_m", height_a_m), ("height_b_m", height_b_m)):
        if not 0 <= height <= 3000:
            raise ValueError(f"{name} must be between 0 and 3000 m above ground")
    if cable_loss_db is not None and not 0 <= cable_loss_db <= 20:
        raise ValueError("cable_loss_db must be between 0 and 20 dB")
    if sensitivity_dbm is not None and not -150 <= sensitivity_dbm <= -100:
        raise ValueError("sensitivity_dbm must be between -150 and -100 dBm")
    r = _radio.resolve(preset, freq_mhz=freq_mhz, tx_power_dbm=tx_power_dbm,
                       antenna_gain_a_dbi=antenna_gain_a_dbi, antenna_gain_b_dbi=antenna_gain_b_dbi,
                       sensitivity_dbm_override=sensitivity_dbm, cable_loss_db=cable_loss_db)
    e = _evaluate({"elevation_m": z, "step_m": step_m}, r, height_a_m, height_b_m)
    return {
        "verdict": e["verdict"],
        "margin_db": e["margin_db"],
        "itm_loss_db": e["loss"]["loss_db"],
        "distance_km": (len(z) - 1) * step_m / 1000,
        "line_of_sight": e["line_of_sight"],
        "main_obstruction": e["main_obstruction"],
        "radio": {k: v for k, v in r.items() if k != "warnings"},
        "warnings": r["warnings"],
    }


def suggest_repeater(
    a: tuple[float, float], b: tuple[float, float], preset: str | None = None, *,
    search_radius_km: float | None = None, height_a_m: float = 2.0, height_b_m: float = 2.0,
    repeater_height_m: float = 5.0, max_results: int = 5, max_repeaters: int = 1,
    candidates: list[dict] | None = None,
) -> dict:
    """Rank repeater sites (or a multi-hop relay chain) between ``a`` and ``b``.

    Args:
        a: First endpoint ``(lat, lon)`` in WGS84 degrees.
        b: Second endpoint ``(lat, lon)`` in WGS84 degrees.
        preset: Radio preset name.
        search_radius_km: Search distance from the A-B path in km (0.5 to 50).
        height_a_m: Antenna height at ``a`` in metres.
        height_b_m: Antenna height at ``b`` in metres.
        repeater_height_m: Repeater mast height in metres.
        max_results: Maximum single-repeater candidates (1 to 20).
        max_repeaters: Maximum relay hops (1 for single, 2 to 4 for a chain).
        candidates: Explicit sites to score instead of searching, each ``{lat, lon, height_m, name?}``.

    Returns:
        Dict with ``summary``, ``direct_link``, ranked ``candidates``, and ``chain``.
    """
    return _suggest_repeater(a, b, preset, search_radius_km=search_radius_km, height_a_m=height_a_m,
                             height_b_m=height_b_m, repeater_height_m=repeater_height_m,
                             max_results=max_results, max_repeaters=max_repeaters,
                             candidates=candidates)


def coverage_map(
    point: tuple[float, float], radius_km: float = 10.0, preset: str | None = None, *,
    height_m: float = 2.0, rx_height_m: float = 2.0, radials: int = 120,
    png: bool = False, include_geojson: bool = False, kml: bool = False,
) -> dict:
    """Compute a radial ITM coverage sweep around ``point``.

    Args:
        point: Transmitter ``(lat, lon)`` in WGS84 degrees.
        radius_km: Sweep radius in km (0.5 to 100).
        preset: Radio preset name.
        height_m: Transmitter antenna height in metres.
        rx_height_m: Receiver antenna height in metres.
        radials: Number of radial bearings (8 to 720).
        png: Render a transparent PNG overlay.
        include_geojson: Include GeoJSON inline.
        kml: Export a KML file.

    Returns:
        Dict with ``summary``, per-band ``stats``, ``geojson_path``, and optional exports.
    """
    return _coverage(point, radius_km, preset, height_m=height_m, rx_height_m=rx_height_m,
                     radials=radials, png=png, include_geojson=include_geojson, kml=kml)


def check_mesh(
    nodes: list[dict], preset: str | None = None, *, max_nodes: int = MAX_NODES,
    bridges: bool = True, max_bridges: int = MAX_BRIDGES, repeater_height_m: float = 5.0,
    plan_new: int = 0, explain: bool = False,
) -> dict:
    """Analyse pairwise links, connected groups, and bridging repeaters for a mesh.

    Args:
        nodes: Node dicts with ``lat`` and ``lon`` (optional ``name``, ``height_m``, ``preset``).
        preset: Default radio preset.
        max_nodes: Safety cap on node count.
        bridges: Search for a repeater joining each pair of disconnected groups.
        max_bridges: Maximum disconnected group pairs to bridge.
        repeater_height_m: Mast height in metres for candidate bridging repeaters and planned nodes.
        plan_new: Suggest up to this many new node sites (0 to 10; 0 = no planning).
        explain: Include the reason for each planned site.

    Returns:
        Dict with ``summary``, ``verdict``, ``links``, ``matrix``, ``components``, ``isolated``, ``bridges``
        and, with ``plan_new``, ``plan``.
    """
    return _mesh_check(nodes, preset, max_nodes=max_nodes, bridges=bridges,
                       max_bridges=max_bridges, repeater_height_m=repeater_height_m,
                       plan_new=plan_new, explain=explain)
# fmt: on
