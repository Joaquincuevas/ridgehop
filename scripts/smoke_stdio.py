"""Smoke test: start `uvx --from <repo> ridgehop` and call every tool over stdio.

Usage:  uv run python scripts/smoke_stdio.py [--from SPEC]
Exits 0 when every tool answers as expected. SPEC defaults to this checkout; pass e.g. `ridgehop` to test the
published package.
"""

import argparse
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

REPO = Path(__file__).resolve().parents[1]
SAN_CRISTOBAL = {"lat": -33.4253, "lon": -70.6331}
MANQUEHUE = {"lat": -33.35082, "lon": -70.58222}
PROVIDENCIA = {"lat": -33.4261, "lon": -70.6106}
LO_BARNECHEA = {"lat": -33.3497, "lon": -70.5178}
ANZ = "meshtastic/ANZ/LONG_FAST"


async def call(session: ClientSession, tool: str, args: dict) -> dict:
    res = await session.call_tool(tool, args)
    assert not res.is_error, f"{tool}: {res.content}"
    return res.structured_content


async def main(spec: str) -> int:
    server = StdioServerParameters(command="uvx", args=["--from", spec, "ridgehop"])
    async with stdio_client(server) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        names = sorted(t.name for t in (await session.list_tools()).tools)
        assert names == [
            "coverage",
            "elevation_profile",
            "link_check",
            "list_presets",
            "mesh_check",
            "suggest_repeater",
        ], names

        f = await call(session, "list_presets", {})
        assert ANZ.split("/")[1] in f["families"]["meshtastic"]["regions"], f
        lp = await call(session, "list_presets", {"filter": "anz/long_fast"})
        assert [p["name"] for p in lp["presets"]] == [ANZ] and lp["presets"][0]["spreading_factor"] == 11, lp
        print(f"list_presets: {f['count']} presets, {ANZ} at {lp['presets'][0]['frequency_mhz']} MHz")

        p = await call(session, "elevation_profile", {"a": SAN_CRISTOBAL, "b": MANQUEHUE, "samples": 50})
        assert len(p["elevations_m"]) == 50 and 9 < p["distance_km"] < 10, p
        print(f"elevation_profile: {p['distance_km']:.2f} km, highest point {p['highest_point']['elevation_m']:.0f} m")

        r = await call(
            session, "link_check", {"a": SAN_CRISTOBAL, "b": MANQUEHUE, "preset": ANZ, "height_a_m": 10, "svg": True}
        )
        assert r["verdict"] == "reachable" and Path(r["html_path"]).exists() and Path(r["svg_path"]).exists(), r
        assert 0 <= r["bearing_a_to_b_deg"] < 360 and 0 <= r["bearing_b_to_a_deg"] < 360, r
        print(f"link_check: {r['summary']}")

        s = await call(session, "suggest_repeater", {"a": PROVIDENCIA, "b": LO_BARNECHEA, "preset": ANZ})
        assert s["direct_link"]["verdict"] == "unreachable" and s["candidates"][0]["verdict"] == "reachable", s
        assert Path(s["html_path"]).exists(), s
        print(f"suggest_repeater: {s['summary']}")

        c = await call(session, "coverage", {"point": SAN_CRISTOBAL, "radius_km": 3, "preset": ANZ, "png": True})
        assert c["stats"]["reachable"]["area_km2"] > 0 and Path(c["png"]["path"]).exists(), c
        assert Path(c["html_path"]).exists(), c
        print(f"coverage: {c['summary']}")
        bands = {"point": SAN_CRISTOBAL, "radius_km": 3, "preset": ANZ, "bands_db": [20, 10, 0, -10], "html": False}
        cb = await call(session, "coverage", bands)
        assert list(cb["stats"]) == ["ge_20_db", "10_to_20_db", "0_to_10_db", "-10_to_0_db"], cb
        print(f"coverage (bands_db): {cb['summary']}")

        nodes = [{"name": "San Cristobal", **SAN_CRISTOBAL, "height_m": 10}, {"name": "Manquehue", **MANQUEHUE}]
        m = await call(session, "mesh_check", {"nodes": nodes, "preset": ANZ})
        assert m["components"] == [["San Cristobal", "Manquehue"]] and m["links"][0]["verdict"] == "reachable", m
        assert Path(m["html_path"]).exists(), m
        print(f"mesh_check: {m['summary']}")

        bad = await session.call_tool("link_check", {"a": SAN_CRISTOBAL, "b": MANQUEHUE, "preset": "no_such"})
        assert bad.is_error and "unknown preset" in bad.content[0].text, bad.content
    print("OK")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="spec", default=str(REPO))
    sys.exit(asyncio.run(main(ap.parse_args().spec)))
