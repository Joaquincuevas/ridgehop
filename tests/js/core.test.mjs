// Unit tests for the web map's pure helpers: `node --test tests/js/`.
import assert from "node:assert/strict";
import test from "node:test";
import {
  MAX_PLACES,
  MAX_RECENT,
  addRecent,
  cliCommand,
  coverageLayout,
  decodeTerrarium,
  formatHash,
  hillshade,
  paintCoverage,
  parseHash,
  parseLatLon,
  parsePlace,
  parsePlaces,
  parseRecent,
  placeUrl,
  sampleElevation,
  tileMetersPerPixel,
  tilesFor,
  worldPixels,
} from "../../docs/site/playground/core.js";

const EXAMPLE = "#a=-33.42530,-70.63310&b=-33.39340,-70.58530&preset=meshtastic/US/LONG_FAST&ha=2&hb=10";

test("the example share link from #234 round-trips exactly", () => {
  const s = parseHash(EXAMPLE);
  assert.deepEqual(s, { a: [-33.4253, -70.6331], b: [-33.3934, -70.5853], preset: "meshtastic/US/LONG_FAST", ha: 2, hb: 10 });
  assert.equal(`#${formatHash(s)}`, EXAMPLE);
});

test("a Find a spot link keeps the third radio's height, and only then", () => {
  assert.equal(`#${formatHash(parseHash(`${EXAMPLE}&spot=2.5`))}`, `${EXAMPLE}&spot=2.5`);
  assert.equal(formatHash({ ...parseHash(EXAMPLE), spot: null }), EXAMPLE.slice(1));
  assert.equal(parseHash("#spot=-1").spot, undefined);
});

test("a coverage link needs only A, and only the circles the page offers", () => {
  const link = "a=-33.42530,-70.63310&preset=meshtastic/US/LONG_FAST&ha=8&hb=2&cover=20";
  assert.equal(formatHash(parseHash(link)), link);
  assert.equal(formatHash({ ...parseHash(link), cover: null }), link.replace("&cover=20", ""));
  for (const bad of ["", "0", "-10", "7", "1000", "x"]) assert.equal(parseHash(`#cover=${bad}`).cover, undefined);
  assert.equal(parseHash(EXAMPLE).cover, undefined);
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

test("recent links: newest first, no repeats, at most MAX_RECENT", () => {
  const item = (n) => ({ hash: `a=1.00000,${n}.00000&b=2.00000,2.00000&preset=x/Y`, verdict: "reachable", margin_db: 3 });
  let list = [];
  for (let n = 0; n < MAX_RECENT + 3; n++) list = addRecent(list, item(n));
  assert.equal(list.length, MAX_RECENT);
  assert.deepEqual(list[0], item(MAX_RECENT + 2));
  list = addRecent(list, item(5));
  assert.equal(list.filter((r) => r.hash === item(5).hash).length, 1);
  assert.deepEqual(list[0], item(5));
  assert.deepEqual(parseRecent(JSON.stringify(list)), list);
});

test("recent links: broken or foreign storage is ignored", () => {
  assert.deepEqual(parseRecent(null), []);
  assert.deepEqual(parseRecent("{oops"), []);
  assert.deepEqual(parseRecent('{"a":1}'), []);
  const good = { hash: "a=1.00000,1.00000&b=2.00000,2.00000&preset=x/Y", verdict: "marginal", margin_db: 0 };
  assert.deepEqual(parseRecent(JSON.stringify([null, { hash: "a=1,1" }, { ...good, margin_db: "3" }, good])), [good]);
  assert.deepEqual(parseRecent(JSON.stringify([good]), () => false), []);
});

test("a place name is looked up, a readable position is not", () => {
  for (const name of ["Cerro San Cristóbal", "Boulder, Colorado", "90210", "110 00", "10001-1234", "SE1 9GF", "N1 5SN", "100 Mile House", "Ñuñoa", "富士山", "Weston 5"]) {
    assert.deepEqual(parsePlace(name), { query: name });
  }
  assert.deepEqual(parsePlace("  Mt   Diablo "), { query: "Mt Diablo" });
  assert.deepEqual(parsePlace(" -33.42530, -70.63310 "), { point: [-33.4253, -70.6331] });
  assert.deepEqual(parsePlace("-33.4253 -70.6331"), { point: [-33.4253, -70.6331] });
  assert.equal(parsePlace("   "), null);
  assert.equal(parsePlace(null), null);
});

test("anything else that looks like a position stays in the browser", () => {
  for (const text of [
    "33.4253° S, 70.6331° W", "33°25'31\"S 70°37'59\"W", "33 25 31 S 70 37 59 W", "S 33.4253 W 70.6331", "33.4253 south, 70.6331 west",
    "-33,4253 -70,6331", "-33,4253; -70,6331", "−33.4253, −70.6331", "(-33.4, -70.6)", "-33.4253", "-33.4253,", "95.5, 200.1",
    "lat: -33.4, lon: -70.6", "latitude -33 longitude -70", "geo:-33.4253,-70.6331", "https://www.google.com/maps/@-33.4253,-70.6331,15z",
    "home -33.4253,-70.6331",
  ]) {
    assert.deepEqual(parsePlace(text), { coordinates: true }, text);
  }
});

test("the search request carries the name and nothing else about the visitor", () => {
  const url = new URL(placeUrl("Cerro Ñielol & co #1"));
  assert.equal(url.origin + url.pathname, "https://nominatim.openstreetmap.org/search");
  assert.deepEqual(Object.fromEntries(url.searchParams), { q: "Cerro Ñielol & co #1", format: "jsonv2", limit: String(MAX_PLACES) });
});

test("search answers: names, bounds as [south-west, north-east], and nothing invalid", () => {
  const peak = { lat: "-33.4251", lon: "-70.6333", type: "peak", display_name: "Cerro San Cristóbal, Santiago, Chile", boundingbox: ["-33.4252", "-33.4250", "-70.6334", "-70.6332"] };
  assert.deepEqual(parsePlaces([peak]), [
    { name: "Cerro San Cristóbal", detail: "peak · Santiago, Chile", at: [-33.4251, -70.6333], bounds: [[-33.4252, -70.6334], [-33.425, -70.6332]] },
  ]);
  assert.equal(parsePlaces([{ ...peak, type: "administrative" }])[0].detail, "Santiago, Chile");
  assert.equal(parsePlaces([{ ...peak, type: "bus_stop", display_name: "Fiji" }])[0].detail, "bus stop");
  // Fiji and others cross the date line; a missing or broken box falls back to the point too.
  for (const boundingbox of [["-21", "-12", "-180", "180"], undefined, ["a", "b", "c", "d"], []]) {
    assert.equal(parsePlaces([{ ...peak, boundingbox }])[0].bounds, null);
  }
  assert.deepEqual(parsePlaces([null, {}, { ...peak, lat: "x" }, { ...peak, lat: "99" }, { ...peak, display_name: 3 }]), []);
  assert.equal(parsePlaces(Array(20).fill(peak)).length, MAX_PLACES);
  assert.throws(() => parsePlaces({ error: "Bandwidth limit exceeded" }));
});

test("every pixel of a coverage image shows the point of the sweep that is there", () => {
  const rad = Math.PI / 180;
  const R = 6371008.8;
  const size = 256;
  const grid = { radials: 120, points: 200, step_m: 150 };
  const yOf = (lat) => Math.log(Math.tan(Math.PI / 4 + (lat * rad) / 2));
  for (const [lat0, lon0] of [[-33.4, -70.6], [0, 179.95], [64, 25]]) {
    const { bounds: [[south, west], [north, east]], index } = coverageLayout([lat0, lon0], 30_000, grid, size);
    assert.equal(index[0], -1); // corners are outside the circle
    for (const [direction, point] of [[0, 190], [30, 190], [60, 100], [90, 190], [13, 150], [101, 60]]) {
      // The same great-circle formula as coverage.destination() in Python.
      const [th, d, p1] = [direction * 3 * rad, ((point + 1) * grid.step_m) / R, lat0 * rad];
      const lat = Math.asin(Math.sin(p1) * Math.cos(d) + Math.cos(p1) * Math.sin(d) * Math.cos(th));
      const lon = lon0 + Math.atan2(Math.sin(th) * Math.sin(d) * Math.cos(p1), Math.cos(d) - Math.sin(p1) * Math.sin(lat)) / rad;
      const col = Math.floor(((lon - west) / (east - west)) * size);
      const row = Math.floor(((yOf(north) - yOf(lat / rad)) / (yOf(north) - yOf(south))) * size);
      const got = index[row * size + col];
      const off = Math.abs(Math.floor(got / grid.points) - direction);
      assert.ok(got >= 0 && Math.min(off, 120 - off) <= 1, `direction ${direction} at ${lat0}`);
      assert.ok(Math.abs((got % grid.points) - point) <= 2, `point ${point} at ${lat0}`); // a pixel is 1.6 points wide
    }
  }
});

test("a coverage image starts coarse: directions still to come borrow the nearest one", () => {
  const grid = { radials: 8, points: 2, step_m: 500 };
  const index = Int32Array.from([0, 1, 2 * 1, 2 * 4, -1]); // direction 0 twice, 1, 4, and outside
  const colors = [undefined, undefined, [2, 2, 2, 255], [3, 3, 3, 255]];
  const rgba = new Uint8ClampedArray(20).fill(9);
  const bands = new Uint8Array(16);
  paintCoverage(bands, index, grid, colors, rgba);
  assert.ok(rgba.every((v) => v === 0)); // nothing computed, nothing drawn
  bands.set([3, 1], 0);
  bands.set([2, 2], 2 * 4);
  paintCoverage(bands, index, grid, colors, rgba);
  assert.deepEqual([...rgba], [3, 3, 3, 255, 0, 0, 0, 0, 3, 3, 3, 255, 2, 2, 2, 255, 0, 0, 0, 0]);
});

test("hillshade: flat ground is one even tone, sun-facing slopes are brighter than away-facing, and edges match", () => {
  const w = 5;
  const h = 5;
  const flat = new Float32Array(w * h).fill(500);
  const flatRgba = hillshade(flat, w, h, 30);
  assert.equal(flatRgba.length, w * h * 4);
  const flatTone = flatRgba[0];
  for (let i = 0; i < w * h; i++) {
    assert.deepEqual([...flatRgba.slice(4 * i, 4 * i + 4)], [flatTone, flatTone, flatTone, 255]);
  }

  // Rising toward SE (+col, +row) faces the default NW light; rising toward NW faces away.
  const facingLight = new Float32Array(w * h);
  const facingAway = new Float32Array(w * h);
  for (let r = 0; r < h; r++) {
    for (let c = 0; c < w; c++) {
      facingLight[r * w + c] = (r + c) * 30;
      facingAway[r * w + c] = -(r + c) * 30;
    }
  }
  const bright = hillshade(facingLight, w, h, 30);
  const dark = hillshade(facingAway, w, h, 30);
  const centre = 4 * (2 * w + 2);
  assert.ok(bright[centre] > flatTone, `expected bright (${bright[centre]}) > flat (${flatTone})`);
  assert.ok(dark[centre] < flatTone, `expected dark (${dark[centre]}) < flat (${flatTone})`);
  // Border and corner pixels on a uniform slope match the interior (no half-slope seam at tile edges).
  for (let i = 0; i < w * h; i++) {
    assert.equal(bright[4 * i], bright[centre]);
    assert.equal(dark[4 * i], dark[centre]);
  }
});

test("tileMetersPerPixel halves per zoom level and shrinks with latitude", () => {
  const eq12 = tileMetersPerPixel(12, 2048);
  const eq13 = tileMetersPerPixel(13, 4096);
  assert.ok(eq12 > 37 && eq12 < 39);
  assert.ok(Math.abs(eq12 / eq13 - 2) < 1e-2);
  // Tile at ~60°N (y ≈ 0.29 * 2^12 = 1188) has about half the metres per pixel of the equator.
  const north = tileMetersPerPixel(12, 1188);
  assert.ok(north < eq12 * 0.55 && north > eq12 * 0.45);
});
