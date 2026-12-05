# Outreach: 10 projects and people to write to

Goal: real integrations and collaborations, not promotion. Write one at a time, personally, and only where the
proposal helps them too. Prefer their own channel (an issue or discussion *only* when it's a concrete technical
proposal, otherwise email or Discord). Never comment on unrelated threads.

| # | Who | Why | Proposal |
|---|---|---|---|
| 1 | Meshtastic Site Planner maintainers (meshtastic/meshtastic-site-planner) | ridgehop is validated against their engine; their users want quick checks | "Open in Site Planner" links from ridgehop (#20) and reuse of the validation data |
| 2 | meshtastic/meshtastic-mcp maintainers | Their MCP drives radios, ridgehop plans links | Agents read node positions from meshtastic-mcp and plan with ridgehop (#47) |
| 3 | Ferit Sari Tomé (fsaritome/LoRascope-Meshsight) | Browser planner for the same problem | Cross-link the projects, compare results on the record links, share the field-data format |
| 4 | MeshCore developers (meshcore-dev) | MeshCore presets are an open issue (#21) | Confirm regional presets; ask whether they'd link ridgehop from their docs |
| 5 | MeshChile | Local community in Santiago | Field data for calibration; repeater planning for their emergency drills |
| 6 | Ed Oughton (itmlogic) | ridgehop runs on itmlogic | Tell him it is used and validated against NTIA/SPLAT!; offer the comparison tests upstream |
| 7 | cyanheads (elevation-mcp-server) | Terrain MCP with line-of-sight checks | Cross-link: elevation-mcp for generic terrain, ridgehop for radio links |
| 8 | oliveres (chirpstack-mcp-server) | LoRaWAN network-side MCP | ridgehop for gateway planning, chirpstack-mcp for operations; cross-link and share LoRaWAN presets |
| 9 | Colorado-Mesh (mesh-client) | Desktop client for Meshtastic/MeshCore/Reticulum | Optional "will it reach?" check through ridgehop's CLI (#43) |
| 10 | The Things Network community (forum, Santiago community) | LoRaWAN gateway placement | Gateway-placement examples with `coverage` and LoRaWAN presets (#49–#51) |

## Drafts

**1. Meshtastic Site Planner**
> Hi! I maintain ridgehop, an MIT MCP server that implements ITM with SPLAT!'s conventions and is validated against the Site Planner's engine (I compiled
> `itwom3.0.cpp` to check it: within 0.01 dB on real profiles, ≤ 0.42 dB on synthetic ones) so AI agents can answer "will this link reach?". I'd like
> ridgehop results to include a ready-to-open Site Planner permalink so people can look at the map. Would you be OK
> with that, and is `src/permalink.ts` the stable format? Happy to contribute the validation profiles (documented
> range records) to your test suite if they're useful.

**2. meshtastic-mcp**
> Hi! ridgehop (MCP, MIT) predicts links and repeater sites over terrain. Combined with meshtastic-mcp, an agent could
> read a mesh's node positions and neighbor SNR and plan the next node from real data. Before I design the input side
> (ridgehop#47): what's the best way to get positions + neighbor info from meshtastic-mcp in a stable shape?

**3. LoRascope · Meshsight**
> Hi Ferit! I found Meshsight while looking for name clashes (my project was called lorascope and I renamed it
> ridgehop to avoid confusion). We solve the same problem from different sides: a map for people, an MCP server for
> agents. Would you like to cross-link the projects? I'd also be curious to compare predictions on the three documented
> Meshtastic records (docs/accuracy.md in my repo).

**4. MeshCore**
> Hi! ridgehop plans MeshCore/Meshtastic links over terrain. I want to add MeshCore's regional presets from
> api.meshcore.nz/api/v1/config (ridgehop#21). Is that the source you'd recommend, and is there a preset you'd suggest
> for Chile?

**5. MeshChile** (Spanish)
> ¡Hola! Hice ridgehop, una herramienta open source para planificar enlaces Meshtastic/MeshCore sobre terreno real.
> Para calibrarla necesito pares de nodos con ubicación, altura de antena y SNR medido. ¿Les interesaría que la
> calibremos con datos de MeshChile y, de paso, que les corra análisis de repetidores para los simulacros de
> emergencia?

**6. itmlogic (Ed Oughton)**
> Hi Ed, thanks for itmlogic! ridgehop, an MCP server for LoRa link planning, uses it at runtime. I validated it against
> NTIA's reference C++ and SPLAT! (≤0.52 dB on 100 synthetic profiles, ≤0.01 dB on real Santiago ones). If you'd like those comparison
> tests upstream, I'm happy to open a PR. (Also: the license field on PyPI is empty, so tools show "NOASSERTION".)

**7. elevation-mcp-server (cyanheads)**
> Hi! Your elevation MCP's line-of-sight tool is great for generic terrain questions. ridgehop focuses on LoRa radio
> links (ITM loss, presets, repeater search). Would you be up for mentioning each other in the READMEs ("for radio link
> budgets see…")?

**8. chirpstack-mcp-server (oliveres)**
> Hi! You cover LoRaWAN operations over MCP, and ridgehop covers planning (gateway placement, coverage over terrain).
> Want to cross-link? I'm also adding LoRaWAN EU868/US915 presets and would value a second pair of eyes on them.

**9. Colorado-Mesh mesh-client**
> Hi! ridgehop is getting a small CLI (`ridgehop check A B --preset …`, ridgehop#43). Would a "will it reach?" button
> in mesh-client that shells out to it be useful to your users? Happy to shape the CLI output to fit.

**10. TTN Santiago / TTN forum**
> Hola: ridgehop is an open-source tool that predicts LoRaWAN coverage over terrain (ITM, Copernicus 30 m). I'd like to
> write a gateway-placement example for a real TTN community. Would Santiago's community be up for it, with real
> gateway positions to compare against?
