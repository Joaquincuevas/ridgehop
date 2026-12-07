# Predecir el alcance LoRa sobre terreno real con ITM, y dejar que tu agente de IA lo haga

*Diciembre de 2026 · Joaquín Cuevas · [English](../../posts/itm-lora-range.md)*

## El problema

Todos los que ponemos un nodo Meshtastic nos hacemos la misma pregunta: *¿llega?* Si le preguntas a un asistente de
IA, normalmente responde con folclor: "LoRa alcanza unos 10 km en ciudad". Ese número no significa nada sin el
terreno. En Santiago, dos antenas a 2 m separadas por 12 km pueden no tener ninguna opción, mientras que un cerro a
30 km se alcanza sin problemas.

Quería una respuesta con números, y que mi agente de IA la diera en vez de adivinar. Por eso hice
[ridgehop](https://github.com/Joaquincuevas/ridgehop): una herramienta open source (MIT) que revisa enlaces LoRa sobre
terreno real. Funciona como línea de comandos y como servidor [MCP](https://modelcontextprotocol.io), así que Claude o
cualquier otro cliente MCP puede usarla.

## Terreno: Copernicus GLO-30

ridgehop lee el modelo digital de superficie [Copernicus GLO-30](https://registry.opendata.aws/copernicus-dem/):
resolución de 30 m, cobertura global, gratis en AWS Open Data. La primera consulta en una zona descarga el tile de
1°×1° y lo guarda en caché, así que nada más sale de tu computador. Los perfiles se muestrean cada ~30 m sobre el
círculo máximo entre los dos puntos, con interpolación bilineal.

## Propagación: ITM (Longley-Rice)

La pérdida de trayecto viene del Irregular Terrain Model (ITM, o Longley-Rice), el modelo estándar para enlaces que
dependen del terreno entre 20 MHz y 20 GHz. ridgehop usa [itmlogic](https://github.com/edwardoughton/itmlogic), un
port en Python puro, con las mismas convenciones que SPLAT!, cuyo ITM es el que corre dentro del
[Site Planner de Meshtastic](https://site.meshtastic.org). Después, el presupuesto de enlace: potencia, ganancias de
antena, pérdida de cable y la sensibilidad del preset de Meshtastic que elijas (todas las regiones y presets salen del
firmware).

El veredicto es simple: **reachable** con al menos 10 dB de margen, **marginal** entre 0 y 10 dB, **unreachable** bajo
0. Los 10 dB son una regla práctica, no un valor medido (más abajo).

```text
$ ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
verdict        UNREACHABLE
margin         -20.1 dB
distance       12.10 km
bearings       A→B 45.4°   B→A 225.4°
line of sight  no, blocked by 157 m
```

Providencia a Lo Barnechea, antenas a 2 m: un cerro queda 157 m por encima de la línea a 8,95 km de A. El código de
salida es el veredicto (0 reachable, 1 marginal, 2 unreachable, 3 error), así que también sirve en scripts.
([corrida](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/v0.2.0-check-providencia-lo-barnechea.json))

## Validación: SPLAT!, NTIA y récords reales de alcance

Una herramienta de propagación solo sirve si puedes confiar en sus números, así que revisé dos cosas por separado.

**El modelo.** Compilé el ITM de SPLAT! (`point_to_point_ITM`, del repositorio del Site Planner) y la implementación
de referencia en C++ de NTIA, y les di a los tres los mismos perfiles de terreno. En enlaces reales de Santiago,
ridgehop queda a **0,01 dB** de ambos; en 60 perfiles sintéticos (2–60 km, línea de vista, uno y dos horizontes,
difracción, troposcatter) la mayor diferencia es **0,42 dB**. El perfil de ejemplo de NTIA da 114,5 dB, igual que su
salida publicada. ([método](https://github.com/Joaquincuevas/ridgehop/blob/main/tests/README.md))

**La realidad.** La página de [Range Tests](https://meshtastic.org/docs/overview/range-tests/) de Meshtastic lista tres
récords tierra a tierra: 331 km (Apeninos → Eslovenia), 254 km (Alberta → Montana) y 166 km (Nueva Zelanda). ridgehop
predice los tres como viables: +5,7 dB y +4,4 dB (marginal) los dos más largos y +27,5 dB el tercero, cada uno a
0,21 dB o menos de SPLAT!. ([docs/accuracy.md](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/accuracy.md))

La lección más útil vino de un error: con el extremo del enlace de 331 km ~60 m fuera de la cumbre real, el mismo
enlace daba **−52 dB**. ITM es muy sensible a obstáculos junto a una antena baja, así que **las coordenadas reales de la
antena importan más que el modelo**.

## Santiago → Valparaíso con una cadena de repetidores

Cuando un enlace falla, ridgehop busca los puntos altos alrededor del trayecto y ordena los sitios para repetidor
según el más débil de los dos saltos. Para Providencia → Lo Barnechea encuentra un punto a 1.314 m con +44,3 dB en el
salto más débil.

Un caso más difícil: del cerro San Cristóbal en Santiago al cerro Alegre en Valparaíso, cruzando la cordillera de la
Costa. En directo el margen es **−58,1 dB**. Ningún repetidor único a menos de 20 km del trayecto lo cierra. Con
`--max-repeaters 3` planifica una cadena de **2 repetidores** (a 1.999 m y 896 m) y tres saltos de 36,3, 34,8 y
31,5 km. El salto más débil tiene **+2,3 dB**, así que ridgehop lo llama *marginal*, con honestidad.
([corrida](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/v0.2.0-repeater-santiago-valparaiso.json))

```bash
ridgehop repeater -33.4253,-70.6331 -33.0425,-71.6278 --preset meshtastic/ANZ/LONG_FAST --max-repeaters 3
```

## Tu malla

Una malla real no es un solo enlace. `ridgehop mesh` (y la tool `mesh_check` para agentes) toma tus nodos desde un
JSON o CSV, o directo desde una radio Meshtastic por USB o TCP, y revisa todos los pares: qué enlaces funcionan, qué
grupos se hablan, qué nodos quedan aislados y dónde poner el repetidor que une cada par de grupos. Los enlaces se
exportan a GeoJSON, KML y PNG, coloreados por veredicto.

![ridgehop mesh con ocho nodos en Santiago](https://raw.githubusercontent.com/Joaquincuevas/ridgehop/main/docs/demo/mesh.gif)

Con ocho nodos en Santiago (cuatro cerros y cuatro comunas) evalúa 28 pares: 14 reachable, 1 marginal y 13
unreachable. Siete nodos forman un grupo. San José de Maipo, en el Cajón del Maipo, no llega a ninguno, y el mejor
repetidor para unirlo está a 2.329 m, con +3,0 dB en el salto más débil.
([corrida](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/v0.2.0-mesh-santiago.json)) Una malla
de 50 nodos (1.225 enlaces) tardó ~1 s en un portátil, con el terreno ya en caché
([corrida](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/v0.2.0-mesh-benchmark-50.json)).

## Que lo haga tu agente de IA

Las mismas funciones son tools MCP: `link_check`, `suggest_repeater`, `coverage`, `elevation_profile` y `mesh_check`.

```bash
claude mcp add ridgehop -- uvx ridgehop
claude "¿Un nodo Meshtastic en -33.4261,-70.6106 llega a -33.3497,-70.5178? Si no, ¿dónde pongo un repetidor?"
```

El agente decide qué tool llamar; los números salen del terreno y de ITM. Dos cosas hicieron que las tools funcionaran
bien con agentes: cada resultado trae un `summary` de una línea más campos estructurados, y las salidas grandes
(polígonos de cobertura) van a un archivo cuya ruta se devuelve, en vez de llenar la conversación.

## Límites

- **Modelo validado, realidad no calibrada.** Los tres récords son éxitos: muestran que ridgehop no descarta enlaces
  que funcionan, no que cada "reachable" sea correcto. El umbral de 10 dB es una regla práctica.
- **Modelo de superficie, sin clutter.** GLO-30 incluye edificios y árboles como altura de superficie, pero no hay
  pérdida aparte por vegetación o edificios.
- **Posición de los extremos.** Unas decenas de metros pueden mover un enlace con antenas bajas en decenas de dB.
- El Site Planner usa terreno SRTM y ridgehop usa Copernicus, así que los mapas pueden diferir en trayectos rasantes.

## Cómo contribuir

Lo que más ayuda son los **datos de campo**: dos nodos con ubicación y altura de antena conocidas, si se hablan o no, y
el SNR/RSSI si lo tienes. Compártelos en el [issue de calibración](https://github.com/Joaquincuevas/ridgehop/issues/25).

También sirven código, documentación y traducciones. Cada
[good first issue](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue) dice qué archivos tocar, los
criterios de aceptación y una pista, y el repo se abre en un Codespace sin instalar nada. Ya contribuyeron cinco
personas de fuera del proyecto.

```bash
uvx ridgehop --help
```
