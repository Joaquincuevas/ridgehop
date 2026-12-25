"""How close is the web map's "See how far A reaches" to `ridgehop coverage`? (docs/decisions.md D10)

Both run the same sweep. The web map's runs on AWS Terrain Tiles, as in the browser, and the CLI's on Copernicus GLO-30.
Random sites in six hilly regions, 10 km around each one, both antennas at 2 m. Neither terrain is the truth: this
measures how much the map depends on the terrain source, not how it does in the field.

uv run python scripts/benchmark_coverage.py [--sites 5]
"""

from __future__ import annotations

import argparse
import json

import numpy as np
from benchmark_find_spot import REGIONS, browser_elevation

from ridgehop import coverage, radio, terrain, webmap

RADIUS_KM = 10.0


def compare(site, preset: str) -> dict:
    """Area-weighted agreement between the two maps of one site."""
    sweep = webmap.CoverageSweep(site, RADIUS_KM, preset, browser_elevation)
    p = sweep.step()
    while p["done"] < p["total"]:
        p = sweep.step(budget_s=1)
    cli, _, dists, _ = coverage.sweep(site, RADIUS_KM * 1000, radio.resolve(preset), 2, 2, webmap.RADIALS)
    web = sweep.margin
    area = np.broadcast_to(dists, cli.shape) / (dists.sum() * len(cli))  # a point stands for more ground farther out

    return {
        "same_colour": float(area[np.digitize(web, [0, 10]) == np.digitize(cli, [0, 10])].sum()),
        "same_connects_or_not": float(area[(web >= 0) == (cli >= 0)].sum()),
        "web_share": float(area[web >= 0].sum()),
        "cli_share": float(area[cli >= 0].sum()),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--sites", type=int, default=5, help="random sites per region")
    args = ap.parse_args()
    out, everything = {}, []
    for k, (name, (lat, lon, preset)) in enumerate(REGIONS.items()):
        rng = np.random.default_rng(100 + k)
        rows = []
        while len(rows) < args.sites:
            site = (lat + rng.uniform(-0.08, 0.08), lon + rng.uniform(-0.1, 0.1))
            if terrain.elevation(*site)[0] > 0:  # not in the sea
                rows.append(compare(site, preset))
        everything += rows
        out[name] = summary(rows)
    out["all"] = summary(everything)
    print(json.dumps(out, indent=2))


def summary(rows: list[dict]) -> dict:
    def mean(key: str) -> float:
        return round(float(np.mean([r[key] for r in rows])), 3)

    return {
        "sites": len(rows),
        "same_colour": mean("same_colour"),
        "same_connects_or_not": mean("same_connects_or_not"),
        "worst_site_same_connects_or_not": round(min(r["same_connects_or_not"] for r in rows), 3),
        "share_that_connects": {"web": mean("web_share"), "cli": mean("cli_share")},
        "largest_difference_in_share": round(max(abs(r["web_share"] - r["cli_share"]) for r in rows), 3),
    }


if __name__ == "__main__":
    main()
