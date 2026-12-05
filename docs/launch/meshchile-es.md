# MeshChile (español): domingo 6 de diciembre, 19:00

**Dónde:** el canal de proyectos o herramientas que liste https://links.meshchile.cl. Revisa sus reglas antes de
publicar. Fuentes de cada número: [SOURCES.md](SOURCES.md).

## Mensaje

```
¡Hola MeshChile! 👋 Soy Joaquín, de Santiago (estudio Ingeniería en la UAndes). Les quiero mostrar ridgehop, una herramienta open source que hice para responder algo que todos nos preguntamos al poner un nodo: "¿llega?".

Es un servidor MCP: se lo agregas a Claude (o a otro agente de IA) y responde con terreno real (Copernicus, 30 m) y el modelo Longley-Rice (ITM), validado contra el Site Planner de Meshtastic (diferencia ≤0,01 dB en perfiles de Santiago). Algunos casos con datos de acá:

• Providencia → Lo Barnechea (12 km, antenas a 2 m): no llega, −20 dB, porque un cerro tapa la línea 157 m a los 9 km. Te da también el rumbo para apuntar la antena: 45° de ida y 225° de vuelta.
• ¿Dónde pongo un repetidor? Encuentra un punto a 1.314 m con +44 dB en ambos saltos.
• Santiago → Valparaíso: el directo es imposible (−58 dB). Con una cadena de 2 repetidores llega, aunque justo: +2,3 dB en el salto más débil.

Trae todas las regiones y presets de Meshtastic sacados del firmware (Chile = ANZ, por ejemplo meshtastic/ANZ/LONG_FAST). Se instala con `uvx ridgehop` y corre en tu computador, sin cuentas ni API keys.

🙏 Lo que más me serviría: mediciones de campo. Si tienen dos nodos con ubicación conocida, altura de antena y si se hablan o no (y el SNR/RSSI, si lo tienen), compártanlos en el issue de calibración: https://github.com/Joaquincuevas/ridgehop/issues/25. Con datos chilenos puedo ajustar los umbrales y decir qué tan bien predice de verdad.

🎥 Demo: https://github.com/Joaquincuevas/ridgehop/blob/main/docs/demo/demo.gif
💻 Repo (README en español): https://github.com/Joaquincuevas/ridgehop/blob/main/README.es.md

Ya tiene 4 colaboradores de afuera y varios issues marcados para empezar: https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue. Feliz de correrle análisis de cobertura o repetidores a quien lo necesite, por ejemplo para los simulacros de emergencia.
```

## Versión corta (si el canal pide mensajes breves)

```
Hice ridgehop (open source): le preguntas a Claude "¿mi nodo llega de A a B?" y responde con terreno real + el modelo ITM, validado contra el Site Planner de Meshtastic. Sugiere repetidores, da el rumbo de la antena y trae los presets ANZ. `uvx ridgehop`. Busco mediciones de campo (ubicación, altura, ¿se hablan?, SNR) para calibrarlo: https://github.com/Joaquincuevas/ridgehop/issues/25
```
