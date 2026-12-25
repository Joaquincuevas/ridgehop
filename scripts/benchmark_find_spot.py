"""Do the spots that the web map's "Find a spot" suggests also connect on the CLI's terrain? (docs/decisions.md D8)

Random links that do not connect on their own, in six hilly regions. The web map's search runs on AWS Terrain Tiles,
as in the browser, and its first spot is then scored on Copernicus GLO-30. Neither terrain is the truth: this measures
how much the suggestion depends on the terrain source, not how it does in the field.

uv run python scripts/benchmark_find_spot.py [--links 50]
"""

from __future__ import annotations

import argparse
import functools
import json
import math
import urllib.request

import numpy as np

from ridgehop import radio, repeater, webmap

URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/12/{}/{}.png"
REGIONS = {
    "Santiago": (-33.42, -70.62, "meshtastic/ANZ/LONG_FAST"),
    "Zurich": (47.33, 8.55, "meshtastic/EU_868/LONG_FAST"),
    "San Francisco": (37.83, -122.25, "meshtastic/US/LONG_FAST"),
    "Rio de Janeiro": (-22.94, -43.28, "meshtastic/BR_902/LONG_FAST"),
    "Lisbon": (38.76, -9.27, "meshtastic/EU_868/LONG_FAST"),
    "Medellin": (6.25, -75.57, "meshtastic/US/LONG_FAST"),
}


@functools.cache
def _tile(x: int, y: int) -> np.ndarray:
    from rasterio.io import MemoryFile

    with urllib.request.urlopen(URL.format(x, y), timeout=60) as res, MemoryFile(res.read()) as mem, mem.open() as ds:
        r, g, b = ds.read()[:3].astype(float)
    return r * 256 + g + b / 256 - 32768


def browser_elevation(lats, lons) -> np.ndarray:
    """The same bilinear sampling as sampleElevation() in docs/site/playground/core.js."""
    n = 256 * 2**12
    s = np.sin(np.radians(np.asarray(lats)))
    px = (np.asarray(lons) + 180) / 360 * n - 0.5
    py = (0.5 - np.log((1 + s) / (1 - s)) / (4 * math.pi)) * n - 0.5
    x0, y0 = np.floor(px).astype(int), np.floor(py).astype(int)
    fx, fy = px - x0, py - y0

    def at(xs, ys):
        return np.array([_tile(x // 256, y // 256)[y % 256, x % 256] for x, y in zip(xs, ys, strict=True)])

    top = at(x0, y0) * (1 - fx) + at(x0 + 1, y0) * fx
    bottom = at(x0, y0 + 1) * (1 - fx) + at(x0 + 1, y0 + 1) * fx
    return np.maximum(top * (1 - fy) + bottom * fy, 0)


def random_link(rng, lat: float, lon: float):
    """3 to 15 km long, starting within about 10 km of the region's centre."""
    a = (lat + rng.uniform(-0.08, 0.08), lon + rng.uniform(-0.1, 0.1))
    d, t = rng.uniform(3, 15) / 111.32, rng.uniform(0, 2 * math.pi)
    return a, (a[0] + d * math.sin(t), a[1] + d * math.cos(t) / math.cos(math.radians(lat)))


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--links", type=int, default=50, help="random links per region")
    args = ap.parse_args()
    spots: list[dict] = []
    links = tried = 0
    for k, (lat, lon, preset) in enumerate(REGIONS.values()):
        rng = np.random.default_rng(k)
        r = radio.resolve(preset)
        for _ in range(args.links):
            a, b = random_link(rng, lat, lon)
            search = webmap.SpotSearch(a, b, preset, browser_elevation)
            p = search.step()
            while p["done"] < p["total"]:
                p = search.step()
            res = search.result()
            if res["direct"]["verdict"] != "unreachable":
                continue
            tried += 1
            found = [s for s in res["spots"] if s["verdict"] != "unreachable"]
            links += bool(found)
            best_margin = max((s["margin_db"] for s in found), default=None)
            for i, s in enumerate(found):
                pt = tuple(s["at"])
                glo = min(repeater._hop(a, pt, r, 2, 2)["margin_db"], repeater._hop(pt, b, r, 2, 2)["margin_db"])
                spots.append({"first": i == 0, "best_margin": s["margin_db"] == best_margin, "ok": glo >= 0} | s)

    def share(rows: list[dict]) -> dict:
        return {"spots": len(rows), "connect_on_glo30": round(sum(s["ok"] for s in rows) / max(len(rows), 1), 2)}

    out = {
        "links_unreachable_on_their_own": tried,
        "links_with_a_spot": links,
        "first_spot": share([s for s in spots if s["first"]]),
        "spot_with_the_largest_margin": share([s for s in spots if s["best_margin"]]),
        "all_listed_by_nearby_ok": {n: share([s for s in spots if s["nearby_ok"] == n]) for n in range(5)},
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
