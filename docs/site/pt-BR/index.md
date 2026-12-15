---
title: "ridgehop — Previsão de alcance LoRa e Meshtastic com terreno real"
description: "Verifique se o seu enlace LoRa ou Meshtastic alcança usando Copernicus GLO-30 (30 m) e o modelo ITM, no terminal ou via MCP."
---

# ridgehop

**Will your LoRa link reach? If not, where to hop.**

O ridgehop responde perguntas de enlaces LoRa / Meshtastic com terreno real (Copernicus GLO-30, 30 m) e o modelo de
propagação Longley-Rice / ITM. Roda no terminal ou como servidor [MCP](https://modelcontextprotocol.io) para o seu
agente de IA. MIT, local, sem conta nem API key.

```bash
uvx ridgehop check -23.4558,-46.7667 -23.5614,-46.6559 --preset meshtastic/BR_902/LONG_FAST
claude mcp add ridgehop -- uvx ridgehop
```

![ridgehop check e repeater no terminal](https://raw.githubusercontent.com/Joaquincuevas/ridgehop/main/docs/demo/cli.gif)

- **Artigo (em inglês):** [Predicting LoRa range over real terrain with ITM](../posts/itm-lora-range.md)
- **Código e issues:** [github.com/Joaquincuevas/ridgehop](https://github.com/Joaquincuevas/ridgehop) ([README em português](https://github.com/Joaquincuevas/ridgehop/blob/main/README.pt-BR.md))
- **Pacote:** [pypi.org/project/ridgehop](https://pypi.org/project/ridgehop/)
- [English](../index.md) · [Español](../es/index.md)
