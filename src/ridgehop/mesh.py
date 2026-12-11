"""Your mesh: every pairwise link between real nodes, connected groups, isolated nodes and repeaters to join them."""

import csv
import json
import math
import time
from collections import OrderedDict
from pathlib import Path

import numpy as np

from ridgehop import coverage, export, link, radio, repeater, terrain

MAX_NODES = 50
MAX_BRIDGES = 10
MAX_PROFILE_CACHE = 131_072
MAX_PROFILE_CACHE_BYTES = 256 * 1024 * 1024
PROFILE_BATCH = 2048
PNG_SIZE = 768
NODE_FIELDS = ("name", "lat", "lon", "height_m", "preset")
# Same colours as the KML styles, RGBA.
PNG_COLORS = {"reachable": (24, 152, 80, 255), "marginal": (254, 196, 79, 255), "unreachable": (215, 44, 44, 90)}


def _node(raw: dict, i: int) -> dict:
    try:
        row = {str(k).strip().lower(): v for k, v in raw.items()}
        lat = row.get("lat", row.get("latitude"))
        lon = row.get("lon", row.get("longitude", row.get("lng")))
        lat, lon = float(lat), float(lon)
    except (AttributeError, KeyError, TypeError, ValueError) as e:
        raise ValueError(f"node {i + 1}: needs numeric lat and lon") from e
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError(f"node {i + 1}: lat/lon out of range")
    h = row.get("height_m")
    h = 2.0 if h in (None, "") else float(h)
    link._check_height(h, f"node {i + 1} height_m")
    return {
        "name": str(row.get("name") or f"node{i + 1}"),
        "lat": lat,
        "lon": lon,
        "height_m": h,
        "preset": row.get("preset") or None,
    }


def normalize(nodes: list[dict]) -> list[dict]:
    out = [_node(n, i) for i, n in enumerate(nodes)]
    names = [n["name"] for n in out]
    if len(set(names)) != len(names):
        raise ValueError("node names must be unique")
    return out


def load(path: str | Path) -> list[dict]:
    """Nodes from a JSON file (a list, or {"nodes": [...]}) or a CSV with columns name,lat,lon[,height_m][,preset].

    Coordinate names are case-insensitive; latitude, longitude and lng are accepted as aliases of lat and lon.
    """
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".csv":
        rows = list(csv.DictReader(text.splitlines()))
    else:
        data = json.loads(text)
        rows = data["nodes"] if isinstance(data, dict) else data
    return normalize(rows)


def from_meshtastic(port: str | None = None, host: str | None = None) -> list[dict]:
    """Nodes with a known position from a Meshtastic device's node database (USB serial or TCP).

    Uses the documented `interface.nodes` table of the official `meshtastic` library (pip install ridgehop[meshtastic]).
    Antenna heights aren't in the node database, so every node gets the default 2 m.
    """
    try:
        if host:
            from meshtastic.tcp_interface import TCPInterface as Interface

            iface = Interface(hostname=host)
        else:
            from meshtastic.serial_interface import SerialInterface as Interface

            iface = Interface(devPath=port)
    except ImportError as e:
        raise ValueError("reading from a device needs the extra: pip install 'ridgehop[meshtastic]'") from e
    try:
        rows = []
        for node_id, n in (iface.nodes or {}).items():
            pos = n.get("position") or {}
            if pos.get("latitude") is None or pos.get("longitude") is None:
                continue
            user = n.get("user") or {}
            rows.append({"name": user.get("longName") or node_id, "lat": pos["latitude"], "lon": pos["longitude"]})
    finally:
        iface.close()
    if not rows:
        raise ValueError("the device knows no node with a position")
    return normalize(rows)


_PROFILE_CACHE: OrderedDict[tuple[tuple[float, float], tuple[float, float]], dict] = OrderedDict()
_PROFILE_CACHE_BYTES = 0


def _cache_clear() -> None:
    global _PROFILE_CACHE_BYTES
    _PROFILE_CACHE.clear()
    _PROFILE_CACHE_BYTES = 0


def _cache_put(key: tuple[tuple[float, float], tuple[float, float]], prof: dict) -> dict:
    global _PROFILE_CACHE_BYTES
    elev = np.asarray(prof["elevation_m"], dtype=np.float32)
    compact = {"distance_m": prof["distance_m"], "step_m": prof["step_m"], "elevation_m": elev}
    old = _PROFILE_CACHE.pop(key, None)
    if old is not None:
        _PROFILE_CACHE_BYTES -= old["elevation_m"].nbytes
    _PROFILE_CACHE[key] = compact
    _PROFILE_CACHE_BYTES += elev.nbytes
    while len(_PROFILE_CACHE) > MAX_PROFILE_CACHE or (
        _PROFILE_CACHE_BYTES > MAX_PROFILE_CACHE_BYTES and len(_PROFILE_CACHE) > 1
    ):
        _, evicted = _PROFILE_CACHE.popitem(last=False)
        _PROFILE_CACHE_BYTES -= evicted["elevation_m"].nbytes
    return compact


def _profile(a: tuple[float, float], b: tuple[float, float]) -> dict:
    """Symmetric LRU cache of compact terrain profiles; reuses unchanged pairs across runs."""
    rev = a > b
    key = (b, a) if rev else (a, b)
    prof = _PROFILE_CACHE.get(key)
    if prof is None:
        prof = _cache_put(key, terrain.profile(key[0], key[1]))
    else:
        _PROFILE_CACHE.move_to_end(key)
    if rev:
        return {**prof, "elevation_m": prof["elevation_m"][::-1]}
    return prof


_profile.cache_clear = _cache_clear  # type: ignore[attr-defined]


def _warm_profiles(pairs: list[tuple[tuple[float, float], tuple[float, float]]]) -> None:
    """Populate uncached profiles in vectorized DEM batches."""
    missing: list[tuple[tuple[float, float], tuple[float, float]]] = []
    seen: set[tuple[tuple[float, float], tuple[float, float]]] = set()
    for a, b in pairs:
        key = (b, a) if a > b else (a, b)
        if key not in _PROFILE_CACHE and key not in seen:
            seen.add(key)
            missing.append(key)
    for start in range(0, len(missing), PROFILE_BATCH):
        chunk = missing[start : start + PROFILE_BATCH]
        for key, prof in zip(chunk, terrain.profiles_batch(chunk), strict=True):
            _cache_put(key, prof)


def _components(n: int, edges: list[tuple[int, int]]) -> list[list[int]]:
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, j in edges:
        parent[find(i)] = find(j)
    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    return sorted(groups.values(), key=lambda g: (-len(g), g[0]))


def mesh_check(
    nodes: list[dict],
    preset: str | None = None,
    *,
    max_nodes: int = MAX_NODES,
    bridges: bool = True,
    max_bridges: int = MAX_BRIDGES,
    repeater_height_m: float = 5.0,
) -> dict:
    """Link matrix between every pair of nodes, connected components (links that are at least marginal), isolated
    nodes and, for each pair of disconnected components, the best repeater between their closest-to-working nodes."""
    nodes = normalize(nodes)
    if len(nodes) < 2:
        raise ValueError("a mesh needs at least 2 nodes")
    if len(nodes) > max_nodes:
        raise ValueError(f"{len(nodes)} nodes; the limit is {max_nodes} (raise max_nodes if you really need more)")
    t0 = time.perf_counter()
    radios = {p: radio.resolve(p) for p in {n["preset"] or preset for n in nodes}}
    n = len(nodes)
    margin = np.full((n, n), np.nan)
    links = []
    all_pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    for start in range(0, len(all_pairs), PROFILE_BATCH):
        chunk = all_pairs[start : start + PROFILE_BATCH]
        _warm_profiles(
            [
                ((nodes[i]["lat"], nodes[i]["lon"]), (nodes[j]["lat"], nodes[j]["lon"]))
                for i, j in chunk
                if radios[nodes[i]["preset"] or preset]["preset"] == radios[nodes[j]["preset"] or preset]["preset"]
            ]
        )
        for i, j in chunk:
            a, b = nodes[i], nodes[j]
            pa, pb = a["preset"] or preset, b["preset"] or preset
            pair = {"a": a["name"], "b": b["name"]}
            pa_name, pb_name = radios[pa]["preset"], radios[pb]["preset"]
            if pa_name != pb_name:
                links.append({**pair, "verdict": "incompatible", "margin_db": None, "distance_km": None})
                continue
            prof = _profile((a["lat"], a["lon"]), (b["lat"], b["lon"]))
            # Same preset and gains on both ends and ITM is reciprocal, so one evaluation serves both directions.
            e = link.evaluate(prof, radios[pa], a["height_m"], b["height_m"])
            margin[i, j] = margin[j, i] = e["margin_db"]
            links.append(
                {
                    **pair,
                    "verdict": e["verdict"],
                    "margin_db": round(e["margin_db"], 1),
                    "distance_km": round(prof["distance_m"] / 1000, 2),
                    "line_of_sight": e["line_of_sight"],
                }
            )
    edges = [(i, j) for i in range(n) for j in range(i + 1, n) if margin[i, j] >= 0]
    comps = _components(n, edges)
    strong = _components(n, [(i, j) for i, j in edges if margin[i, j] >= link.MARGIN_OK_DB])

    bridge_list = []
    if bridges and len(comps) > 1:
        pairs = [(x, y) for x in range(len(comps)) for y in range(x + 1, len(comps))]
        for x, y in pairs[:max_bridges]:
            # The closest miss between the two components is the most promising place for a repeater.
            i, j = max(((i, j) for i in comps[x] for j in comps[y]), key=lambda p: np.nan_to_num(margin[p], nan=-1e9))
            a, b = nodes[i], nodes[j]
            s = repeater.suggest_repeater(
                (a["lat"], a["lon"]),
                (b["lat"], b["lon"]),
                a["preset"] or preset,
                height_a_m=a["height_m"],
                height_b_m=b["height_m"],
                repeater_height_m=repeater_height_m,
                max_results=1,
            )
            best = s["candidates"][0] if s["candidates"] else None
            bridge_list.append(
                {
                    "components": [x, y],
                    "between": [a["name"], b["name"]],
                    "direct_margin_db": round(float(margin[i, j]), 1) if not np.isnan(margin[i, j]) else None,
                    "repeater": None
                    if best is None
                    else {
                        "lat": best["lat"],
                        "lon": best["lon"],
                        "elevation_m": best["elevation_m"],
                        "min_margin_db": round(best["min_margin_db"], 1),
                        "verdict": best["verdict"],
                    },
                }
            )

    names = [nd["name"] for nd in nodes]
    isolated = [names[g[0]] for g in comps if len(g) == 1]
    counts = {
        v: sum(lk["verdict"] == v for lk in links) for v in ("reachable", "marginal", "unreachable", "incompatible")
    }
    verdict = "reachable" if len(strong) == 1 else "marginal" if len(comps) == 1 else "unreachable"
    summary = (
        f"{n} nodes, {len(links)} pairs: {counts['reachable']} reachable, {counts['marginal']} marginal, "
        f"{counts['unreachable']} unreachable. "
        + (
            "The mesh is connected" + (" (some only through marginal links)." if verdict == "marginal" else ".")
            if len(comps) == 1
            else f"{len(comps)} separate groups" + (f"; isolated: {', '.join(isolated)}" if isolated else "") + "."
        )
    )
    joined = [b for b in bridge_list if b["repeater"] and b["repeater"]["verdict"] != "unreachable"]
    if joined:
        summary += f" {len(joined)} of {len(bridge_list)} gaps can be closed with one repeater."
    return {
        "summary": summary,
        "verdict": verdict,
        "nodes": nodes,
        "links": links,
        "matrix": {
            "names": names,
            "margin_db": [[None if np.isnan(v) else round(float(v), 1) for v in row] for row in margin],
        },
        "components": [[names[i] for i in g] for g in comps],
        "isolated": isolated,
        "bridges": bridge_list,
        "radio": {k: {kk: vv for kk, vv in v.items() if kk != "warnings"} for k, v in radios.items()},
        "assumptions": {
            "connected_if_margin_db_at_least": 0.0,
            "verdict_thresholds_db": {"reachable": link.MARGIN_OK_DB, "marginal": 0.0},
            "repeater_height_m": repeater_height_m,
        },
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "attribution": terrain.ATTRIBUTION,
    }


def to_geojson(result: dict) -> dict:
    """Links as LineStrings (property `verdict`), nodes and suggested repeaters as Points."""
    pos = {nd["name"]: [nd["lon"], nd["lat"]] for nd in result["nodes"]}
    feats = [
        {
            "type": "Feature",
            "properties": {k: v for k, v in lk.items() if k not in ("a", "b")} | {"name": f"{lk['a']} – {lk['b']}"},
            "geometry": {"type": "LineString", "coordinates": [pos[lk["a"]], pos[lk["b"]]]},
        }
        for lk in result["links"]
        if lk["verdict"] != "incompatible"
    ]
    feats += [
        {
            "type": "Feature",
            "properties": {"name": nd["name"], "kind": "node"},
            "geometry": {"type": "Point", "coordinates": pos[nd["name"]]},
        }
        for nd in result["nodes"]
    ]
    for b in result["bridges"]:
        if b["repeater"]:
            r = b["repeater"]
            feats.append(
                {
                    "type": "Feature",
                    "properties": {"name": f"repeater {b['between'][0]} – {b['between'][1]}", "kind": "repeater", **r},
                    "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
                }
            )
    return {"type": "FeatureCollection", "features": feats}


def to_kml(result: dict) -> str:
    return export.geojson_to_kml(to_geojson(result), "ridgehop mesh")


def render_png(result: dict, path: Path, size: int = PNG_SIZE) -> dict:
    """Links coloured by verdict and nodes as dots on a transparent square; returns the bounds for overlays."""
    reps = [b["repeater"] for b in result["bridges"] if b["repeater"]]
    lats = [nd["lat"] for nd in result["nodes"]] + [r["lat"] for r in reps]
    lons = [nd["lon"] for nd in result["nodes"]] + [r["lon"] for r in reps]
    pad = 0.08 * max(max(lats) - min(lats), max(lons) - min(lons), 0.01)
    south, north, west, east = min(lats) - pad, max(lats) + pad, min(lons) - pad, max(lons) + pad
    kx = math.cos(math.radians((south + north) / 2))  # keep metres square in the picture
    span = max(north - south, (east - west) * kx)
    north, south = (north + south) / 2 + span / 2, (north + south) / 2 - span / 2
    east, west = (east + west) / 2 + span / (2 * kx), (east + west) / 2 - span / (2 * kx)

    def px(lat, lon):
        return (lon - west) / (east - west) * (size - 1), (north - lat) / (north - south) * (size - 1)

    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    pos = {nd["name"]: px(nd["lat"], nd["lon"]) for nd in result["nodes"]}
    # Draw weak links first so good ones end on top.
    for v in ("unreachable", "marginal", "reachable"):
        for lk in result["links"]:
            if lk["verdict"] != v:
                continue
            (x0, y0), (x1, y1) = pos[lk["a"]], pos[lk["b"]]
            t = np.linspace(0, 1, int(max(abs(x1 - x0), abs(y1 - y0))) * 2 + 2)
            for dx in (-1, 0, 1):
                xs = np.clip(np.round(x0 + (x1 - x0) * t) + dx, 0, size - 1).astype(int)
                ys = np.clip(np.round(y0 + (y1 - y0) * t), 0, size - 1).astype(int)
                rgba[ys, xs] = PNG_COLORS[v]
    yy, xx = np.mgrid[0:size, 0:size]
    for x, y in pos.values():
        rgba[(xx - x) ** 2 + (yy - y) ** 2 <= 36] = (30, 30, 30, 255)
    for r in reps:  # suggested repeaters: blue squares
        x, y = px(r["lat"], r["lon"])
        rgba[(abs(xx - x) <= 6) & (abs(yy - y) <= 6)] = (37, 99, 235, 255)
    coverage._write_png(path, rgba)
    return {"south": south, "north": north, "west": west, "east": east}
