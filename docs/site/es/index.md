---
title: "ridgehop — Alcance LoRa y Meshtastic sobre terreno real"
description: "Verifica si tu enlace LoRa o Meshtastic llega usando terreno Copernicus GLO-30 (30 m) y el modelo ITM, desde terminal o MCP."
---

# ridgehop

**¿Llega tu enlace LoRa? Si no, dónde saltar.**

ridgehop responde preguntas de enlaces LoRa / Meshtastic con terreno real (Copernicus GLO-30, 30 m) y el modelo de
propagación Longley-Rice / ITM. Se usa desde la terminal o como servidor [MCP](https://modelcontextprotocol.io) para tu
agente de IA. MIT, corre en tu computador, sin cuentas ni API keys.

```bash
uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
claude mcp add ridgehop -- uvx ridgehop
```

![ridgehop check y repeater en la terminal](https://raw.githubusercontent.com/Joaquincuevas/ridgehop/main/docs/demo/cli.gif)

- **Artículo:** [Predecir el alcance LoRa sobre terreno real con ITM, y dejar que tu agente de IA lo haga](posts/itm-alcance-lora.md)
- **Guía:** [ITM en 10 minutos](posts/itm-en-10-minutos.md)
- **Guía:** [Por qué el cerro más alto no es el mejor repetidor](posts/por-que-el-cerro-mas-alto-no-es-el-mejor-repetidor.md)
- **Guía:** [Mitos del alcance LoRa frente al terreno](posts/mitos-alcance-lora-vs-terreno.md)
- **Código y issues:** [github.com/Joaquincuevas/ridgehop](https://github.com/Joaquincuevas/ridgehop) (README en español)
- **Paquete:** [pypi.org/project/ridgehop](https://pypi.org/project/ridgehop/)
- [English](../index.md)
