"""Command line: `ridgehop` alone runs the MCP server (stdio or Streamable HTTP); subcommands answer in a terminal.

Exit codes follow the verdict so scripts and CI can use them: 0 reachable, 1 marginal, 2 unreachable, 3 error.
"""

import argparse
import csv
import difflib
import json
import logging
import os
import re
import shlex
import shutil
import sys
import xml.etree.ElementTree as ET
from importlib.metadata import version
from pathlib import Path

from ridgehop import coverage as cov
from ridgehop import evaluate as ev
from ridgehop import export, link, mesh, mesh_coverage, radio, repeater, terrain, viewer

GPX_NS = "http://www.topografix.com/GPX/1/1"
ET.register_namespace("", GPX_NS)
EXIT = {"reachable": 0, "marginal": 1, "unreachable": 2}
EXIT_ERROR = 3
COORD = re.compile(r"^\s*-?\d+(\.\d+)?\s*,\s*-?\d+(\.\d+)?\s*$")
MAIDENHEAD = re.compile(r"[A-R]{2}[0-9]{2}(?:[A-X]{2}(?:[0-9]{2})?)?", re.ASCII | re.IGNORECASE)
COLORS = {"reachable": "32", "marginal": "33", "unreachable": "31", "incompatible": "90", "bold": "1", "dim": "2"}
_color = True  # main() sets it from --no-color


def maidenhead(s: str) -> tuple[float, float]:
    """Return the centre (lat, lon) of a validated Maidenhead locator."""
    s = s.upper()
    # Each pair gives longitude first, then latitude. Start at the square's southwest corner.
    lon = (ord(s[0]) - ord("A")) * 20 - 180 + int(s[2]) * 2
    lat = (ord(s[1]) - ord("A")) * 10 - 90 + int(s[3])
    width, height = 2.0, 1.0
    if len(s) >= 6:
        width /= 24
        height /= 24
        lon += (ord(s[4]) - ord("A")) * width
        lat += (ord(s[5]) - ord("A")) * height
    if len(s) == 8:
        width /= 10
        height /= 10
        lon += int(s[6]) * width
        lat += int(s[7]) * height
    return lat + height / 2, lon + width / 2


def coords(s: str) -> tuple[float, float]:
    """argparse type for decimal coordinates or a Maidenhead locator."""
    s = s.strip()
    if MAIDENHEAD.fullmatch(s):
        return maidenhead(s)
    if not COORD.match(s):
        raise argparse.ArgumentTypeError(f"expected lat,lon or a Maidenhead locator (e.g. FF46ql), got '{s}'")
    lat, lon = (float(v) for v in s.split(","))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise argparse.ArgumentTypeError(f"lat,lon out of range: '{s}'")
    return lat, lon


def _paint(text: str, style: str) -> str:
    if not _color or not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
        return text
    return f"\033[{COLORS.get(style, '0')}m{text}\033[0m"


def _table(rows: list[list[str]], header: list[str], styles: list[str | None] | None = None) -> str:
    """Plain aligned table; `styles` colours whole rows (by verdict)."""
    widths = [max(len(str(c)) for c in col) for col in zip(header, *rows, strict=True)]
    fmt = "  ".join(f"{{:{'<' if i == 0 else '>'}{w}}}" for i, w in enumerate(widths))
    lines = [_paint(fmt.format(*header), "bold")]
    for k, row in enumerate(rows):
        line = fmt.format(*[str(c) for c in row])
        style = styles[k] if styles else None
        lines.append(_paint(line, style) if style else line)
    return "\n".join(lines)


def _kv(pairs: list[tuple[str, str]]) -> str:
    w = max(len(k) for k, _ in pairs)
    return "\n".join(f"{_paint(k.ljust(w), 'dim')}  {v}" for k, v in pairs)


def _verdict(v: str) -> str:
    return _paint(v.upper(), v)


def _dist(km: float, units: str) -> str:
    """Distance in km (metric) or miles (imperial)."""
    if units == "imperial":
        return f"{km / 1.609344:.2f} mi"
    return f"{km:.2f} km"


def _height(m: float, units: str, signed: bool = False) -> str:
    """Height or vertical obstruction in metres (metric) or feet (imperial)."""
    value, suffix = (m / 0.3048, "ft") if units == "imperial" else (m, "m")
    return f"{value:+.0f} {suffix}" if signed else f"{value:.0f} {suffix}"


def _mast(m: float, units: str) -> str:
    """Antenna height for --min-height output, preserving 0.5 m steps."""
    if units == "imperial":
        return f"{m / 0.3048:.1f} ft"
    return f"{m:g} m"


def _min_height_line(mh: dict, current_verdict: str, units: str) -> str:
    """One plain sentence summarising a --min-height search."""
    end = mh["end"]
    who = {"a": "A", "b": "B", "both": "A and B"}[end]
    rh = mh["reachable_height_m"]
    marg = mh["marginal_height_m"]
    max_h = _mast(mh["max_height_m"], units)
    if rh is not None:
        if current_verdict == "reachable" and rh == mh["start_height_m"]:
            verb = "are" if end == "both" else "is"
            return f"{who} {verb} already reachable at {_mast(rh, units)}."
        need = "need antennas" if end == "both" else "needs an antenna"
        extra = f" (marginal from {_mast(marg, units)})" if marg is not None and marg < rh else ""
        return f"{who} {need} at {_mast(rh, units)} to be reachable{extra}."
    if marg is not None:
        return f"No height for {who} up to {max_h} is reachable (marginal from {_mast(marg, units)})."
    return f"No height for {who} up to {max_h} makes the link reachable or marginal."


def _emit(args, data: dict, human: str) -> None:
    if args.json:
        print(json.dumps(data, indent=2, default=float))
    else:
        print(human)


def _radio_overrides(args) -> dict:
    return {
        "freq_mhz": args.freq,
        "tx_power_dbm": args.power,
        "antenna_gain_a_dbi": args.gain_a,
        "antenna_gain_b_dbi": args.gain_b,
    }


def _check_geojson(a, b, r: dict) -> dict:
    """Build the A→B link and its main obstruction as GeoJSON."""
    line = {
        "name": "A → B",
        "verdict": r["verdict"],
        "margin": f"{r['margin_db']:+.1f} dB",
        "distance": f"{r['distance_km']:.2f} km",
    }
    feats = [
        {
            "type": "Feature",
            "properties": line,
            "geometry": {"type": "LineString", "coordinates": [[a[1], a[0]], [b[1], b[0]]]},
        }
    ]
    if r["obstructions"]:  # empty when nothing intrudes into 60 % of the first Fresnel zone
        m = r["main_obstruction"]
        lat, lon = cov.destination(a[0], a[1], terrain.bearing_deg(a, b), m["distance_km"] * 1000)
        props = {
            "name": "main obstruction",
            "from A": f"{m['distance_km']:.2f} km",
            "above line": f"{m['above_line_m']:+.0f} m",
            "terrain": f"{m['terrain_m']:.0f} m",
            "Fresnel clear": f"{m['fresnel_clearance_ratio']:.0%}",
        }
        feats.append({"type": "Feature", "properties": props, "geometry": {"type": "Point", "coordinates": [lon, lat]}})

    return {"type": "FeatureCollection", "features": feats}


def _check_kml(a, b, r: dict) -> str:
    """The A→B line styled by verdict and, if the path has one, a point on it at the main obstruction."""
    fc = _check_geojson(a, b, r)
    return export.geojson_to_kml(fc, f"ridgehop check {a[0]:.5f},{a[1]:.5f} → {b[0]:.5f},{b[1]:.5f}")


def _check_gpx(a, b, r: dict) -> str:
    """Export the two check endpoints as a GPX 1.1 document."""
    root = ET.Element(
        f"{{{GPX_NS}}}gpx",
        {
            "version": "1.1",
            "creator": "ridgehop",
        },
    )

    for name, point, elevation in (
        ("A", a, r.get("elevation_a_m")),
        ("B", b, r.get("elevation_b_m")),
    ):
        waypoint = ET.SubElement(
            root,
            f"{{{GPX_NS}}}wpt",
            {"lat": str(point[0]), "lon": str(point[1])},
        )

        if elevation is not None:
            ET.SubElement(waypoint, f"{{{GPX_NS}}}ele").text = str(elevation)

        ET.SubElement(waypoint, f"{{{GPX_NS}}}name").text = name

    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def _check_oneline(a: tuple[float, float], b: tuple[float, float], r: dict) -> str:
    """One line per link for scripts and logs: verdict, margin, distance and both points."""
    return (
        f"{r['verdict']} {r['margin_db']:+.1f} dB {r['distance_km']:.1f} km "
        f"{a[0]:.5f},{a[1]:.5f} -> {b[0]:.5f},{b[1]:.5f}"
    )


def cmd_check(args) -> int:
    r = link.link_check(
        args.a,
        args.b,
        args.preset,
        height_a_m=args.height_a,
        height_b_m=args.height_b,
        clutter=args.clutter,
        min_height=args.min_height,
        max_height_m=args.max_height,
        **_radio_overrides(args),
    )
    m = r["main_obstruction"]
    rows = [
        ("verdict", _verdict(r["verdict"])),
        ("margin", f"{r['margin_db']:+.1f} dB"),
        ("distance", _dist(r["distance_km"], args.units)),
        ("bearings", f"A→B {r['bearing_a_to_b_deg']:.1f}°   B→A {r['bearing_b_to_a_deg']:.1f}°"),
        ("line of sight", "yes" if r["line_of_sight"] else f"no, blocked by {_height(m['above_line_m'], args.units)}"),
        (
            "Fresnel",
            "blocked"
            if not r["line_of_sight"]
            else f"{r['fresnel_min_clearance_ratio']:.0%} of the first zone clear"
            + (" (ok)" if r["fresnel_clear"] else " (< 60 %)"),
        ),
        (
            "path loss",
            f"{r['itm_loss_db']:.1f} dB ITM ({r['propagation_mode']}), free space {r['free_space_loss_db']:.0f} dB",
        ),
        ("received", f"{r['received_power_dbm']:.1f} dBm vs sensitivity {r['radio']['sensitivity_dbm']:.1f} dBm"),
        ("radio", f"{r['radio']['preset']}, {r['radio']['frequency_mhz']:.3f} MHz, {r['radio']['tx_power_dbm']:g} dBm"),
    ]
    out = _kv(rows)
    if r["obstructions"]:
        obs = [
            [
                _dist(o["distance_km"], args.units),
                _height(o["terrain_m"], args.units),
                _height(o["above_line_m"], args.units, signed=True),
                f"{o['fresnel_clearance_ratio']:.0%}",
            ]
            for o in r["obstructions"]
        ]
        out += "\n\n" + _table(obs, ["from A", "terrain", "above line", "Fresnel clear"])
    if mh := r.get("min_height"):
        out += "\n\n" + _min_height_line(mh, r["verdict"], args.units)
    for w in r["warnings"]:
        out += "\n" + _paint(f"warning: {w}", "marginal")
    if args.site_planner_url:
        out += f"\n\nSite Planner: {r['site_planner_url']}"
    files = []
    if args.kml:
        Path(args.kml).write_text(_check_kml(args.a, args.b, r), encoding="utf-8")
        r["kml_path"] = args.kml
        files.append(("KML", args.kml))
    if args.geojson:
        fc = _check_geojson(args.a, args.b, r)
        Path(args.geojson).write_text(json.dumps(fc, default=float), encoding="utf-8")
        r["geojson_path"] = args.geojson
        files.append(("GeoJSON", args.geojson))
    if args.gpx:
        Path(args.gpx).write_text(_check_gpx(args.a, args.b, r), encoding="utf-8")
        r["gpx_path"] = args.gpx
        files.append(("GPX", args.gpx))
    if args.qth:
        qth_dir = Path(args.qth)
        qth_dir.mkdir(parents=True, exist_ok=True)
        qth_a = qth_dir / "A.qth"
        qth_b = qth_dir / "B.qth"
        qth_a.write_text(export.qth("A", args.a[0], args.a[1], args.height_a), encoding="utf-8")
        qth_b.write_text(export.qth("B", args.b[0], args.b[1], args.height_b), encoding="utf-8")
        r["qth_paths"] = [str(qth_a), str(qth_b)]
        files.append(("QTH", f"{qth_a}, {qth_b}"))
    if args.html:
        viewer.write_html(viewer.render_check(args.a, args.b, r), args.html)
        r["html_path"] = args.html
        files.append(("HTML", args.html))
    if files:
        out += f"\n\n{_kv(files)}"
    if args.oneline and not args.json:
        out = _check_oneline(args.a, args.b, r)
    _emit(args, r, out)
    return EXIT[r["verdict"]]


def _repeater_geojson(a, b, s: dict) -> dict:
    """A, B and the candidate sites as Points, the best candidate's hops as LineStrings, plus the relay chain if any."""

    def feature(kind: str, coordinates: list, **props) -> dict:
        return {"type": "Feature", "properties": props, "geometry": {"type": kind, "coordinates": coordinates}}

    def hops(role: str, sites: list[dict], results: list[dict]) -> list[dict]:
        path = [[a[1], a[0]], *([p["lon"], p["lat"]] for p in sites), [b[1], b[0]]]
        return [
            feature("LineString", [start, end], role=role, **{k: h[k] for k in ("margin_db", "verdict", "distance_km")})
            for start, end, h in zip(path[:-1], path[1:], results, strict=True)
        ]

    feats = [feature("Point", [p[1], p[0]], role="endpoint", name=name) for name, p in (("A", a), ("B", b))]
    feats += [
        feature(
            "Point",
            [c["lon"], c["lat"]],
            role="candidate",
            **{k: c[k] for k in ("elevation_m", "min_margin_db", "verdict")},
        )
        for c in s["candidates"]
    ]
    if s["candidates"]:
        best = s["candidates"][0]
        feats += hops("hop", [best], [best["hop_a_to_repeater"], best["hop_repeater_to_b"]])
    if chain := s.get("chain"):
        feats += [
            feature("Point", [p["lon"], p["lat"]], role="chain_repeater", elevation_m=p["elevation_m"])
            for p in chain["repeaters"]
        ]
        feats += hops("chain_hop", chain["repeaters"], chain["hops"])
    return {"type": "FeatureCollection", "features": feats}


def cmd_repeater(args) -> int:
    s = repeater.suggest_repeater(
        args.a,
        args.b,
        args.preset,
        search_radius_km=args.radius,
        height_a_m=args.height_a,
        height_b_m=args.height_b,
        repeater_height_m=args.repeater_height,
        max_repeaters=args.max_repeaters,
    )
    rows, styles = [], []
    for c in s["candidates"]:
        rows.append(
            [
                f"{c['lat']:.5f},{c['lon']:.5f}",
                f"{c['elevation_m']:.0f} m",
                f"{c['hop_a_to_repeater']['margin_db']:+.1f}",
                f"{c['hop_repeater_to_b']['margin_db']:+.1f}",
                c["verdict"],
            ]
        )
        styles.append(c["verdict"])
    out = s["summary"] + "\n\n" + _table(rows, ["repeater", "elevation", "A→R dB", "R→B dB", "verdict"], styles)
    chain = s.get("chain")
    if chain:
        hops = [
            [f"hop {k + 1}", f"{h['distance_km']:.1f} km", f"{h['margin_db']:+.1f}", h["verdict"]]
            for k, h in enumerate(chain["hops"])
        ]
        sites = ", ".join(f"{p['lat']:.5f},{p['lon']:.5f} ({p['elevation_m']:.0f} m)" for p in chain["repeaters"])
        out += f"\n\nRelay chain via {sites}\n" + _table(
            hops, ["", "distance", "margin dB", "verdict"], [h["verdict"] for h in chain["hops"]]
        )
    files = []
    if args.geojson:
        fc = _repeater_geojson(args.a, args.b, s)
        Path(args.geojson).write_text(json.dumps(fc, default=float), encoding="utf-8")
        s["geojson_path"] = args.geojson
        files.append(("GeoJSON", args.geojson))
    if args.html:
        viewer.write_html(viewer.render_repeater(args.a, args.b, s), args.html)
        s["html_path"] = args.html
        files.append(("HTML", args.html))
    for w in s.get("warnings", []):
        out += "\n" + _paint(f"warning: {w}", "marginal")
    if files:
        out += f"\n\n{_kv(files)}"
    _emit(args, s, out)
    best = [c["min_margin_db"] for c in s["candidates"]] + ([chain["min_margin_db"]] if chain else [])
    return EXIT[link.verdict(max(best))] if best else EXIT["unreachable"]


def _copy(src: str, dst: str | None) -> None:
    if dst:
        shutil.copyfile(src, dst)


def cmd_coverage(args) -> int:
    c = cov.coverage(
        args.point,
        args.radius,
        args.preset,
        height_m=args.height,
        rx_height_m=args.rx_height,
        radials=args.radials,
        png=bool(args.png or args.kmz),
        kml=bool(args.kml),
    )
    _copy(c["geojson_path"], args.geojson)
    if args.kml:
        _copy(c["kml_path"], args.kml)
    if args.png:
        _copy(c["png"]["path"], args.png)
    if args.kmz:
        fc = json.loads(Path(c["geojson_path"]).read_text(encoding="utf-8"))
        name = f"ridgehop coverage {args.point[0]:.5f}, {args.point[1]:.5f}"
        kmz_bytes = export.coverage_kmz(fc, Path(c["png"]["path"]).read_bytes(), c["png"]["bounds"], name)
        Path(args.kmz).write_bytes(kmz_bytes)
        c["kmz_path"] = args.kmz
    st = c["stats"]
    rows = [[b, f"{st[b]['area_km2']:.1f}", f"{st[b]['max_distance_km']:.1f}"] for b in ("reachable", "marginal")]
    out = c["summary"] + "\n\n" + _table(rows, ["band", "area km²", "farthest km"], ["reachable", "marginal"])
    files = [("GeoJSON", args.geojson or c["geojson_path"])]
    files += [("KML", args.kml)] if args.kml else []
    files += [("KMZ", args.kmz)] if args.kmz else []
    files += [("PNG", args.png)] if args.png else []
    if args.html:
        viewer.write_html(viewer.render_coverage(args.point, c), args.html)
        c["html_path"] = args.html
        files.append(("HTML", args.html))
    out += "\n\n" + _kv(files)
    for w in c.get("warnings", []):
        out += "\n" + _paint(f"warning: {w}", "marginal")
    if args.site_planner_url:
        out += f"\n\nSite Planner: {c['site_planner_url']}"
    _emit(args, c, out)
    return (
        EXIT["reachable"]
        if st["reachable"]["area_km2"] > 0
        else EXIT["marginal" if st["marginal"]["area_km2"] else "unreachable"]
    )


def cmd_profile(args) -> int:
    p = terrain.profile(args.a, args.b, args.samples)
    z = p["elevation_m"]
    fallback = p.get("terrain_fallback", [])
    data: dict = {
        "distance_km": p["distance_m"] / 1000,
        "step_m": p["step_m"],
        "elevations_m": [round(float(v), 1) for v in z],
        "min_m": float(z.min()),
        "max_m": float(z.max()),
        "attribution": terrain.attribution(fallback),
    }
    if fallback:
        data["terrain_fallback"] = fallback
    if fw := terrain.fallback_warning(fallback):
        data["warnings"] = [fw]
    cols = min(len(z), shutil.get_terminal_size((80, 20)).columns - 10)
    idx = [round(k * (len(z) - 1) / (cols - 1)) for k in range(cols)]
    lo, hi = float(z.min()), float(z.max())
    levels = " ▁▂▃▄▅▆▇█"
    spark = "".join(levels[round((float(z[i]) - lo) / ((hi - lo) or 1) * 8)] for i in idx)
    out = _kv(
        [
            ("distance", f"{_dist(data['distance_km'], args.units)}, {len(z)} points every {p['step_m']:.0f} m"),
            (
                "elevation",
                f"A {_height(z[0], args.units)}, B {_height(z[-1], args.units)}, "
                f"min {_height(lo, args.units)}, max {_height(hi, args.units)}",
            ),
        ]
    )
    if args.csv:
        with Path(args.csv).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["index", "distance_m", "lat", "lon", "elevation_m"])
            for i, (lat, lon, elevation) in enumerate(zip(p["lats"], p["lons"], z, strict=True)):
                writer.writerow([i, round(i * p["step_m"], 1), lat, lon, elevation])
        out += "\n" + _kv([("CSV", args.csv)])
    text = out + "\n\n" + spark
    for w in data.get("warnings", []):
        text += "\n" + _paint(f"warning: {w}", "marginal")
    _emit(args, data, text)
    return 0


def cmd_evaluate(args) -> int:
    s = ev.run(args.path)
    cmd = f"ridgehop evaluate {shlex.quote(args.path)}" + "".join(
        f" --{k} {shlex.quote(v)}" for k, v in (("report", args.report), ("png", args.png)) if v
    )
    if args.png:
        ev.render_png(s, args.png)
    if args.report:
        png = (
            args.png and Path(os.path.relpath(Path(args.png).resolve(), Path(args.report).resolve().parent)).as_posix()
        )
        Path(args.report).write_text(ev.markdown(s, cmd, png), encoding="utf-8")
    label = " (preliminary)" if s["preliminary"] else ""
    rows = [
        [f"{c['threshold_db']:+.0f} dB", str(c["tp"]), str(c["fp"]), str(c["fn"]), str(c["tn"])]
        + [ev.pct(c["accuracy"])]
        for c in s["confusion"]
    ]
    out = f"{s['reports']} reports, {s['independent']} independent sites{label}\n\n" + _table(
        rows, ["threshold", "TP", "FP", "FN", "TN", "accuracy (95% CI)"]
    )
    _emit(args, s, out)
    return 0


def cmd_presets(args) -> int:
    names = radio.preset_names()
    if args.region:
        regions = sorted({n.split("/")[1] for n in names})
        names = [n for n in names if n.split("/")[1].upper() == args.region.upper()]
        if not names:
            msg = f"no presets for region '{args.region}'"
            matches = difflib.get_close_matches(args.region.upper(), [r.upper() for r in regions], n=3)
            if matches:
                msg += f". Did you mean: {', '.join(matches)}?"
            raise ValueError(msg)
    if args.search:
        query = args.search.lower()
        names = [n for n in names if query in n.lower()]
        if not names:
            raise ValueError(f"no presets match '{args.search}'")
    if not args.details:
        _emit(args, {"presets": names}, "\n".join(names))
        return 0
    presets = []
    for name in names:
        r = radio.resolve(name)
        presets.append(
            {
                "name": name,
                "frequency_mhz": round(r["frequency_mhz"], 4),
                "spreading_factor": r["spreading_factor"],
                "bandwidth_khz": r["bandwidth_khz"],
                "tx_power_dbm": r["tx_power_dbm"],
                "sensitivity_dbm": round(r["sensitivity_dbm"], 1),
            }
        )
    rows = [
        [
            p["name"],
            f"{p['frequency_mhz']:.3f}",
            p["spreading_factor"],
            f"{p['bandwidth_khz']:g}",
            f"{p['tx_power_dbm']:g}",
            f"{p['sensitivity_dbm']:.1f}",
        ]
        for p in presets
    ]
    _emit(args, {"presets": presets}, _table(rows, ["preset", "MHz", "SF", "BW kHz", "TX dBm", "sensitivity dBm"]))
    return 0


def cmd_mesh(args) -> int:
    warnings: list[str] = []
    if args.file:
        nodes = mesh.load(args.file)
    elif args.port or args.host:
        nodes, warnings = mesh.from_meshtastic(port=args.port, host=args.host, preset=args.preset)
    else:
        raise ValueError("give a nodes file (JSON or CSV), --port or --host")
    res = mesh.mesh_check(
        nodes,
        args.preset,
        max_nodes=args.max_nodes,
        bridges=not args.no_repeaters,
        repeater_height_m=args.repeater_height,
        plan_new=args.max_new if args.plan else 0,
        explain=args.explain,
    )
    warnings = [*warnings, *res.get("warnings", [])]
    res["warnings"] = warnings
    cov_fc = mesh_coverage.add_to(res, args.preset, args.coverage_radius) if args.coverage else None
    if args.geojson:
        Path(args.geojson).write_text(json.dumps(mesh.to_geojson(res, cov_fc)), encoding="utf-8")
    if args.kml:
        Path(args.kml).write_text(mesh.to_kml(res, cov_fc), encoding="utf-8")
    if args.png:
        res["png"] = {"path": args.png, "bounds": mesh.render_png(res, Path(args.png))}
    if args.html:
        viewer.write_html(viewer.render_mesh(res, coverage_fc=cov_fc), args.html)
        res["html_path"] = args.html
    rows = [
        [f"{lk['a']} ↔ {lk['b']}", "" if lk["distance_km"] is None else f"{lk['distance_km']:.1f}"]
        + ["" if lk["margin_db"] is None else f"{lk['margin_db']:+.1f}", lk["verdict"]]
        for lk in sorted(res["links"], key=lambda lk: -(lk["margin_db"] if lk["margin_db"] is not None else -1e9))
    ]
    out = res["summary"] + "".join("\n" + _paint(f"warning: {w}", "marginal") for w in warnings)
    out += "\n\n" + _table(rows, ["link", "km", "margin dB", "verdict"], [lk[3] for lk in rows])
    groups = [f"  {k + 1}. {', '.join(g)}" for k, g in enumerate(res["components"])]
    out += "\n\n" + _paint("groups", "bold") + "\n" + "\n".join(groups)
    if res["critical_nodes"] or res["critical_links"]:
        out += "\n\n" + _paint("single points of failure", "bold")
        for name in res["critical_nodes"]:
            out += f"\n  node {name}: the mesh splits without it"
        for lk in res["critical_links"]:
            out += f"\n  link {lk['a']} ↔ {lk['b']}: {lk['margin_db']:+.1f} dB, the mesh splits without it"
    if res["bridges"]:
        out += "\n\n" + _paint("repeaters to join groups", "bold")
        for b in res["bridges"]:
            r = b["repeater"]
            where = (
                "none found"
                if r is None
                else (
                    f"{r['lat']:.5f},{r['lon']:.5f} ({r['elevation_m']:.0f} m): {_verdict(r['verdict'])}, "
                    f"weakest hop {r['min_margin_db']:+.1f} dB"
                )
            )
            out += f"\n  {b['between'][0]} ↔ {b['between'][1]}: {where}"
    if res.get("plan"):
        out += "\n\n" + _paint("suggested next nodes", "bold")
        prows = [
            [
                f"#{p['rank']} {p['lat']:.5f},{p['lon']:.5f}",
                f"{p['elevation_m']:.0f} m",
                str(len(p["connects_nodes"])),
                f"+{p['new_coverage_km2']:.1f} km²",
                f"{p['weakest_link_db']:+.1f}",
                p["verdict"],
            ]
            for p in res["plan"]
        ]
        out += "\n" + _table(
            prows,
            ["site", "elevation", "reaches", "new area", "weakest dB", "verdict"],
            [p["verdict"] for p in res["plan"]],
        )
        if args.explain:
            for p in res["plan"]:
                out += f"\n  #{p['rank']}: {p['reason']}"
    if args.coverage:
        c = res["coverage"]
        crows = [
            [nd["name"]] + [f"{nd[k]:.1f}" for k in ("reachable_km2", "marginal_km2", "only_this_node_km2")]
            for nd in c["nodes"]
        ]
        out += f"\n\n{_paint('coverage', 'bold')}\n{c['summary']}\n\n"
        out += _table(crows, ["node", "reachable km²", "marginal km²", "only this node km²"])
        for nd in c["not_merged"]:
            out += "\n" + _paint(f"not merged: {nd['name']} uses {nd['preset']}, not {c['preset']}", "marginal")
    if args.site_planner_url:
        out += "\n\n" + _paint("Site Planner", "bold")
        out += "".join(f"\n  {nd['name']}: {nd['site_planner_url']}" for nd in res["nodes"])
    if args.html:
        out += f"\n\n{_kv([('HTML', args.html)])}"
    _emit(args, res, out)
    return EXIT[res["verdict"]]


def cmd_tiles_fetch(args: argparse.Namespace) -> int:
    lat, lon = args.around
    res = terrain.fetch_tiles(lat, lon, args.radius)
    mb = res["total_bytes"] / (1024 * 1024)
    text = (
        f"Fetched {len(res['downloaded'])} tile(s), {len(res['cached'])} already cached, "
        f"{len(res['ocean'])} ocean ({mb:.1f} MB in {res['cache_dir']})."
    )
    _emit(args, res, text)
    return 0


def cmd_tiles_list(args: argparse.Namespace) -> int:
    info = terrain.cache_info()
    mb = info["total_bytes"] / (1024 * 1024)
    lines = [f"{info['tile_count']} tile(s) cached ({mb:.1f} MB) in {info['cache_dir']}"]
    for t in info["tiles"]:
        lines.append(f"  {t['name']}  {t['size_bytes'] / (1024 * 1024):.1f} MB")
    _emit(args, info, "\n".join(lines))
    return 0


def cmd_tiles_clear(args: argparse.Namespace) -> int:
    res = terrain.clear_cache(older_than_days=args.older_than)
    mb = res["freed_bytes"] / (1024 * 1024)
    text = f"Removed {res['removed']} tile(s) ({mb:.1f} MB freed, {res['remaining']} remaining)."
    _emit(args, res, text)
    return 0


def _endpoint_args(p: argparse.ArgumentParser) -> None:
    point = "as lat,lon in decimal degrees or a 4-, 6- or 8-character Maidenhead locator"
    p.add_argument("a", type=coords, help=f"point A {point} (e.g. -33.4253,-70.6331 or FF46ql)")
    p.add_argument("b", type=coords, help=f"point B {point} (e.g. -33.3497,-70.5178 or FF46rm)")


def _radio_args(p: argparse.ArgumentParser, gains: bool = True) -> None:
    p.add_argument("--preset", help=f"radio preset (default {radio.DEFAULT_PRESET}); see `ridgehop presets`")
    if gains:
        p.add_argument("--freq", type=float, help="override the frequency (MHz)")
        p.add_argument("--power", type=float, help="override the TX power (dBm)")
        p.add_argument("--gain-a", type=float, help="antenna gain at A (dBi, default 2)")
        p.add_argument("--gain-b", type=float, help="antenna gain at B (dBi, default 2)")


def _units_arg(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--units",
        choices=("metric", "imperial"),
        default="metric",
        help="distance and height units in the text output (default metric)",
    )


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="ridgehop",
        description="LoRa link planning over real terrain. Without a command it runs the MCP server.",
        epilog=(
            "Exit codes: 0 reachable, 1 marginal, 2 unreachable, 3 error. "
            "Coordinates are lat,lon or Maidenhead locators (square centre)."
        ),
    )
    ap.add_argument("--version", action="version", version=f"ridgehop {version('ridgehop')}")
    ap.add_argument(
        "--offline",
        action="store_true",
        default=False,
        help="use cached terrain tiles only; never download from Copernicus (also RIDGEHOP_OFFLINE=1)",
    )
    ap.add_argument(
        "--transport",
        choices=("stdio", "http"),
        default="stdio",
        help="MCP transport when running the server (default: stdio)",
    )
    ap.add_argument("--http", action="store_true", help="shorthand for --transport http (Streamable HTTP)")
    ap.add_argument(
        "--host", dest="http_host", default="127.0.0.1", help="bind address for HTTP transport (default: 127.0.0.1)"
    )
    ap.add_argument("--port", dest="http_port", type=int, default=8000, help="port for HTTP transport (default: 8000)")
    sub = ap.add_subparsers(dest="command", metavar="command")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="print the full result as JSON")
    common.add_argument("--no-color", action="store_true", help="no colours, even on a terminal")
    common.add_argument(
        "--offline",
        action="store_true",
        default=argparse.SUPPRESS,
        help="use cached terrain tiles only (also RIDGEHOP_OFFLINE=1)",
    )

    p = sub.add_parser(
        "check",
        parents=[common],
        help="will A reach B?",
        epilog="example:\n  ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _endpoint_args(p)
    _radio_args(p)
    _units_arg(p)
    p.add_argument("--height-a", type=float, default=2.0, help="antenna height at A above ground (m, default 2)")
    p.add_argument("--height-b", type=float, default=2.0, help="antenna height at B above ground (m, default 2)")
    p.add_argument(
        "--min-height",
        choices=link.MIN_HEIGHT_ENDS,
        help="find the lowest antenna height at A, B or both that makes the link reachable (0.5 m steps)",
    )
    p.add_argument(
        "--max-height",
        type=float,
        default=link.MIN_HEIGHT_MAX_M,
        help=f"maximum antenna height to test with --min-height (m, default {link.MIN_HEIGHT_MAX_M:g})",
    )
    p.add_argument("--clutter", action="store_true", help="experimental: apply ESA WorldCover 10 m clutter loss")
    p.add_argument("--site-planner-url", action="store_true", help="print a Meshtastic Site Planner link for A")
    p.add_argument("--kml", metavar="FILE", help="write the link and its main obstruction as KML (Google Earth)")
    p.add_argument("--geojson", metavar="FILE", help="write the link and its main obstruction as GeoJSON")
    p.add_argument("--gpx", metavar="FILE", help="write the two endpoints as a GPX 1.1 file")
    p.add_argument("--qth", metavar="DIR", help="write A.qth and B.qth site files for SPLAT! into DIR")
    p.add_argument("--html", metavar="FILE", help="write a self-contained interactive HTML map")
    p.add_argument(
        "--oneline",
        action="store_true",
        help="print one line: verdict, margin, distance and both points (for scripts and logs)",
    )
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("repeater", parents=[common], help="where to put a repeater (or a chain) between A and B")
    _endpoint_args(p)
    _radio_args(p, gains=False)
    p.add_argument("--max-repeaters", type=int, default=1, help="1-4; more than 1 also plans a relay chain")
    p.add_argument("--radius", type=float, help="search distance from the A-B line (km)")
    p.add_argument("--height-a", type=float, default=2.0, help="antenna height at A above ground (m, default 2)")
    p.add_argument("--height-b", type=float, default=2.0, help="antenna height at B above ground (m, default 2)")
    p.add_argument(
        "--repeater-height", type=float, default=5.0, help="antenna height for suggested sites (m, default 5)"
    )
    p.add_argument("--geojson", metavar="FILE", help="write the suggested sites and their hops as GeoJSON")
    p.add_argument("--html", metavar="FILE", help="write a self-contained interactive HTML map")
    p.set_defaults(func=cmd_repeater)

    p = sub.add_parser("coverage", parents=[common], help="area a node covers")
    p.add_argument("point", type=coords, help="site as lat,lon in decimal degrees or a Maidenhead locator")
    p.add_argument("--radius", type=float, default=10.0, help="km (default 10)")
    _radio_args(p, gains=False)
    p.add_argument("--height", type=float, default=2.0, help="antenna height (m, default 2)")
    p.add_argument("--rx-height", type=float, default=2.0, help="receiver height (m, default 2)")
    p.add_argument("--radials", type=int, default=120, help="number of radial lines, 8-720 (default 120)")
    p.add_argument("--png", metavar="FILE", help="write a transparent PNG overlay")
    p.add_argument("--geojson", metavar="FILE", help="write the coverage bands as GeoJSON")
    p.add_argument("--kml", metavar="FILE", help="write the coverage bands as KML (Google Earth)")
    p.add_argument("--kmz", metavar="FILE", help="write the coverage PNG and bands as KMZ (Google Earth)")
    p.add_argument("--html", metavar="FILE", help="write a self-contained interactive HTML map")
    p.add_argument("--site-planner-url", action="store_true", help="print a Meshtastic Site Planner link")
    p.set_defaults(func=cmd_coverage)

    p = sub.add_parser("profile", parents=[common], help="terrain profile between A and B")
    _endpoint_args(p)
    _units_arg(p)
    p.add_argument("--samples", type=int, help="number of points (default one every ~30 m)")
    p.add_argument("--csv", metavar="FILE", help="write distance, coordinates and elevation for each sample")
    p.set_defaults(func=cmd_profile)

    p = sub.add_parser("evaluate", parents=[common], help="compare predictions with observed field reports")
    p.add_argument("path", nargs="?", default="data/field-reports", help="directory of field reports, or one file")
    p.add_argument("--report", metavar="FILE", help="write the accuracy report as Markdown")
    p.add_argument("--png", metavar="FILE", help="write the calibration chart as PNG")
    p.set_defaults(func=cmd_evaluate)

    p = sub.add_parser("presets", parents=[common], help="list radio presets")
    p.add_argument("--region", help="only this region, e.g. ANZ, EU_868, US, AU915")
    p.add_argument("--search", metavar="TEXT", help="filter preset names by substring, ignoring case")
    p.add_argument(
        "--details", action="store_true", help="also show frequency, SF, bandwidth, TX power and sensitivity"
    )
    p.set_defaults(func=cmd_presets)

    p = sub.add_parser("mesh", parents=[common], help="analyse a real mesh: links, groups, isolated nodes")
    p.add_argument("file", nargs="?", help="nodes as JSON or CSV: name, lat, lon, optional height_m and preset")
    p.add_argument("--port", help="read node positions from a Meshtastic device on this serial port")
    p.add_argument("--host", help="read node positions from a Meshtastic device over TCP")
    _radio_args(p, gains=False)
    p.add_argument(
        "--max-nodes", type=int, default=mesh.MAX_NODES, help="maximum number of nodes (default %(default)s)"
    )
    p.add_argument("--no-repeaters", action="store_true", help="skip the repeater search between groups")
    p.add_argument("--plan", action="store_true", help="suggest where to add the next node(s)")
    p.add_argument("--max-new", type=int, default=1, help="number of new nodes to suggest with --plan (1-10)")
    p.add_argument("--explain", action="store_true", help="include the reason for each --plan suggestion")
    p.add_argument("--repeater-height", type=float, default=5.0, help="antenna height for suggested sites (m)")
    p.add_argument("--coverage", action="store_true", help="combined coverage of the nodes and the best node per area")
    p.add_argument("--coverage-radius", type=float, default=10.0, metavar="KM", help="km around each node (default 10)")
    p.add_argument("--geojson", metavar="FILE", help="links and nodes as GeoJSON")
    p.add_argument("--kml", metavar="FILE", help="links and nodes as KML")
    p.add_argument("--png", metavar="FILE", help="links coloured by verdict as a PNG")
    p.add_argument("--html", metavar="FILE", help="write a self-contained interactive HTML map")
    p.add_argument("--site-planner-url", action="store_true", help="print a Meshtastic Site Planner link per node")
    p.set_defaults(func=cmd_mesh)

    tp = sub.add_parser("tiles", help="pre-fetch and manage cached Copernicus GLO-30 terrain tiles")
    tsub = tp.add_subparsers(dest="tiles_command", metavar="action", required=True)
    tf = tsub.add_parser("fetch", parents=[common], help="download all tiles within a radius for offline field use")
    tf.add_argument(
        "--around",
        type=coords,
        required=True,
        metavar="LAT,LON",
        help="centre point as lat,lon or a Maidenhead locator",
    )
    tf.add_argument("--radius", type=float, required=True, metavar="KM", help="radius in km (0 < KM <= 500)")
    tf.set_defaults(func=cmd_tiles_fetch)
    tl = tsub.add_parser("list", parents=[common], help="list cached terrain tiles and disk usage")
    tl.set_defaults(func=cmd_tiles_list)
    tc = tsub.add_parser("clear", parents=[common], help="delete cached terrain tiles")
    tc.add_argument("--older-than", type=float, metavar="DAYS", help="only remove tiles older than DAYS")
    tc.set_defaults(func=cmd_tiles_clear)
    return ap


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    # argparse reads "-33.4,-70.6" as an option; a leading space makes it a positional and coords() strips it.
    argv = [" " + a if COORD.match(a) else a for a in argv]
    args = parser().parse_args(argv)
    global _color
    _color = not getattr(args, "no_color", False)
    prev_offline = terrain._offline
    terrain.set_offline(bool(getattr(args, "offline", False)))
    try:
        if args.command is None:
            return _serve(args)
        try:
            return args.func(args)
        except (ValueError, OSError) as e:
            print(f"ridgehop: error: {e}", file=sys.stderr)
            return EXIT_ERROR
    finally:
        terrain.set_offline(prev_offline)


def _serve(args) -> int:
    """Run the MCP server over stdio (default) or Streamable HTTP."""
    from ridgehop import server

    logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="ridgehop: %(message)s")
    if not (args.http or args.transport == "http"):
        server.mcp.run("stdio")
        return 0
    if not 1 <= args.http_port <= 65535:
        print(f"ridgehop: error: --port must be between 1 and 65535, got {args.http_port}", file=sys.stderr)
        return EXIT_ERROR
    if args.http_host not in ("127.0.0.1", "localhost", "::1"):
        logging.warning(
            "binding Streamable HTTP to %s without authentication; place behind a TLS + auth proxy", args.http_host
        )
    server.mcp.run("streamable-http", host=args.http_host, port=args.http_port)
    return 0


def run() -> None:
    """Console-script entry point; argparse usage errors already exit with 2, so map them to 3."""
    try:
        code = main()
    except SystemExit as e:
        code = e.code if e.code in (0, None) else EXIT_ERROR
    sys.exit(code)


if __name__ == "__main__":
    run()
