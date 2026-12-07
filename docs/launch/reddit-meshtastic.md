# r/meshtastic: Tue Dec 8, 9:00 ET (11:00 Chile)

**Rules:** reddit blocks automated reads, so check https://www.reddit.com/r/meshtastic/about/rules and the sidebar
before posting. Public listings show a **"Self-Promotion"** flair for posts like this. Post as yourself, say you built
it, and stay in the comments. Numbers: SOURCES.md.

**Post type:** video/image post with `docs/demo/mesh.gif` (upload the file), or text post with the GIF link.
**Flair:** Self-Promotion.

**Title**

```
I built a free tool that checks every link in your Meshtastic mesh over real terrain, and finds where a repeater would join the gaps
```

**Body**

```markdown
Give **ridgehop** your node positions (a JSON/CSV file, or straight from your radio over USB/TCP) and it checks every
pair over real terrain (Copernicus 30 m) with the Longley-Rice / ITM model, validated against the Site Planner's
engine (within 0.01 dB on Santiago profiles):

- which links work (reachable / marginal / unreachable, with the margin),
- which groups of nodes can talk, and which nodes are isolated,
- the repeater site that would join each pair of groups.

On 8 nodes around Santiago, Chile, it finds that San José de Maipo (down in the Cajón del Maipo) can't reach the other
seven, and proposes a 2,329 m site that joins it with +3.0 dB on the weakest hop: marginal, and it says so.
Links export as GeoJSON, KML (Google Earth) and PNG, coloured by verdict.

For single links: `ridgehop check A B --preset meshtastic/EU_868/LONG_FAST` gives the margin, the obstruction and the
antenna bearings, and `--site-planner-url` opens the same site in the Meshtastic Site Planner. `ridgehop repeater A B`
ranks hilltops for a repeater (or plans a chain). All regions and modem presets come from the firmware.

Install: `uvx ridgehop` (MIT, runs locally, no account). It's also an MCP server, so Claude and other AI assistants
can use it instead of guessing ranges.
GIF: https://github.com/Joaquincuevas/ridgehop/blob/main/docs/demo/mesh.gif
Repo: https://github.com/Joaquincuevas/ridgehop · write-up: https://joaquincuevas.github.io/ridgehop/posts/itm-lora-range/

What would help most: **range tests**. Two nodes, known positions and antenna heights, worked or not, SNR/RSSI if you
have it → https://github.com/Joaquincuevas/ridgehop/issues/25

Limits: 30 m surface model (no separate tree/building loss), 10 dB rule-of-thumb threshold, not calibrated yet.
```
