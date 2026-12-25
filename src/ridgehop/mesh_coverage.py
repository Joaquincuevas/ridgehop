"""Combined coverage of a mesh: the sweep of every node merged on one grid, with the best node of each cell."""

import math
import multiprocessing
import os
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from ridgehop import coverage, radio, terrain

RADIALS = 120  # one direction every 3 degrees, as `ridgehop coverage` does by default
RX_HEIGHT_M = 2.0
MAX_WORKERS = 8
SERIAL_POINTS = 30_000  # up to this many ITM runs, starting worker processes costs more than it saves


def _sweep(job) -> np.ndarray:
    return coverage.sweep(*job)[0]


def _sweep_all(jobs: list[tuple], workers: int | None) -> list[np.ndarray]:
    if workers is None:
        points = sum(len(coverage.polar_grid(job[1], job[5])[1]) * job[5] for job in jobs)
        workers = 1 if points <= SERIAL_POINTS else min(os.cpu_count() or 1, MAX_WORKERS)
    if terrain._source.get() is not None:  # a custom elevation source does not reach other processes
        workers = 1
    workers = min(workers, len(jobs))
    if workers <= 1:
        return [_sweep(job) for job in jobs]
    # Read the terrain here first: one download per tile, and GLO-90 fallback and offline errors reach the caller.
    for center, radius_m, _, _, _, radials in jobs:
        coverage.grid_elevation(center, *coverage.polar_grid(radius_m, radials)[:2])
    # "spawn", because forked workers would share the file offsets of the tiles this process has open.
    ctx, offline = multiprocessing.get_context("spawn"), (terrain.is_offline(),)
    with ProcessPoolExecutor(workers, mp_context=ctx, initializer=terrain.set_offline, initargs=offline) as pool:
        return list(pool.map(_sweep, jobs))


class _Window:
    """The part of the shared grid that one node reaches: its margin per cell, NaN outside the circle.

    Rows and columns count from the first node, so the windows of all the nodes line up cell by cell.
    """

    def __init__(self, center, margin: np.ndarray, radius_m: float, origin, dlat: float, dlon: float):
        lat, lon = center
        radials = margin.shape[0]
        _, dists, step = coverage.polar_grid(radius_m, radials)
        reach = dists[-1] + step / 2  # where the outer edge of the `coverage` polygons is
        self.origin, self.dlat, self.dlon = origin, dlat, dlon
        y, x = lat - origin[0], (lon - origin[1] + 540) % 360 - 180
        half_y = math.degrees(reach / terrain.EARTH_RADIUS_M)
        half_x = min(half_y / max(math.cos(math.radians(min(abs(lat) + half_y, 90))), 1e-9), 180.0)
        self.row, self.col = math.floor((y - half_y) / dlat), math.floor((x - half_x) / dlon)
        rows = np.arange(self.row, math.ceil((y + half_y) / dlat))
        cols = np.arange(self.col, math.ceil((x + half_x) / dlon))
        south = np.radians(np.clip(origin[0] + rows * dlat, -90, 90))
        north = np.radians(np.clip(origin[0] + (rows + 1) * dlat, -90, 90))
        self.row_cell_km2 = terrain.EARTH_RADIUS_M**2 * math.radians(dlon) * (np.sin(north) - np.sin(south)) / 1e6

        p1, p2 = math.radians(lat), ((south + north) / 2)[:, None]
        dl = np.radians((cols + 0.5) * dlon - x)[None, :]
        h = np.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
        dist = 2 * terrain.EARTH_RADIUS_M * np.arcsin(np.sqrt(np.minimum(h, 1.0)))
        east = np.sin(dl) * np.cos(p2)
        bearing = np.degrees(np.arctan2(east, math.cos(p1) * np.sin(p2) - math.sin(p1) * np.cos(p2) * np.cos(dl)))
        bi = np.round(bearing * radials / 360).astype(int) % radials
        di = np.clip(np.round(dist / step).astype(int) - 1, 0, len(dists) - 1)
        self.margin = np.where(dist <= reach, margin[bi, di], np.nan)
        self.covered = self.margin >= 0
        self.others = np.zeros(self.margin.shape, dtype=np.int32)  # how many other nodes also cover the cell
        self.best = self.covered.copy()  # cells where this node has the best margin

    def compare(self, other: "_Window", wins_ties: bool) -> None:
        r0, r1 = max(self.row, other.row), min(self.row + self.margin.shape[0], other.row + other.margin.shape[0])
        c0, c1 = max(self.col, other.col), min(self.col + self.margin.shape[1], other.col + other.margin.shape[1])
        if r0 >= r1 or c0 >= c1:
            return
        mine = np.s_[r0 - self.row : r1 - self.row, c0 - self.col : c1 - self.col]
        theirs = np.s_[r0 - other.row : r1 - other.row, c0 - other.col : c1 - other.col]
        a, b = self.margin[mine], other.margin[theirs]
        self.others[mine] += other.covered[theirs]
        self.best[mine] &= ~(b > a if wins_ties else b >= a)

    def area_km2(self, cells: np.ndarray) -> float:
        return float(cells.sum(axis=1) @ self.row_cell_km2)

    def polygons(self, cells: np.ndarray) -> list:
        """Outlines (with holes) of a set of cells, as MultiPolygon coordinates."""
        from rasterio import features
        from rasterio.transform import Affine

        west, south = self.origin[1] + self.col * self.dlon, self.origin[0] + self.row * self.dlat
        shapes = features.shapes(
            cells.astype(np.uint8), mask=cells, transform=Affine(self.dlon, 0, west, 0, self.dlat, south)
        )
        # Rows go north, so rasterio's rings come out clockwise: reverse them, as GeoJSON wants outer rings the other
        # way. Five decimals are about 1 m, far below the cell size.
        return [
            [[[round(x, 5), round(y, 5)] for x, y in reversed(ring)] for ring in geom["coordinates"]]
            for geom, _ in shapes
        ]


def _km2(x: float) -> float:
    return round(x, 2)


@terrain.report_fallback
def mesh_coverage(
    nodes: list[dict],
    preset: str | None = None,
    *,
    radius_km: float = 10.0,
    radials: int = RADIALS,
    workers: int | None = None,
) -> dict:
    """Area covered by a list of normalized nodes (see mesh.normalize), and which node covers each part best.

    Only nodes on the same preset are merged: the one most nodes use, or the first of them in a tie. The rest are
    listed in `not_merged`. `geojson` holds one MultiPolygon per node and margin band, without overlaps.
    """
    if not 0.5 <= radius_km <= 100:
        raise ValueError("coverage radius must be between 0.5 and 100 km")
    if not nodes:
        raise ValueError("mesh coverage needs at least 1 node")
    t0 = time.perf_counter()
    radios = [radio.resolve(nd["preset"] or preset) for nd in nodes]
    used = Counter(r["preset"] for r in radios).most_common(1)[0][0]
    merged = [(nd, r) for nd, r in zip(nodes, radios, strict=True) if r["preset"] == used]
    not_merged = [
        {"name": nd["name"], "preset": r["preset"]} for nd, r in zip(nodes, radios, strict=True) if r["preset"] != used
    ]

    radius_m = radius_km * 1000
    cell_m = coverage.polar_grid(radius_m, radials)[2]
    margins = _sweep_all(
        [((nd["lat"], nd["lon"]), radius_m, r, nd["height_m"], RX_HEIGHT_M, radials) for nd, r in merged], workers
    )
    lats = [nd["lat"] for nd, _ in merged]
    dlat = math.degrees(cell_m / terrain.EARTH_RADIUS_M)
    dlon = dlat / max(math.cos(math.radians((min(lats) + max(lats)) / 2)), 1e-6)
    origin = (merged[0][0]["lat"], merged[0][0]["lon"])
    windows = [
        _Window((nd["lat"], nd["lon"]), m, radius_m, origin, dlat, dlon)
        for (nd, _), m in zip(merged, margins, strict=True)
    ]
    for i, w in enumerate(windows):
        for j, other in enumerate(windows):
            if i != j:
                w.compare(other, wins_ties=i < j)

    total = {name: 0.0 for name, *_ in coverage.BANDS}
    overlap, per_node, features = 0.0, [], []
    for (nd, _), w in zip(merged, windows, strict=True):
        own = {}
        for name, lo, hi, _ in coverage.BANDS:
            in_band = (w.margin >= lo) & (w.margin < hi)
            own[name] = w.area_km2(in_band)
            best = in_band & w.best
            area = w.area_km2(best)
            total[name] += area
            if best.any():
                props = {"name": f"{nd['name']} ({name})", "kind": "coverage", "band": name, "best_node": nd["name"]}
                features.append(
                    {
                        "type": "Feature",
                        "properties": {**props, "area_km2": _km2(area)},
                        "geometry": {"type": "MultiPolygon", "coordinates": w.polygons(best)},
                    }
                )
        overlap += w.area_km2(w.best & (w.others > 0))
        per_node.append(
            {
                "name": nd["name"],
                "area_km2": _km2(sum(own.values())),
                "reachable_km2": _km2(own["reachable"]),
                "marginal_km2": _km2(own["marginal"]),
                "only_this_node_km2": _km2(w.area_km2(w.covered & (w.others == 0))),
            }
        )
    per_node.sort(key=lambda p: -p["only_this_node_km2"])
    covered = sum(total.values())
    summary = (
        f"Within {radius_km:g} km of each node, {len(merged)} node{'s' * (len(merged) != 1)} "
        f"cover{'s' * (len(merged) == 1)} {covered:.1f} km²: {total['reachable']:.1f} km² reachable and "
        f"{total['marginal']:.1f} km² marginal; {overlap:.1f} km² is covered by two or more nodes."
    )
    return {
        "summary": summary,
        "area_km2": _km2(covered),
        "reachable_km2": _km2(total["reachable"]),
        "marginal_km2": _km2(total["marginal"]),
        "overlap_km2": _km2(overlap),
        "nodes": per_node,
        "preset": used,
        "not_merged": not_merged,
        "assumptions": {
            "radius_km": radius_km,
            "radials": radials,
            "cell_m": cell_m,
            "receiver_height_m": RX_HEIGHT_M,
        },
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "geojson": {"type": "FeatureCollection", "features": features},
    }


def add_to(result: dict, preset: str | None, radius_km: float) -> dict:
    """Add `coverage` to a mesh_check result and return its polygons, which go to files and not into the result."""
    cov = mesh_coverage(result["nodes"], preset, radius_km=radius_km)
    geojson = cov.pop("geojson")
    result["warnings"] += [w for w in cov.pop("warnings", []) if w not in result["warnings"]]
    result["attribution"] = cov.pop("attribution", result["attribution"])
    if tiles := cov.pop("terrain_fallback", None):
        result["terrain_fallback"] = sorted({*result.get("terrain_fallback", []), *tiles})
    result["coverage"] = cov
    return geojson
