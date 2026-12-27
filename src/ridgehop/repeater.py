"""Repeater site search: high points around the A→B path, ranked by the weaker hop.

With max_repeaters > 1 it also plans a relay chain: a widest-path search (maximise the weakest hop) over a graph of
candidate high points, using the fewest repeaters that close the link.
"""

import math

import numpy as np

from ridgehop import link, radio, terrain

GRID_POINTS = 70  # per side of the search box
MAX_CANDIDATES = 60
MAX_CHAIN_CANDIDATES = 80
MAX_REPEATERS = 4
# Coarser profiles while searching the chain graph; the final chain is re-checked at full resolution.
CHAIN_STEP_M = 90.0
MIN_HOP_M = 200.0


def _to_xy(lat, lon, lat0, lon0):
    """Local equirectangular projection (m) around (lat0, lon0); fine at the scale of a repeater search."""
    k = math.radians(1) * terrain.EARTH_RADIUS_M
    return (np.asarray(lon) - lon0) * k * math.cos(math.radians(lat0)), (np.asarray(lat) - lat0) * k


def _to_latlon(x, y, lat0, lon0):
    k = math.radians(1) * terrain.EARTH_RADIUS_M
    return lat0 + np.asarray(y) / k, lon0 + np.asarray(x) / (k * math.cos(math.radians(lat0)))


def _distance_to_segment(px, py, bx, by):
    """Distance from points to the segment (0,0)→(bx,by)."""
    t = np.clip((px * bx + py * by) / (bx * bx + by * by), 0, 1)
    return np.hypot(px - t * bx, py - t * by)


def _grid_visibility(z_grid: np.ndarray, reach: int = 8) -> np.ndarray:
    """Fraction of 8 compass rays around each grid cell with samples that stay at or below the cell's elevation."""
    h, w = z_grid.shape
    clear = np.zeros((h, w), dtype=float)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
        ray_clear = np.ones((h, w), dtype=bool)
        ray_sampled = np.zeros((h, w), dtype=bool)
        for s in range(1, reach + 1):
            r0, r1 = max(0, -s * dy), min(h, h - s * dy)
            c0, c1 = max(0, -s * dx), min(w, w - s * dx)
            if r0 >= r1 or c0 >= c1:
                break
            src = z_grid[r0:r1, c0:c1]
            dst = z_grid[r0 + s * dy : r1 + s * dy, c0 + s * dx : c1 + s * dx]
            valid = ~np.isnan(src) & ~np.isnan(dst)
            ray_sampled[r0:r1, c0:c1] |= valid
            ray_clear[r0:r1, c0:c1] &= (~valid) | (dst <= src)
        clear += ray_clear & ray_sampled
    return clear / 8.0


def _high_points(
    a, b, radius_m: float, max_candidates: int = MAX_CANDIDATES, skip_sea: bool = False
) -> list[tuple[float, float, float]]:
    """Well-separated high, visible points within radius_m of the A→B segment, nudged to their local summit.

    skip_sea leaves out points with nothing but 0 m around them. The web map can't use it: its terrain also has
    land below sea level at 0 m.
    """
    lat0, lon0 = a
    bx, by = _to_xy(b[0], b[1], lat0, lon0)
    xs = np.linspace(min(0, bx) - radius_m, max(0, bx) + radius_m, GRID_POINTS)
    ys = np.linspace(min(0, by) - radius_m, max(0, by) + radius_m, GRID_POINTS)
    gx, gy = np.meshgrid(xs, ys)
    inside = _distance_to_segment(gx, gy, bx, by) <= radius_m
    lats, lons = _to_latlon(gx[inside], gy[inside], lat0, lon0)
    z = terrain.elevation(lats, lons)
    z_grid = np.full(gx.shape, np.nan)
    z_grid[inside] = z
    vis = _grid_visibility(z_grid)[inside]
    gx, gy = gx[inside], gy[inside]
    z_span = float(z.max() - z.min()) if len(z) else 0.0
    score = ((z - z.min()) / z_span if z_span > 0 else np.zeros_like(z)) + 0.5 * vis

    spacing = max(xs[1] - xs[0], ys[1] - ys[0])
    off = np.linspace(-spacing, spacing, 9)
    ox, oy = (v.ravel() for v in np.meshgrid(off, off))
    if skip_sea:
        # The flat sea counts as fully visible. Drop it here, before it takes the places of points on land.
        zero = np.flatnonzero(z == 0)
        around = terrain.elevation(
            *_to_latlon((gx[zero, None] + ox).ravel(), (gy[zero, None] + oy).ravel(), lat0, lon0)
        ).reshape(len(zero), len(ox))
        score[zero[(around == 0).all(axis=1)]] = -np.inf

    min_sep = max(3 * spacing, 300.0)
    picked: list[int] = []
    for i in np.argsort(-score):  # ponytail: O(n·k) non-max suppression; fine for ~5k grid points
        if np.isneginf(score[i]):
            break
        if np.hypot(gx[i], gy[i]) < MIN_HOP_M or np.hypot(gx[i] - bx, gy[i] - by) < MIN_HOP_M:
            continue
        if all(np.hypot(gx[i] - gx[j], gy[i] - gy[j]) >= min_sep for j in picked):
            picked.append(int(i))
            if len(picked) == max_candidates:
                break

    # Refine each pick to the highest DEM point within one grid cell.
    out = []
    for i in picked:
        la, lo = _to_latlon(gx[i] + ox, gy[i] + oy, lat0, lon0)
        zz = terrain.elevation(la, lo)
        j = int(np.argmax(zz))
        out.append((float(la[j]), float(lo[j]), float(zz[j])))
    return out


def _hop(p, q, r, h_p, h_q) -> dict:
    e = link.evaluate(terrain.profile(p, q), r, h_p, h_q)
    return {
        "distance_km": terrain.great_circle(p, q, 2)[2] / 1000,
        "margin_db": e["margin_db"],
        "verdict": e["verdict"],
        "line_of_sight": e["line_of_sight"],
    }


def _widest_path(weights: np.ndarray, src: int, dst: int, max_edges: int) -> list[tuple[float, list[int]] | None]:
    """Best bottleneck path src→dst for each number of edges 1..max_edges.

    weights[i, j] is the margin of the hop i→j (NaN = no usable hop). Returns, per edge count, (weakest margin, nodes)
    or None when dst can't be reached with exactly that many edges. Paths never revisit a node.
    """
    n = len(weights)
    frontier: dict[int, tuple[float, list[int]]] = {src: (math.inf, [src])}
    results: list[tuple[float, list[int]] | None] = []
    for _ in range(max_edges):
        nxt: dict[int, tuple[float, list[int]]] = {}
        for u, (bottleneck, path) in frontier.items():
            for v in range(n):
                w = weights[u, v]
                if v in path or np.isnan(w):
                    continue
                m = min(bottleneck, float(w))
                if v not in nxt or m > nxt[v][0]:
                    nxt[v] = (m, [*path, v])
        results.append(nxt.get(dst))
        frontier = {k: v for k, v in nxt.items() if k != dst}
    return results


def _pick_chain(options: list[tuple[float, list[int]] | None]) -> tuple[float, list[int]] | None:
    """Fewest hops that is reachable; else fewest hops that is at least marginal; else the strongest weakest hop."""
    found = [o for o in options if o is not None]
    if not found:
        return None
    for ok in (lambda m: m >= link.MARGIN_OK_DB, lambda m: m >= 0):
        for o in found:  # options are ordered by number of hops
            if ok(o[0]):
                return o
    return max(found, key=lambda o: o[0])


def _chain(a, b, r, radius_m, h_a, h_b, h_rep, max_repeaters, items: list[dict] | None = None) -> dict | None:
    if items is None:
        raw = _high_points(a, b, radius_m, MAX_CHAIN_CANDIDATES, skip_sea=True)
        sites = [{"lat": lat, "lon": lon, "elevation_m": elev, "height_m": h_rep} for lat, lon, elev in raw]
    else:
        sites = items
    nodes = [(a[0], a[1]), (b[0], b[1])] + [(s["lat"], s["lon"]) for s in sites]
    heights = [h_a, h_b] + [s["height_m"] for s in sites]
    n = len(nodes)
    w = np.full((n, n), np.nan)
    for i in range(n):
        for j in range(i + 1, n):
            if (i, j) == (0, 1) or nodes[i] == nodes[j]:
                continue  # direct link is separate; co-located candidates have no hop between them
            dist = terrain.great_circle(nodes[i], nodes[j], 2)[2]
            if dist < MIN_HOP_M:
                continue
            samples = int(min(max(dist / CHAIN_STEP_M, 10), 2000)) + 1
            prof = terrain.profile(nodes[i], nodes[j], samples)
            # ITM is reciprocal for our purposes, so one evaluation serves both directions.
            w[i, j] = w[j, i] = link.evaluate(prof, r, heights[i], heights[j])["margin_db"]
    best = _pick_chain(_widest_path(w, 0, 1, max_repeaters + 1))
    if best is None:
        return None
    path = best[1]
    hops = [_hop(nodes[p], nodes[q], r, heights[p], heights[q]) for p, q in zip(path[:-1], path[1:], strict=True)]
    worst = min(h["margin_db"] for h in hops)
    reps = []
    for k in path[1:-1]:
        s = sites[k - 2]
        rep = {"lat": s["lat"], "lon": s["lon"], "elevation_m": s["elevation_m"], "height_m": s["height_m"]}
        if s.get("name") is not None:
            rep["name"] = s["name"]
        reps.append(rep)
    return {
        "repeaters": reps,
        "hops": hops,
        "min_margin_db": worst,
        "verdict": link.verdict(worst),
        "candidates_evaluated": len(sites),
    }


def _score_candidates(a, b, r, height_a_m: float, height_b_m: float, items: list[dict]) -> list[dict]:
    """Score a list of candidate sites ({lat, lon, elevation_m, height_m, name?}) by weakest hop."""
    sites = []
    for item in items:
        h_rep = item["height_m"]
        pt = (item["lat"], item["lon"])
        h1 = _hop(a, pt, r, height_a_m, h_rep)
        h2 = _hop(pt, b, r, h_rep, height_b_m)
        worst = min(h1["margin_db"], h2["margin_db"])
        entry = {
            "lat": item["lat"],
            "lon": item["lon"],
            "elevation_m": item["elevation_m"],
            "height_m": h_rep,
            "min_margin_db": worst,
            "verdict": link.verdict(worst),
            "hop_a_to_repeater": h1,
            "hop_repeater_to_b": h2,
        }
        if item.get("name") is not None:
            entry["name"] = item["name"]
        sites.append(entry)
    sites.sort(key=lambda s: -s["min_margin_db"])
    return sites


def default_radius_km(distance_m: float) -> float:
    """How far from the A→B line to search when the caller does not say: half the link, from 2 to 20 km."""
    return min(max(distance_m / 2000, 2.0), 20.0)


@terrain.report_fallback
def suggest_repeater(
    a,
    b,
    preset: str | None = None,
    *,
    search_radius_km: float | None = None,
    height_a_m: float = 2.0,
    height_b_m: float = 2.0,
    repeater_height_m: float = 5.0,
    max_results: int = 5,
    max_repeaters: int = 1,
    candidates: list[dict] | None = None,
) -> dict:
    for h, name in ((height_a_m, "height_a_m"), (height_b_m, "height_b_m"), (repeater_height_m, "repeater_height_m")):
        link._check_height(h, name)
    r = radio.resolve(preset)
    dist_m = terrain.great_circle(a, b, 2)[2]
    if search_radius_km is None:
        search_radius_km = default_radius_km(dist_m)
    if not 0.5 <= search_radius_km <= 50:
        raise ValueError("search_radius_km must be between 0.5 and 50")
    if not 1 <= max_results <= 20:
        raise ValueError("max_results must be between 1 and 20")
    if not 1 <= max_repeaters <= MAX_REPEATERS:
        raise ValueError(f"max_repeaters must be between 1 and {MAX_REPEATERS}")
    if candidates is not None and not candidates:
        raise ValueError("candidates must not be empty")

    direct = link.evaluate(terrain.profile(a, b), r, height_a_m, height_b_m)
    if candidates is not None:
        items = []
        for idx, c in enumerate(candidates):
            h_c = repeater_height_m if c.get("height_m") is None else float(c["height_m"])
            link._check_height(h_c, f"candidate {idx + 1} height_m")
            lat, lon = float(c["lat"]), float(c["lon"])
            elev = float(terrain.elevation([lat], [lon])[0])
            items.append({"lat": lat, "lon": lon, "elevation_m": elev, "height_m": h_c, "name": c.get("name")})
    else:
        items = [
            {"lat": lat, "lon": lon, "elevation_m": elev, "height_m": repeater_height_m}
            for lat, lon, elev in _high_points(a, b, search_radius_km * 1000, skip_sea=True)
        ]
    sites = _score_candidates(a, b, r, height_a_m, height_b_m, items)
    best = sites[:max_results]
    viable = [s for s in best if s["verdict"] != "unreachable"]
    if viable:
        s = viable[0]
        summary = (
            f"Best repeater at ({s['lat']:.5f}, {s['lon']:.5f}), {s['elevation_m']:.0f} m: {s['verdict']}, "
            f"weakest hop margin {s['min_margin_db']:+.1f} dB (direct link: {direct['margin_db']:+.1f} dB)."
        )
    else:
        summary = (
            f"No single repeater within {search_radius_km:g} km of the path closes the link; "
            "try a larger search radius, a taller mast or max_repeaters > 1 for a relay chain."
        )
    chain = None
    if max_repeaters > 1:
        chain = _chain(
            a,
            b,
            r,
            search_radius_km * 1000,
            height_a_m,
            height_b_m,
            repeater_height_m,
            max_repeaters,
            items=items if candidates is not None else None,
        )
        if chain is not None and (not viable or chain["min_margin_db"] > viable[0]["min_margin_db"]):
            k = len(chain["repeaters"])
            summary += (
                f" Relay chain with {k} repeater{'s' if k > 1 else ''}: {chain['verdict']}, "
                f"weakest hop margin {chain['min_margin_db']:+.1f} dB."
            )
    out = {
        "summary": summary,
        "direct_link": {
            "margin_db": direct["margin_db"],
            "verdict": direct["verdict"],
            "line_of_sight": direct["line_of_sight"],
        },
        "candidates": best,
        "candidates_evaluated": len(sites),
        "radio": {k: v for k, v in r.items() if k != "warnings"},
        "warnings": list(r["warnings"]),
        "assumptions": {
            "search_radius_km": search_radius_km,
            "heights_m": {"a": height_a_m, "b": height_b_m, "repeater": repeater_height_m},
            "max_repeaters": max_repeaters,
        },
        "attribution": terrain.ATTRIBUTION,
    }
    if max_repeaters > 1:
        out["chain"] = chain
    return out
