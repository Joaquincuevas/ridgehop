# Roadmap

ridgehop answers **"will this LoRa link reach, and if not, where do I hop?"** with real terrain and a validated
propagation model, for AI agents and the people using them. The roadmap follows from that: more correct answers, more
radios and regions, and results people can see and trust.

Want to help with something here? Comment on the issue. Items marked 🟢 are good first issues.

## Done: v0.1, first public release (2026-12-05)

- [x] `link_check`, `suggest_repeater` (one repeater or a chain with height + visibility search, #18), `coverage`, `elevation_profile`
- [x] Every Meshtastic region and modem preset, sourced from the firmware
- [x] Validation against SPLAT! (Site Planner) and NTIA, and against the documented Meshtastic range records
- [x] PyPI release and the official MCP registry; Glama and Smithery metadata
- [x] `--version` (#32), antenna bearings in `link_check`, Brazilian Portuguese README (#37), pre-commit hooks (#41)

## Done: v0.2, easier to use and to trust (2026-12-07)

- [x] Human CLI: `ridgehop check`, `repeater`, `coverage`, `profile`, `presets` (#43)
- [x] Your mesh: `ridgehop mesh` and `mesh_check`, from a file or a Meshtastic device
- [x] Outputs people can open: KML (#19), Meshtastic Site Planner links (#20)
- [x] Terrain interpolated across tile boundaries (#23)

## In `main`, not released yet

- [x] `list_presets` tool (#31), `cable_loss_db` and `sensitivity_dbm` overrides (#33), `--no-color` (#79)
- [x] LoRaWAN US915 (#50); `latitude` / `longitude` aliases in mesh files (#80)
- [x] Faster `mesh`: vectorized terrain profiles and a symmetric profile cache, benchmarked at 50, 200 and 500 nodes
- [x] Offline field mode (`--offline`, `RIDGEHOP_OFFLINE=1`) and terrain cache management (`ridgehop tiles fetch|list|clear`) (#64)
- [x] Registry manifests aligned: `RIDGEHOP_OFFLINE` and `uvx` in `server.json`, cache and offline options in `smithery.yaml`
- [x] Next-node planning: `ridgehop mesh --plan --max-new N --explain` and `mesh_check(plan_new=…)` (#65)
- [x] Python library API (`import ridgehop`), API reference on the site and three Colab notebooks
- [x] Install guide for Claude Desktop, Claude Code, Cursor and other clients, and a one-click MCPB bundle (#55)
- [x] Field report format, validator and issue form, so anyone can contribute real link data (#39, [guide](docs/field-reports.md))
- [x] First public field reports: 15 links from the Funchal (Madeira) LoRa campaign and one Meshtastic record; more regions wanted (#39)
- [x] [Accuracy report](docs/accuracy-report.md) on the field reports, regenerated nightly on real terrain (preliminary until 30 independent sites)
- [x] Link atlas generator (`scripts/build_atlas.py`) that rebuilds the site from `docs/atlas/cases.yaml` (#42)
- [x] 18 regional atlas cases (CL, US, EU, ANZ, BR, IN) with saved runs (#42)
- [x] Site in Portuguese, Open Graph cards and SEO metadata for every page
- [x] Guide: "ITM in 10 minutes" (EN/ES), every number from a saved run
- [x] Guide: "Why the highest hill is not the best repeater site" (EN/ES)
- [x] Guide: "LoRa range myths vs terrain" (EN/ES)

## Contributor experience

Easier first PRs and credit for every kind of help. Each item lands in its own PR.

- [x] Zero to first PR in 15 minutes, measured from a clean clone (CONTRIBUTING)

- [x] PR templates for presets, atlas cases, field reports and translations; "Add your region" issue form

- [x] Claims released after 14 days without activity, welcome for first-time contributors

- [x] Contributors table checked against the CHANGELOG for every kind of contribution

- [x] Weekly report in a pinned issue: open PRs, unanswered issues, time to first review

## Next: v0.3, more radios and regions, and docs for newcomers

- 🟢 Country aliases like `meshtastic/CL/…` (#34); `presets --details` (#83)
- 🟢 More radios: MeshCore regional presets (#21), LoRaWAN EU868 and AS923 (#49, #51)
- 🟢 Warning when an obstruction sits next to an antenna (#28); KML for `check` (#81), Site Planner links per mesh
  node (#82)
- 🟢 Docs for newcomers: tool reference (#35), glossary (#36), Docker (#61), other MCP clients (#55)
- 🟢 Translations: German README (#38), Spanish README up to date (#56), Spanish CONTRIBUTING (#59)
- 🟢 Field data without code: field report form (#39), range-test guide (#58)
- Custom coverage bands with a legend (#44), terrain profile chart (#63), terrain cache report and pruning (#64)
- Smaller memory use: windowed terrain reads (#62); type checking in CI (#45)
- Glama and Smithery listings claimed and checked

## Later: v0.4+, planning real meshes

- **Calibration with field data** (#25): predicted vs. measured, then tuned thresholds. Needs reports from #39.
  `ridgehop evaluate` measures it (report and calibration chart); thresholds change only with at least 30 independent sites.
- **Plan from a real mesh** (#47, #84): neighbor SNR from Meshtastic nodes compared with predictions, the device's own
  preset and antenna height.
- **Mesh planning** (#65): combined coverage of several nodes and where a new node adds the most.
- [x] **Map viewer** (#48): a self-contained HTML map for every result.
- [x] **Clutter / land cover** (#16, experimental opt-in via ESA WorldCover 10 m CC BY 4.0) and per-site antenna heights (#15).
- [x] **Remote MCP** over Streamable HTTP (#46) and GHCR Docker image (#61).
- End-to-end comparison with the Site Planner's own SRTM terrain (#24).

## Not planned

- A full GUI or web app: the Meshtastic Site Planner and LoRascope · Meshsight already do that well; ridgehop stays a
  tool that agents and scripts call.
- Transmit-side control of radios: the official `meshtastic-mcp` does that; ridgehop should integrate with it, not
  duplicate it.
