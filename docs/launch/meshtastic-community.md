# Meshtastic forum and Discord: Wed Dec 9, 9:00 ET (11:00 Chile)

Post in the projects / show-and-tell space (check the current channel name and its rules). `meshtastic.discourse.group`
did not resolve on 2026-12-04, so Discord is probably the place; keep the forum version for whichever forum the
community uses now.

## Forum post

**Title:** `ridgehop: will a link reach? Real terrain + ITM for AI agents, every region/preset from the firmware`

```markdown
Hi all! ridgehop is an open-source (MIT) MCP server that lets Claude and other AI agents answer link questions with
terrain and the ITM model instead of guessing ranges. v0.1.0 is on PyPI: `uvx ridgehop`.

- ITM (Longley-Rice), implemented independently and validated against the Site Planner's engine: within 0.01 dB of
  SPLAT! on the same Santiago profiles. The three ground records on the
  Range Tests docs page (331/254/166 km) all come out viable.
- Presets for all 34 regions × 16 modem presets, read from `RadioInterface.cpp` / `MeshRadio.h`; TX power defaults to
  `min(region limit, 22 dBm)`, as the firmware does on SX126x.
- `link_check` (margin, Fresnel, obstructions, antenna bearings both ways), `suggest_repeater` (single site or a chain),
  `coverage` (GeoJSON + PNG).

v0.2.0 adds a CLI (`ridgehop check A B --preset …`, exit code = verdict, `--site-planner-url` to open the same site
in the Site Planner) and `ridgehop mesh`, which checks every pair of your nodes (from a file or your radio over
USB/TCP) and finds where a repeater would join groups that can't talk.

It's not meant to replace the Site Planner; it's for asking in the middle of a conversation ("which of these three
rooftops should host the router?"). I'd like range-test data for calibration (issue #25) and corrections to the
presets if I got your region wrong. I'm also happy to upstream things, e.g. "open in Site Planner" links (#20).

https://github.com/Joaquincuevas/ridgehop
```

## Discord (short)

```
Built an open-source CLI + MCP server to check Meshtastic links, and whole meshes, over real terrain: ITM validated against the Site Planner's engine (within 0.01 dB of SPLAT! on Santiago profiles), all 34 regions × 16 presets from the firmware, repeater chains and antenna bearings. `uvx ridgehop` (v0.1.0, MIT, local, no keys) → https://github.com/Joaquincuevas/ridgehop
Looking for range-test data to calibrate it: https://github.com/Joaquincuevas/ridgehop/issues/25 🙏
```
