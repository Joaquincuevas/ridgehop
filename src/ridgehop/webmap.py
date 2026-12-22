"""What the browser web map (docs/site/playground/) runs through Pyodide.

The page samples terrain itself (the browser cannot read the Copernicus bucket, see
docs/decisions.md D7), so it asks ``plan()`` where to sample and hands the elevations to
``check()``, which runs the same model as ``ridgehop check``.
"""

from __future__ import annotations

from ridgehop import _api, link, terrain, viewer

MAX_DISTANCE_KM = 2000.0  # ITM's distance range; longer paths are outside the model


def _point(p) -> tuple[float, float]:
    lat, lon = float(p[0]), float(p[1])
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("coordinates out of range")
    return lat, lon


def plan(a, b) -> dict:
    """The points the web map must sample, the same ones ``terrain.profile()`` uses."""
    pa, pb = _point(a), _point(b)
    pts = terrain.sample_points(pa, pb)
    if pts["distance_m"] / 1000 > MAX_DISTANCE_KM:
        raise ValueError(f"the link is longer than {MAX_DISTANCE_KM:.0f} km, outside ITM's range")
    return {
        "lats": [float(v) for v in pts["lats"]],
        "lons": [float(v) for v in pts["lons"]],
        "distance_m": float(pts["distance_m"]),
        "step_m": float(pts["step_m"]),
    }


def command(a, b, preset: str, height_a_m: float, height_b_m: float) -> str:
    """The ``ridgehop check`` command that repeats this check with GLO-30 terrain."""
    pa, pb = _point(a), _point(b)
    return (
        f"uvx ridgehop check {pa[0]:.5f},{pa[1]:.5f} {pb[0]:.5f},{pb[1]:.5f} "
        f"--preset {preset} --height-a {height_a_m:g} --height-b {height_b_m:g}"
    )


def check(
    a,
    b,
    elevation_m: list[float],
    step_m: float,
    preset: str,
    height_a_m: float = 2.0,
    height_b_m: float = 2.0,
    lats: list[float] | None = None,
    lons: list[float] | None = None,
) -> dict:
    """``check_profile()`` plus what the page draws: the chart series and the main obstruction."""
    r = _api.check_profile(elevation_m, step_m, preset, height_a_m=height_a_m, height_b_m=height_b_m)
    main = r["main_obstruction"]
    fresnel_clear = bool(r["line_of_sight"] and main["fresnel_clearance_ratio"] >= link.FRESNEL_OK)
    warnings = list(r["warnings"])
    if w := link.endpoint_obstruction_warning(
        {"fresnel_clear": fresnel_clear, "main_obstruction": main}, r["distance_km"]
    ):
        warnings.append(w)
    prof = {"elevation_m": elevation_m, "step_m": step_m}
    if lats is not None and lons is not None:
        prof.update(lats=lats, lons=lons)
    obs = None if fresnel_clear else main
    chart, obs_pos = viewer.build_profile_data(prof, r["radio"], height_a_m, height_b_m, obs)
    return {
        "verdict": r["verdict"],
        "margin_db": float(r["margin_db"]),
        "itm_loss_db": float(r["itm_loss_db"]),
        "distance_km": float(r["distance_km"]),
        "line_of_sight": bool(r["line_of_sight"]),
        "fresnel_clear": fresnel_clear,
        "main_obstruction": main,
        "obstruction_at": list(obs_pos) if obs_pos else None,
        "elevation_a_m": float(elevation_m[0]),
        "elevation_b_m": float(elevation_m[-1]),
        "radio": r["radio"],
        "warnings": warnings,
        "profile": chart,
        "command": command(a, b, preset, height_a_m, height_b_m),
    }
