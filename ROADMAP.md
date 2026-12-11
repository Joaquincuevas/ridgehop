# Roadmap

ridgehop answers **"will this LoRa link reach, and if not, where do I hop?"** with real terrain and a validated
propagation model, for AI agents and the people using them. The roadmap follows from that: more correct answers, more
radios and regions, and results people can see and trust.

Want to help with something here? Comment on the issue. Items marked 🟢 are good first issues.

## Now: v0.1 (first public release)

- [x] `link_check`, `suggest_repeater` (one repeater or a chain), `coverage`, `elevation_profile`
- [x] Every Meshtastic region and modem preset, sourced from the firmware
- [x] Validation against SPLAT! (Site Planner) and NTIA, and against the documented Meshtastic range records
- [ ] PyPI release, official MCP registry, Glama and Smithery listings

## Next: v0.2, easier to use and to trust (early 2027)

- 🟢 `list_presets` tool (#31), country aliases like `meshtastic/CL/…` (#34), `--version` (#32)
- 🟢 Overrides for cable loss and sensitivity (#33); warning when an obstruction sits next to an antenna (#28)
- 🟢 Outputs people can open: KML (#19), Meshtastic Site Planner links (#20)
- 🟢 More radios: MeshCore regional presets (#21), LoRaWAN EU868, US915 and AS923 (#49, #50, #51)
- 🟢 Docs for newcomers: tool reference (#35), glossary (#36), examples from other regions (#42), translations (#37, #38)
- Human CLI `ridgehop check …` (#43), custom coverage bands with a legend (#44)
- [x] Field report format, validator and form, so anyone can contribute real link data (#39,
  [guide](docs/field-reports.md))
- [x] First public reports: 15 links from the Funchal campaign and one Meshtastic record; more regions wanted (#39)
- [x] [Accuracy report](docs/accuracy-report.md) regenerated nightly on real terrain (preliminary until 30 independent sites)

## Later: v0.3+, planning real meshes

- **Calibration with field data** (#25): predicted vs. measured, then tuned thresholds. Needs reports from #39.
  `ridgehop evaluate` measures it (report and calibration chart); thresholds change only with at least 30 independent sites.
- **Plan from a real mesh** (#47): import Meshtastic node positions and neighbor SNR, find coverage gaps, suggest the
  next node.
- **Map viewer** (#48): a self-contained HTML map for every result.
- **Clutter / land cover** (#16) and per-site antenna heights (#15).
- **Remote MCP** over Streamable HTTP (#46).
- End-to-end comparison with the Site Planner's own SRTM terrain (#24).

## Not planned

- A full GUI or web app: the Meshtastic Site Planner and LoRascope · Meshsight already do that well; ridgehop stays a
  tool that agents and scripts call.
- Transmit-side control of radios: the official `meshtastic-mcp` does that; ridgehop should integrate with it, not
  duplicate it.
