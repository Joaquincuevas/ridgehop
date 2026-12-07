# r/ClaudeAI: Tue Jan 12, 9:00 ET (11:00 Chile)

Check the flair rules ("Built with Claude" / MCP). Lead with the problem and the GIF. Numbers: SOURCES.md.

**Title**

```
I built an MCP server so Claude stops guessing radio range: real terrain + the ITM model for LoRa/Meshtastic links
```

**Body**

```markdown
Ask an LLM "will my LoRa radio reach that hill?" and you get folklore. So I gave Claude tools instead: **ridgehop**, an
MCP server with Copernicus 30 m terrain and the Longley-Rice / ITM propagation model.

[GIF: https://github.com/Joaquincuevas/ridgehop/blob/main/docs/demo/demo.gif]

In the demo Claude calls `link_check` (unreachable, −20.1 dB: a ridge 157 m above the line), then `suggest_repeater`
(a hilltop at 1,314 m with +44.3 dB on the weakest hop), and answers in three lines. Every number comes from the tools.
The new `mesh_check` tool takes a list of your nodes and tells Claude which ones are cut off and where a repeater would
join them.

Things I learned building it for agents:
- Big outputs (coverage GeoJSON, mesh KML) go to a file; the tool returns the path and a one-line summary.
- Return a `summary` plus structured fields; the model quotes the summary and reasons over the fields.
- Validate the deterministic part hard: the model matches SPLAT! (the Meshtastic Site Planner's engine) within
  0.01 dB on real profiles.

Install: `claude mcp add ridgehop -- uvx ridgehop` (MIT, local, no keys). There's also a plain CLI.
Repo: https://github.com/Joaquincuevas/ridgehop · good first issues: https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue
```
