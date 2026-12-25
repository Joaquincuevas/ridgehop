// Pure helpers for the web map: share-link format and terrain sampling. No DOM, so Node can test them
// (tests/js/core.test.mjs). The page itself is in app.js.

export const DEFAULTS = { preset: "meshtastic/US/LONG_FAST", ha: 2, hb: 2, spot: 2 };
export const MAX_HEIGHT_M = 3000;

// AWS Terrain Tiles (Terrarium PNG). Zoom 12 is about 38 m per pixel at the equator and finer at higher
// latitudes, close to the 30 m spacing ridgehop samples at. See docs/decisions.md D7.
export const TERRAIN_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png";
export const TERRAIN_ZOOM = 12;
export const MAX_LAT = 85; // Web Mercator tiles stop at about ±85.05°
// "Find a spot" reads an area, not a line: this many tiles (roughly 10 MB) is as much as it asks a phone to download.
export const MAX_SPOT_TILES = 150;

const PRESET_RE = /^[A-Za-z0-9_./-]{1,80}$/;

/** "lat,lon" (comma or spaces) to [lat, lon], or null when it is not a valid coordinate. */
export function parseLatLon(text) {
  const m = String(text ?? "").trim().match(/^(-?\d+(?:\.\d+)?)\s*(?:,|\s)\s*(-?\d+(?:\.\d+)?)$/);
  if (!m) return null;
  const lat = Number(m[1]);
  const lon = Number(m[2]);
  if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) return null;
  return [lat, lon];
}

export function formatLatLon(p) {
  return `${p[0].toFixed(5)},${p[1].toFixed(5)}`;
}

function parseHeight(text) {
  if (text === null || text === "") return null;
  const h = Number(text);
  return Number.isFinite(h) && h >= 0 && h <= MAX_HEIGHT_M ? h : null;
}

/**
 * Read a share link fragment: a=LAT,LON&b=LAT,LON&preset=NAME&ha=METRES&hb=METRES (see #234).
 * `spot=METRES` opens the "Find a spot" result instead, for a third radio with its antenna at that height.
 * Values that are not valid are dropped; `isPreset(name)` decides which preset names are known.
 */
export function parseHash(hash, isPreset = () => true) {
  const q = new URLSearchParams(String(hash ?? "").replace(/^#/, ""));
  const out = {};
  const a = parseLatLon(q.get("a"));
  const b = parseLatLon(q.get("b"));
  if (a) out.a = a;
  if (b) out.b = b;
  const preset = q.get("preset");
  if (preset && PRESET_RE.test(preset) && isPreset(preset)) out.preset = preset;
  for (const k of ["ha", "hb", "spot"]) {
    const h = parseHeight(q.get(k));
    if (h !== null) out[k] = h;
  }
  return out;
}

/** The fragment for a state, without "#"; the preset keeps its "/" readable. */
export function formatHash(s) {
  const parts = [];
  if (s.a) parts.push(`a=${formatLatLon(s.a)}`);
  if (s.b) parts.push(`b=${formatLatLon(s.b)}`);
  if (s.preset) parts.push(`preset=${encodeURIComponent(s.preset).replace(/%2F/gi, "/")}`);
  if (s.ha !== undefined && s.ha !== null) parts.push(`ha=${+s.ha}`);
  if (s.hb !== undefined && s.hb !== null) parts.push(`hb=${+s.hb}`);
  if (s.spot !== undefined && s.spot !== null) parts.push(`spot=${+s.spot}`);
  return parts.join("&");
}

export const MAX_RECENT = 8;

/** Recent links read from storage: anything that is not a complete, valid link is dropped. */
export function parseRecent(text, isPreset = () => true) {
  let list;
  try {
    list = JSON.parse(text ?? "[]");
  } catch {
    return [];
  }
  if (!Array.isArray(list)) return [];
  return list
    .filter((r) => {
      const h = parseHash(r?.hash, isPreset);
      return h.a && h.b && h.preset && typeof r.verdict === "string" && Number.isFinite(r.margin_db);
    })
    .slice(0, MAX_RECENT);
}

/** Put a link first; checking the same one again moves it up instead of repeating it. */
export function addRecent(list, item) {
  return [item, ...list.filter((r) => r.hash !== item.hash)].slice(0, MAX_RECENT);
}

/** Terrarium RGBA bytes (256×256) to elevation in metres. */
export function decodeTerrarium(rgba) {
  const out = new Float32Array(rgba.length / 4);
  for (let i = 0; i < out.length; i++) {
    out[i] = rgba[4 * i] * 256 + rgba[4 * i + 1] + rgba[4 * i + 2] / 256 - 32768;
  }
  return out;
}

/** Fractional global pixel coordinates (pixel centres at .0) of WGS84 points at a zoom level. */
export function worldPixels(lats, lons, zoom = TERRAIN_ZOOM) {
  const n = 256 * 2 ** zoom;
  const px = new Float64Array(lats.length);
  const py = new Float64Array(lats.length);
  for (let i = 0; i < lats.length; i++) {
    const s = Math.sin((lats[i] * Math.PI) / 180);
    px[i] = ((lons[i] + 180) / 360) * n - 0.5;
    py[i] = (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n - 0.5;
  }
  return { px, py, n };
}

/** The "x/y" keys of every tile that bilinear sampling of these points reads. */
export function tilesFor(lats, lons, zoom = TERRAIN_ZOOM) {
  const { px, py, n } = worldPixels(lats, lons, zoom);
  const keys = new Set();
  for (let i = 0; i < px.length; i++) {
    const x0 = Math.floor(px[i]);
    const y0 = Math.floor(py[i]);
    for (const x of [x0, x0 + 1]) {
      for (const y of [y0, y0 + 1]) {
        const xx = ((x % n) + n) % n;
        const yy = Math.min(Math.max(y, 0), n - 1);
        keys.add(`${Math.floor(xx / 256)}/${Math.floor(yy / 256)}`);
      }
    }
  }
  return [...keys];
}

/**
 * Bilinear elevation at each point from decoded tiles (`tiles.get("x/y")` → Float32Array of 65536).
 * Returns the raw values (negative over the sea) and the profile ridgehop uses (sea clamped to 0 m,
 * as the CLI treats ocean tiles).
 */
export function sampleElevation(lats, lons, tiles, zoom = TERRAIN_ZOOM) {
  const { px, py, n } = worldPixels(lats, lons, zoom);
  const at = (x, y) => {
    const xx = ((x % n) + n) % n;
    const yy = Math.min(Math.max(y, 0), n - 1);
    const t = tiles.get(`${Math.floor(xx / 256)}/${Math.floor(yy / 256)}`);
    if (!t) throw new Error(`terrain tile ${zoom}/${Math.floor(xx / 256)}/${Math.floor(yy / 256)} is missing`);
    return t[(yy % 256) * 256 + (xx % 256)];
  };
  const raw = new Array(px.length);
  const elevation = new Array(px.length);
  for (let i = 0; i < px.length; i++) {
    const x0 = Math.floor(px[i]);
    const y0 = Math.floor(py[i]);
    const fx = px[i] - x0;
    const fy = py[i] - y0;
    const top = at(x0, y0) * (1 - fx) + at(x0 + 1, y0) * fx;
    const bottom = at(x0, y0 + 1) * (1 - fx) + at(x0 + 1, y0 + 1) * fx;
    raw[i] = top * (1 - fy) + bottom * fy;
    elevation[i] = Math.max(raw[i], 0);
  }
  return { raw, elevation };
}

/** The `ridgehop check` command for the same link, so people can repeat it with GLO-30 terrain. */
export function cliCommand(s) {
  return (
    `uvx ridgehop check ${formatLatLon(s.a)} ${formatLatLon(s.b)} --preset ${s.preset}` +
    ` --height-a ${+s.ha} --height-b ${+s.hb}`
  );
}
