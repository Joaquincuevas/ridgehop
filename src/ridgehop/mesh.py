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
MAX_PLAN_NEW = 10
PLAN_GRID = 25
PLAN_CANDIDATES = 24
PLAN_PROBES = 6
PNG_SIZE = 768
NODE_FIELDS = ("name", "lat", "lon", "height_m", "preset")
SITE_PLANNER_RX_HEIGHT_M = 2.0  # receiver height for the per-node Site Planner links (the default node height)
# Same colours as the KML styles, RGBA.
PNG_COLORS = {"reachable": (24, 152, 80, 255), "marginal": (254, 196, 79, 255), "unreachable": (215, 44, 44, 90)}


def _node(raw: dict, i: int) -> dict:
    try:
        row = {str(k).strip().lower(): v for k, v in raw.items()}
        lat = row.get("lat", row.get("latitude"))
        lon = row.get("lon", row.get("longitude", row.get("lng")))
        if lat is None or lon is None:
            raise TypeError("lat and lon are required")
        lat, lon = float(lat), float(lon)
    except (AttributeError, KeyError, TypeError, ValueError) as e:
        raise ValueError(f"node {i + 1}: needs numeric lat and lon") from e
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError(f"node {i + 1}: lat/lon out of range")
    h = row.get("height_m")
    if h in (None, ""):
        h = 2.0
    else:
        try:
            h = float(h)
        except (TypeError, ValueError) as e:
            raise ValueError(f"node {i + 1}: height_m must be a number, got {h!r}") from e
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


def _geojson_rows(data: dict) -> list[dict]:
    """Rows from a GeoJSON FeatureCollection of Points (#246).

    GeoJSON stores coordinates longitude-first, and only Point features make
    sense as mesh nodes, so anything else fails with the feature number.
    """
    rows = []
    for i, feature in enumerate(data.get("features") or []):
        geometry = (feature or {}).get("geometry") or {}
        if geometry.get("type") != "Point":
            raise ValueError(f"feature {i + 1}: only Point geometries are supported")
        coords = geometry.get("coordinates") or []
        if len(coords) < 2:
            raise ValueError(f"feature {i + 1}: needs at least a longitude and a latitude")
        lon, lat = coords[0], coords[1]
        props = {str(k).strip().lower(): v for k, v in ((feature or {}).get("properties") or {}).items()}
        row = {"lat": lat, "lon": lon}
        for key in ("name", "height_m", "preset"):
            if props.get(key) not in (None, ""):
                row[key] = props[key]
        rows.append(row)
    return rows


def load(path: str | Path) -> list[dict]:
    """Nodes from a JSON file (a list, {"nodes": [...]} or a GeoJSON FeatureCollection of Points),
    or a CSV with columns name,lat,lon[,height_m][,preset].

    Coordinate names are case-insensitive; latitude, longitude and lng are accepted as aliases of lat and lon.
    """
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".csv":
        rows = list(csv.DictReader(text.splitlines()))
    else:
        data = json.loads(text)
        if isinstance(data, dict) and data.get("type") == "FeatureCollection":
            rows = _geojson_rows(data)
        else:
            rows = data["nodes"] if isinstance(data, dict) else data
    return normalize(rows)


# Enum values that the `meshtastic` library in uv.lock (2.7.11) can't name yet, from meshtastic/protobufs commit
# 47e37688fbef9fe8470504e603b1761db78e0d5a, meshtastic/config.proto, Config.LoRaConfig enums RegionCode and ModemPreset.
# Only used for numbers the installed library can't name: its own names win.
_REGION_CODES = {34: "ITU1_70CM", 35: "ITU2_70CM", 36: "ITU3_70CM", 37: "ITU2_125CM"}
_MODEM_PRESETS = {14: "TINY_FAST", 15: "TINY_SLOW", 16: "MEDIUM_TURBO"}


def _enum_name(enum, number: int, newer: dict[int, str]) -> str | None:
    """The value name from the installed library's enum, else from `newer`, else None."""
    try:
        return enum.Name(number)
    except ValueError:
        return newer.get(number)


def device_preset(lora) -> tuple[str | None, str | None]:
    """The ridgehop preset of a Meshtastic `LoRaConfig`, as (preset, None), or (None, why it can't be used).

    Field and enum names are those of meshtastic/protobufs `meshtastic/config.proto`, message `Config.LoRaConfig`:
    `use_preset`, `region` (enum `RegionCode`) and `modem_preset` (enum `ModemPreset`). presets.yaml uses the same
    value names as its region and modem preset keys, so the name is `meshtastic/<RegionCode name>/<ModemPreset name>`.
    Names come from the installed library's enums; numbers it can't name fall back to `_REGION_CODES` and
    `_MODEM_PRESETS`.
    """
    if lora is None:
        return None, "the device didn't report its LoRa config"
    if not lora.use_preset:
        return None, "the device's LoRa config has use_preset off (custom bandwidth / spreading factor)"
    region = _enum_name(lora.RegionCode, lora.region, _REGION_CODES)
    modem = _enum_name(lora.ModemPreset, lora.modem_preset, _MODEM_PRESETS)
    if region is None or modem is None:
        unknown = [f"region {lora.region}"] if region is None else []
        unknown += [f"modem preset {lora.modem_preset}"] if modem is None else []
        return None, (
            f"the device's LoRa {' and '.join(unknown)} {'are' if len(unknown) > 1 else 'is'} unknown to the installed "
            "meshtastic library, which may be older than the device's firmware"
        )
    if region == "UNSET":
        return None, "the device's LoRa region is UNSET"
    name = f"meshtastic/{region}/{modem}"
    if name not in radio.preset_names():
        return None, f"the device's LoRa config ({region}, {modem}) has no ridgehop preset"
    return name, None


def from_meshtastic(
    port: str | None = None, host: str | None = None, preset: str | None = None
) -> tuple[list[dict], list[str]]:
    """Nodes with a known position from a Meshtastic device's node database (USB serial or TCP), and warnings.

    Uses the documented `interface.nodes` table of the official `meshtastic` library (pip install ridgehop[meshtastic]).
    Antenna heights aren't in the node database, so every node gets the default 2 m. Without `preset`, every node gets
    the device's own preset from `interface.localNode.localConfig.lora` (see `device_preset`); when that can't be
    used, nodes keep no preset (so the default applies) and a warning says why. An explicit `preset` always wins: the
    device's config isn't read and nodes keep no preset, so the caller's preset applies.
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
    warnings: list[str] = []
    try:
        node_preset = None
        if preset is None:
            local = getattr(iface, "localNode", None)
            node_preset, why = device_preset(getattr(getattr(local, "localConfig", None), "lora", None))
            if why:
                warnings.append(f"{why}; using the default preset {radio.DEFAULT_PRESET} (set one with --preset)")
        rows = []
        for node_id, n in (iface.nodes or {}).items():
            pos = n.get("position") or {}
            if pos.get("latitude") is None or pos.get("longitude") is None:
                continue
            user = n.get("user") or {}
            name = user.get("longName") or node_id
            rows.append({"name": name, "lat": pos["latitude"], "lon": pos["longitude"], "preset": node_preset})
    finally:
        iface.close()
    if not rows:
        raise ValueError("the device knows no node with a position")
    return normalize(rows), warnings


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


def _cut_links(n: int, edges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Links whose removal increases the number of groups (bridges), sorted.

    A mesh has at most 50 nodes, so counting groups once per edge with the
    existing union-find is fast enough and needs no extra algorithm. Each
    link is returned once as ``(i, j)`` with ``i < j``; duplicate edges and
    reversed input order do not change the answer. The count is relative to
    the input as given, so an already disconnected mesh still reports the
    links that split one of its islands further.
    """
    unique = sorted({(min(i, j), max(i, j)) for i, j in edges})
    before = len(_components(n, unique))
    return [(i, j) for i, j in unique if len(_components(n, [e for e in unique if e != (i, j)])) > before]


def _cut_nodes(n: int, edges: list[tuple[int, int]]) -> list[int]:
    """Nodes whose removal disconnects the rest of the mesh (articulation points).

    A removed node is always its own group, so counting groups naively would
    make every node critical (a leaf would count too). The removed node's own
    singleton is therefore excluded: what is compared is the number of groups
    the *remaining* nodes form, so a leaf and a node in a cycle are both
    correctly not critical. Sorted, so the output is deterministic.
    """
    unique = sorted({(min(i, j), max(i, j)) for i, j in edges})

    def remaining_groups(without: int | None) -> int:
        groups = _components(n, [e for e in unique if without is None or without not in e])
        return len([g for g in groups if without is None or g != [without]])

    before = remaining_groups(None)
    return [node for node in range(n) if remaining_groups(node) > before]


def _plan_candidates(nodes: list[dict]) -> tuple[list[dict], list[tuple[float, float]], float]:
    """Deterministic high-point candidates and coverage probe grid over the mesh bounding box."""
    lat0 = sum(nd["lat"] for nd in nodes) / len(nodes)
    lon0 = sum(nd["lon"] for nd in nodes) / len(nodes)
    nx, ny = repeater._to_xy([nd["lat"] for nd in nodes], [nd["lon"] for nd in nodes], lat0, lon0)
    span = max(float(nx.max() - nx.min()), float(ny.max() - ny.min()), 2000.0)
    pad = min(max(0.25 * span, 1500.0), 15000.0)
    x0, x1 = float(nx.min()) - pad, float(nx.max()) + pad
    y0, y1 = float(ny.min()) - pad, float(ny.max()) + pad

    xs = np.linspace(x0, x1, PLAN_GRID)
    ys = np.linspace(y0, y1, PLAN_GRID)
    gx, gy = np.meshgrid(xs, ys)
    lats, lons = repeater._to_latlon(gx, gy, lat0, lon0)
    z = terrain.elevation(lats.ravel(), lons.ravel()).reshape(gx.shape)
    gx_f, gy_f, z_f = gx.ravel(), gy.ravel(), z.ravel()

    spacing = max(xs[1] - xs[0], ys[1] - ys[0])
    min_sep = max(2.0 * spacing, 300.0)
    picked: list[int] = []
    for i in np.argsort(-z_f, kind="stable"):
        if np.any(np.hypot(gx_f[i] - nx, gy_f[i] - ny) < repeater.MIN_HOP_M):
            continue
        if all(np.hypot(gx_f[i] - gx_f[j], gy_f[i] - gy_f[j]) >= min_sep for j in picked):
            picked.append(int(i))
            if len(picked) == PLAN_CANDIDATES:
                break

    off = np.linspace(-spacing, spacing, 5)
    ox, oy = (v.ravel() for v in np.meshgrid(off, off))
    cands: list[dict] = []
    for i in picked:
        la, lo = repeater._to_latlon(gx_f[i] + ox, gy_f[i] + oy, lat0, lon0)
        zz = terrain.elevation(la, lo)
        j = int(np.argmax(zz))
        clat, clon = float(la[j]), float(lo[j])
        cx, cy = repeater._to_xy(clat, clon, lat0, lon0)
        if np.any(np.hypot(cx - nx, cy - ny) < repeater.MIN_HOP_M):
            continue
        if any(np.hypot(cx - c["_x"], cy - c["_y"]) < repeater.MIN_HOP_M for c in cands):
            continue
        cands.append({"lat": clat, "lon": clon, "elevation_m": float(zz[j]), "_x": float(cx), "_y": float(cy)})
    for c in cands:
        del c["_x"], c["_y"]

    px = np.linspace(x0, x1, PLAN_PROBES)
    py = np.linspace(y0, y1, PLAN_PROBES)
    pgx, pgy = np.meshgrid(px, py)
    plats, plons = repeater._to_latlon(pgx.ravel(), pgy.ravel(), lat0, lon0)
    probes = [(float(la), float(lo)) for la, lo in zip(plats, plons, strict=True)]
    cell_area_km2 = ((x1 - x0) / PLAN_PROBES) * ((y1 - y0) / PLAN_PROBES) / 1e6
    return cands, probes, cell_area_km2


def _probe_mask(pt: tuple[float, float], h_m: float, probes: list[tuple[float, float]], r: dict) -> np.ndarray:
    mask = np.zeros(len(probes), dtype=bool)
    for k, q in enumerate(probes):
        if abs(pt[0] - q[0]) < 1e-9 and abs(pt[1] - q[1]) < 1e-9:
            mask[k] = True
            continue
        if terrain.great_circle(pt, q, 2)[2] < repeater.MIN_HOP_M:
            mask[k] = True
            continue
        prof = terrain.profile(pt, q, 15)
        if link.evaluate(prof, r, h_m, 2.0)["margin_db"] >= 0:
            mask[k] = True
    return mask


def _plan_next_nodes(
    nodes: list[dict],
    margin: np.ndarray,
    radios: dict[str | None, dict],
    default_preset: str | None,
    *,
    max_new: int,
    repeater_height_m: float,
    explain: bool,
) -> list[dict]:
    """Greedily pick up to max_new sites maximising connected nodes and newly covered area."""
    if not 1 <= max_new <= MAX_PLAN_NEW:
        raise ValueError(f"max_new must be between 1 and {MAX_PLAN_NEW}")
    link._check_height(repeater_height_m, "repeater_height_m")
    cands, probes, cell_km2 = _plan_candidates(nodes)
    if not cands:
        return []

    plan_preset = nodes[0]["preset"] or default_preset
    r = radios[plan_preset]
    covered = np.zeros(len(probes), dtype=bool)
    for nd in nodes:
        nd_r = radios[nd["preset"] or default_preset]
        covered |= _probe_mask((nd["lat"], nd["lon"]), nd["height_m"], probes, nd_r)
    cand_cov = [_probe_mask((c["lat"], c["lon"]), repeater_height_m, probes, r) for c in cands]

    active = [dict(nd) for nd in nodes]
    edges = [(i, j) for i in range(len(active)) for j in range(i + 1, len(active)) if margin[i, j] >= 0]
    cand_margins: list[list[float]] = []
    for c in cands:
        ms = []
        for nd in active:
            if radios[nd["preset"] or default_preset]["preset"] != r["preset"]:
                ms.append(float("nan"))
                continue
            prof = _profile((c["lat"], c["lon"]), (nd["lat"], nd["lon"]))
            ms.append(float(link.evaluate(prof, r, repeater_height_m, nd["height_m"])["margin_db"]))
        cand_margins.append(ms)

    used: set[int] = set()
    planned: list[dict] = []
    for step in range(1, max_new + 1):
        comps_before = _components(len(active), edges)
        size_before = {i: len(g) for g in comps_before for i in g}
        best_idx, best_key, best_info = None, None, None
        for idx in range(len(cands)):
            if idx in used:
                continue
            ms = cand_margins[idx]
            reached = [(i, ms[i]) for i in range(len(active)) if not np.isnan(ms[i]) and ms[i] >= 0]
            new_idx = len(active)
            new_edges = edges + [(new_idx, i) for i, _ in reached]
            comps_after = _components(new_idx + 1, new_edges)
            size_after = {i: len(g) for g in comps_after for i in g}
            newly_connected = sum(1 for i in range(len(active)) if size_after[i] > size_before[i])
            comp_reduction = len(comps_before) - len(comps_after)
            new_cov = float(np.sum(cand_cov[idx] & ~covered) * cell_km2)
            valid_ms = [m for m in ms if not np.isnan(m)]
            weakest = min((m for _, m in reached), default=max(valid_ms, default=-999.0))
            key = (comp_reduction, newly_connected, len(reached), round(new_cov, 4), round(weakest, 3), -idx)
            if best_key is None or key > best_key:
                best_idx, best_key = idx, key
                best_info = (reached, comps_before, comps_after, newly_connected, new_cov, weakest)
        if best_idx is None or best_info is None:
            break
        used.add(best_idx)
        c = cands[best_idx]
        reached, comps_before, comps_after, newly_connected, new_cov, weakest = best_info
        reached_names = [active[i]["name"] for i, _ in reached]
        covered |= cand_cov[best_idx]
        new_node = {
            "name": f"planned-{step}",
            "lat": c["lat"],
            "lon": c["lon"],
            "height_m": repeater_height_m,
            "preset": plan_preset,
        }
        new_id = len(active)
        active.append(new_node)
        edges.extend((new_id, i) for i, _ in reached)
        for j, other in enumerate(cands):
            if j not in used:
                prof = _profile((other["lat"], other["lon"]), (c["lat"], c["lon"]))
                cand_margins[j].append(float(link.evaluate(prof, r, repeater_height_m, repeater_height_m)["margin_db"]))
        reason = (
            f"merges {len(comps_before)}→{len(comps_after)} groups, "
            f"reaches {len(reached_names)} node(s) ({', '.join(reached_names) or 'none'}), "
            f"adds {new_cov:.1f} km² coverage, weakest link {weakest:+.1f} dB"
        )
        item = {
            "rank": step,
            "name": new_node["name"],
            "lat": c["lat"],
            "lon": c["lon"],
            "elevation_m": round(c["elevation_m"], 1),
            "height_m": repeater_height_m,
            "connects_nodes": reached_names,
            "components_before": len(comps_before),
            "components_after": len(comps_after),
            "newly_connected_nodes": newly_connected,
            "new_coverage_km2": round(new_cov, 2),
            "weakest_link_db": round(weakest, 1),
            "verdict": link.verdict(weakest),
        }
        if explain:
            item["reason"] = reason
            item["explanation"] = {
                "links": [
                    {"to": active[i]["name"], "margin_db": round(m, 1), "verdict": link.verdict(m)} for i, m in reached
                ],
                "components_before": len(comps_before),
                "components_after": len(comps_after),
                "newly_connected_nodes": newly_connected,
                "new_coverage_km2": round(new_cov, 2),
            }
        planned.append(item)
    return planned


def mesh_check(
    nodes: list[dict],
    preset: str | None = None,
    *,
    max_nodes: int = MAX_NODES,
    bridges: bool = True,
    max_bridges: int = MAX_BRIDGES,
    repeater_height_m: float = 5.0,
    plan_new: int = 0,
    explain: bool = False,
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
    dist_m = np.zeros((n, n))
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
                d = terrain._distance_rad((a["lat"], a["lon"]), (b["lat"], b["lon"])) * terrain.EARTH_RADIUS_M
                dist_m[i, j] = dist_m[j, i] = d
                links.append({**pair, "verdict": "incompatible", "margin_db": None, "distance_km": None})
                continue
            prof = _profile((a["lat"], a["lon"]), (b["lat"], b["lon"]))
            dist_m[i, j] = dist_m[j, i] = prof["distance_m"]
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
    for i, nd in enumerate(nodes):
        # Open the planner on this node, with a range out to its farthest other node (whatever its preset).
        nd["site_planner_url"] = export.site_planner_url(
            (nd["lat"], nd["lon"]),
            radios[nd["preset"] or preset],
            nd["height_m"],
            SITE_PLANNER_RX_HEIGHT_M,
            float(dist_m[i].max()) / 1000,
        )
    edges = [(i, j) for i in range(n) for j in range(i + 1, n) if margin[i, j] >= 0]
    comps = _components(n, edges)
    strong = _components(n, [(i, j) for i, j in edges if margin[i, j] >= link.MARGIN_OK_DB])
    # The single points of failure, on the same edges as the groups: losing one
    # of these splits the mesh, so it is where a backup is worth it (#247).
    cut_node_idx = _cut_nodes(n, edges)
    cut_link_idx = _cut_links(n, edges)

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
    critical_nodes = [names[i] for i in cut_node_idx]
    critical_links = [
        {"a": names[i], "b": names[j], "margin_db": round(float(margin[i, j]), 1)} for i, j in cut_link_idx
    ]
    if critical_nodes or critical_links:
        # Name the worst dependency so the sentence is actionable, not just a count.
        if critical_nodes:
            summary += (
                f" If {critical_nodes[0]} goes down, the mesh splits"
                f" ({len(critical_nodes)} critical node(s),"
                f" {len(critical_links)} critical link(s))."
            )
        else:
            summary += f" {len(critical_links)} link(s) are single points of failure."
    plan = (
        _plan_next_nodes(
            nodes,
            margin,
            radios,
            preset,
            max_new=plan_new,
            repeater_height_m=repeater_height_m,
            explain=explain,
        )
        if plan_new > 0
        else []
    )
    out = {
        "summary": summary,
        "verdict": verdict,
        "nodes": nodes,
        "links": links,
        "critical_nodes": critical_nodes,
        "critical_links": critical_links,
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
    if plan_new > 0:
        out["plan"] = plan
    return out


def to_geojson(result: dict) -> dict:
    """Links as LineStrings (property `verdict`), nodes and suggested repeaters as Points.

    Every feature carries `critical` (bool), so a consumer can style single
    points of failure without knowing which list they came from (#247).
    """
    pos = {nd["name"]: [nd["lon"], nd["lat"]] for nd in result["nodes"]}
    critical_nodes = set(result.get("critical_nodes", ()))
    critical_links = {frozenset((lk["a"], lk["b"])) for lk in result.get("critical_links", ())}
    feats = [
        {
            "type": "Feature",
            "properties": {k: v for k, v in lk.items() if k not in ("a", "b")}
            | {"name": f"{lk['a']} – {lk['b']}", "critical": frozenset((lk["a"], lk["b"])) in critical_links},
            "geometry": {"type": "LineString", "coordinates": [pos[lk["a"]], pos[lk["b"]]]},
        }
        for lk in result["links"]
        if lk["verdict"] != "incompatible"
    ]
    feats += [
        {
            "type": "Feature",
            "properties": {"name": nd["name"], "kind": "node", "critical": nd["name"] in critical_nodes},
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
