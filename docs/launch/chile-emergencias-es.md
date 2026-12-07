# Grupos chilenos de emergencias y radioaficionados: viernes 11 de diciembre, 19:00

**Dónde:** grupos de WhatsApp/Telegram/foros de radioaficionados (radioclubes regionales), voluntarios de emergencia
(bomberos, CERT/brigadas comunales) y MeshChile. Pide permiso al administrador antes de publicar en un grupo donde no
participas. Números: SOURCES.md.

```
Hola, soy Joaquín Cuevas, estudiante de Ingeniería en la UAndes. Hice una herramienta gratuita (open source) que puede servir para planificar comunicaciones de respaldo con radios LoRa/Meshtastic cuando fallan la red celular o la electricidad.

Se llama ridgehop. Le das la ubicación de tus nodos y, usando el terreno real (datos de elevación Copernicus de 30 m) y el modelo de propagación Longley-Rice (ITM), te dice:
• qué enlaces funcionan y cuáles no, con el margen en dB;
• qué nodos quedan aislados;
• en qué cerro poner un repetidor para unirlos.

Un ejemplo con ocho nodos en Santiago: detecta que San José de Maipo queda aislado del resto y propone un punto a 2.329 m para unirlo. Para Providencia → Lo Barnechea encuentra un repetidor a 1.314 m con +44 dB de margen.

Corre en el computador, sin cuentas: `uvx ridgehop mesh nodos.csv`. Todo está explicado en español aquí:
https://joaquincuevas.github.io/ridgehop/es/posts/itm-alcance-lora/

Es una predicción, no una garantía: lo ideal es validarla con una prueba en terreno. Si hacen pruebas de alcance (dos equipos, ubicación, altura de antena y si se escucharon), me ayudaría mucho que las compartan para calibrar la herramienta: https://github.com/Joaquincuevas/ridgehop/issues/25

Con gusto corro el análisis para su red o simulacro si me mandan las ubicaciones.
```
