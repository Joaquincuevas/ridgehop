<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/site/assets/brand/logo.svg">
    <img src="docs/site/assets/brand/logo-ink.svg" alt="ridgehop" width="420">
  </picture>
</h1>

[English](README.md) · **Español** · [Português](README.pt-BR.md)

[![CI](https://github.com/Joaquincuevas/ridgehop/actions/workflows/ci.yml/badge.svg)](https://github.com/Joaquincuevas/ridgehop/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ridgehop)](https://pypi.org/project/ridgehop/)
[![Licencia: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
<!-- ALL-CONTRIBUTORS-BADGE:START - Do not remove or modify this section -->
[![All Contributors](https://img.shields.io/badge/all_contributors-49-orange.svg?style=flat-square)](#contributors-)
<!-- ALL-CONTRIBUTORS-BADGE:END -->
[![Python 3.10–3.13](https://img.shields.io/badge/python-3.10%E2%80%933.13-blue.svg)](pyproject.toml)
[![Good first issues](https://img.shields.io/github/issues/Joaquincuevas/ridgehop/good%20first%20issue?color=7057ff&label=good%20first%20issues)](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue)
[![first-timers-only](https://img.shields.io/badge/first--timers--only-friendly-blue.svg)](https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only)
[![Validated on 16 reports (preliminary)](https://img.shields.io/badge/validated%20on-16%20reports%20%28preliminary%29-yellow)](docs/accuracy-report.md)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

**Will your LoRa link reach? If not, where to hop.**

🗺️ **[Prueba el mapa web](https://ridgehop.org/playground/)** (en inglés): marca dos puntos y mira si el enlace alcanza. Sin instalar nada.

Pregúntale a tu agente de IA si tu enlace LoRa / Meshtastic alcanza, y dónde poner el repetidor si no. Terreno real y modelo de propagación real, sin adivinar.

ridgehop es un servidor [MCP](https://modelcontextprotocol.io). Le da a Claude (o a cualquier cliente MCP) el terreno
de Copernicus GLO-30 (30 m) y el modelo de propagación Longley-Rice / ITM, con presets para todas las regiones y modem
presets de Meshtastic. Corre en tu computador: no hay backend ni API keys.

**Qué responde**

- **¿Este enlace funciona?** Un veredicto y el margen en dB, con terreno de 30 m y el modelo ITM, no un alcance a ojo.
- **No funciona. ¿Dónde pongo un repetidor?** Sitios ordenados que cierran el enlace, o una cadena de hasta 4 repetidores.
- **¿Dónde necesita mi malla su próximo nodo?** Los nodos y enlaces que tu malla no puede perder, y dónde un nodo nuevo ayuda más.

[![ridgehop revisando un enlace bloqueado y encontrando un repetidor](docs/demo/promo.gif)](https://github.com/user-attachments/assets/72085a45-4247-4025-b148-a9a904d53c78)

▶ [Mira la demo completa de 47 s](https://github.com/user-attachments/assets/72085a45-4247-4025-b148-a9a904d53c78)

<sub>Ejecuciones reales de ridgehop con los datos de ejemplo del repo. Una sesión de Claude Code usando ridgehop, reproducida desde su log, está en [`docs/demo/`](docs/demo/).</sub>

### Pruébalo con un comando

```bash
uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
```

Solo necesitas [uv](https://docs.astral.sh/uv/). Dos puntos en Santiago: la respuesta es `UNREACHABLE`, −20,1 dB, con el
terreno 157 m sobre la línea de vista. Cambia `check` por `repeater` para ver dónde saltar: un cerro de 1.314 m deja
ambos saltos sobre +44 dB. La primera vez descarga unos 40 MB de terreno, que quedan en caché. Para preguntarle a tu
agente: `claude mcp add ridgehop -- uvx ridgehop` (otros clientes en [Configuración](#configuración)).

📝 **El artículo:** [Predecir el alcance LoRa sobre terreno real con ITM, y dejar que tu agente de IA lo haga](https://ridgehop.org/es/posts/itm-alcance-lora/) · [Atlas de enlaces](https://ridgehop.org/es/atlas/) · [Sitio](https://ridgehop.org/es/) · [ITM en 10 minutos](https://ridgehop.org/es/posts/itm-en-10-minutos/) · [Por qué el cerro más alto no es el mejor repetidor](https://ridgehop.org/es/posts/por-que-el-cerro-mas-alto-no-es-el-mejor-repetidor/) · [Mitos del alcance LoRa frente al terreno](https://ridgehop.org/es/posts/mitos-alcance-lora-vs-terreno/)

## Try it, no install (Pruébalo sin instalar)

Abre un mapa interactivo directo en tu navegador — cada uno es un solo archivo HTML autocontenido generado con `ridgehop … --html` (funciona sin internet salvo las teselas; usa `RIDGEHOP_TILES` para otro proveedor). Las teselas de OpenStreetMap, que se usan por defecto, siguen la [política de uso de teselas de OSM](https://operations.osmfoundation.org/policies/tiles/); si están bloqueadas, `RIDGEHOP_TILES` cambia a otro servidor:

- [Malla de Santiago (8 nodos + repetidor sugerido)](https://ridgehop.org/maps/santiago-mesh.html)
- [Enlace largo: Manquehue ↔ Cerro Chena (30,9 km, +33,3 dB)](https://ridgehop.org/maps/long-link.html)
- [Cobertura: Cerro San Cristóbal (15 km de radio)](https://ridgehop.org/maps/santiago-coverage.html)

## Contribuir

ridgehop es nuevo y se construye en abierto. **Cuentan el código, la documentación, las traducciones, los presets y los
reportes de enlaces reales** (usa la plantilla [Add your region](https://github.com/Joaquincuevas/ridgehop/issues/new?template=add_region.yml) para proponer un enlace en `docs/atlas/cases.yaml`), y cada persona que aporta aparece en la [tabla de contribuidores](#contribuidores).

- 🐣 ¿Tu primer PR? Los [issues first-timers-only](https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only) están
  reservados para quienes nunca han contribuido aquí (uno por persona), y [tu primera contribución en 10 minutos](CONTRIBUTING.md#your-first-contribution-in-10-minutes)
  (en inglés) solo necesita un navegador.
- 🟢 [Good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue): cada uno dice qué
  archivos tocar, el criterio de aceptación y una pista. Reclámalo antes de empezar: comenta "I'd like to take this" y queda asignado a ti; si
  pasan 14 días sin actividad, se libera.
- 📊 Los tiempos de respuesta son públicos: el issue fijado [Weekly report](https://github.com/Joaquincuevas/ridgehop/labels/weekly-report) lista los PRs
  abiertos, el tiempo hasta la primera revisión y los issues sin respuesta, y se actualiza cada lunes.
- ⚡ Sin instalar nada: [![Abrir en GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/ridgehop?quickstart=1)
- 📡 ¿No programas? [Reporta un enlace real](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml) o agrega un JSON como en la
  [guía de reportes de campo](docs/field-reports.md): es el dato más valioso para calibrar. Los nodos de MeshChile sirven.
  El [dataset](data/field-reports) parte con una campaña de medición pública en Funchal (Madeira) y un récord de Meshtastic.
  Explora 18 casos regionales, con la fuente de cada coordenada, en [`docs/atlas/cases.yaml`](docs/atlas/cases.yaml).
- 🗺️ [ROADMAP.md](ROADMAP.md) · [CONTRIBUTING.md](CONTRIBUTING.md) (en inglés; de cero a tu primer PR en 15 minutos, [medido](docs/launch/runs/2026-12-11-first-pr-walkthrough.txt)) ·
  [Discussions](https://github.com/Joaquincuevas/ridgehop/discussions)

## Inicio rápido

```bash
uvx ridgehop --version                         # ridgehop 0.3.0, directo desde PyPI
claude mcp add ridgehop -- uvx ridgehop
claude "¿Un nodo Meshtastic en -33.4261,-70.6106 llega a -33.3497,-70.5178? Si no, ¿dónde pongo un repetidor?"
```

Requiere [uv](https://docs.astral.sh/uv/); no hay que clonar nada. ridgehop está en [PyPI](https://pypi.org/project/ridgehop/) y en el
[registro oficial de MCP](https://registry.modelcontextprotocol.io/v0.1/servers?search=ridgehop).

## CLI

Las mismas respuestas en la terminal, sin IA. `ridgehop` solo sigue levantando el servidor MCP.

```bash
uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --html enlace.html [--kml enlace.kml] [--min-height {a,b,both}] [--max-height M]
uvx ridgehop repeater A B [--max-repeaters 3] [--radius KM] [--html repetidor.html]
uvx ridgehop coverage -33.4253,-70.6331 --radius 10 --html cob.html [--png out.png] [--kml out.kml] [--geojson out.geojson]
uvx ridgehop profile A B
uvx ridgehop presets --region ANZ
uvx ridgehop evaluate data/field-reports --report docs/accuracy-report.md --png docs/accuracy-report.png
```

![ridgehop check y repeater en la terminal](docs/demo/cli.gif)

Las coordenadas van como `lat,lon`. Todos los comandos aceptan `--json` para scripts. El código de salida es el
veredicto, así que sirve en scripts y CI: **0** reachable, **1** marginal, **2** unreachable, **3** error. `check` y
`coverage` aceptan `--site-planner-url` para abrir el mismo sitio en el [Site Planner de Meshtastic](https://site.meshtastic.org).
`check` también acepta `--min-height {a,b,both}` (hasta `--max-height`, 30 m por defecto) para buscar la altura mínima
de antena que hace alcanzable el enlace.

## API de Python

```python
import ridgehop

link = ridgehop.check_link((-33.4261, -70.6106), (-33.3497, -70.5178), preset="meshtastic/ANZ/LONG_FAST")
```

Funciones estables (`check_link`, `suggest_repeater`, `coverage_map`, `check_mesh`) en la
[referencia de la API](https://ridgehop.org/api/), con notebooks para Colab en [`notebooks/`](notebooks/).

## Tu malla

Dale a ridgehop tus nodos reales y revisa todos los pares: qué enlaces funcionan, qué grupos se hablan, qué nodos
quedan aislados y dónde poner el repetidor que une cada par de grupos.

```bash
uvx ridgehop mesh examples/santiago-mesh.json --preset meshtastic/ANZ/LONG_FAST --html malla.html --kml malla.kml --png malla.png
uvx ridgehop mesh examples/santiago-mesh.json --plan --max-new 3 --explain
uvx ridgehop mesh examples/santiago-mesh.json --preset meshtastic/ANZ/LONG_FAST --coverage --html malla-cobertura.html   # qué cubre la malla completa y qué nodo cubre cada zona
uvx --from 'ridgehop[meshtastic]' ridgehop mesh --port /dev/ttyUSB0   # lee las posiciones desde tu propia radio
```

![ridgehop mesh con ocho nodos en Santiago](docs/demo/mesh.gif)

Los nodos vienen de un JSON o CSV (`name, lat, lon`, y opcionalmente `height_m` y `preset`; también acepta `latitude`, `longitude` y `lng`, sin distinguir mayúsculas, y si vienen ambas formas gana `lat`/`lon`), o de un equipo Meshtastic
por USB (`--port`) o TCP (`--host`). En el [ejemplo de Santiago](examples/santiago-mesh.json) detecta que San José de
Maipo, en el Cajón del Maipo, no llega a ninguno de los otros siete nodos, y propone un punto a 2.329 m que lo une con
+3,0 dB (marginal) en el salto más débil ([salida completa](docs/launch/runs/v0.2.0-mesh-santiago.json)). Los enlaces se
exportan a GeoJSON, KML y PNG, coloreados por veredicto. Hasta 50 nodos por defecto; 50 nodos (1.225 enlaces) tardaron
~1 s en un portátil ([corrida](docs/launch/runs/v0.2.0-mesh-benchmark-50.json)). Los agentes usan lo mismo con la tool
`mesh_check`.
Al leer desde un equipo sin `--preset`, cada nodo usa la región y el preset de módem del propio equipo (`meshtastic/<REGION>/<PRESET>`); si tiene `use_preset` desactivado, no tiene región o usa una combinación de región y preset de módem para la que ridgehop no tiene preset, ridgehop usa el preset por defecto y muestra un aviso.

## Tools

| Tool | Qué responde |
|---|---|
| `link_check(a, b, preset \| freq_mhz, tx_power_dbm, antenna_gain_a_dbi, antenna_gain_b_dbi, cable_loss_db, sensitivity_dbm, height_a_m, height_b_m, clutter?, svg?)` | ¿A llega a B? Veredicto (`reachable` con margen ≥ 10 dB, `marginal` entre 0 y 10 dB, `unreachable`), margen, pérdida ITM, potencia recibida, Fresnel, obstrucciones y pérdida experimental por vegetación/edificación con ESA WorldCover (`clutter=True`, CC BY 4.0, desactivada por defecto). Con `svg=True` también escribe un gráfico SVG del perfil del terreno (terreno con curvatura terrestre, línea de vista, 60 % de la primera zona de Fresnel, obstrucción principal) en `~/.cache/ridgehop/coverage/` y devuelve `svg_path`. |
| `suggest_repeater(a, b, preset, search_radius_km?, max_repeaters?, candidates?)` | Busca puntos altos y visibles alrededor del trayecto (o evalúa `candidates` explícitos con `height_m` y `name` por sitio) y los ordena por el salto más débil (A→R, R→B). Con `max_repeaters` entre 2 y 4 arma una cadena que maximiza el peor salto ([benchmark](docs/launch/runs/repeater-chain-benchmark.json)). |
| `coverage(point, radius_km, preset, height_m)` | Barrido radial con ITM: área por banda de margen (o bandas propias con `bands_db=[20, 10, 0, -10]`), punto alcanzable más lejano, GeoJSON (un MultiPolygon por banda) y PNG transparente opcional con leyenda. 10 km en ~1 s. |
| `elevation_profile(a, b, samples)` | Perfil de terreno entre dos puntos. |
| `mesh_check(nodes, preset, find_repeaters?, plan_new?, explain?, export?)` | Todos los enlaces entre tus nodos (veredicto y margen), grupos conectados, nodos aislados, repetidores entre grupos y sugerencias de próximos nodos (`plan_new`, `explain`) maximizando conectividad y cobertura; GeoJSON/KML/PNG opcional. Los perfiles de terreno vectorizados y cacheados simétricamente escalan a 50 / 200 / 500 nodos en 0.53 s / 8.42 s / 56.03 s en frío y 0.39 s / 6.50 s / 41.57 s en caliente ([benchmark](docs/launch/runs/mesh-scale-benchmark.json)). |
| `list_presets(filter?)` | Nombres de presets para el parámetro `preset`. Sin filtro: solo los nombres, agrupados por familia; con filtro (subcadena, p. ej. `EU_868`): frecuencia, ancho de banda, spreading factor y sensibilidad de cada coincidencia. |

`link_check`, `suggest_repeater`, `coverage` y `mesh_check` también guardan un mapa HTML interactivo autocontenido en
`~/.cache/ridgehop/maps/` y devuelven `html_path` (usa `html=false` para omitirlo).

**Presets:**
- `meshtastic/<REGIÓN>/<MODEM_PRESET>`: todas las regiones del firmware y todos los modem presets. **Chile usa la región `ANZ`**, por ejemplo `meshtastic/ANZ/LONG_FAST`.
- `lorawan/AU915/DR0`–`DR6` (TTN Chile usa AU915 FSB2).
- `lorawan/EU868/DR0`–`DR6` (868,3 MHz, EIRP máxima de 16 dBm).
- `lorawan/US915/DR0`–`DR4` (uplink; DR5/DR6 son LR-FHSS y DR8–DR13 son solo de bajada).
- `lorawan/KR920/DR0`–`DR5` (Corea del Sur, 14 dBm de PIRE).
- `lorawan/IN865/DR0`–`DR5` (DR7 es FSK).
- `lorawan/AS923_1/DR0`–`DR5` … `lorawan/AS923_4/DR0`–`DR5` (`AS923_N` es el grupo N de AS923 en RP002; canales por defecto 923,2/923,4, 921,4/921,6, 916,6/916,8 y 917,3/917,5 MHz; PIRE máxima de 16 dBm).
- `meshcore/firmware_default`.

Cada valor cita su fuente en [`src/ridgehop/presets.yaml`](src/ridgehop/presets.yaml).

## Configuración

[![Instalar en Cursor](https://img.shields.io/badge/Cursor-Install_MCP-000000?logo=cursor&logoColor=white)](https://cursor.com/en/install-mcp?name=ridgehop&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJyaWRnZWhvcCJdfQ%3D%3D)
[![Instalar en VS Code](https://img.shields.io/badge/VS_Code-Install_MCP-007ACC?logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect/mcp/install?name=ridgehop&config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22ridgehop%22%5D%7D)
[![Guía de instalación](https://img.shields.io/badge/Install_guide-8_clients-009688)](https://ridgehop.org/install/)

Para instalación en un clic en **Claude Desktop** (paquete `.mcpb`), genera `dist/ridgehop.mcpb` con
`uv run python scripts/build_mcpb.py` (desde `manifest.json`) y ábrelo. Configuraciones verificadas para Claude Desktop,
Claude Code, Cursor, VS Code, Cline, Zed, Gemini CLI y Codex CLI en [docs/site/install.md](docs/site/install.md).

**Claude Code:** `claude mcp add ridgehop -- uvx ridgehop` (para desarrollar desde un clon: `uvx --from /ruta/a/ridgehop ridgehop`).

**Claude Desktop** (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "ridgehop": { "command": "uvx", "args": ["ridgehop"] }
  }
}
```

La primera consulta en una zona nueva descarga un tile de terreno de ~40 MB a `~/.cache/ridgehop` (cambia con `RIDGEHOP_CACHE`).

**Uso offline en terreno y gestión de caché:**

```bash
uvx ridgehop tiles fetch --around -33.45,-70.65 --radius 50   # pre-descarga tiles antes de salir a terreno
uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --offline   # o RIDGEHOP_OFFLINE=1
uvx ridgehop tiles list                                      # ver tiles en caché y uso de disco
uvx ridgehop tiles clear [--older-than 30]                   # limpiar caché completa o por antigüedad
```

**Streamable HTTP**

Para clientes MCP que se conectan por HTTP en lugar de stdio:

```bash
uvx ridgehop --transport http --port 8000       # expone MCP en http://127.0.0.1:8000/mcp
```

Por defecto se enlaza solo a `127.0.0.1`. **ridgehop no tiene autenticación integrada**: no lo enlaces a `0.0.0.0` ni
expongas el puerto directamente en red. Si lo alojas de forma remota, colócalo detrás de un proxy inverso con TLS y
autenticación (las consultas pueden descargar tiles de terreno en la caché).

**Docker**

```bash
docker run -i --rm -v ridgehop-cache:/tmp/ridgehop ghcr.io/joaquincuevas/ridgehop
docker run --rm -p 127.0.0.1:8000:8000 -v ridgehop-cache:/tmp/ridgehop \
  ghcr.io/joaquincuevas/ridgehop --transport http --host 0.0.0.0 --port 8000
```

Para construir en local: `docker build -t ridgehop .`. Usa `-i` sin `-t` para clientes stdio; monta un volumen en
`/tmp/ridgehop` (`RIDGEHOP_CACHE`) para conservar los tiles entre reinicios.

## En qué se diferencia

ridgehop se llamaba **lorascope** antes de su primer release. Se renombró para no confundirse con dos proyectos sin relación:

- **[LoRascope · Meshsight](https://github.com/fsaritome/LoRascope-Meshsight)**: app web para planificar enlaces MeshCore/Meshtastic sobre un mapa. ridgehop no tiene interfaz; lo usa un agente.
- **[CORIOTLAB/LoRaScope](https://github.com/CORIOTLAB/LoRaScope)**: hardware abierto para medir cobertura LoRaWAN en terreno. ridgehop la predice a partir del terreno.
- **Frente al Site Planner de Meshtastic, CloudRF, SPLAT! y Radio Mobile:** ridgehop implementa el modelo ITM (Longley-Rice) por su cuenta, validado contra el motor del Site Planner (SPLAT!) con diferencias de ≤0,01 dB en perfiles de Santiago, y lo expone como tools para agentes, con búsqueda automática de repetidores y presets completos de Meshtastic. No reemplaza esas herramientas: sirve para obtener una respuesta verificada en medio de una conversación. La tabla comparativa completa está en el [README en inglés](README.md#how-it-differs).

## Precisión y limitaciones

**Validado con 16 reportes (preliminar).** El [informe de precisión](docs/accuracy-report.md) compara cada
[reporte de campo](data/field-reports) con la predicción de ridgehop: los enlaces predichos `reachable` funcionaron 10 de
11 veces (intervalo de 95%: 62–98%). Los 16 reportes vienen de solo 2 sitios independientes, así que los umbrales por
defecto no cambian hasta tener al menos 30. Un [job nocturno](.github/workflows/accuracy.yml) regenera el informe sobre
terreno real ([corrida](docs/launch/runs/field-reports-accuracy.json)).

Verificado con los tres récords tierra-tierra de la página oficial
[Range Tests](https://meshtastic.org/docs/overview/range-tests/) de Meshtastic ([detalle](docs/accuracy.es.md)):

| Récord | ridgehop vs SPLAT! (Site Planner) | Predicción de ridgehop | Realidad |
|---|---|---|---|
| 331 km, Apeninos → Snežnik | −0.05 dB | marginal, +5.7 dB | funcionó |
| 254 km, Hailstone Butte → West Butte | +0.21 dB | marginal, +4.4 dB | funcionó |
| 166 km, Karioi → Taranaki | +0.15 dB | reachable, +27.5 dB | funcionó |

- El motor ITM coincide con el de SPLAT! (el del Site Planner) y con la implementación de referencia de NTIA, con diferencias de hasta 0.01 dB en perfiles reales de Santiago ([método](tests/README.md)).
- Eso valida el modelo, no el terreno. GLO-30 es un modelo de superficie de 30 m y no modela edificios individuales, follaje ni interferencia.
- El umbral de 10 dB para `reachable` es una regla práctica, no una calibración ([#25](https://github.com/Joaquincuevas/ridgehop/issues/25)).
- `suggest_repeater` encadena como máximo 4 repetidores (`max_repeaters`). Los sitios que encuentra solo usan `repeater_height_m`; pasa `candidates` para darle a cada sitio su propia altura.
- `mesh --plan` estima el área nueva de cada nodo sugerido con una grilla gruesa de 6×6 puntos: sirve para ordenar sitios; para el área real del que elijas, usa `coverage`.

Es una predicción: confírmala con una prueba de alcance.

## Contribuidores

Hay plantillas de PR para presets, casos del atlas, reportes de campo y traducciones: [CONTRIBUTING.md](CONTRIBUTING.md#pr-templates).

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->
<table>
  <tbody>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Joaquincuevas"><img src="https://avatars.githubusercontent.com/u/104908303?v=4&size=80" width="80px" height="80px" alt="Joaquín Cuevas"/><br /><sub><b>Joaquín Cuevas</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Joaquincuevas" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Joaquincuevas" title="Documentation">📖</a> <a href="#research-Joaquincuevas" title="Research">🔬</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Joaquincuevas" title="Tests">⚠️</a> <a href="#maintenance-Joaquincuevas" title="Maintenance">🚧</a> <a href="#data-Joaquincuevas" title="Data">🔣</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/anjana-cell"><img src="https://avatars.githubusercontent.com/u/184753388?v=4&size=80" width="80px" height="80px" alt="Anjana TK"/><br /><sub><b>Anjana TK</b></sub></a><br /><a href="#infra-anjana-cell" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=anjana-cell" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Aishk12"><img src="https://avatars.githubusercontent.com/u/120543985?v=4&size=80" width="80px" height="80px" alt="Aishwarya Kamble"/><br /><sub><b>Aishwarya Kamble</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Aishk12" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Aishk12" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/SHANNWD"><img src="https://avatars.githubusercontent.com/u/167665311?v=4&size=80" width="80px" height="80px" alt="SHANN"/><br /><sub><b>SHANN</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=SHANNWD" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=SHANNWD" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Dokaxz"><img src="https://avatars.githubusercontent.com/u/128160409?v=4&size=80" width="80px" height="80px" alt="Dokaxz"/><br /><sub><b>Dokaxz</b></sub></a><br /><a href="#translation-Dokaxz" title="Translation">🌍</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/maoji-y"><img src="https://avatars.githubusercontent.com/u/255648417?v=4&size=80" width="80px" height="80px" alt="maoji-y"/><br /><sub><b>maoji-y</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=maoji-y" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=maoji-y" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/mir-ashiq"><img src="https://github.com/mir-ashiq.png?size=80" width="80px" height="80px" alt="Ashiq Hussain Mir"/><br /><sub><b>Ashiq Hussain Mir</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=mir-ashiq" title="Code">💻</a> <a href="#data-mir-ashiq" title="Data">🔣</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=mir-ashiq" title="Tests">⚠️</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/TheNinoDev"><img src="https://github.com/TheNinoDev.png?size=80" width="80px" height="80px" alt="TheNinoDev"/><br /><sub><b>TheNinoDev</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=TheNinoDev" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=TheNinoDev" title="Tests">⚠️</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=TheNinoDev" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/ktwu1997"><img src="https://github.com/ktwu1997.png?size=80" width="80px" height="80px" alt="ktwu1997"/><br /><sub><b>ktwu1997</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=ktwu1997" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=ktwu1997" title="Tests">⚠️</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=ktwu1997" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/suirindo"><img src="https://avatars.githubusercontent.com/u/45725946?v=4&size=80" width="80px" height="80px" alt="Tomohiro Iida"/><br /><sub><b>Tomohiro Iida</b></sub></a><br /><a href="#ideas-suirindo" title="Ideas, Planning, & Feedback">🤔</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/upasanaraut07"><img src="https://avatars.githubusercontent.com/u/228177353?v=4&size=80" width="80px" height="80px" alt="upasanaraut07"/><br /><sub><b>upasanaraut07</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/issues?q=author%3Aupasanaraut07" title="Bug reports">🐛</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/sharvilshimpi27-gif"><img src="https://github.com/sharvilshimpi27-gif.png?size=80" width="80px" height="80px" alt="sharvilshimpi27-gif"/><br /><sub><b>sharvilshimpi27-gif</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=sharvilshimpi27-gif" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/flaviomartil"><img src="https://github.com/flaviomartil.png?size=80" width="80px" height="80px" alt="Flavio Martil"/><br /><sub><b>Flavio Martil</b></sub></a><br /><a href="#research-flaviomartil" title="Research">🔬</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=flaviomartil" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/aetsr"><img src="https://avatars.githubusercontent.com/u/94400509?v=4&size=80" width="80px" height="80px" alt="aetsr"/><br /><sub><b>aetsr</b></sub></a><br /><a href="#translation-aetsr" title="Translation">🌍</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=aetsr" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=aetsr" title="Tests">⚠️</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=aetsr" title="Documentation">📖</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/pkray2012"><img src="https://github.com/pkray2012.png?size=80" width="80px" height="80px" alt="Pradipta Ray"/><br /><sub><b>Pradipta Ray</b></sub></a><br /><a href="#translation-pkray2012" title="Translation">🌍</a></td>
          <td align="center" valign="top" width="14.28%"><a href="https://github.com/lumen482"><img src="https://github.com/lumen482.png?size=80" width="80px" height="80px" alt="lumen482"/><br /><sub><b>lumen482</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=lumen482" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=lumen482" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/priyanshiranawat15"><img src="https://github.com/priyanshiranawat15.png?size=80" width="80px" height="80px" alt="priyanshiranawat15"/><br /><sub><b>priyanshiranawat15</b></sub></a><br /><a href="#translation-priyanshiranawat15" title="Translation">🌍</a> <a href="#data-priyanshiranawat15" title="Data">🔣</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/aarithooda"><img src="https://github.com/aarithooda.png?size=80" width="80px" height="80px" alt="aarithooda"/><br /><sub><b>aarithooda</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=aarithooda" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=aarithooda" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/amirplop"><img src="https://github.com/amirplop.png?size=80" width="80px" height="80px" alt="amirplop"/><br /><sub><b>amirplop</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=amirplop" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/YJuDeAd"><img src="https://github.com/YJuDeAd.png?size=80" width="80px" height="80px" alt="YJuDeAd"/><br /><sub><b>YJuDeAd</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=YJuDeAd" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=YJuDeAd" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/qiaobochi040726-source"><img src="https://github.com/qiaobochi040726-source.png?size=80" width="80px" height="80px" alt="qiaobochi040726-source"/><br /><sub><b>qiaobochi040726-source</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=qiaobochi040726-source" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=qiaobochi040726-source" title="Tests">⚠️</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/exitliqllm"><img src="https://github.com/exitliqllm.png?size=80" width="80px" height="80px" alt="exitliqllm"/><br /><sub><b>exitliqllm</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=exitliqllm" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=exitliqllm" title="Tests">⚠️</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=exitliqllm" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/atom2558"><img src="https://github.com/atom2558.png?size=80" width="80px" height="80px" alt="atom2558"/><br /><sub><b>atom2558</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=atom2558" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Kadafimuamar"><img src="https://github.com/Kadafimuamar.png?size=80" width="80px" height="80px" alt="Kadafimuamar"/><br /><sub><b>Kadafimuamar</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Kadafimuamar" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/mahdi-taghi"><img src="https://github.com/mahdi-taghi.png?size=80" width="80px" height="80px" alt="mahdi-taghi"/><br /><sub><b>mahdi-taghi</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=mahdi-taghi" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=mahdi-taghi" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/kristianalbertyn-svg"><img src="https://github.com/kristianalbertyn-svg.png?size=80" width="80px" height="80px" alt="kristianalbertyn-svg"/><br /><sub><b>kristianalbertyn-svg</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=kristianalbertyn-svg" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/gardemia-desing"><img src="https://github.com/gardemia-desing.png?size=80" width="80px" height="80px" alt="gardemia-desing"/><br /><sub><b>gardemia-desing</b></sub></a><br /><a href="#translation-gardemia-desing" title="Translation">🌍</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/RamiNoodle733"><img src="https://github.com/RamiNoodle733.png?size=80" width="80px" height="80px" alt="RamiNoodle733"/><br /><sub><b>RamiNoodle733</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=RamiNoodle733" title="Tests">⚠️</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/NginxL"><img src="https://github.com/NginxL.png?size=80" width="80px" height="80px" alt="NginxL"/><br /><sub><b>NginxL</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=NginxL" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/FuzzyLogic112"><img src="https://github.com/FuzzyLogic112.png?size=80" width="80px" height="80px" alt="FuzzyLogic"/><br /><sub><b>FuzzyLogic</b></sub></a><br /><a href="#translation-fuzzylogic112" title="Translation">🌍</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/k48561276-a11y"><img src="https://github.com/k48561276-a11y.png?size=80" width="80px" height="80px" alt="k48561276-a11y"/><br /><sub><b>k48561276-a11y</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=k48561276-a11y" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/mrorobot"><img src="https://github.com/mrorobot.png?size=80" width="80px" height="80px" alt="mrorobot"/><br /><sub><b>mrorobot</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=mrorobot" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/maxlongartist"><img src="https://github.com/maxlongartist.png?size=80" width="80px" height="80px" alt="maxlongartist"/><br /><sub><b>maxlongartist</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=maxlongartist" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=maxlongartist" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/zigma51"><img src="https://github.com/zigma51.png?size=80" width="80px" height="80px" alt="zigma51"/><br /><sub><b>zigma51</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=zigma51" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=zigma51" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/KangW1201"><img src="https://github.com/KangW1201.png?size=80" width="80px" height="80px" alt="KangW1201"/><br /><sub><b>KangW1201</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=KangW1201" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=KangW1201" title="Documentation">📖</a> <a href="#infra-KangW1201" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=KangW1201" title="Tests">⚠️</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/anaydev29"><img src="https://github.com/anaydev29.png?size=80" width="80px" height="80px" alt="anaydev29"/><br /><sub><b>anaydev29</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=anaydev29" title="Documentation">📖</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=anaydev29" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/VENKATESH7569"><img src="https://github.com/VENKATESH7569.png?size=80" width="80px" height="80px" alt="VENKATESH7569"/><br /><sub><b>VENKATESH7569</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=VENKATESH7569" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=VENKATESH7569" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/jeremyjpj0916"><img src="https://github.com/jeremyjpj0916.png?size=80" width="80px" height="80px" alt="jeremyjpj0916"/><br /><sub><b>jeremyjpj0916</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=jeremyjpj0916" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/deepankarokade"><img src="https://github.com/deepankarokade.png?size=80" width="80px" height="80px" alt="deepankarokade"/><br /><sub><b>deepankarokade</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=deepankarokade" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=deepankarokade" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Onkar-stac"><img src="https://github.com/Onkar-stac.png?size=80" width="80px" height="80px" alt="Onkar-stac"/><br /><sub><b>Onkar-stac</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Onkar-stac" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Onkar-stac" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Amaann190"><img src="https://github.com/Amaann190.png?size=80" width="80px" height="80px" alt="Amaann190"/><br /><sub><b>Amaann190</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Amaann190" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Amaann190" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/saftman"><img src="https://github.com/saftman.png?size=80" width="80px" height="80px" alt="saftman"/><br /><sub><b>saftman</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=saftman" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=saftman" title="Tests">⚠️</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Kartikey22196"><img src="https://github.com/Kartikey22196.png?size=80" width="80px" height="80px" alt="Kartikey22196"/><br /><sub><b>Kartikey22196</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Kartikey22196" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Kartikey22196" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Prabhhx07"><img src="https://github.com/Prabhhx07.png?size=80" width="80px" height="80px" alt="Prabhhx07"/><br /><sub><b>Prabhhx07</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Prabhhx07" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Prabhhx07" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/omerdeb"><img src="https://github.com/omerdeb.png?size=80" width="80px" height="80px" alt="omerdeb"/><br /><sub><b>omerdeb</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=omerdeb" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/RohaibRazzaq"><img src="https://github.com/RohaibRazzaq.png?size=80" width="80px" height="80px" alt="RohaibRazzaq"/><br /><sub><b>RohaibRazzaq</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=RohaibRazzaq" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=RohaibRazzaq" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/CODEwthJit"><img src="https://github.com/CODEwthJit.png?size=80" width="80px" height="80px" alt="CODEwthJit"/><br /><sub><b>CODEwthJit</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=CODEwthJit" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Smaran1202"><img src="https://github.com/Smaran1202.png?size=80" width="80px" height="80px" alt="Smaran1202"/><br /><sub><b>Smaran1202</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Smaran1202" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Smaran1202" title="Tests">⚠️</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Smaran1202" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/MarcoBraanco"><img src="https://github.com/MarcoBraanco.png?size=80" width="80px" height="80px" alt="MarcoBraanco"/><br /><sub><b>MarcoBraanco</b></sub></a><br /><a href="#translation-MarcoBraanco" title="Translation">🌍</a></td>
    </tr>
  </tbody>
</table>

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->

<!-- ALL-CONTRIBUTORS-LIST:END -->

Toda ayuda tiene su fila: código, documentación, datos, traducciones, ideas y reportes de bugs. ¿Quieres aparecer
aquí? Empieza por una [good first issue](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue).

## Proyectos hermanos

- [**clarent**](https://github.com/Joaquincuevas/clarent): métodos clásicos de decisión, optimización e ingeniería
  (TRIZ, Kepner-Tregoe, ACH, SPC…) como herramientas que calculan, para desarrolladores y agentes de IA.
- [**esp32-iot-kit**](https://github.com/Joaquincuevas/esp32-iot-kit): ESP32 + DHT22 por MQTT hacia InfluxDB y Grafana,
  con el servidor en un solo `docker compose`.

## Registros y directorios

Los manifiestos alineados están en [`server.json`](server.json) (Official MCP Registry),
[`smithery.yaml`](smithery.yaml) y [`glama.json`](glama.json), con entradas listas para directorios en
[`docs/registries.md`](docs/registries.md).

## Atribución y licencias

- **Código de ridgehop:** MIT.
- **Terreno:** Copernicus DEM GLO-30 (con respaldo de GLO-90 donde un tile GLO-30 no es público), *© DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, provisto bajo COPERNICUS por la Unión Europea y la ESA*.
- **Modelo:** ITM de NTIA/ITS, vía [itmlogic](https://github.com/edwardoughton/itmlogic) (MIT).

Detalle en [NOTICE](NOTICE).
