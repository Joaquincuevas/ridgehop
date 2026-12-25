// Pure helpers for the web map: share-link format and terrain sampling. No DOM, so Node can test them
// (tests/js/core.test.mjs). The page itself is in app.js.

export const DEFAULTS = { preset: "meshtastic/US/LONG_FAST", ha: 2, hb: 2, spot: 2 };
export const MAX_HEIGHT_M = 3000;

// AWS Terrain Tiles (Terrarium PNG). Zoom 12 is about 38 m per pixel at the equator and finer at higher
// latitudes, close to the 30 m spacing ridgehop samples at. See docs/decisions.md D7.
export const TERRAIN_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png";
export const TERRAIN_ZOOM = 12;
export const TERRAIN_MAX_ZOOM = 15;
export const MAX_LAT = 85; // Web Mercator tiles stop at about ±85.05°
// "Find a spot" and coverage read an area, not a line: this many tiles (roughly 10 MB) is as much as they ask a phone
// to download.
export const MAX_AREA_TILES = 150;

// Coverage circles the page offers, in km; webmap.CoverageSweep accepts 1 to 30.
export const COVER_RADII = [5, 10, 20, 30];
export const DEFAULT_COVER_KM = 10; // the same as `ridgehop coverage`
const EARTH_RADIUS_M = 6371008.8;

// Place search: OpenStreetMap's public Nominatim, only when the visitor presses Search, never while typing. Its policy
// allows one request per second for the whole site and wants results cached. See docs/decisions.md D9.
export const PLACE_URL = "https://nominatim.openstreetmap.org/search";
export const PLACE_INTERVAL_MS = 1100;
export const MAX_PLACES = 5;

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
 * `spot=METRES` opens the "Find a spot" result instead, for a third radio with its antenna at that height, and
 * `cover=KM` how far A reaches inside a circle of that radius; B can be missing then.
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
  const cover = Number(q.get("cover"));
  if (COVER_RADII.includes(cover)) out.cover = cover;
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
  if (s.cover !== undefined && s.cover !== null) parts.push(`cover=${+s.cover}`);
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

/** Ground resolution in metres per pixel at the centre of Web Mercator tile (z, y). */
export function tileMetersPerPixel(z, y) {
  const n = 2 ** z;
  const mercY = Math.PI * (1 - (2 * (y + 0.5)) / n);
  return (2 * Math.PI * EARTH_RADIUS_M) / (256 * n * Math.cosh(mercY));
}

/**
 * Shaded relief (RGBA) from an elevation grid in metres, row-major from the north-west.
 * Uses Horn's 3×3 gradient with exact one-sided spans at the tile border so uniform slopes
 * keep the same tone to the edge without seams. Light defaults to north-west (315°, 45°).
 */
export function hillshade(elevation, width, height, cellSizeM, { azimuthDeg = 315, altitudeDeg = 45, zFactor = 1 } = {}) {
  const rad = Math.PI / 180;
  const az = azimuthDeg * rad;
  const alt = altitudeDeg * rad;
  const cosAlt = Math.cos(alt);
  const lx = cosAlt * Math.sin(az);
  const ly = cosAlt * Math.cos(az);
  const lz = Math.sin(alt);
  const scale = cellSizeM / zFactor;
  const out = new Uint8ClampedArray(width * height * 4);
  for (let row = 0; row < height; row++) {
    const y0 = row > 0 ? row - 1 : 0;
    const y1 = row < height - 1 ? row + 1 : height - 1;
    const dySpan = y1 - y0;
    const r0 = y0 * width;
    const r1 = row * width;
    const r2 = y1 * width;
    for (let col = 0; col < width; col++) {
      const x0 = col > 0 ? col - 1 : 0;
      const x1 = col < width - 1 ? col + 1 : width - 1;
      const dxSpan = x1 - x0;
      const dzdx = dxSpan
        ? (elevation[r0 + x1] + 2 * elevation[r1 + x1] + elevation[r2 + x1] -
            (elevation[r0 + x0] + 2 * elevation[r1 + x0] + elevation[r2 + x0])) / (4 * dxSpan * scale)
        : 0;
      const dzdy = dySpan
        ? (elevation[r2 + x0] + 2 * elevation[r2 + col] + elevation[r2 + x1] -
            (elevation[r0 + x0] + 2 * elevation[r0 + col] + elevation[r0 + x1])) / (4 * dySpan * scale)
        : 0;
      const dot = (-dzdx * lx + dzdy * ly + lz) / Math.hypot(dzdx, dzdy, 1);
      const v = Math.round(Math.max(0, Math.min(1, dot)) * 255);
      const p = 4 * (r1 + col);
      out[p] = v;
      out[p + 1] = v;
      out[p + 2] = v;
      out[p + 3] = 255;
    }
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

/**
 * Read the "Go to a place" box: { point } for "lat, lon", { query } for a name to look up, { coordinates: true } for
 * anything else that looks like a position (degrees, N/S/E/W, decimal commas, a map link), or null when it is empty.
 * Only { query } may leave the browser: a position can be somebody's home.
 */
export function parsePlace(text) {
  const t = String(text ?? "").trim().replace(/\s+/g, " ");
  if (!t) return null;
  const point = parseLatLon(t);
  if (point) return { point };
  if ((t.match(/\d{1,3}[.,]\d{3,}/g) ?? []).length >= 2) return { coordinates: true };
  const bare = t.replace(/lat(itude)?|lon(gitude|g)?|lng|north|south|east|west|deg(rees)?/gi, " ").trim();
  const onlyPosition = /\d/.test(bare) && !/[^\d\s.,;:+\-−°º'"′″’”()/NSEWO]/i.test(bare) && !/[a-z]{2}/i.test(bare);
  // A plain number, or two, can still be a postcode; a sign, decimals, degrees or a compass letter make it a position.
  const marked = /(^|[\s,;(:])[+\-−]\d|\d[.,]\d|[°º'"′″’”]/.test(bare) || (/[NSEWO]/i.test(bare) && /\d\D+\d/.test(bare));
  return onlyPosition && marked ? { coordinates: true } : { query: t };
}

/** The search request. It carries the typed name and nothing about the map, A or B. */
export function placeUrl(query) {
  return `${PLACE_URL}?${new URLSearchParams({ q: query, format: "jsonv2", limit: String(MAX_PLACES) })}`;
}

/** Nominatim's answer to [{ name, detail, at, bounds }]; entries without a valid position are dropped. */
export function parsePlaces(json) {
  if (!Array.isArray(json)) throw new Error("unexpected answer");
  const out = [];
  for (const r of json) {
    const at = parseLatLon(`${r?.lat},${r?.lon}`);
    if (!at || typeof r.display_name !== "string" || !r.display_name) continue;
    const [name, ...rest] = r.display_name.split(", ");
    const kind = typeof r.type === "string" && !["yes", "administrative"].includes(r.type) ? r.type.replaceAll("_", " ") : "";
    // boundingbox is [south, north, west, east]. One that spans the date line covers the whole world: use the point.
    const [s, n, w, e] = Array.isArray(r.boundingbox) ? r.boundingbox.map(Number) : [];
    const ok = [s, n, w, e].every(Number.isFinite) && s <= n && w <= e && e - w <= 180;
    out.push({ name, detail: [kind, rest.join(", ")].filter(Boolean).join(" · "), at, bounds: ok ? [[s, w], [n, e]] : null });
  }
  return out.slice(0, MAX_PLACES);
}

const mercatorY = (lat) => Math.asinh(Math.tan((lat * Math.PI) / 180));

/**
 * Where a coverage circle goes on the map and which point of the sweep each pixel of its image shows.
 * `grid` is webmap.CoverageSweep.grid(): { radials, points, step_m }. Returns { bounds, index }: Leaflet bounds, and
 * for each pixel, row by row from the north-west, `direction * points + point`, or -1 outside the circle.
 */
export function coverageLayout(center, radiusM, grid, size) {
  const rad = Math.PI / 180;
  const lat0 = center[0] * rad;
  const ang = radiusM / EARTH_RADIUS_M;
  const dLat = ang / rad;
  const dLon = Math.asin(Math.min(1, Math.sin(ang) / Math.cos(lat0))) / rad;
  const south = center[0] - dLat;
  const north = center[0] + dLat;
  const top = mercatorY(north);
  const bottom = mercatorY(south);
  const index = new Int32Array(size * size).fill(-1);
  for (let row = 0; row < size; row++) {
    // Leaflet stretches the image evenly in Mercator, so rows are evenly spaced there and not in latitude.
    const lat = Math.atan(Math.sinh(top - ((row + 0.5) / size) * (top - bottom)));
    for (let col = 0; col < size; col++) {
      const dl = ((((col + 0.5) / size) * 2 - 1) * dLon) * rad;
      const h = Math.sin((lat - lat0) / 2) ** 2 + Math.cos(lat0) * Math.cos(lat) * Math.sin(dl / 2) ** 2;
      const dist = 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(h)));
      if (dist > radiusM) continue;
      const bearing = Math.atan2(Math.sin(dl) * Math.cos(lat), Math.cos(lat0) * Math.sin(lat) - Math.sin(lat0) * Math.cos(lat) * Math.cos(dl));
      const direction = Math.round((((bearing / rad) + 360) % 360) / (360 / grid.radials)) % grid.radials;
      const point = Math.min(grid.points - 1, Math.max(0, Math.round(dist / grid.step_m) - 1));
      index[row * size + col] = direction * grid.points + point;
    }
  }
  return { bounds: [[south, center[1] - dLon], [north, center[1] + dLon]], index };
}

/**
 * Paint a coverage image into RGBA bytes. `bands` is webmap.CoverageSweep.bands(); `colors[band]` is [r, g, b, a] or
 * undefined for nothing. A direction that is not computed yet borrows the nearest one that is.
 */
export function paintCoverage(bands, index, grid, colors, rgba) {
  const { radials, points } = grid;
  const from = new Int32Array(radials).fill(-1);
  for (let i = 0; i < radials; i++) {
    for (let d = 0; d <= radials / 2 && from[i] < 0; d++) {
      for (const j of [(i + d) % radials, (i - d + radials) % radials]) if (bands[j * points]) { from[i] = j; break; }
    }
  }
  rgba.fill(0);
  for (let p = 0; p < index.length; p++) {
    if (index[p] < 0) continue;
    const j = from[Math.floor(index[p] / points)];
    const c = j < 0 ? undefined : colors[bands[j * points + (index[p] % points)]];
    if (c) rgba.set(c, 4 * p);
  }
}
