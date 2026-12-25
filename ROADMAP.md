# Roadmap

ridgehop answers **"will this LoRa link reach, and if not, where do I hop?"** with real terrain and a validated
propagation model, for AI agents and the people using them. The roadmap follows from that: more correct answers, more
radios and regions, and results people can see and trust.

Want to help with something here? Claim the issue first: comment *"I'd like to take this"* and it is assigned to you,
then start. Items marked 🟢 are good first issues; issues labelled `first-timers-only` are only for people who have
never contributed to ridgehop.

## Where this is going

ridgehop started as a check for one link. The goal is to become **the planner people open before they build a LoRa or
Meshtastic network**: from "will these two points talk?" to "where do my nodes go, what breaks if one fails, and how do
I know the model is right here?". Four pillars get there, and the [first one](#1-a-web-map-nothing-to-install) is
under way:

1. **A web map, nothing to install:** click two points, see the verdict and the terrain profile, share the link.
2. **Plan a whole network:** many nodes, where repeaters go, and what happens when one goes down.
3. **Calibrate with real measurements:** compare predictions with links people measured, and tune the model.
4. **More radios, formats and agents:** MeshCore, Reticulum and LoRaWAN gateways, Google Earth, and planning from an AI
   chat.

Every pillar builds on what ridgehop already does, listed under each one below, and splits into small issues for new
contributors.

## Done: v0.1, first public release (2026-12-05)

- [x] `link_check`, `suggest_repeater` (one repeater or a chain, #18), `coverage`, `elevation_profile`
- [x] Every Meshtastic region and modem preset, sourced from the firmware
- [x] Validation against SPLAT! (Site Planner) and NTIA, and against the documented Meshtastic range records
- [x] PyPI release and the official MCP registry; Glama and Smithery metadata
- [x] `--version` (#32), antenna bearings in `link_check`, Brazilian Portuguese README (#37), pre-commit hooks (#41)

## Done: v0.2, easier to use and to trust (2026-12-07)

- [x] Human CLI: `ridgehop check`, `repeater`, `coverage`, `profile`, `presets` (#43)
- [x] Your mesh: `ridgehop mesh` and `mesh_check`, from a file or a Meshtastic device
- [x] Outputs people can open: KML (#19), Meshtastic Site Planner links (#20)
- [x] Terrain interpolated across tile boundaries (#23)

## Done: v0.3, plan, map and measure (2026-12-25)

**Planning**
- [x] Repeater search ranks visible sites, not just high ones; per-site antenna heights with `candidates` (#15)
- [x] Next-node planning: `ridgehop mesh --plan --max-new N --explain` and `mesh_check(plan_new=…)` (#65)
- [x] Faster `mesh`: vectorized terrain profiles and a symmetric profile cache, benchmarked at 50, 200 and 500 nodes
- [x] Experimental clutter loss from ESA WorldCover 10 m, off by default (#16)
- [x] `list_presets` tool (#31), `presets --details` (#83), `cable_loss_db` and `sensitivity_dbm` overrides (#33),
  `--no-color` (#79), LoRaWAN US915 (#50), `latitude` / `longitude` aliases in mesh files (#80)

**Maps, server and install**
- [x] Self-contained HTML map for every result (`--html`, `html_path`) (#48), with three example maps on the site
- [x] HTML maps say so when the basemap does not load, and point to `RIDGEHOP_TILES` (#318)
- [x] Offline field mode and terrain cache management: `ridgehop tiles fetch|list|clear`, `--offline` (#64)
- [x] Streamable HTTP transport (#46) and a GHCR Docker image (#61)
- [x] Install guide for Claude Desktop, Claude Code, Cursor and other clients, and an MCPB bundle (#55)
- [x] Python library API (`check_link`, `suggest_repeater`, `coverage_map`, `check_mesh`), API reference and three
  Colab notebooks
- [x] Registry manifests aligned (`server.json`, `smithery.yaml`, `glama.json`)
- [x] Country aliases like `meshtastic/CL/…` (#34), LoRaWAN EU868 and AS923 (#49, #51), warning when an obstruction
  sits next to an antenna (#28), KML for `check` (#81), Site Planner links per mesh node (#82), custom coverage bands
  (#44), terrain profile chart (#63), windowed terrain reads (#62, #76), type checking in CI (#45)

**Field data and accuracy**
- [x] Field report format, validator and issue form (#39, [guide](docs/field-reports.md)); first 16 reports (Funchal
  campaign and one Meshtastic record)
- [x] `ridgehop evaluate` and an [accuracy report](docs/accuracy-report.md) regenerated nightly on real terrain
  (preliminary until 30 independent sites) (#25)
- [x] GLO-30 vs SRTM terrain comparison (#24)

**Site and docs**
- [x] Link atlas: generator and 18 regional cases with saved runs (#42)
- [x] Guides (EN/ES): "ITM in 10 minutes", "Why the highest hill is not the best repeater site", "LoRa range myths vs
  terrain"; site in Portuguese; Open Graph cards

## Contributor experience

- [x] Zero to first PR in 15 minutes, measured from a clean clone (CONTRIBUTING)
- [x] PR templates for presets, atlas cases, field reports and translations; "Add your region" issue form
- [x] Claims released after 14 days without activity, welcome for first-time contributors
- [x] Contributors table checked against the CHANGELOG for every kind of contribution
- [x] Weekly report in a pinned issue: open PRs, unanswered issues, time to first review
- [x] "Your first contribution in 10 minutes" (browser only), preset and translation issue forms, `first-timers-only` issues

## Next: v0.4, more radios and regions, and docs for newcomers

- 🟢 More radios: MeshCore regional presets (#21), LoRaWAN CN470, RU864 and EU433 (#169, #179, #180)
- 🟢 Docs for newcomers: tool reference (#35), glossary (#36), troubleshooting (#173)
- 🟢 Translations: German README (#38), Spanish README up to date (#56), Spanish CONTRIBUTING (#59)
- 🟢 Range-test guide (#58)
- Glama and Smithery listings claimed and checked

## The big goal: an end-to-end network planner

### 1. A web map, nothing to install

**Now.** Tracked in #226. A static page on the project site: click A and B, pick a radio, and get the verdict, the
margin and the terrain profile. The same Python model runs in the browser (Pyodide), so the answer matches
`ridgehop check`, and every result is a link you can share.

- Already in ridgehop: a self-contained HTML map with the profile chart for every result (`--html`, #48), example maps
  on the site, Site Planner links, and a pure-Python ITM model.
- 🟢 The model without rasterio (#227, done) and `check_profile()` for a profile you already have (#228, done)
- Where the browser gets terrain (#229) and a Pyodide proof of concept (#230)
- 🟢 The page: reusable viewer script (#231, done), presets file (#232), place A and B on the map (#233), shareable URL (#234)
- 🟢 Links into it: `ridgehop check --web-url` (#235) and "Open in the web map" on every Link Atlas case (#236)
- Verdict and terrain profile computed in the page (#237)
- Done: how far one radio reaches, up to 30 km, with the sweep of `ridgehop coverage`

### 2. Plan a whole network

Tracked in #241.

- Already in ridgehop: `ridgehop mesh` from a file or a Meshtastic device, one repeater per gap, next-node planning
  (`--plan --max-new N`), repeater chains (#18) and single-site coverage.
- Done: lowest antenna height that makes a link reachable (`ridgehop check --min-height {a,b,both}`, #307)
- 🟢 What breaks if a node goes down: nodes (#244) and links (#245) whose loss splits the mesh, then one report for a
  node or link that goes down (#247)
- 🟢 Mesh files from GeoJSON (#246)
- Done: combined coverage of several nodes and which node covers each area (`ridgehop mesh --coverage`), and where a new
  node adds the most (`--plan`) (#65)
- Plan from a real mesh: node positions from Meshtastic MQTT or `meshtastic-mcp` (#47)
- Cover an area: given a polygon and a number of repeaters, where to put them (#248)

### 3. Calibrate with real measurements

Tracked in #242.

- Already in ridgehop: a field report format with a validator and an issue form (#39), 16 reports, `ridgehop evaluate`
  with a nightly [accuracy report](docs/accuracy-report.md), and the GLO-30 vs SRTM comparison (#24).
- Done: predicted vs measured SNR in the accuracy report (#251) and Meshtastic Range Test CSV to field reports (#252)
- 🟢 Accuracy report: packets received out of packets sent for each report (#249); `ridgehop evaluate --csv` (#250)
- 🟢 Field reports from more countries (#126–#134) and the Madeira campaign (#118); a range-test guide (#58)
- Tuned verdict thresholds once there are at least 30 independent sites (#25)
- Neighbor SNR from a live Meshtastic mesh compared with predictions (#47)

### 4. More radios, formats and agents

Tracked in #243.

- Already in ridgehop: every Meshtastic region and modem preset, LoRaWAN US915, EU868, AS923, AU915, IN865 and KR920,
  the MeshCore firmware default, KML and GeoJSON for every result, and an MCP server (stdio and HTTP) with
  `link_check`, `suggest_repeater`, `coverage`, `mesh_check` and `list_presets`.
- 🟢 MeshCore regional presets (#21); LoRaWAN CN470, RU864 and EU433 (#169, #179, #180)
- 🟢 Reticulum: RNode radio settings as presets (#255)
- 🟢 GPS and spreadsheets: `ridgehop mesh --gpx` (#253) and `ridgehop mesh --csv` (#254)
- Google Earth: `ridgehop coverage --kmz` with the coverage image, not only lines and points (#256)
- Done: planning from an AI chat, a `plan_network` MCP prompt that plans a mesh from a list of sites (#257)
- Later: LoRaWAN gateways, combined coverage of several gateways and where the next one helps most (builds on #65)

## Not planned

- A hosted app with accounts or a server to run: the web map is a static page that runs the model in your browser.
  Coverage wider than 30 km, coverage of several nodes and large meshes stay in the CLI, the library and the MCP server;
  the Meshtastic Site Planner and LoRascope · Meshsight also draw coverage in a browser.
- Transmit-side control of radios: the official `meshtastic-mcp` does that; ridgehop should integrate with it, not
  duplicate it.
