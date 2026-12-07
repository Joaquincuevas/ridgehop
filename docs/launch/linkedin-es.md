# LinkedIn (español): jueves 10 de diciembre, 10:00

```
Publiqué ridgehop v0.1.0. 🎉

El problema: si le preguntas a una IA si tu radio LoRa (Meshtastic) llega de un punto a otro, te contesta algo como "LoRa alcanza unos 10 km". La respuesta real depende del terreno.

ridgehop es un servidor MCP que le da a Claude (o a cualquier agente) terreno real (Copernicus, 30 m) y el modelo de propagación Longley-Rice (ITM), validado contra el Site Planner de Meshtastic (diferencia ≤0,01 dB en perfiles de Santiago). Casos reales en Santiago:
📡 Providencia → Lo Barnechea: no llega (−20 dB), un cerro tapa la línea. También te dice hacia dónde apuntar la antena.
⛰️ Encuentra el cerro donde poner un repetidor: +44 dB en ambos saltos.
🔗 Santiago → Valparaíso: imposible en directo (−58 dB). Con una cadena de 2 repetidores llega, justo (+2,3 dB).

Lo validé con SPLAT! y con la implementación de referencia de NTIA (diferencias de 0,01 dB en perfiles reales) y con los tres récords oficiales de alcance de Meshtastic (331, 254 y 166 km).

Ya va en la v0.2.0, que suma una línea de comandos y "tu malla": le das las ubicaciones de tus nodos y te dice cuáles quedan aislados y dónde poner el repetidor que los une.

Lo que más me alegra: en su primera semana ya tiene 5 colaboradores externos, con un README en portugués, flags de CLI, rumbos de antena, terreno entre tiles y pre-commit. El README está en inglés, español y portugués.

Se instala con `uvx ridgehop` y corre en tu computador, sin cuentas ni API keys.

👉 https://github.com/Joaquincuevas/ridgehop
📦 https://pypi.org/project/ridgehop/

Si tienes nodos LoRa, me ayudarías mucho con mediciones reales para calibrarlo (issue #25).

#Meshtastic #LoRa #OpenSource #IA #IoT #Chile #UAndes
```
