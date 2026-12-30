"""What the browser web map (docs/site/playground/) runs through Pyodide.

The page samples terrain itself (the browser cannot read the Copernicus bucket, see
docs/decisions.md D7), so it asks ``plan()`` where to sample and hands the elevations to
``check()``, which runs the same model as ``ridgehop check``. ``SpotSearch`` is ``ridgehop repeater``
and ``CoverageSweep`` is ``ridgehop coverage``, both in steps and reading terrain through a function the
page provides.
"""

from __future__ import annotations

import time
from collections.abc import Callable

import numpy as np

from ridgehop import _api, coverage, itm, link, radio, repeater, terrain, viewer

MAX_DISTANCE_KM = 2000.0  # ITM's distance range; longer paths are outside the model
MAX_SPOTS = 5  # as many as `ridgehop repeater` prints
NEARBY_M = 40.0  # about one cell of the terrain grid
MIN_RADIUS_KM, MAX_RADIUS_KM = 1.0, 30.0  # coverage circle; a wider one downloads too much terrain for a phone
RADIALS = 120  # one direction every 3 degrees, as `ridgehop coverage` does by default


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


class TerrainMissing(Exception):
    """The page's elevation function has not loaded the terrain it was asked for yet."""


class SpotSearch:
    """Where a third radio connects A and B: `ridgehop repeater`, one step at a time.

    The search takes seconds in the browser, so the page calls ``step()`` until ``done == total`` and draws the
    progress in between. ``elevation(lats, lons)`` returns metres, or raises ``TerrainMissing``; the page then loads
    those tiles and calls the same step again.

    The spots are the ones ``ridgehop repeater`` would list on the same terrain, in a different order. A search picks
    the places where terrain errors happen to help, so each listed spot is also tried ``NEARBY_M`` to the north, south,
    east and west, and those that still connect from more sides come first (docs/decisions.md D8).
    """

    def __init__(
        self,
        a,
        b,
        preset: str,
        elevation: Callable[[np.ndarray, np.ndarray], np.ndarray],
        *,
        height_a_m: float = 2.0,
        height_b_m: float = 2.0,
        spot_height_m: float = 2.0,
    ):
        self.a, self.b, self.preset = _point(a), _point(b), preset
        self.heights = (height_a_m, height_b_m, spot_height_m)
        for h, name in zip(self.heights, ("height_a_m", "height_b_m", "spot_height_m"), strict=True):
            link._check_height(h, name)
        self.radio = radio.resolve(preset)
        self.radius_km = repeater.default_radius_km(terrain.great_circle(self.a, self.b, 2)[2])
        self._elevation = elevation
        self._direct: dict | None = None
        self._items: list[dict] = []
        self._scored: list[dict] = []
        self._listed: list[dict] = []

    def step(self) -> dict:
        """Find the candidate high points (first call), score one per call, then look around the best ones."""
        ha, hb, _ = self.heights
        try:
            with terrain.elevation_source(self._elevation):
                if self._direct is None:
                    direct = link.evaluate(terrain.profile(self.a, self.b), self.radio, ha, hb)
                    # Five decimals (about 1 m), as shown: checking a listed hop gives the listed margin.
                    self._items = [
                        {"lat": round(lat, 5), "lon": round(lon, 5), "elevation_m": elev, "height_m": self.heights[2]}
                        for lat, lon, elev in repeater._high_points(self.a, self.b, self.radius_km * 1000)
                    ]
                    self._direct = direct
                elif len(self._scored) < len(self._items):
                    item = self._items[len(self._scored)]
                    self._scored += repeater._score_candidates(self.a, self.b, self.radio, ha, hb, [item])
                elif len(self._listed) < min(MAX_SPOTS, len(self._items)):
                    best = sorted(self._scored, key=lambda s: -s["min_margin_db"])
                    spot = best[len(self._listed)]
                    self._listed.append({**spot, "nearby_ok": self._nearby(spot)})
        except TerrainMissing:
            return self._progress(needs_terrain=True)
        return self._progress(needs_terrain=False)

    def _progress(self, needs_terrain: bool) -> dict:
        total = 1 if self._direct is None else len(self._items) + min(MAX_SPOTS, len(self._items))
        return {"needs_terrain": needs_terrain, "done": len(self._scored) + len(self._listed), "total": total}

    def _nearby(self, spot: dict) -> int:
        """How many of the four points around a spot also connect A and B."""
        if spot["verdict"] == "unreachable":
            return 0
        east = np.array([0.0, 0.0, NEARBY_M, -NEARBY_M])
        lats, lons = repeater._to_latlon(east, east[::-1], spot["lat"], spot["lon"])
        around = [
            {"lat": float(lat), "lon": float(lon), "elevation_m": spot["elevation_m"], "height_m": spot["height_m"]}
            for lat, lon in zip(lats, lons, strict=True)
        ]
        ha, hb, _ = self.heights
        scored = repeater._score_candidates(self.a, self.b, self.radio, ha, hb, around)
        return sum(s["verdict"] != "unreachable" for s in scored)

    def result(self) -> dict:
        """The best spots: the steadier ones first, then by the margin of the weaker hop."""
        if self._direct is None:
            raise RuntimeError("call step() first")
        ha, hb, hs = self.heights
        spots = sorted(self._listed, key=lambda s: (-s["nearby_ok"], -s["min_margin_db"]))
        (la, lo), (lb, lob) = self.a, self.b
        return {
            "direct": {"margin_db": float(self._direct["margin_db"]), "verdict": self._direct["verdict"]},
            "spots": [
                {
                    "at": [s["lat"], s["lon"]],
                    "elevation_m": float(s["elevation_m"]),
                    "margin_db": float(s["min_margin_db"]),
                    "verdict": s["verdict"],
                    "nearby_ok": s["nearby_ok"],
                    "a": _hop_summary(s["hop_a_to_repeater"]),
                    "b": _hop_summary(s["hop_repeater_to_b"]),
                }
                for s in spots
            ],
            "evaluated": len(self._scored),
            "radius_km": self.radius_km,
            "command": (
                f"uvx ridgehop repeater {la:.5f},{lo:.5f} {lb:.5f},{lob:.5f} --preset {self.preset} "
                f"--height-a {ha:g} --height-b {hb:g} --repeater-height {hs:g}"
            ),
        }


def _hop_summary(hop: dict) -> dict:
    return {k: float(hop[k]) for k in ("margin_db", "distance_km")} | {"verdict": hop["verdict"]}


class CoverageSweep:
    """How far A reaches on its own: `ridgehop coverage`, a slice of time per step.

    The sweep runs ITM some 24,000 times, which takes seconds on a laptop and longer on a phone, so the page calls
    ``step()`` until ``done == total`` and draws what ``bands()`` holds in between. Directions are taken far apart
    first, so the whole circle shows early and then sharpens. Same grid and model as the CLI: on the same terrain the
    result is the same (docs/decisions.md D10). ``elevation`` works as in ``SpotSearch``.
    """

    def __init__(
        self,
        a,
        radius_km: float,
        preset: str,
        elevation: Callable[[np.ndarray, np.ndarray], np.ndarray],
        *,
        height_a_m: float = 2.0,
        height_b_m: float = 2.0,
    ):
        if not MIN_RADIUS_KM <= radius_km <= MAX_RADIUS_KM:
            raise ValueError(f"the radius must be between {MIN_RADIUS_KM:g} and {MAX_RADIUS_KM:g} km")
        self.a, self.radius_km, self.preset = _point(a), float(radius_km), preset
        self.heights = (height_a_m, height_b_m)
        for h, name in zip(self.heights, ("height_a_m", "height_b_m"), strict=True):
            link._check_height(h, name)
        self.radio = radio.resolve(preset)
        self.bearings, self.dists, self.grid_step_m = coverage.polar_grid(self.radius_km * 1000, RADIALS)
        self.margin = np.full((RADIALS, len(self.dists)), np.nan)
        self._order = sorted(range(RADIALS), key=lambda i: (next(-s for s in (8, 4, 2, 1) if i % s == 0), i))
        self._elevation = elevation
        self._z: np.ndarray | None = None
        self._next = 0  # points computed so far, along the radials in _order

    def step(self, budget_s: float = 0.04) -> dict:
        """Read the terrain (first call), then compute points for about ``budget_s`` seconds, at least one."""
        if self._z is None:
            try:
                with terrain.elevation_source(self._elevation):
                    self._z = coverage.grid_elevation(self.a, self.bearings, self.dists)
            except TerrainMissing:
                return self._progress(needs_terrain=True)
            return self._progress(needs_terrain=False)
        n = len(self.dists)
        end = time.perf_counter() + budget_s
        use_radial = itm.native_available() and n >= 2 and budget_s > 0
        while self._next < self.margin.size:
            i, k = self._order[self._next // n], self._next % n
            if use_radial and k == 0:
                losses = itm.path_loss_radial(self._z[i], self.grid_step_m, *self.heights, self.radio["frequency_mhz"])
                self.margin[i] = [link.margin_db(loss, self.radio) for loss in losses]
                self._next += n
            else:
                self.margin[i, k] = coverage.point_margin(self._z[i], k, self.grid_step_m, self.radio, *self.heights)
                self._next += 1
            if time.perf_counter() >= end:
                break
        return self._progress(needs_terrain=False)

    def _progress(self, needs_terrain: bool) -> dict:
        n = len(self.dists)
        return {
            "needs_terrain": needs_terrain,
            "done": self._next,
            "total": self.margin.size,
            "directions": self._next // n,
        }

    def bands(self) -> np.ndarray:
        """One byte per point, direction by direction: 0 not computed yet, 1 unreachable, 2 marginal, 3 reachable."""
        out = 1 + (self.margin >= 0).astype(np.uint8) + (self.margin >= link.MARGIN_OK_DB).astype(np.uint8)
        pending = self._order[self._next // len(self.dists) :]  # a direction shows once it is complete
        out[pending] = 0
        return out.ravel()

    def grid(self) -> dict:
        """What the page needs to place ``bands()`` on the map."""
        return {"radials": RADIALS, "points": len(self.dists), "step_m": self.grid_step_m}

    def result(self) -> dict:
        """The figures `ridgehop coverage` prints, once every point is computed."""
        if self._z is None or self._next < self.margin.size:
            raise RuntimeError("call step() until done == total first")
        _, stats = coverage.polygons(self.a, self.margin, self.bearings, self.dists, self.grid_step_m)
        disk = np.pi * self.radius_km**2
        ha, hb = self.heights
        return {
            **{
                name: {k: float(v) for k, v in st.items()} | {"share": min(float(st["area_km2"] / disk), 1.0)}
                for name, st in stats.items()
            },
            "radius_km": self.radius_km,
            "elevation_a_m": float(self._z[0, 0]),
            "command": (
                f"uvx ridgehop coverage {self.a[0]:.5f},{self.a[1]:.5f} --radius {self.radius_km:g} "
                f"--preset {self.preset} --height {ha:g} --rx-height {hb:g} --html coverage.html"
            ),
        }
