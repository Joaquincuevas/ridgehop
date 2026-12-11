# ridgehop

<!-- mcp-name: io.github.Joaquincuevas/ridgehop -->

**English** · [Español](README.es.md) · [Português](README.pt-BR.md)

[![CI](https://github.com/Joaquincuevas/ridgehop/actions/workflows/ci.yml/badge.svg)](https://github.com/Joaquincuevas/ridgehop/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ridgehop)](https://pypi.org/project/ridgehop/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10–3.13](https://img.shields.io/badge/python-3.10%E2%80%933.13-blue.svg)](pyproject.toml)
[![Good first issues](https://img.shields.io/github/issues/Joaquincuevas/ridgehop/good%20first%20issue?color=7057ff&label=good%20first%20issues)](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
<!-- ALL-CONTRIBUTORS-BADGE:START - Do not remove or modify this section -->
[![All Contributors](https://img.shields.io/badge/all_contributors-13-orange.svg?style=flat-square)](#contributors-)
<!-- ALL-CONTRIBUTORS-BADGE:END -->

**Will your LoRa link reach? If not, where to hop.**

Ask your AI agent whether a LoRa / Meshtastic link will reach, and where to put the repeater when it won't. Real terrain,
real propagation model, no guessing.

ridgehop is an [MCP](https://modelcontextprotocol.io) server. It gives Claude (or any MCP client) Copernicus GLO-30
terrain (30 m) and the Longley-Rice / ITM propagation model, with presets for every Meshtastic region and modem preset.
It runs locally: no backend, no API keys.

![ridgehop answering a link question in Claude Code](docs/demo/demo.gif)

<sub>A real Claude Code session using ridgehop, replayed from its log ([`docs/demo/`](docs/demo/)).</sub>

📝 **Read the story:** [Predicting LoRa range over real terrain with ITM, and letting your AI agent do it](https://joaquincuevas.github.io/ridgehop/posts/itm-lora-range/)

## Contributing

ridgehop is young and built in the open. **Code, docs, translations, presets and real-world link reports all count** (use the [Add your region](https://github.com/Joaquincuevas/ridgehop/issues/new?template=add_region.yml) issue template to propose a link for `docs/atlas/cases.yaml`),
and every contributor goes in the [table below](#contributors).

- 🟢 [Good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue): each one lists the
  files to touch, acceptance criteria and a hint. Comment "I'd like to take this" and it is assigned to you; claims
  with no activity for 14 days are released.
- 📊 Response times are public: the pinned [Weekly report](https://github.com/Joaquincuevas/ridgehop/labels/weekly-report) issue lists open PRs, time to
  first review and unanswered issues, updated every Monday.
- ⚡ Zero setup: [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/ridgehop?quickstart=1)
  (or a local devcontainer), then `uv run pytest -m "not network"`.
- 📡 No code? [Report a real link](https://github.com/Joaquincuevas/ridgehop/labels/field-data) (positions, heights,
  did it work?); it is the most valuable data for calibration.
- 🗺️ [ROADMAP.md](ROADMAP.md) · [CONTRIBUTING.md](CONTRIBUTING.md) (zero to first PR in 15 minutes, [measured](docs/launch/runs/2026-12-11-first-pr-walkthrough.txt)) ·
  [Discussions](https://github.com/Joaquincuevas/ridgehop/discussions)

## Quickstart

[![Install in Cursor](https://img.shields.io/badge/Cursor-Install_MCP-000000?logo=cursor&logoColor=white)](https://cursor.com/en/install-mcp?name=ridgehop&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJyaWRnZWhvcCJdfQ%3D%3D)
[![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_MCP-007ACC?logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect/mcp/install?name=ridgehop&config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22ridgehop%22%5D%7D)
[![All MCP clients](https://img.shields.io/badge/Install_guide-8_clients-009688)](https://joaquincuevas.github.io/ridgehop/install/)

```bash
uvx ridgehop --version                         # ridgehop 0.2.0, straight from PyPI
claude mcp add ridgehop -- uvx ridgehop
claude "Does a Meshtastic node at -33.4261,-70.6106 reach -33.3497,-70.5178? If not, where do I put a repeater?"
```

Needs [uv](https://docs.astral.sh/uv/); nothing to clone. For **Claude Desktop** one-click install, build the `.mcpb`
bundle with `uv run python scripts/build_mcpb.py` (from `manifest.json`) and open `dist/ridgehop.mcpb`. Verified
configs for Claude Desktop, Claude Code, Cursor, VS Code, Cline, Zed, Gemini CLI, and Codex CLI are in the
[Install guide](docs/site/install.md). ridgehop is on [PyPI](https://pypi.org/project/ridgehop/) and in the
[official MCP registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=ridgehop).

## CLI

The same answers in a terminal, no AI needed. `ridgehop` alone still starts the MCP server.

```bash
uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
uvx ridgehop repeater A B [--max-repeaters 3] [--radius KM]
uvx ridgehop coverage -33.4253,-70.6331 --radius 10 --png out.png --kml out.kml [--geojson out.geojson]
uvx ridgehop profile A B
uvx ridgehop presets --region ANZ
```

![ridgehop check and repeater in a terminal](docs/demo/cli.gif)

Coordinates are `lat,lon`. Every command takes `--json` for scripts. The exit code is the verdict, so it works in shell
scripts and CI: **0** reachable, **1** marginal, **2** unreachable, **3** error. `check` and `coverage` take
`--site-planner-url` to open the same site in the [Meshtastic Site Planner](https://site.meshtastic.org).

## Python API

```python
import ridgehop

link = ridgehop.check_link((-33.4261, -70.6106), (-33.3497, -70.5178), preset="meshtastic/ANZ/LONG_FAST")
```

Stable top-level functions (`check_link`, `suggest_repeater`, `coverage_map`, `check_mesh`) are documented in the
[API reference](https://joaquincuevas.github.io/ridgehop/api/), with Colab-ready notebooks in [`notebooks/`](notebooks/).

## Your mesh

Give ridgehop your real nodes and it checks every pair: which links work, which groups can talk, which nodes are
isolated, and the repeater site that would join each pair of groups.

```bash
uvx ridgehop mesh examples/santiago-mesh.json --preset meshtastic/ANZ/LONG_FAST --kml mesh.kml --png mesh.png
uvx ridgehop mesh examples/santiago-mesh.json --plan --max-new 3 --explain
uvx --from 'ridgehop[meshtastic]' ridgehop mesh --port /dev/ttyUSB0   # read the node positions from your own radio
```

![ridgehop mesh on eight nodes around Santiago](docs/demo/mesh.gif)

Nodes come from a JSON or CSV file (`name, lat, lon`, optional `height_m` and `preset`; `latitude`, `longitude`
and `lng` are accepted as aliases, case-insensitive, and `lat`/`lon` win when both spellings are present), or
from a Meshtastic device over USB (`--port`) or TCP (`--host`). On the
[Santiago example](examples/santiago-mesh.json) it finds that San José de Maipo, down in the Cajón del Maipo, can't
reach the other seven nodes and proposes a 2,329 m site that joins it with a +3.0 dB (marginal) weakest hop
([full output](docs/launch/runs/v0.2.0-mesh-santiago.json)). Links export as GeoJSON, KML and PNG, coloured by
verdict. Up to 50 nodes by default; 50 nodes (1,225 links) took about 1 s on a laptop
([run](docs/launch/runs/v0.2.0-mesh-benchmark-50.json)). Agents get the same through the `mesh_check` tool.

## Tools

| Tool | What it answers |
|---|---|
| `link_check(a, b, preset \| freq_mhz, tx_power_dbm, antenna_gain_a_dbi, antenna_gain_b_dbi, cable_loss_db, sensitivity_dbm, height_a_m, height_b_m, clutter?)` | Does A reach B? Verdict (`reachable` ≥ 10 dB margin, `marginal` 0–10 dB, `unreachable`), margin, ITM path loss, received power, first Fresnel zone clearance, obstructions, and optional experimental ESA WorldCover clutter loss (`clutter=True`, off by default). |
| `suggest_repeater(a, b, preset, search_radius_km?, max_repeaters?, candidates?)` | Searches high, visible points around the path (or scores explicit `candidates` with per-site `height_m` and `name`) and ranks repeater sites by the weaker of the two hops (A→R, R→B). With `max_repeaters` 2–4 it plans a relay chain maximising the weakest hop ([benchmark](docs/launch/runs/repeater-chain-benchmark.json)). |
| `coverage(point, radius_km, preset, height_m)` | Radial ITM sweep: area per margin band, farthest reachable point, a GeoJSON file (one MultiPolygon per band), optional KML and an optional transparent PNG overlay. 10 km in ~1 s. |
| `elevation_profile(a, b, samples)` | Terrain profile between two points. |
| `mesh_check(nodes, preset, find_repeaters?, plan_new?, explain?, export?)` | Every link between your nodes (verdict and margin), connected groups, isolated nodes, repeaters joining groups, and optional next-node placement (`plan_new`, `explain`) maximising connectivity and covered area; optional GeoJSON/KML/PNG. Vectorized, symmetrically cached terrain profiles scale to 50 / 200 / 500 nodes in 0.53 s / 8.42 s / 56.03 s cold and 0.39 s / 6.50 s / 41.57 s warm ([benchmark](docs/launch/runs/mesh-scale-benchmark.json)). |
| `list_presets(filter?)` | Preset names for the `preset` parameter. No filter: names only, grouped by family; with a filter (substring, e.g. `EU_868`): frequency, bandwidth, spreading factor and sensitivity of each match. |

Points are `{"lat": …, "lon": …}` (WGS84).

**Presets:**
- `meshtastic/<REGION>/<MODEM_PRESET>`: every region in the Meshtastic firmware (US, EU_868, ANZ, IN, BR_902, …)
  and every modem preset (LONG_FAST, LONG_SLOW, MEDIUM_FAST, SHORT_TURBO, …). Frequency is the band centre; TX power
  is `min(region limit, 22 dBm)`, like the firmware does with `tx_power = 0` on SX126x radios.
- `lorawan/AU915/DR0`–`DR6`.
- `lorawan/US915/DR0`–`DR4` (uplink; DR5/DR6 are LR-FHSS, DR8–DR13 are downlink-only).
- `meshcore/firmware_default`.

Every value cites its source in [`src/ridgehop/presets.yaml`](src/ridgehop/presets.yaml). Sensitivity uses Semtech's
formula with a 6.5 dB noise figure, which reproduces the official Meshtastic link-budget table
([test](tests/test_radio.py)).

Example, what the agent gets back from `link_check` (abridged):

```json
{
  "verdict": "unreachable",
  "margin_db": -20.1,
  "summary": "unreachable: margin -20.1 dB (terrain blocks the line by 157 m at 8.95 km from A).",
  "line_of_sight": false,
  "main_obstruction": {"distance_km": 8.95, "terrain_m": 938.5, "above_line_m": 156.9},
  "radio": {"preset": "meshtastic/ANZ/LONG_FAST", "frequency_mhz": 921.5, "tx_power_dbm": 22, "sensitivity_dbm": -131.0}
}
```

## Try it on Glama

[![ridgehop MCP server](https://glama.ai/mcp/servers/Joaquincuevas/ridgehop/badges/card.svg)](https://glama.ai/mcp/servers/Joaquincuevas/ridgehop)

The [Glama listing](https://glama.ai/mcp/servers/Joaquincuevas/ridgehop) lets you browse the tools, check the quality
score and call them from the [MCP Inspector](https://glama.ai/mcp/inspector) before installing anything.

## Setup

**Claude Code**

```bash
claude mcp add ridgehop -- uvx ridgehop                             # from PyPI
claude mcp add ridgehop -- uvx --from /path/to/ridgehop ridgehop   # from a checkout, for development
```

**Claude Desktop** (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "ridgehop": {
      "command": "uvx",
      "args": ["ridgehop"]
    }
  }
}
```

From a checkout, use `"args": ["--from", "/path/to/ridgehop", "ridgehop"]`.

**Streamable HTTP**

For MCP clients that connect over HTTP instead of stdio:

```bash
uvx ridgehop --transport http --port 8000       # serves MCP at http://127.0.0.1:8000/mcp
```

By default, HTTP mode binds to `127.0.0.1` only. **ridgehop has no built-in authentication**: do not bind to `0.0.0.0`
or expose the port directly on a network. If you host it remotely, place it behind a reverse proxy that enforces TLS
and authentication (and restrict access, since requests can trigger Copernicus terrain tile downloads into the cache).

**Docker**

```bash
docker run -i --rm -v ridgehop-cache:/tmp/ridgehop ghcr.io/joaquincuevas/ridgehop
docker run --rm -p 127.0.0.1:8000:8000 -v ridgehop-cache:/tmp/ridgehop \
  ghcr.io/joaquincuevas/ridgehop --transport http --host 0.0.0.0 --port 8000
```

To build locally: `docker build -t ridgehop .`. Use `-i` without `-t` for stdio clients; mount a volume on
`/tmp/ridgehop` (`RIDGEHOP_CACHE`) so downloaded terrain tiles persist across restarts.

The first query in a new area downloads one ~40 MB terrain tile (1°×1°) to `~/.cache/ridgehop`
(override with `RIDGEHOP_CACHE`). Coverage GeoJSON/PNG files go to `~/.cache/ridgehop/coverage/`.

**Offline field use & cache management:**

```bash
uvx ridgehop tiles fetch --around -33.45,-70.65 --radius 50   # pre-download tiles before going offline
uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --offline   # or RIDGEHOP_OFFLINE=1
uvx ridgehop tiles list                                      # inspect cached tiles and disk usage
uvx ridgehop tiles clear [--older-than 30]                   # prune or empty the tile cache
```

## How it differs

ridgehop was called **lorascope** before its first release. It was renamed so it wouldn't be confused with two
unrelated projects:

- **[LoRascope · Meshsight](https://github.com/fsaritome/LoRascope-Meshsight)**: a browser app for planning
  MeshCore/Meshtastic links on a map (line of sight, Fresnel, coverage). Good if you want to click around a map;
  ridgehop has no UI and is meant to be called by an agent.
- **[CORIOTLAB/LoRaScope](https://github.com/CORIOTLAB/LoRaScope)**: open hardware for LoRaWAN coverage mapping and
  GNSS quality measurements. It measures coverage in the field; ridgehop predicts it from terrain.

| | ridgehop | [Meshtastic Site Planner](https://site.meshtastic.org) | [CloudRF](https://cloudrf.com) | [SPLAT!](https://www.qsl.net/kd2bd/splat.html) | [Radio Mobile](https://www.ve2dbe.com/english1.html) |
|---|---|---|---|---|---|
| Interface | MCP tools for AI agents | Web app | Web app + paid API | CLI | Windows desktop app |
| Model | ITM (Longley-Rice), own implementation validated against the Site Planner's engine (≤ 0.01 dB) | ITM via SPLAT! | Several (ITM, ITU, …) | ITM / ITWOM | Longley-Rice |
| Terrain | Copernicus GLO-30 (30 m DSM), auto-download | SRTM (AWS Terrain Tiles) | Global, high-res, clutter | SRTM files you prepare | SRTM and others |
| Repeater search | ✅ ranks hilltops by weakest hop | Highest point near a site | ✅ Best Site Analysis (paid) | ❌ | Manual |
| Meshtastic presets | All regions and modem presets | Per-device profiles | Generic | Manual | Manual |
| Cost / license | Free, MIT | Free, GPL-3 | Commercial | Free, GPL-2 | Freeware |

ridgehop does not try to replace these tools. Its job is to let an agent get a checked answer in the middle of a
conversation ("is this link viable? where's the best hill?"), instead of guessing a range from memory.

## Accuracy and limitations

Checked on the three ground-to-ground records in Meshtastic's official
[Range Tests](https://meshtastic.org/docs/overview/range-tests/) page ([details](docs/accuracy.md)):

| Record | ridgehop vs SPLAT! (Site Planner) | ridgehop prediction | Reality |
|---|---|---|---|
| 331 km, Apennines → Snežnik | −0.05 dB | marginal, +5.7 dB | worked |
| 254 km, Hailstone Butte → West Butte | +0.21 dB | marginal, +4.4 dB | worked |
| 166 km, Karioi → Taranaki | +0.15 dB | reachable, +27.5 dB | worked |

- ridgehop's ITM engine (pure-Python [itmlogic](https://github.com/edwardoughton/itmlogic)) matches SPLAT!'s
  `point_to_point_ITM` (the engine behind the Meshtastic Site Planner) and the NTIA reference implementation within
  0.01 dB on real Santiago profiles, and within 0.42 dB on 60 synthetic profiles. Method:
  [`tests/README.md`](tests/README.md); decision record: [`docs/decisions.md`](docs/decisions.md).
- That comparison validates the propagation model, not the terrain. GLO-30 is a surface model: rooftops and tree
  canopy are included at 30 m resolution, while individual buildings, foliage loss and interference are not modeled.
- The 10 dB `reachable` threshold is a rule of thumb, not a calibration
  ([#25](https://github.com/Joaquincuevas/ridgehop/issues/25)).
- `suggest_repeater` chains at most 4 repeaters (`max_repeaters`). Sites it finds on its own all use
  `repeater_height_m`; pass `candidates` to give each site its own height.

Treat the output as a prediction and confirm with a range test.

## Development

```bash
uv sync
uv run pytest                     # first run downloads ~80 MB of terrain
uv run pytest -m "not network"    # offline subset
uv run ruff check . && uv run ruff format --check .
uv run python scripts/smoke_stdio.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Good first issues:
[link](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue).

## Contributors

PR templates for presets, atlas cases, field reports and translations: [CONTRIBUTING.md](CONTRIBUTING.md#pr-templates).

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
    </tr>
  </tbody>
</table>

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->

<!-- ALL-CONTRIBUTORS-LIST:END -->

Every kind of help gets a row: code, docs, data, translations, ideas and bug reports. Want to be here? Start with a
[good first issue](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue).

## Sibling projects

- [**clarent**](https://github.com/Joaquincuevas/clarent): classic decision, optimization and engineering methods
  (TRIZ, Kepner-Tregoe, ACH, SPC…) as tools that compute, for developers and AI agents.
- [**esp32-iot-kit**](https://github.com/Joaquincuevas/esp32-iot-kit): ESP32 + DHT22 telemetry over MQTT into
  InfluxDB and Grafana, with the server stack in one `docker compose` command.

## Registries

Aligned MCP registry manifests live in [`server.json`](server.json) (Official MCP Registry),
[`smithery.yaml`](smithery.yaml), and [`glama.json`](glama.json), with ready-to-submit directory entries in
[`docs/registries.md`](docs/registries.md).

## Attribution and licenses

- **ridgehop:** MIT ([LICENSE](LICENSE)).
- **Terrain:** Copernicus DEM GLO-30. *© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided
  under COPERNICUS by the European Union and ESA; all rights reserved.* Read at runtime from
  [AWS Open Data](https://registry.opendata.aws/copernicus-dem/); ridgehop does not redistribute terrain data.
- **Land cover (experimental, opt-in):** ESA WorldCover 10 m 2021 v200. *© ESA WorldCover project 2021 / Contains
  modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium* (CC BY 4.0). Read at runtime from
  [AWS Open Data](https://registry.opendata.aws/esa-worldcover/) only when `clutter=True`.
- **Propagation model:** the Irregular Terrain Model (Longley-Rice) by NTIA/ITS. At runtime ridgehop uses
  [itmlogic](https://github.com/edwardoughton/itmlogic) (MIT). The [NTIA reference code](https://github.com/NTIA/itm)
  (a U.S. Government work) and SPLAT! (GPL) are compiled only locally by `tests/reference/` to validate results;
  neither is distributed.
- Radio parameters come from the Meshtastic firmware and docs, The Things Stack and MeshCore, cited per value.

Full notices: [NOTICE](NOTICE). Español: [README.es.md](README.es.md).
