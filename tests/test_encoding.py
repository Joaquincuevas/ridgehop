"""Every text file ridgehop writes is UTF-8, also where the system encoding is another one, as on Windows (#304)."""

import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

NAMES = ["San Cristóbal", "Гора", "山顶"]
KML_NAME = ".//{http://www.opengis.net/kml/2.2}name"

# Python only reports a missing encoding= in an interpreter started with -X warn_default_encoding.
WRITERS = """
import json, sys
import numpy as np
from ridgehop import cli, server, terrain

terrain.elevation = lambda lats, lons: np.full(np.shape(np.atleast_1d(lats)), 500.0)
a, b = "-33.40,-70.60", "-33.41,-70.61"
for argv in (
    ["mesh", "nodes.json", "--no-repeaters", "--geojson", "mesh.geojson", "--kml", "mesh.kml", "--html", "mesh.html"],
    ["coverage", a, "--radius", "3", "--radials", "16", "--geojson", "cov.geojson", "--kml", "cov.kml"],
    ["check", a, b, "--kml", "check.kml", "--qth", ".", "--html", "check.html"],
    ["repeater", a, b, "--radius", "2", "--geojson", "rep.geojson"],
    ["profile", a, b, "--csv", "profile.csv"],
):
    assert cli.main(argv) != cli.EXIT_ERROR, argv
nodes = [server.Node(**n) for n in json.load(open("nodes.json", encoding="utf-8"))]
server.mesh_check(nodes, find_repeaters=False, export=True)
"""


def test_written_files_are_utf8(tmp_path):
    nodes = [{"name": n, "lat": -33.40 - i / 100, "lon": -70.60} for i, n in enumerate(NAMES)]
    (tmp_path / "nodes.json").write_text(json.dumps(nodes), encoding="utf-8")
    p = subprocess.run(
        [sys.executable, "-X", "warn_default_encoding", "-W", "error::EncodingWarning", "-c", WRITERS],
        cwd=tmp_path,
        env={**os.environ, "RIDGEHOP_CACHE": str(tmp_path / "cache"), "PYTHONIOENCODING": "utf-8"},
        capture_output=True,
        encoding="utf-8",
    )
    assert p.returncode == 0, p.stderr

    for folder in (tmp_path, tmp_path / "cache" / "mesh"):
        (kml,) = folder.glob("mesh*.kml")
        assert set(NAMES) <= {e.text for e in ET.parse(kml).iterfind(KML_NAME)}
        (geojson,) = folder.glob("mesh*.geojson")
        features = json.loads(geojson.read_text(encoding="utf-8"))["features"]
        assert set(NAMES) <= {f["properties"].get("name") for f in features}
    ET.parse(tmp_path / "cov.kml")
