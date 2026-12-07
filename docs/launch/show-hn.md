# Show HN: Tue Dec 8, 9:00 ET (11:00 Chile)

**Title** (≤ 80 characters; this one is 75):

```
Show HN: Ridgehop – check whether a LoRa link will reach, over real terrain
```

**URL:** https://joaquincuevas.github.io/ridgehop/posts/itm-lora-range/ (the write-up; it links the repo)

**First comment** (post right after submitting; every number is in SOURCES.md):

```
Hi HN, I'm Joaquín, a CS student in Santiago, Chile, who builds LoRa/Meshtastic gear.

The problem: people setting up mesh radios constantly ask "will node A reach node B?", and the usual answers (and
AI assistants) are folklore: "LoRa does about 10 km". The real answer depends on terrain. ridgehop gives a number.

How it works:
- Terrain: Copernicus GLO-30 (30 m surface model) from AWS Open Data, cached locally.
- Propagation: the Longley-Rice / Irregular Terrain Model (ITM), via the pure-Python itmlogic port run with SPLAT!'s
  conventions, validated against SPLAT!'s ITM, the engine of the Meshtastic Site Planner.
- Radio: every Meshtastic region and modem preset taken from the firmware, plus LoRaWAN AU915 and MeshCore.

v0.2.0 is a CLI as well as an MCP server:
  uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
says Providencia → Lo Barnechea (12 km, 2 m antennas) is unreachable at −20.1 dB because a ridge sits 157 m above the
line, gives the antenna bearings, and exits with code 2 (0 reachable, 1 marginal, 2 unreachable), so it works in
scripts. `ridgehop repeater` finds a 1,314 m site with +44.3 dB on the weakest hop; for Santiago → Valparaíso (−58.1 dB
direct) `--max-repeaters 3` plans a 2-repeater chain whose weakest hop is +2.3 dB, and calls it "marginal".

`ridgehop mesh nodes.json` checks every pair in a real mesh (or reads node positions from your radio over USB/TCP):
groups, isolated nodes, and the repeater that joins each pair of groups. On 8 nodes around Santiago it finds the one
in the Cajón del Maipo isolated and a 2,329 m site that joins it at +3.0 dB. 50 nodes (1,225 links) take about a
second.

Accuracy: fed the same profiles, ridgehop is within 0.01 dB of SPLAT! and NTIA's reference code on real Santiago links
and ≤ 0.42 dB on 60 synthetic ones. On the three ground records in Meshtastic's Range Tests page (331, 254, 166 km)
it predicts all three as viable, within 0.21 dB of SPLAT!.

Limits: that validates the model, not reality. GLO-30 is a surface model with no separate foliage/building loss, the
10 dB "reachable" threshold is a rule of thumb, and moving an endpoint ~60 m off a summit changed one record from
+5.7 to −52 dB. I'd love field data (positions, heights, SNR/RSSI, worked or not) in issue #25.

MIT, runs locally, no keys. 5 outside contributors so far and 27 open good first issues:
https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue

[Disclose here how the project was built, if relevant.]
```
