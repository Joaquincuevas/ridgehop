---
title: LoRa range myths vs terrain
description: Four common LoRa and Meshtastic range myths tested with measured Longley-Rice (ITM) runs on Copernicus GLO-30 terrain.
---

# LoRa range myths vs terrain

*Datasheets quote a single range number ("15 km!"). Forums suggest cranking TX power to 1 W, switching to `LONG_SLOW`, or bolting on 9 dBi antennas. Here is what actually happens when you test all four claims against real 30 m terrain.*

*También disponible en [español](../es/posts/mitos-alcance-lora-vs-terreno.md). Every figure below comes from measured Copernicus GLO-30 runs saved in [`docs/launch/runs/article-lora-range-myths.json`](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/article-lora-range-myths.json).*

---

## Myth 1: "LoRa gets 15–20 km"

Range is not a property of the radio; it is a property of **terrain clearance**. Compare three real links running the same `LONG_FAST` modem (22 dBm TX, −131.0 dBm sensitivity, 2 dBi antennas):

```bash
# 9.5 km hilltop-to-hilltop (Santiago)
ridgehop check -33.4253,-70.6331 -33.3961,-70.5369 --preset meshtastic/ANZ/LONG_FAST

# 12.1 km across a 157 m ridge (Santiago)
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST

# 253.6 km documented Meshtastic record (Hailstone Butte, AB -> West Butte, MT)
ridgehop check 50.1986,-114.4575 48.9316,-111.5325 --preset meshtastic/US/LONG_FAST
```

| Link | Distance | Free space | ITM loss | Margin | Verdict |
|---|---:|---:|---:|---:|---|
| San Cristóbal → Cerro Calán | 9.50 km | 111.3 dB | 111.3 dB | +43.7 dB | **reachable** |
| Providencia → Lo Barnechea | 12.10 km | 113.4 dB | 175.2 dB | −20.1 dB | **unreachable** |
| Hailstone Butte → West Butte | 253.64 km | 139.8 dB | 154.5 dB | +0.6 dB | **marginal** |

The 253.6 km mountain-to-mountain record suffers **20.7 dB less path loss** than the 12.1 km urban link — at **21× the distance** — because it clears the terrain.

## Myth 2: "Just turn TX power up to 1 W (30 dBm)"

On the blocked 12.1 km Providencia → Lo Barnechea link, sweep TX power from 14 dBm (25 mW) to 22 dBm (158 mW) to 30 dBm (1,000 mW — 6.3× more power than default ANZ):

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --power 14
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --power 22
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --power 30
```

| TX power | Watts | ITM loss | Margin | Verdict |
|---:|---:|---:|---:|---|
| 14 dBm | 0.025 W | 175.2 dB | −28.1 dB | **unreachable** |
| 22 dBm | 0.158 W | 175.2 dB | −20.1 dB | **unreachable** |
| 30 dBm | 1.000 W | 175.2 dB | −12.1 dB | **unreachable** |

Jumping from 158 mW to 1 W buys **+8.0 dB**. The 157 m ridge adds **+61.8 dB** of terrain loss. Power amplifiers also drain batteries faster, heat up enclosures, and only help one direction unless both ends upgrade.

## Myth 3: "Switch to LONG_SLOW to punch through hills"

Slower LoRa spreading factors lower the receiver's noise floor, which really helps on **marginal** line-of-sight links — but let's measure all four presets on the same 12.1 km blocked path:

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/SHORT_TURBO
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/SHORT_FAST
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_SLOW
```

| Preset | Sensitivity | Margin | Verdict |
|---|---:|---:|---|
| `SHORT_TURBO` | −118.0 dBm | −33.1 dB | **unreachable** |
| `SHORT_FAST` | −121.0 dBm | −30.1 dB | **unreachable** |
| `LONG_FAST` | −131.0 dBm | −20.1 dB | **unreachable** |
| `LONG_SLOW` | −136.5 dBm | −14.6 dB | **unreachable** |

Moving from `LONG_FAST` to `LONG_SLOW` buys **+5.5 dB** of sensitivity at the cost of much longer airtime (and lower mesh capacity) — still 14.6 dB short of clearing the ridge.

## Myth 4: "Bolt 9 dBi high-gain antennas onto both ends"

Upgrading both ends from stock 2 dBi whips to 6 dBi or 9 dBi collinear antennas adds real dB, yet still loses to bare rock:

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --gain-a 6 --gain-b 6
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --gain-a 9 --gain-b 9
```

| Antennas (both ends) | Extra gain | Margin | Verdict |
|---|---:|---:|---|
| 2 dBi + 2 dBi | 0 dB | −20.1 dB | **unreachable** |
| 6 dBi + 6 dBi | +8 dB | −12.1 dB | **unreachable** |
| 9 dBi + 9 dBi | +14 dB | −6.1 dB | **unreachable** |

In the field, 9 dBi omnidirectional antennas also narrow the vertical beamwidth, so a steep hilltop-to-valley path can actually lose signal if the lobe shoots over the valley.

## The takeaway

Before spending money on 1 W amps, 9 dBi fiberglass sticks, or slower presets, check the terrain profile first. On a blocked path, **+8 dB of hardware cannot erase 60 dB of rock** — whereas moving one endpoint or adding a well-placed relay changes the path loss by 60+ dB using stock 2 dBi antennas.

If you're not sure terrain is your problem, start with
[why is my Meshtastic range so short](why-is-my-meshtastic-range-so-short.md). To choose that relay's spot, see [where to put a Meshtastic or MeshCore repeater](where-to-put-a-repeater.md).
