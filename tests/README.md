# Tests

```bash
uv run pytest                      # todo (la primera vez descarga 2 tiles GLO-30, ~80 MB, a ~/.cache/ridgehop)
uv run pytest -m "not network"     # solo lo que no necesita red
uv run python scripts/smoke_stdio.py   # levanta `uvx --from . ridgehop` y llama las 6 tools por stdio
```

## Comparación contra el Site Planner de Meshtastic (SPLAT!) y NTIA

**Criterio del Día 1:** la pérdida ITM de ridgehop debe quedar a ±6 dB de la referencia. Lo verifica `test_itm.py::test_matches_site_planner_splat_and_ntia`.

**Método** (`tests/reference/make_reference.py`):

1. Para cada enlace se arma el perfil de terreno con `ridgehop.terrain` (Copernicus GLO-30, un punto cada ~30 m).
2. **El mismo perfil** se le pasa a tres motores:
   - **SPLAT!** `point_to_point_ITM()` de `splat/itwom3.0.cpp`, tal como lo incluye `meshtastic/meshtastic-site-planner` (rama `main`). Es exactamente el modelo que corre el Site Planner, compilado a nativo en vez de WASM.
   - **NTIA ITM** `ITM_P2P_TLS` (https://github.com/NTIA/itm), con `mdvar=12` para igualar a SPLAT!.
   - **ridgehop** (`ridgehop.itm.path_loss`, sobre itmlogic).
3. Parámetros (defaults del Site Planner, `parameters.md`): 915 MHz, polarización vertical, ε=15, σ=0.005 S/m, N₀=301, clima continental templado, 90 % del tiempo, 50 % de situaciones.
4. Los resultados quedan en `tests/reference/reference.json` (perfiles incluidos), así que pytest no necesita compilador ni red para esta comparación. SPLAT! es GPL: se clona y compila en `tests/reference/build/` (ignorado por git) y no se distribuye.

**Resultados (2026-11-28)**

| Enlace | km | ridgehop (dB) | SPLAT! (dB) | NTIA (dB) | ridgehop − SPLAT! | ridgehop − NTIA |
|---|---|---|---|---|---|---|
| san_cristobal_manquehue (línea de vista) | 9.5 | 111.3 | 111.3 | 111.3 | +0.00 | +0.00 |
| providencia_lo_barnechea (bloqueado) | 12.1 | 175.0 | 175.0 | 175.0 | +0.00 | −0.00 |
| san_cristobal_calan | 9.5 | 111.3 | 111.3 | 111.3 | +0.00 | +0.00 |
| manquehue_el_plomo | 36.5 | 162.7 | 162.7 | 162.7 | +0.00 | −0.00 |
| san_cristobal_valparaiso (cordillera de la Costa) | 101.8 | 221.7 | 221.7 | 221.7 | +0.00 | −0.00 |

Además, sobre 60 perfiles sintéticos (2–60 km, cerros de 0–900 m): |ridgehop − SPLAT!| ≤ 0.42 dB. El ejemplo oficial de NTIA (`tests/data/ntia_pfl.txt`, 3.5 GHz) da 114.5 dB, igual que su salida publicada. Ver `docs/decisions.md` D1.

**Lo que esta comparación NO cubre:** usa el mismo perfil en los tres motores, así que valida el **modelo de propagación**, no la fuente de terreno. El Site Planner usa AWS Terrain Tiles (SRTM) y llega usa Copernicus GLO-30 (un DSM con techos y árboles), por lo que en enlaces rasantes los resultados de punta a punta pueden diferir más. Pendiente: comparar también con el terreno del Site Planner y con mediciones reales (Semana 4).

## Enlaces de prueba de punta a punta (`test_link.py`, con red)

- **Línea de vista libre:** cumbre del San Cristóbal (10 m) → cumbre del Manquehue (2 m), LongFast. Resultado: reachable, margen ≈ +44 dB, Fresnel despejado.
- **Bloqueado:** Providencia (Pedro de Valdivia, 2 m) → pueblo de Lo Barnechea (2 m). Resultado: unreachable, margen ≈ −20 dB. Lo tapa un cerro que sobresale ~157 m sobre la línea a 8.95 km de A.
