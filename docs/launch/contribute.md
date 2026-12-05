# Call for contributors (r/opensource, GitHub Discussions → Announcements)

Post in Discussions first (pin it), then r/opensource in week 1 (see CALENDAR.md). Check r/opensource's rules; it
accepts project posts that ask for contributors.

**Title**

```
ridgehop: help an MCP server answer "will my LoRa radio reach?": 25 scoped good first issues, no RF background needed
```

**Body**

```markdown
ridgehop (v0.1.0 on PyPI: `uvx ridgehop`) is an open-source (MIT) MCP server that tells AI agents whether a LoRa / Meshtastic link will reach, using
real terrain (Copernicus 30 m) and the Longley-Rice / ITM model, and where to put a repeater when it won't. It's
validated against the Meshtastic Site Planner's engine and against Meshtastic's documented range records.

Four people outside the project have already contributed (a Portuguese README, CLI flags, antenna bearings,
pre-commit). I'd like more, and you don't need to know radio. Every good first issue lists the files to touch,
acceptance criteria and a hint, and there's a Codespace so you can start in a minute:

- Python, small: a `list_presets` tool (#31), country aliases like `meshtastic/CL/…` (#34), a warning when terrain
  sits next to an antenna (#28)
- Outputs: KML export (#19), "open in Meshtastic Site Planner" links (#20)
- Data/presets: MeshCore regional presets (#21), LoRaWAN EU868, US915 and AS923 (#49, #50, #51)
- Docs: tool reference (#35), RF glossary for newcomers (#36), examples from your region (#42)
- Translations: German (#38) (Portuguese already landed, thanks to an outside contributor)
- No code at all: report a real link you've tested (#39); field data is what calibration needs most

All good first issues: https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue
Contributing guide (zero to first PR in ~15 min): https://github.com/Joaquincuevas/ridgehop/blob/main/CONTRIBUTING.md

Every contributor (code, docs, translations, data) goes in the README's contributors table, and releases thank people
by name. First replies within 48 h.
```
