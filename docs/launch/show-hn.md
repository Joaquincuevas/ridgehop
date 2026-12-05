# Show HN: Tue Dec 8, 9:00 ET (11:00 Chile)

**Title** (must be ≤ 80 characters; checked below):

```
Show HN: Ridgehop – check whether a LoRa link will reach, over real terrain
```

**URL:** https://github.com/Joaquincuevas/ridgehop

**First comment** (post right after submitting; numbers sourced in SOURCES.md):

```
Hi HN, I'm Joaquín, a CS student in Santiago, Chile, who builds LoRa/Meshtastic gear.

The problem: people setting up mesh radios constantly ask "will node A reach node B?", and AI assistants answer with
folklore ("LoRa does about 10 km"). The real answer depends on terrain. ridgehop is an MCP server that gives the agent
a deterministic answer instead.

How it works:
- Terrain: Copernicus GLO-30 (30 m surface model), read from AWS Open Data and cached locally.
- Propagation: the Longley-Rice / Irregular Terrain Model (ITM), via the pure-Python itmlogic port run with SPLAT!'s
  conventions, and validated against SPLAT!'s ITM, the engine of the Meshtastic Site Planner.
- Radio: every Meshtastic region and modem preset taken from the firmware (34 × 16), plus LoRaWAN AU915 and MeshCore.
- Tools: link_check (margin, Fresnel clearance, obstructions, antenna bearings both ways), suggest_repeater (best
  hilltop, or a chain of up to N repeaters) and coverage (GeoJSON + PNG).

Example from Santiago: Providencia → Lo Barnechea (12 km, 2 m antennas) is unreachable at −20 dB because a ridge sits
157 m above the line; the best repeater site gives +44 dB on both hops. Santiago → Valparaíso directly is −58 dB; with
max_repeaters=3 it finds a 2-repeater chain whose weakest hop is +2.3 dB, so "marginal", and it says so.

Accuracy: I compiled SPLAT!'s ITM and NTIA's reference implementation and fed them the same profiles; ridgehop is
within 0.01 dB on real Santiago links and ≤ 0.42 dB on 60 synthetic ones. On the three ground-to-ground records in
Meshtastic's Range Tests page (331, 254, 166 km) it predicts all three as viable, within 0.21 dB of SPLAT!.

Limits: that validates the model, not reality. GLO-30 is a 30 m surface model (no individual buildings or foliage
loss), the 10 dB "reachable" threshold is a rule of thumb, and it's three successful links, not a calibration. I'd
love field data (positions, heights, SNR/RSSI, worked or not) in issue #25.

Install: `uvx ridgehop`, or `claude mcp add ridgehop -- uvx ridgehop`. MIT, runs locally, no API keys. It already has
4 outside contributors (a Portuguese README, CLI flags, antenna bearings, pre-commit), and there are 25 open good
first issues if you want to help: https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue

[Disclose here how the project was built, if relevant.]
```
