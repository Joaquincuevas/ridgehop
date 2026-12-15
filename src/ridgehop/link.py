"""Point-to-point link check: ITM over real terrain, first Fresnel zone clearance and a verdict."""

import numpy as np

from ridgehop import clutter as clutter_mod
from ridgehop import export, itm, radio, terrain

K_FACTOR = 4 / 3  # standard effective Earth radius factor
C_M_S = 299_792_458.0
FRESNEL_OK = 0.6  # usual minimum clearance of the first Fresnel zone
MARGIN_OK_DB = 10.0  # see docs/decisions.md D3
MAX_OBSTRUCTIONS = 5
NEAR_ENDPOINT_M = 100  # an obstruction this close to an antenna is usually a placement problem, not a ridge


def geometry(elev_m, step_m: float, h_a_m: float, h_b_m: float, f_mhz: float) -> dict:
    """Clearance of the A→B line over terrain (k=4/3 Earth bulge) and of the first Fresnel zone."""
    z = np.asarray(elev_m, dtype=float)
    d = np.arange(len(z)) * step_m
    total = d[-1]
    line = (z[0] + h_a_m) + ((z[-1] + h_b_m) - (z[0] + h_a_m)) * d / total
    bulge = d * (total - d) / (2 * K_FACTOR * terrain.EARTH_RADIUS_M)
    clearance = (line - (z + bulge))[1:-1]
    wavelength = C_M_S / (f_mhz * 1e6)
    r1 = np.sqrt(wavelength * d[1:-1] * (total - d[1:-1]) / total)
    ratio = clearance / r1

    def point(i: int) -> dict:
        return {
            "distance_km": float(d[i + 1] / 1000),
            "terrain_m": float(z[i + 1]),
            "above_line_m": float(-clearance[i]),  # > 0: terrain (with bulge) pokes above the A→B line
            "fresnel_clearance_ratio": float(ratio[i]),
            "fresnel_radius_m": float(r1[i]),
        }

    # One obstruction per contiguous stretch that intrudes into 60 % of the first Fresnel zone.
    intruding = ratio < FRESNEL_OK
    edges = np.flatnonzero(np.diff(np.concatenate(([0], intruding.astype(int), [0]))))
    worst = [int(s + np.argmin(ratio[s:e])) for s, e in zip(edges[::2], edges[1::2], strict=True)]
    worst.sort(key=lambda i: ratio[i])

    blocked = bool(clearance.min() <= 0)
    main = int(np.argmin(clearance if blocked else ratio))
    return {
        "line_of_sight": not blocked,
        "fresnel_min_clearance_ratio": float(ratio.min()),
        "fresnel_clear": bool(ratio.min() >= FRESNEL_OK),
        "main_obstruction": point(main),
        "obstructions": [point(i) for i in worst[:MAX_OBSTRUCTIONS]],
    }


def verdict(margin_db: float) -> str:
    if margin_db >= MARGIN_OK_DB:
        return "reachable"
    return "marginal" if margin_db >= 0 else "unreachable"


def margin_db(loss_db: float, r: dict) -> float:
    """Link margin over receiver sensitivity for a resolved radio (see radio.resolve)."""
    rx = r["tx_power_dbm"] + r["antenna_gain_a_dbi"] + r["antenna_gain_b_dbi"] - r["cable_loss_db"] - loss_db
    return rx - r["sensitivity_dbm"]


def evaluate(prof: dict, r: dict, height_a_m: float, height_b_m: float) -> dict:
    """ITM loss, margin and geometry for an already sampled terrain profile."""
    z, step, f = prof["elevation_m"], prof["step_m"], r["frequency_mhz"]
    loss = itm.path_loss(z, step, height_a_m, height_b_m, f)
    margin = margin_db(loss["loss_db"], r)
    return {
        "loss": loss,
        "margin_db": margin,
        "verdict": verdict(margin),
        **geometry(z, step, height_a_m, height_b_m, f),
    }


def endpoint_obstruction_warning(g: dict, total_km: float) -> str | None:
    """Warn when the main obstruction (see geometry) blocks the line or the Fresnel zone right next to A or B."""
    if g["fresnel_clear"]:
        return None
    m = g["main_obstruction"]
    from_a_m = m["distance_km"] * 1000
    from_b_m = (total_km - m["distance_km"]) * 1000
    end, dist_m = ("A", from_a_m) if from_a_m <= from_b_m else ("B", from_b_m)
    if round(dist_m) > NEAR_ENDPOINT_M:
        return None
    h = m["above_line_m"]
    where = (
        f"{h:.0f} m above the antenna line"
        if h > 0
        else f"{-h:.0f} m below the antenna line, inside the first Fresnel zone"
    )
    return f"terrain {dist_m:.0f} m from {end} is {where}; check the coordinates or raise the antenna"


def _check_height(h: float, name: str) -> None:
    if not 0 <= h <= 3000:
        raise ValueError(f"{name} must be between 0 and 3000 m above ground")


def _check_rx_overrides(cable_loss_db: float | None, sensitivity_dbm: float | None) -> None:
    if cable_loss_db is not None and not 0 <= cable_loss_db <= 20:
        raise ValueError("cable_loss_db must be between 0 and 20 dB")
    if sensitivity_dbm is not None and not -150 <= sensitivity_dbm <= -100:
        raise ValueError("sensitivity_dbm must be between -150 and -100 dBm")


def link_check(
    a,
    b,
    preset: str | None = None,
    *,
    freq_mhz: float | None = None,
    tx_power_dbm: float | None = None,
    antenna_gain_a_dbi: float | None = None,
    antenna_gain_b_dbi: float | None = None,
    cable_loss_db: float | None = None,
    sensitivity_dbm: float | None = None,
    height_a_m: float = 2.0,
    height_b_m: float = 2.0,
    samples: int | None = None,
    clutter: bool = False,
    svg: bool = False,
) -> dict:
    _check_height(height_a_m, "height_a_m")
    _check_height(height_b_m, "height_b_m")
    _check_rx_overrides(cable_loss_db, sensitivity_dbm)
    r = radio.resolve(
        preset,
        freq_mhz=freq_mhz,
        tx_power_dbm=tx_power_dbm,
        antenna_gain_a_dbi=antenna_gain_a_dbi,
        antenna_gain_b_dbi=antenna_gain_b_dbi,
        sensitivity_dbm_override=sensitivity_dbm,
        cable_loss_db=cable_loss_db,
    )
    prof = terrain.profile(a, b, samples)
    e = evaluate(prof, r, height_a_m, height_b_m)
    margin = e["margin_db"]
    warnings = list(r["warnings"])
    if w := endpoint_obstruction_warning(e, prof["distance_m"] / 1000):
        warnings.append(w)
    attribution = terrain.ATTRIBUTION
    clutter_info = None
    if clutter:
        ca = clutter_mod.endpoint_clutter(a, r["frequency_mhz"], height_a_m)
        cb = clutter_mod.endpoint_clutter(b, r["frequency_mhz"], height_b_m)
        total_clutter = round(ca["loss_db"] + cb["loss_db"], 2)
        margin -= total_clutter
        clutter_info = {"a": ca, "b": cb, "total_loss_db": total_clutter}
        warnings.append("Experimental ESA WorldCover clutter model enabled; validate with field measurements.")
        attribution = f"{terrain.ATTRIBUTION} {clutter_mod.ATTRIBUTION}"
    v = verdict(margin)
    z = prof["elevation_m"]
    m = e["main_obstruction"]
    if e["line_of_sight"]:
        why = f"clear line of sight; first Fresnel zone {e['fresnel_min_clearance_ratio']:.0%} clear"
    else:
        why = f"terrain blocks the line by {m['above_line_m']:.0f} m at {m['distance_km']:.2f} km from A"
    out = {
        "verdict": v,
        "margin_db": margin,
        "summary": f"{v}: margin {margin:+.1f} dB ({why}).",
        "distance_km": prof["distance_m"] / 1000,
        "bearing_a_to_b_deg": round(terrain.bearing_deg(a, b), 1) % 360,
        "bearing_b_to_a_deg": round(terrain.bearing_deg(b, a), 1) % 360,
        "elevation_a_m": float(z[0]),
        "elevation_b_m": float(z[-1]),
        "itm_loss_db": e["loss"]["loss_db"],
        "free_space_loss_db": e["loss"]["free_space_db"],
        "propagation_mode": e["loss"]["mode"],
        "itm_warning": e["loss"]["warning"],
        "received_power_dbm": margin + r["sensitivity_dbm"],
        "line_of_sight": e["line_of_sight"],
        "fresnel_clear": e["fresnel_clear"],
        "fresnel_min_clearance_ratio": e["fresnel_min_clearance_ratio"],
        "main_obstruction": m,
        "obstructions": e["obstructions"],
        "radio": {k: v for k, v in r.items() if k != "warnings"},
        "warnings": warnings,
        "assumptions": {
            "itm": itm.DEFAULTS,
            "k_factor": K_FACTOR,
            "verdict_thresholds_db": {"reachable": MARGIN_OK_DB, "marginal": 0.0},
            "heights_m": {"a": height_a_m, "b": height_b_m},
            "profile_points": len(z),
        },
        "site_planner_url": export.site_planner_url(a, r, height_a_m, height_b_m, prof["distance_m"] / 1000 + 1),
        "attribution": attribution,
    }
    if clutter_info is not None:
        out["clutter"] = clutter_info
    if svg:
        from ridgehop import chart  # chart -> viewer -> link: imported here to avoid the cycle

        out["svg_path"] = str(chart.write_link_svg(a, b, prof, out))
    return out
