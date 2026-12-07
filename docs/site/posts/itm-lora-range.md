# Predicting LoRa range over real terrain with ITM, and letting your AI agent do it

*December 2026 · Joaquín Cuevas · [Español](../es/posts/itm-alcance-lora.md)*

## The problem

Everyone who sets up a Meshtastic node asks the same question: *will it reach?* Ask an AI assistant and you usually
get folklore: "LoRa does about 10 km in a city." That number is meaningless without the terrain. In Santiago, Chile,
two 2 m antennas 12 km apart can be hopeless while a hilltop 30 km away is easy.

I wanted an answer with numbers, and I wanted my AI agent to give it instead of guessing. So I built
[ridgehop](https://github.com/Joaquincuevas/ridgehop): an open-source (MIT) tool that checks LoRa links over real
terrain. It works as a command line and as an [MCP](https://modelcontextprotocol.io) server, so Claude or any other
MCP client can call it.

## Terrain: Copernicus GLO-30

ridgehop samples the [Copernicus GLO-30](https://registry.opendata.aws/copernicus-dem/) digital surface model: 30 m
resolution, global coverage, free on AWS Open Data. The first query in an area downloads the 1°×1° tile and caches it
locally, so nothing else leaves your machine. Profiles are sampled every ~30 m along the great circle between the two
points, with bilinear interpolation.

## Propagation: ITM (Longley-Rice)

The path loss comes from the Irregular Terrain Model (ITM, also called Longley-Rice), the standard model for
terrain-dependent links between 20 MHz and 20 GHz. ridgehop uses [itmlogic](https://github.com/edwardoughton/itmlogic),
a pure-Python port, with the same conventions as SPLAT!, whose ITM runs inside the
[Meshtastic Site Planner](https://site.meshtastic.org). Then a link budget: TX power, antenna gains, cable loss and the
receiver sensitivity of the Meshtastic preset you name (every region and modem preset is read from the firmware).

The verdict is plain: **reachable** with at least 10 dB of margin, **marginal** between 0 and 10 dB, **unreachable**
below 0. The 10 dB is a rule of thumb, not a measured value (more on that below).

```text
$ ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
verdict        UNREACHABLE
margin         -20.1 dB
distance       12.10 km
bearings       A→B 45.4°   B→A 225.4°
line of sight  no, blocked by 157 m
```

Providencia to Lo Barnechea, 2 m antennas: a ridge sits 157 m above the line 8.95 km from A. The exit code is the
verdict (0 reachable, 1 marginal, 2 unreachable, 3 error), so it also works in scripts.
([run](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/v0.2.0-check-providencia-lo-barnechea.json))

## Validation: SPLAT!, NTIA and real range records

A propagation tool is only useful if you can trust the numbers, so I checked two separate things.

**The model.** I compiled SPLAT!'s ITM (`point_to_point_ITM` from the Site Planner's repository) and NTIA's reference
C++ implementation, and fed all three the same terrain profiles. On real Santiago links ridgehop is within
**0.01 dB** of both; over 60 synthetic profiles (2–60 km, line of sight, one and two horizons, diffraction,
troposcatter) the largest difference is **0.42 dB**. NTIA's own example profile gives 114.5 dB, the same as its
published output. ([method](https://github.com/Joaquincuevas/ridgehop/blob/main/tests/README.md))

**Reality.** Meshtastic's [Range Tests](https://meshtastic.org/docs/overview/range-tests/) page lists three
ground-to-ground records: 331 km (Apennines → Slovenia), 254 km (Alberta → Montana) and 166 km (New Zealand). ridgehop
predicts all three as viable: +5.7 dB and +4.4 dB (marginal) for the two longest, +27.5 dB for the third, each within
0.21 dB of SPLAT!. ([docs/accuracy.md](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/accuracy.md))

The most useful lesson came from a mistake: with the 331 km endpoint snapped ~60 m off the real summit, the same link
came out **−52 dB**. ITM is very sensitive to obstacles next to a low antenna, so **real antenna coordinates matter
more than the model**.

## Santiago → Valparaíso with a relay chain

When a link fails, ridgehop searches the high points around the path and ranks repeater sites by the weaker of the
two hops. For Providencia → Lo Barnechea it finds a point at 1,314 m with +44.3 dB on the weakest hop.

A harder case: Cerro San Cristóbal in Santiago to Cerro Alegre in Valparaíso, over the Coastal Range. Direct, the
margin is **−58.1 dB**. No single repeater within 20 km of the path closes it. With `--max-repeaters 3` it plans a
chain with **2 repeaters** (at 1,999 m and 896 m) and three hops of 36.3, 34.8 and 31.5 km. The weakest hop has
**+2.3 dB**, so ridgehop calls it *marginal*, honestly.
([run](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/v0.2.0-repeater-santiago-valparaiso.json))

```bash
ridgehop repeater -33.4253,-70.6331 -33.0425,-71.6278 --preset meshtastic/ANZ/LONG_FAST --max-repeaters 3
```

## Your mesh

Real meshes aren't one link. `ridgehop mesh` (and the `mesh_check` tool for agents) takes your nodes from a JSON/CSV
file, or straight from a Meshtastic radio over USB or TCP, and checks every pair: which links work, which groups can
talk to each other, which nodes are isolated, and the repeater site that would join each pair of groups. Links export
as GeoJSON, KML and PNG, coloured by verdict.

![ridgehop mesh on eight nodes around Santiago](https://raw.githubusercontent.com/Joaquincuevas/ridgehop/main/docs/demo/mesh.gif)

On eight nodes around Santiago (four hilltops and four towns) it evaluates 28 pairs: 14 reachable, 1 marginal and
13 unreachable. Seven nodes form one group. San José de Maipo, down in the Cajón del Maipo, can't reach any of them,
and the best repeater to join it sits at 2,329 m with a +3.0 dB weakest hop.
([run](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/v0.2.0-mesh-santiago.json)) A
50-node mesh (1,225 links) took about 1 s on a laptop with the terrain already cached
([run](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/v0.2.0-mesh-benchmark-50.json)).

## Letting your AI agent do it

The same functions are MCP tools: `link_check`, `suggest_repeater`, `coverage`, `elevation_profile` and `mesh_check`.

```bash
claude mcp add ridgehop -- uvx ridgehop
claude "Does a Meshtastic node at -33.4261,-70.6106 reach -33.3497,-70.5178? If not, where do I put a repeater?"
```

The agent decides which tool to call; the numbers come from the terrain and ITM. Two things made the tools work well
for agents: every result has a one-line `summary` plus structured fields, and big outputs (coverage polygons) go to a
file whose path is returned instead of flooding the conversation.

## Limits

- **Validated model, not calibrated reality.** The three records are successes; they show ridgehop doesn't miss
  known-good links, not that every "reachable" is right. The 10 dB threshold is a rule of thumb.
- **Surface model, no clutter.** GLO-30 includes buildings and trees as surface height but there's no separate
  foliage or building loss.
- **Endpoint position.** A few tens of metres can swing a short-antenna link by tens of dB.
- The Site Planner uses SRTM terrain; ridgehop uses Copernicus, so maps can differ on grazing paths.

## How to contribute

What would help most is **field data**: two nodes with known positions and antenna heights, whether they talk, and
SNR/RSSI if you have it. Share it in the [calibration issue](https://github.com/Joaquincuevas/ridgehop/issues/25).

Code, docs and translations are welcome too. Every
[good first issue](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue) lists the files to touch,
acceptance criteria and a hint, and the repo opens in a Codespace with nothing to install. Five people outside the
project have already contributed.

```bash
uvx ridgehop --help
```
