# X (thread): not scheduled this week

Attach `docs/demo/demo.gif` to tweet 1. Numbers: SOURCES.md.

```
1/ Asked an AI if my Meshtastic node in Santiago reaches a friend 12 km away. It said "LoRa does 10 km, should be fine".
It doesn't: a ridge sits 157 m above the line.
So I built ridgehop: real terrain + the ITM radio model for AI agents. 🧵
```

```
2/ It answers with numbers:
• link_check → unreachable, −20 dB, plus antenna bearings both ways
• suggest_repeater → a hilltop at 1,314 m, +44 dB on both hops, or a relay chain
• coverage → GeoJSON + PNG of what a node covers
```

```
3/ ITM validated against the Meshtastic Site Planner's engine (within 0.01 dB of SPLAT! on Santiago profiles), Copernicus 30 m terrain, all Meshtastic
regions and presets from the firmware. The 331/254/166 km range records all come out viable.
```

```
4/ v0.1.0, MIT, local, no keys: uvx ridgehop
5 outside contributors already, 27 good first issues open:
https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue
#Meshtastic #LoRa #MCP #opensource
```
