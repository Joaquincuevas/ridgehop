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
- Los tiles que no existen (océano) devuelven 404 y se tratan como 0 m.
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
