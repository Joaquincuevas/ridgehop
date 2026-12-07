# r/mcp: Tue Dec 29, 9:00 ET (11:00 Chile)

Check the sub's rules and flair ("server", "showcase"). Numbers: SOURCES.md.

**Title**

```
ridgehop: an MCP server that answers "will this radio link reach?" with terrain data instead of guesses
```

**Body**

```markdown
ridgehop is a Python MCP server (stdio, `uvx ridgehop`, also in the official MCP registry) with five tools:
`link_check`, `suggest_repeater`, `coverage`, `elevation_profile` and `mesh_check`. They use Copernicus 30 m terrain
and the ITM propagation model; the model doesn't guess, it picks a tool and quotes the result.

Things that made it work well with agents:
- Every result has a one-line `summary` plus structured fields; the model quotes the summary and reasons over the rest.
- Big outputs (coverage polygons, mesh KML/PNG) go to files; the tool returns paths, not 50 KB of GeoJSON.
- Validation errors are short and say what to fix ("unknown preset 'x'. Examples: …").
- The same functions are a CLI with exit codes, so the tools are easy to test without a model.

Demo GIF of a real Claude Code session: https://github.com/Joaquincuevas/ridgehop/blob/main/docs/demo/demo.gif
Repo: https://github.com/Joaquincuevas/ridgehop · write-up: https://joaquincuevas.github.io/ridgehop/posts/itm-lora-range/
```
