// Unit tests for the web map's pure helpers: `node --test tests/js/`.
import assert from "node:assert/strict";
import test from "node:test";
import {
  cliCommand,
  decodeTerrarium,
  formatHash,
  parseHash,
  parseLatLon,
  sampleElevation,
  tilesFor,
  worldPixels,
} from "../../docs/site/playground/core.js";

const EXAMPLE = "#a=-33.42530,-70.63310&b=-33.39340,-70.58530&preset=meshtastic/US/LONG_FAST&ha=2&hb=10";

test("the example share link from #234 round-trips exactly", () => {
  const s = parseHash(EXAMPLE);
  assert.deepEqual(s, { a: [-33.4253, -70.6331], b: [-33.3934, -70.5853], preset: "meshtastic/US/LONG_FAST", ha: 2, hb: 10 });
  assert.equal(`#${formatHash(s)}`, EXAMPLE);
});

test("invalid values in the hash are dropped, not fatal", () => {
  const s = parseHash("#a=999,1&b=foo&preset=<script>&ha=-3&hb=abc", () => true);
  assert.deepEqual(s, {});
  assert.deepEqual(parseHash("#preset=meshtastic/XX/NOPE", (p) => p === "meshtastic/US/LONG_FAST"), {});
  assert.deepEqual(parseHash(""), {});
});

test("coordinates accept a comma or spaces", () => {
  assert.deepEqual(parseLatLon(" -33.4, -70.6 "), [-33.4, -70.6]);
  assert.deepEqual(parseLatLon("-33.4 -70.6"), [-33.4, -70.6]);
  assert.equal(parseLatLon("91,0"), null);
  assert.equal(parseLatLon("FF46ql"), null);
});

test("cliCommand matches webmap.command() in Python", () => {
  const s = { a: [-33.4253, -70.6331], b: [-33.3934, -70.5853], preset: "meshtastic/US/LONG_FAST", ha: 2, hb: 10 };
  assert.equal(
    cliCommand(s),
    "uvx ridgehop check -33.42530,-70.63310 -33.39340,-70.58530 --preset meshtastic/US/LONG_FAST --height-a 2 --height-b 10",
  );
});

test("Terrarium pixels decode to metres", () => {
  // 32768 + 1000.5 m = R 131, G 232, B 128
  assert.deepEqual([...decodeTerrarium(new Uint8ClampedArray([131, 232, 128, 255]))], [1000.5]);
  assert.deepEqual([...decodeTerrarium(new Uint8ClampedArray([128, 0, 0, 255]))], [0]);
});

test("bilinear sampling interpolates between pixel centres and clamps the sea to 0 m", () => {
  // A synthetic world at zoom 1 (2×2 tiles) where elevation = global pixel x, so the result is the
  // fractional pixel coordinate itself.
  const zoom = 1;
  const tiles = new Map();
  for (const tx of [0, 1]) {
    for (const ty of [0, 1]) {
      const t = new Float32Array(65536);
      for (let i = 0; i < 65536; i++) t[i] = tx * 256 + (i % 256) - 100;
      tiles.set(`${tx}/${ty}`, t);
    }
  }
  const lats = [10, -20];
  const lons = [5.3, 90.7];
  const { px } = worldPixels(lats, lons, zoom);
  const { raw, elevation } = sampleElevation(lats, lons, tiles, zoom);
  for (let i = 0; i < lats.length; i++) assert.ok(Math.abs(raw[i] - (px[i] - 100)) < 1e-3);
  assert.deepEqual(tilesFor([0], [-179.99], zoom).sort(), ["0/0", "0/1", "1/0", "1/1"]);
  const sea = sampleElevation([0], [-170], tiles, zoom);
  assert.ok(sea.raw[0] < 0);
  assert.equal(sea.elevation[0], 0);
});
