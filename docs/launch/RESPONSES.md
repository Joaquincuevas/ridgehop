# Prepared answers

For HN, Reddit and the forums. Adapt the tone, keep the facts. Numbers are sourced in [SOURCES.md](SOURCES.md).

## Why ITM and not another model?

> ITM (Longley-Rice) is the standard model for terrain-dependent links between 20 MHz and 20 GHz, and SPLAT!'s ITM is
> the engine of the Meshtastic Site Planner. That gives two practical advantages: results are directly comparable with the
> tool most Meshtastic users already know, and there is a public-domain reference implementation from NTIA to validate
> against. I did that: ridgehop matches SPLAT! within 0.01 dB on real profiles and NTIA's code as well (method in
> tests/README.md). It's also deterministic and fast enough to sweep a 10 km coverage area in about a second.
> Its limits are real: it's a statistical point-to-point model with no per-building or foliage loss. Clutter/land
> cover is an open roadmap item (#16), and adding ITU-R P.1812 later is possible if someone wants to work on it.

## How is it different from the Meshtastic Site Planner?

> Same model family (ITM), separate implementation, different job. ridgehop doesn't run the Site Planner's code: it
> implements ITM on its own and is validated against the Planner's engine (within 0.01 dB on Santiago profiles). The Site Planner is a web map for people: you click a site and look at the
> coverage. ridgehop is a tool an AI agent (or a script) calls in the middle of a conversation: "does A reach B, and
> if not, which hilltop?". It returns numbers and a verdict. Other differences: it searches for repeater sites and relay
> chains, it gives antenna bearings, it uses Copernicus GLO-30 (30 m) instead of SRTM, and it ships every region and
> modem preset from the firmware, and it checks a whole mesh at once (`ridgehop mesh`). I see them as complements:
> `link_check`/`coverage` return a `site_planner_url` (and the CLI prints it with `--site-planner-url`) that opens the
> same site in the Site Planner, using its documented query parameters. I'd rather integrate than compete.

## How accurate is it?

> Two separate questions. **Model:** fed the same terrain profile, ridgehop matches SPLAT! within 0.01 dB on real
> Santiago links and ≤ 0.42 dB on 60 synthetic ones. **Reality:** on the three ground-to-ground records in Meshtastic's
> Range Tests page (331, 254 and 166 km), it predicts all three as viable, within 0.21 dB of SPLAT! (docs/accuracy.md).
> That shows it doesn't miss known-good links; it does *not* prove a "reachable" is always right. The 10 dB threshold
> is a rule of thumb. Terrain is a 30 m surface model, and in that check, placing an antenna ~60 m off a summit changed
> the answer by tens of dB, so give real coordinates. What would make it better is field data, successes and failures,
> in issue #25.

## Does it work without Claude?

> Yes. It's a standard MCP server over stdio, so any MCP client can use it, although I've only tested it with Claude
> Code/Desktop and the official MCP Python client (that's what the smoke test uses). It's also a plain Python package
> (`from ridgehop.link import link_check`) and, since v0.2.0, a CLI: `ridgehop check A B --preset …`, `repeater`,
> `coverage`, `profile`, `presets` and `mesh`, with `--json` and exit codes that follow the verdict. There's no model
> inside ridgehop: the agent only decides which tool to call; the answer comes from the terrain and ITM.

## Does it send my data to a server?

> ridgehop itself makes exactly one kind of network request: it downloads Copernicus terrain tiles (1°×1°, ~40 MB)
> from the public AWS Open Data bucket the first time you query an area, and caches them in `~/.cache/ridgehop`. Your
> coordinates are never sent anywhere; AWS only sees which tile is downloaded. There's no telemetry, no account and no
> API key. Coverage files are written locally too. As always with MCP, whatever the tool returns becomes part of your
> conversation with your AI provider (e.g. Anthropic, if you use Claude), so the agent's provider does see the results.
