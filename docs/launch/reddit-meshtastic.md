# r/meshtastic: Tue Dec 8, 9:00 ET (11:00 Chile)

**Rules:** I could not read the subreddit's rules page from here (reddit blocks automated reads). Public listings show
the sub uses a **"Self-Promotion"** flair for posts like this. Before posting, open https://www.reddit.com/r/meshtastic/about/rules
and the sidebar and check: self-promotion allowed with the flair? link vs. text post? any ratio rule? Post as yourself,
say you built it, and stay in the comments.

**Post type:** image/video post with `docs/demo/demo.gif` (upload the GIF), or a text post with the GIF link if the sub
prefers text. **Flair:** Self-Promotion.

**Title**

```
I built a free tool that tells your AI assistant whether your Meshtastic link will reach, using real terrain
```

**Body**

```markdown
I kept asking AI assistants "will my node reach that hill?" and getting "LoRa does ~10 km". So I built **ridgehop**,
an open-source (MIT) MCP server that gives Claude (or any MCP client) real terrain (Copernicus 30 m) and the
Longley-Rice / ITM model, validated against the Meshtastic Site Planner's engine (within 0.01 dB on Santiago profiles).

What it answers (real outputs from Santiago, Chile):
- **link_check**: Providencia → Lo Barnechea, 12 km, 2 m antennas → *unreachable, −20 dB*, a ridge 157 m above the
  line at 9 km. It also gives the antenna bearings: 45° one way, 225° back.
- **suggest_repeater**: best hilltop at 1,314 m, +44 dB on both hops. For Santiago → Valparaíso (−58 dB direct) it
  finds a 2-repeater chain, weakest hop +2.3 dB, honestly "marginal".
- **coverage**: what a node covers, as GeoJSON + PNG.

Every Meshtastic region and modem preset is read from the firmware (`meshtastic/EU_868/LONG_FAST`,
`meshtastic/ANZ/MEDIUM_FAST`, …). I checked it against the three ground records on the official Range Tests page
(331/254/166 km): all three come out viable.

Install: `uvx ridgehop` · `claude mcp add ridgehop -- uvx ridgehop`. Runs locally, no account, no keys.
GIF: https://github.com/Joaquincuevas/ridgehop/blob/main/docs/demo/demo.gif
Repo (README in EN/ES/PT-BR): https://github.com/Joaquincuevas/ridgehop

What would help most: **range tests**. Two nodes, known positions and antenna heights, worked or not, SNR/RSSI if you
have it → https://github.com/Joaquincuevas/ridgehop/issues/25. That's how the thresholds get calibrated.

Limits, honestly: 30 m terrain (no buildings or trees one by one), a 10 dB rule-of-thumb threshold, not calibrated yet.
```
