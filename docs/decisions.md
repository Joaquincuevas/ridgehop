# Decisiones

## D1. Motor ITM: itmlogic (Python puro), validado contra NTIA y SPLAT! — 2026-11-28

**Contexto.** ridgehop necesita Longley-Rice/ITM en modo punto a punto, instalable con `uvx` sin compilador.

**Opciones evaluadas**

| Opción | Licencia | Instalación | Resultado |
|---|---|---|---|
| [itmlogic](https://github.com/edwardoughton/itmlogic) 1.2 (PyPI, 2025-03-17) | MIT | wheel puro, solo depende de numpy | ✅ coincide con las dos referencias (abajo) |
| [NTIA/itm](https://github.com/NTIA/itm) C++ vía ctypes | Dominio público (EE.UU.) + licencia mundial libre de regalías | exige compilar: wheels por SO o compilador en la máquina del usuario | ✅ referencia oficial; compila con un parche de 1 línea (`#include "..\include\itm.h"` usa backslash) |
| SPLAT! `itwom3.0.cpp` (lo que usa el Site Planner de Meshtastic) | GPL-2 | compilar | ✅ como oráculo de pruebas; ❌ para distribuir (GPL) |

**Validación (scripts en `tests/reference/`)**

1. Ejemplo oficial de NTIA (`cmd_examples/i_p2ptls.txt` + `pfl.txt`, 3.5 GHz): NTIA da 114.54 dB (su salida publicada dice 114.5); itmlogic da **114.54 dB**.
2. 40 perfiles sintéticos a 915 MHz (2–60 km, cerros de 0–900 m): |itmlogic − NTIA| ≤ **0.52 dB**.
3. 60 perfiles sintéticos, con `ridgehop.itm` replicando las convenciones de SPLAT! (`zsys` = elevación media, `mdvar=12`, `avar(tiempo, 0, situación)`): |ridgehop − SPLAT!| ≤ **0.42 dB**, cubriendo línea de vista, uno y dos horizontes, difracción y troposcatter.
4. Perfiles reales de Santiago (Copernicus GLO-30): ver `tests/README.md`.

itmlogic no escribe a stdout (verificado con grep), lo que importa porque el MCP habla por stdio.

**Decisión.** Usar itmlogic en `src/ridgehop/itm.py`, con las convenciones de SPLAT! para que los resultados se puedan comparar directamente con el Site Planner. NTIA y SPLAT! solo se compilan en el script de referencia de los tests; no se distribuyen.

**Riesgos.** itmlogic tiene poca actividad (clasificador "Planning"). Si se rompe, el plan B es NTIA vía ctypes con wheels de cibuildwheel; la interfaz `path_loss()` no cambia.

## D2. Terreno: Copernicus GLO-30 desde AWS Open Data, tile completo en caché + rasterio

- El bucket público `copernicus-dem-30m` sirve COG Float32 de 1°×1° (≈40 MB por tile; 3600×3600 bajo 50° de latitud). Comprimen con DEFLATE + predictor de punto flotante, que `tifffile` solo lee si se instala `imagecodecs`; rasterio lo lee directamente.
- Se descarga el tile completo una vez a `~/.cache/ridgehop` (o `$RIDGEHOP_CACHE`) y se reutiliza. Las lecturas por rango (`/vsicurl/`) ahorrarían descarga, pero complican la caché offline; se puede revisar cuando existan los mapas de cobertura.
- Los tiles que no existen en `copernicus-dem-30m` (403/404) se intentan en `copernicus-dem-90m` (`Copernicus_DSM_COG_30_...`, ~90 m, misma licencia) antes de tratarlos como océano a 0 m (#314). Los marcadores `.missing` de 30 m y 90 m se guardan separados; cuando se usa GLO-90, el resultado lista los tiles en `terrain_fallback`, agrega una advertencia y extiende la atribución.
- GLO-30 es un DSM: incluye techos y árboles, así que no hace falta sumar "clutter" aparte.

## D3. Veredicto

Margen = potencia recibida − sensibilidad.
- **reachable:** margen ≥ 10 dB.
- **marginal:** 0 ≤ margen < 10 dB.
- **unreachable:** margen < 0 dB.

Los 10 dB son una regla práctica de margen de desvanecimiento, no un valor medido. TODO: calibrar con enlaces reales (Semana 4 del plan).

## D4. CLI sin `rich`: argparse + colores ANSI de la librería estándar — 2026-12-06

**Contexto.** v0.2.0 agrega subcomandos (`check`, `repeater`, `coverage`, `profile`, `presets`, `mesh`) con salida en tabla y colores por veredicto.

| Opción | Qué agrega al `uvx ridgehop` | Veredicto |
|---|---|---|
| `rich` | `rich` + `pygments` + `markdown-it-py` + `mdurl`; ninguna viene hoy en el árbol de dependencias (`uv tree`) | ❌ |
| `click`/`typer` | `click` ya llega con `mcp`, pero `typer` suma `rich` igual | ❌ |
| argparse + ANSI | nada | ✅ |

**Decisión.** argparse y códigos ANSI propios (`cli.py`, ~10 líneas para tablas y colores). Los colores se apagan si stdout no es una terminal o si existe `NO_COLOR`. La salida "bonita" es una tabla alineada, que es lo que se necesita; `--json` entrega el resultado completo para scripts. Si algún día hace falta algo que ANSI no resuelve (barras de progreso, tablas con ajuste de línea), `rich` es el reemplazo natural.

**Códigos de salida.** 0 reachable, 1 marginal, 2 unreachable, 3 error (incluye errores de argumentos, que argparse saca con 2 por defecto). En `repeater` cuenta la mejor opción encontrada; en `coverage`, si hay algún área reachable; en `mesh`, 0 si la malla está conectada con enlaces reachable, 1 si depende de alguno marginal, 2 si queda partida.

## D5. `mesh`: una evaluación ITM por par, sin paralelizar — 2026-12-06

ITM con un perfil de 1000 puntos tarda ~0,2 ms (medido en un portátil); lo que domina es leer el terreno. 50 nodos son 1225 pares, así que no hace falta paralelizar. Cada par se evalúa una vez (ITM es recíproco y ambos extremos usan el mismo preset y ganancias), y los perfiles quedan en un `lru_cache` para que volver a correr la malla tras mover un nodo reutilice los pares que no cambiaron. Nodos con presets distintos no se hablan (`incompatible`). Para unir dos grupos se busca repetidor entre el par de nodos con el mejor margen directo entre ellos (el "casi enlace"), con `suggest_repeater`.

## D6. Experimental clutter loss: ESA WorldCover 10 m, opt-in only — 2026-12-11

**Context.** Copernicus GLO-30 is a 30 m DSM that includes tree canopy and buildings as elevation, but handheld terminals inside forest or urban canyons experience extra local attenuation (#16).

**Decision.** Add an optional, off-by-default (`clutter=False`) terminal clutter model in `src/ridgehop/clutter.py` using [ESA WorldCover 10 m v200 (2021)](https://esa-worldcover.org) (CC BY 4.0, streamed as 3°×3° COGs from AWS Open Data and cached locally under `~/.cache/ridgehop/worldcover/`). Tree cover and mangroves use ITU-R P.833-inspired frequency scaling (`(f/900)^0.39`), built-up uses ITU-R P.2108-inspired scaling (`(f/900)^0.25`), and loss tapers linearly to 0 dB once the antenna exceeds typical canopy/building height (15 m / 12 m). Default predictions remain unchanged until calibrated with field measurements (#25).

## D7. Web map terrain: AWS Terrain Tiles in the browser, GLO-30 stays in the CLI — 2026-12-22

**Context.** The web map (`docs/site/playground/`, #226) has no server, so the browser must read terrain itself (#229).

**Can the browser read GLO-30?** No. A request to a GLO-30 COG with an `Origin` header (2026-12-22) returns
`206 Partial Content` and no `Access-Control-Allow-Origin`, from both `copernicus-dem-30m.s3.amazonaws.com` and the
regional endpoint `copernicus-dem-30m.s3.eu-central-1.amazonaws.com`, so `fetch()` and geotiff.js are blocked:

```bash
curl -s -o /dev/null -D - -H "Origin: https://joaquincuevas.github.io" -r 0-15 \
  https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S34_00_W071_00_DEM/Copernicus_DSM_COG_10_S34_00_W071_00_DEM.tif
# HTTP/1.1 206 Partial Content, no Access-Control-Allow-Origin header
```

| Option | Same data as the CLI | Cost and limits | Licence | Verdict |
|---|---|---|---|---|
| GLO-30 bucket directly | yes | free | Copernicus DEM licence | ❌ no CORS |
| Small proxy (e.g. a Cloudflare Worker) adding CORS in front of the bucket | yes | free tier is 100k requests/day; needs an account and someone to run it | same | later, if the difference below matters |
| [AWS Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) (Terrarium PNG, `elevation-tiles-prod`) | no: mostly SRTM 30 m, plus NED, GMTED, ETOPO1 and others | free, no key, AWS Open Data; tiles answer with `Access-Control-Allow-Origin: *` | [per source, attribution required](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) | ✅ |

**Decision.** The web map samples AWS Terrain Tiles at zoom 12 (about 38 m per pixel at the equator, finer at higher
latitudes) with bilinear interpolation at the same points as `terrain.profile()` (`terrain.sample_points()`), clamps
the sea to 0 m as the CLI does, and runs the real model (`webmap.check()` → `check_profile()`) with Pyodide. The page
says the terrain differs from the CLI's and shows the `ridgehop check` command for the GLO-30 answer.

**How far it differs.** Six Link Atlas cases with no radio overrides, CLI (GLO-30) against the web map's terrain:

| Case | Distance | CLI margin | Web map margin | Difference |
|---|---|---|---|---|
| Providencia → Lo Barnechea | 12.1 km | −20.1 dB unreachable | −20.6 dB unreachable | −0.5 dB |
| San Cristóbal → Cerro Calán | 9.5 km | +43.7 dB reachable | +43.7 dB reachable | 0.0 dB |
| Santiago → Valparaíso | 101.8 km | −58.1 dB unreachable | −58.2 dB unreachable | −0.1 dB |
| Twin Peaks → Mt Diablo | 49.0 km | −34.7 dB unreachable | −33.1 dB unreachable | +1.6 dB |
| Uetliberg → Rigi | 32.6 km | +33.3 dB reachable | +33.3 dB reachable | 0.0 dB |
| Corcovado → Pão de Açúcar | 5.7 km | −34.8 dB unreachable | −32.8 dB unreachable | +2.1 dB |

Same verdict in all six; four within 0.5 dB. The two larger gaps are short, steep paths, likely where SRTM (2000) and
GLO-30 (2011–2015) see different surfaces. So the promise is "same model as the CLI", not "same number": the
accuracy report (`docs/accuracy-report.md`) still describes the CLI. A CORS proxy in front of GLO-30 would close the
gap; it needs someone to own the account, so it is left for when field data shows the gap matters.

## D8. "Find a spot" in the web map: the CLI's search, steadier spots first — 2026-12-25

**Context.** The web map only said whether A reaches B. The next question is where another radio would connect them,
which `ridgehop repeater` already answers. #226 left the search in the CLI; it turns out to be light enough for a
browser: 60 candidate high points take well under a second for a short link, and up to 150 terrain tiles (about 10 MB)
cover links of up to about 100 km at mid latitudes. Longer ones are sent to the CLI.

**Decision.** `webmap.SpotSearch` runs the functions behind `suggest_repeater()` step by step, reading terrain through
`terrain.elevation_source()`. On the same terrain and heights it lists the same five spots as the CLI. Two differences:

- **Default height.** The third radio's antenna is at 2 m, like A and B on the page; `ridgehop repeater` assumes a 5 m
  mast. The page shows the height, lets people change it and prints the CLI command with it.
- **Order.** The CLI sorts by the margin of the weaker hop. The page first counts how many of the points 40 m to the
  north, south, east and west also connect, and sorts by that, then by margin.

**Why the order.** The browser's terrain is not the CLI's (D7), and a search picks the places where terrain errors
happen to help, so it is more exposed to them than a single check. `scripts/benchmark_find_spot.py` takes 300 random
links of 3 to 15 km in six hilly regions; 205 do not connect on their own and the web map finds a spot for 182 of them.
Scoring those spots on GLO-30, with 2 m antennas:

| Spots | Also connect on GLO-30 |
|---|---|
| Largest margin (the CLI's order) | 79% |
| First on the page | 83% |
| Listed, 4 of 4 nearby points connect | 87% |
| Listed, 2 of 4 | 59% |
| Listed, 0 of 4 | 36% |

Neither terrain is the truth, so this is not accuracy in the field: it says how much a suggestion depends on the terrain
source. A field report from a spot the page suggested would say more.

## D9. "Go to a place" in the web map: OpenStreetMap's Nominatim, names only — 2026-12-25

**Context.** The web map opens on the whole world, and people had to pan and zoom to find their hill. The page has no
server and no budget, so the search must be free, need no key and answer a browser directly.

**Decision.** Use the public [Nominatim](https://nominatim.org/) service, which knows hills as well as towns and sends
[permissive CORS headers by default](https://nominatim.org/release-docs/latest/customize/Settings/). Its
[usage policy](https://operations.osmfoundation.org/policies/nominatim/) (read 2026-12-25) accepts searches that a
visitor of a website with moderate traffic starts, on these conditions:

| The policy asks for | The page |
|---|---|
| No autocomplete | searches only on Enter or the Search button |
| At most 1 request per second, for all visitors together | waits 1.1 s between requests of one visitor; it cannot see the others |
| No repeated queries | keeps every answer while the page is open |
| A valid Referer | the browser sends the site's address |
| Attribution | in the page's footer and on the map |
| A way to switch the service off | `PLACE_URL` in `core.js`; the site is redeployed on every merge |

CI answers these requests itself (`scripts/smoke_web_map.py`): the public service is for people, not for test runs.

**What leaves the browser.** The typed name, and only when the visitor asks. The page says so next to the box. A
`lat, lon` moves the map without a request, and anything else that looks like a position (degrees, compass letters, a
map link) is refused with the format to use, because it can be somebody's home. Nominatim can rank results near a given
area first; the page does not use it, since that would send where the visitor is looking.

**When it stops fitting.** If the site grows past moderate traffic, or OpenStreetMap asks us to stop, the options are a
small caching proxy or another geocoder. Until then the map still works by hand and with typed coordinates when the
search does not answer.

## D10. "See how far A reaches" in the web map: the CLI's sweep, at most 30 km — 2026-12-25

**Context.** The web map needed two points. Somebody with one radio and no idea of who is around first asks how far it
reaches. #226 and the roadmap left coverage in the CLI and pointed browsers to the Meshtastic Site Planner; a sweep turns
out to fit in a phone, and here it leads to the link check with the same model.

**Decision.** `webmap.CoverageSweep` runs the functions behind `ridgehop coverage`: 120 directions, up to 200 points in
each, ITM over the growing profile. On the same terrain and heights the margins are identical
(`tests/test_webmap.py`). What the page does differently:

- **It draws while it works.** Some 24,000 runs of ITM took 6 to 8 s in Chromium on a 4-core cloud machine and about 30 s
  with the CPU slowed four times, as a stand-in for a phone. Directions 24° apart come first, so the whole circle shows
  early and then sharpens. The page gets control back several times a second, and any change to A, a height or the preset
  stops the sweep.
- **Circles of 5, 10, 20 and 30 km.** 10 km is the CLI's default. The limit is the terrain to download, not the model.
- **B's height is the other radio's.** The page already asks for it, and the result says which height it used.

**What it asks of the terrain source.** [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) is an AWS Open Data
set with no key. Its page, read 2026-12-25, states no request limit and links the attribution its sources require, which
the page's footer links too.
The page still keeps to the same ceiling as "Find a spot": nothing is read until the visitor presses the button, six
requests at a time, no tile twice while the page is open, and never more than 150 tiles. In Santiago that is 11 tiles
(0.4 MB) for 10 km and 58 (2.4 MB) for 30 km; in Helsinki, where tiles cover less ground, 142 (11 MB) for 30 km. Farther
north a 30 km circle is refused with a message to pick a smaller one.

**How close it is to the CLI.** `scripts/benchmark_coverage.py` sweeps 10 km around 30 random sites in six hilly regions
with 2 m antennas, on the browser's terrain and on GLO-30, and compares the two maps by area:

| Region (5 sites each) | Agree on connects or not | Lowest site | Same colour | Connects, web map | Connects, CLI |
|---|---|---|---|---|---|
| Santiago | 97% | 96% | 93% | 47% | 47% |
| Zurich | 91% | 87% | 86% | 41% | 34% |
| San Francisco | 97% | 96% | 93% | 56% | 56% |
| Rio de Janeiro | 96% | 94% | 92% | 29% | 28% |
| Lisbon | 88% | 85% | 79% | 51% | 45% |
| Medellin | 95% | 92% | 91% | 33% | 32% |
| **All 30** | **94%** | **85%** | **89%** | **43%** | **40%** |

The web map tends to show a little more reach. At single sites the area that connects differs by up to
11 points of the circle. Neither terrain is the truth, so this says how much the picture depends on the terrain
source, not how it does in the field.

## D11. `mesh --coverage`: one sweep per node, merged on one grid — 2026-12-25

**Context.** A community with 5 to 20 nodes asks where its mesh reaches and where the holes are (#65). `coverage`
answers for one node, and adding up its areas counts the overlaps twice.

**Inputs.** The nodes of `ridgehop mesh`, each with its own height and preset (the gains come from the preset), and
`--coverage-radius` (0.5 to 100 km, default 10). The receiver is at 2 m, as in `coverage`. Only nodes on the same preset
can use each other, so the map merges the preset most nodes use (the first one in the file wins a tie) and lists the
others in `not_merged`.

**Merge.** `coverage.sweep` runs once per node, unchanged. Its margins are read at the centres of a grid of square cells
as wide as the step of the sweep (50 m for 10 km, never under 30 m). Each cell keeps the best margin and its node. The
grid is regular in latitude and longitude, so each row uses the true area of its cells. A single node gives the area of
`coverage` within 3% (tested). Each node only stores its own circle, so nodes far apart cost no extra memory.

**Outputs.** The result gets the figures only: covered, reachable, marginal and overlap areas, and one row per node.
The polygons go to the files the user asks for.

**How the files stay small.** Cells with the same best node and band become one outline with holes, not one shape per
cell, and coordinates have five decimals (about 1 m). A larger radius uses larger cells, so the detail per node does not
grow. The eight nodes of `examples/santiago-mesh.json` give 1.4 MB of GeoJSON, 1.5 MB of HTML and 1.6 MB of KML.

**Speed.** D5 keeps `mesh` in one process because terrain dominates there. Here ITM does: 24,000 runs per node. Sweeps
are independent, so they run in up to 8 processes, one per CPU. A small job stays in one process.

## D12. Optional Rust accelerator for ITM (`ridgehop_native`) — 2026-12-29

**Context.** Profiling `main` on an Intel Xeon 8-vCPU Linux machine (Python 3.12.16, warm Copernicus GLO-30 tile cache;
cold download of the four Santiago tiles / 139.9 MB took 11.75 s separately) showed that radial coverage is almost
entirely Longley-Rice ITM in pure-Python `itmlogic`:

| Workload (warm-cache median) | Total | ITM | Terrain | ITM runs |
|---|---:|---:|---:|---:|
| `coverage` 10 km (120 radials) | 2.636 s | 2.560 s (97.1%) | 0.005 s | 23,880 |
| `coverage` 30 km (120 radials) | 2.810 s | 2.702 s (96.2%) | 0.011 s | 23,880 |
| `mesh --coverage-radius 10` (1 proc) | 20.936 s | 20.143 s (96.2%) | 0.181 s | 191,189 |
| `mesh --coverage-radius 10` (8 procs wall) | 5.741 s | — | — | 191,189 |
| `repeater` (3 repeaters) | 2.804 s | 0.863 s (30.8%) | 1.305 s | 3,444 |

Terrain reading (`rasterio`/GDAL + NumPy) is under 0.5% of coverage runtime and is not worth porting. (In `repeater`
and `mesh --plan`, per-pair `terrain.profile()` calls take 47–51%, which is a Python batching fix.) Inside
`itm.path_loss()`, converting arrays to Python lists is 6.3% of a 10 km sweep, and pure-Python micro-optimizations
(list reuse, caching `qerfi`, `cmath.sqrt`, prefix-summing `zsys`) top out at 1.25× because ~80% of the time stays in
`itmlogic`'s Python loops.

**Decision.** Keep `ridgehop` as a pure-Python wheel (so `pip install ridgehop`, `uvx ridgehop`, Python-only
contributors and the Pyodide web map work with no compiler and no behavior change) and put the Rust ITM port in a
separate, optional `cp310-abi3` extension module (`ridgehop_native`, built from `rust/python/` over
`ridgehop-core::itm`). `itm.py` imports it dynamically when present and falls back to `itmlogic` when absent or when
`RIDGEHOP_NATIVE=0`. `itmlogic` remains both the fallback and the numerical oracle. `ridgehop-core` stays pure Rust
with `#![forbid(unsafe_code)]`, zero runtime dependencies and `default-members = ["core"]`, so Rust-only contributors
still need only `cd rust && cargo test`.

**Measured parity and speed** (same machine, single thread, warm cache, repeatable with
`scripts/compare_itm_native.py`):

- **Accuracy vs `itmlogic`**: `0.000e+00 dB` max diff on all 8 links in `tests/reference/` (`reference.json` +
  `field_links.json`), `2.274e-13 dB` max (`5.684e-14 dB` p99) on 2,400 random synthetic profiles (3–4,000 points,
  169–2,400 MHz, LOS / single horizon / double horizon / troposcatter), and `3.695e-13 dB` max (`5.684e-14 dB` p99)
  across three real 24,000-point Santiago sweeps (72,000 points). Zero mode, warning or verdict differences.
- **Speed**: one 201-point profile `145.9 µs → 4.6 µs` (**31.9×**); one 201-point radial (199 growing ITM runs via
  `path_loss_radial`) `22.71 ms → 0.320 ms` (**70.9×**); one 10 km coverage map end to end (`sweep` + `polygons`, one
  thread) `2.783 s → 0.084 s` (**33.1×**).

**Browser web map (`rust/wasm/`, 2026-12-29).** The same `ridgehop-core::itm` crate compiles to a 54,198 B (22,845 B
gzipped) `wasm32-unknown-unknown` module with zero external crates. Before importing `ridgehop.webmap`, `app.js`
fetches `wasm/ridgehop_itm.wasm` in parallel with Pyodide and registers a `sys.modules["ridgehop_native"]` shim so
`itm.py`, `webmap.py` and the page UI need no changes; if the file is missing, blocked or unsupported, it falls back
silently to `itmlogic`. Measured in Playwright Chromium on the same Intel Xeon Linux host (Cerro San Cristóbal, warm
tiles, 5-run medians):

| Workload | `main` (1× CPU) | `rust/web-map` (1× CPU) | `main` (4× CPU) | `rust/web-map` (4× CPU) |
|---|---:|---:|---:|---:|
| Coverage 10 km | 4.86 s | 0.23 s (21.1×) | 22.84 s | 1.00 s (22.8×) |
| Coverage 30 km | 4.95 s | 0.27 s (18.3×) | 21.05 s | 1.17 s (18.0×) |
| Find a spot | 0.67 s | 0.21 s (3.1×) | 1.41 s | 0.98 s (1.4×) |
| Check link | 0.09 s | 0.10 s | 0.12 s | 0.12 s |

Point-by-point parity on the 24,000-point 10 km sweep is `1.71e-13 dB` max diff, 0 band diffs and 0 RGBA pixel diffs
across the 512×512 image; first cold load is unchanged (`3.81 s → 3.60 s`). Inside a warm 10 km sweep, ITM drops from
4,157 ms to 66 ms (63×), leaving WASM ITM (~66 ms), `coverage.polygons()` (~50 ms), JS/canvas painting (~50 ms) and
warm terrain sampling (~15 ms) roughly tied, while cold loads remain dominated by Pyodide (~3.6 s) and tile downloads.
