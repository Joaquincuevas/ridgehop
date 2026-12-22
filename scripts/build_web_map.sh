#!/usr/bin/env bash
# Files the web map (docs/site/playground/) needs at site build time; none are committed (see .gitignore).
#   vendor/  Leaflet, the same copy the CLI's HTML maps embed
#   py/      the ridgehop wheel and its pure-Python dependency itmlogic, for Pyodide; py/wheels.txt lists them
# Run from the repository root before `mkdocs build` or `mkdocs serve` (the Pages workflow does).
set -euo pipefail
out=docs/site/playground
rm -rf "$out/vendor" "$out/py"
mkdir -p "$out/vendor" "$out/py"
cp src/ridgehop/assets/leaflet.min.js src/ridgehop/assets/leaflet.min.css src/ridgehop/assets/LICENSE.leaflet "$out/vendor/"
uv build --wheel --out-dir "$out/py"
itm=$(uv run python -c 'from importlib.metadata import version; print(version("itmlogic"))')
uvx pip download --quiet --no-deps --only-binary=:all: --dest "$out/py" "itmlogic==$itm"
(cd "$out/py" && ls -1 ./*.whl | sed 's|^\./||') > "$out/py/wheels.txt"
echo "web map files written to $out/vendor and $out/py:"
cat "$out/py/wheels.txt"
