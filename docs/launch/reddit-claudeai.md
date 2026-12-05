# r/ClaudeAI: not scheduled this week

Check the flair rules (e.g. "Built with Claude" / MCP). Lead with the problem and the GIF. Numbers: SOURCES.md.

**Title**

```
I built an MCP server so Claude stops guessing radio range: real terrain + the ITM model for LoRa/Meshtastic links
```

**Body**

```markdown
Ask an LLM "will my LoRa radio reach that hill?" and you get folklore. So I gave Claude a tool instead: **ridgehop**,
an MCP server with Copernicus 30 m terrain and the Longley-Rice / ITM propagation model.

[GIF: https://github.com/Joaquincuevas/ridgehop/blob/main/docs/demo/demo.gif]

In the demo Claude calls `link_check` (unreachable, −20 dB: a ridge 157 m above the line), then `suggest_repeater`
(a hilltop at 1,314 m with +44 dB on both hops), and answers in three lines. Every number comes from the tools.

Things I learned building it for agents:
- Big outputs (coverage GeoJSON) go to a file; the tool returns the path and a one-line summary.
- Return a `summary` plus structured fields; the model quotes the summary and reasons over the fields.
- Validate the deterministic part hard: the model matches SPLAT! (the Meshtastic Site Planner engine) within 0.01 dB
  on real profiles.

Install: `claude mcp add ridgehop -- uvx ridgehop` (v0.1.0 on PyPI, MIT, local, no keys).
Repo: https://github.com/Joaquincuevas/ridgehop · 25 open good first issues: https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue
```
