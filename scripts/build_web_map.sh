#!/usr/bin/env bash
# Files the web map (docs/site/playground/) needs at site build time; none are committed (see .gitignore).
#   vendor/  Leaflet, the same copy the CLI's HTML maps embed
#   py/      the ridgehop wheel and its pure-Python dependency itmlogic, for Pyodide; py/wheels.txt lists them
#   wasm/    optional ridgehop_itm.wasm built from rust/wasm/ (falls back to Python itmlogic when absent)
# Run from the repository root before `mkdocs build` or `mkdocs serve` (the Pages workflow does).
set -euo pipefail
out=docs/site/playground
rm -rf "$out/vendor" "$out/py" "$out/wasm"
mkdir -p "$out/vendor" "$out/py"
cp src/ridgehop/assets/leaflet.min.js src/ridgehop/assets/leaflet.min.css src/ridgehop/assets/LICENSE.leaflet "$out/vendor/"
uv build --wheel --out-dir "$out/py"
itm=$(uv run python -c 'from importlib.metadata import version; print(version("itmlogic"))')
uvx pip download --quiet --no-deps --only-binary=:all: --dest "$out/py" "itmlogic==$itm"
(cd "$out/py" && ls -1 ./*.whl | sed 's|^\./||') > "$out/py/wheels.txt"
echo "web map files written to $out/vendor and $out/py:"
cat "$out/py/wheels.txt"

if command -v cargo >/dev/null 2>&1 && rustup target list --installed 2>/dev/null | grep -qx wasm32-unknown-unknown; then
  cargo build --manifest-path rust/Cargo.toml -p ridgehop-wasm --target wasm32-unknown-unknown --profile wasm
  mkdir -p "$out/wasm"
  cp rust/target/wasm32-unknown-unknown/wasm/ridgehop_wasm.wasm "$out/wasm/ridgehop_itm.wasm"
  echo "wasm written to $out/wasm/ridgehop_itm.wasm ($(wc -c < "$out/wasm/ridgehop_itm.wasm") bytes)"
elif [ "${RIDGEHOP_REQUIRE_WASM:-0}" = "1" ]; then
  echo "error: RIDGEHOP_REQUIRE_WASM=1 but cargo with wasm32-unknown-unknown target is not available" >&2
  exit 1
else
  echo "wasm skipped (no Rust wasm32-unknown-unknown toolchain; web map will use Python ITM)"
fi
