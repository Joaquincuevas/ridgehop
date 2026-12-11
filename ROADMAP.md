# Roadmap

ridgehop answers **"will this LoRa link reach, and if not, where do I hop?"** with real terrain and a validated
propagation model, for AI agents and the people using them. The roadmap follows from that: more correct answers, more
radios and regions, and results people can see and trust.

Want to help with something here? Comment on the issue. Items marked 🟢 are good first issues.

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

## In `main`, to be released as v0.3

**Planning**
- [x] Repeater search ranks visible sites, not just high ones; per-site antenna heights with `candidates` (#15)
- [x] Next-node planning: `ridgehop mesh --plan --max-new N --explain` and `mesh_check(plan_new=…)` (#65)
- [x] Faster `mesh`: vectorized terrain profiles and a symmetric profile cache, benchmarked at 50, 200 and 500 nodes
- [x] Experimental clutter loss from ESA WorldCover 10 m, off by default (#16)
- [x] `list_presets` tool (#31), `presets --details` (#83), `cable_loss_db` and `sensitivity_dbm` overrides (#33),
  `--no-color` (#79), LoRaWAN US915 (#50), `latitude` / `longitude` aliases in mesh files (#80)

**Maps, server and install**
- [x] Self-contained HTML map for every result (`--html`, `html_path`) (#48), with three example maps on the site
- [x] Offline field mode and terrain cache management: `ridgehop tiles fetch|list|clear`, `--offline` (#64)
- [x] Streamable HTTP transport (#46) and a GHCR Docker image (#61)
- [x] Install guide for Claude Desktop, Claude Code, Cursor and other clients, and an MCPB bundle (#55)
- [x] Python library API (`check_link`, `suggest_repeater`, `coverage_map`, `check_mesh`), API reference and three
  Colab notebooks
- [x] Registry manifests aligned (`server.json`, `smithery.yaml`, `glama.json`)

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

## Next: v0.4, more radios and regions, and docs for newcomers

- 🟢 Country aliases like `meshtastic/CL/…` (#34)
- 🟢 More radios: MeshCore regional presets (#21), LoRaWAN EU868 and AS923 (#49, #51)
- 🟢 Warning when an obstruction sits next to an antenna (#28); KML for `check` (#81), Site Planner links per mesh
  node (#82)
- 🟢 Docs for newcomers: tool reference (#35), glossary (#36)
- 🟢 Translations: German README (#38), Spanish README up to date (#56), Spanish CONTRIBUTING (#59)
- 🟢 Range-test guide (#58)
- Custom coverage bands with a legend (#44), terrain profile chart (#63)
- Smaller memory use: windowed terrain reads (#62, #76); type checking in CI (#45)
- Glama and Smithery listings claimed and checked

## Later: planning real meshes

- **Calibration with field data** (#25): tuned thresholds once there are at least 30 independent sites.
- **Plan from a real mesh** (#47, #84): neighbor SNR from Meshtastic nodes compared with predictions, the device's own
  preset and antenna height.
- **Mesh coverage**: combined coverage of several nodes, with a finer area estimate than the planner's probe grid.

## Not planned

- A full GUI or web app: the Meshtastic Site Planner and LoRascope · Meshsight already do that well; ridgehop stays a
  tool that agents and scripts call.
- Transmit-side control of radios: the official `meshtastic-mcp` does that; ridgehop should integrate with it, not
  duplicate it.
