---
template: home.html
hide: [navigation, toc]
title: "ridgehop — LoRa and Meshtastic range over real terrain"
description: "Check whether a LoRa or Meshtastic link will reach using Copernicus GLO-30 (30 m) terrain and ITM, from a CLI or MCP server."
---

# ridgehop

**Will your LoRa link reach? If not, where to hop.**

ridgehop answers LoRa / Meshtastic link questions with real terrain (Copernicus GLO-30, 30 m) and the Longley-Rice /
ITM propagation model. Use it from a terminal or give it to your AI agent as an [MCP](https://modelcontextprotocol.io)
server. MIT, runs locally, no account or API key.

```bash
uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
claude mcp add ridgehop -- uvx ridgehop
```

![ridgehop check and repeater in a terminal](https://raw.githubusercontent.com/Joaquincuevas/ridgehop/main/docs/demo/cli.gif)

- **Try it in your browser:** [web map](playground/index.html): click two points, nothing to install
- **Guide:** [Why is my Meshtastic range so short?](posts/why-is-my-meshtastic-range-so-short.md)
- **Guide:** [Where to put a Meshtastic or MeshCore repeater](posts/where-to-put-a-repeater.md)
- **Guide:** [Meshtastic range calculator: how it works and what it ignores](posts/meshtastic-range-calculator.md)
- **Post:** [Predicting LoRa range over real terrain with ITM, and letting your AI agent do it](posts/itm-lora-range.md)
- **Guide:** [ITM in 10 minutes](posts/itm-in-10-minutes.md)
- **Guide:** [Why the highest hill is not the best repeater site](posts/why-highest-hill-is-not-best-repeater.md)
- **Guide:** [LoRa range myths vs terrain](posts/lora-range-myths-vs-terrain.md)
- **Code, docs and issues:** [github.com/Joaquincuevas/ridgehop](https://github.com/Joaquincuevas/ridgehop)
- **Package:** [pypi.org/project/ridgehop](https://pypi.org/project/ridgehop/)
- [Español](es/index.md)
