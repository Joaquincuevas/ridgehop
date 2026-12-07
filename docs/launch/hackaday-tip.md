# Hackaday tip: Thu Dec 10 (email, 12:00 Chile / 10:00 ET)

Send to **tips@hackaday.com** from your own address. Attach `docs/demo/mesh.gif` (or link it). Body ≤ 150 words
(this one is ~130). Numbers: SOURCES.md.

**Subject:** `Tip: checking a whole Meshtastic mesh over real terrain from the command line`

```
Hi Hackaday,

I'm a student in Santiago, Chile, and I built ridgehop, an open-source (MIT) tool that answers "will my LoRa node
reach?" with terrain instead of rules of thumb. It samples Copernicus 30 m elevation data and runs the Longley-Rice /
ITM model, which I checked against SPLAT! (the Meshtastic Site Planner's engine) to within 0.01 dB on the same
profiles.

The new `ridgehop mesh` takes your node positions, or reads them from your radio over USB, checks every pair, and
tells you which nodes are cut off and which hilltop would join them. On eight nodes around Santiago it found the one
in the Cajón del Maipo isolated and a 2,329 m site to reach it.

It also works as an MCP server, so AI assistants can use it.

Repo: https://github.com/Joaquincuevas/ridgehop
Write-up: https://joaquincuevas.github.io/ridgehop/posts/itm-lora-range/
GIF: https://github.com/Joaquincuevas/ridgehop/blob/main/docs/demo/mesh.gif

Joaquín Cuevas
```
