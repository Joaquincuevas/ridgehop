---
title: "ITM in 10 minutes"
description: "How the Irregular Terrain Model (Longley-Rice) turns an elevation profile into path loss and link margin, with reproducible ridgehop runs."
---

# ITM in 10 minutes

*December 2026 · Joaquín Cuevas · [Español](../es/posts/itm-en-10-minutos.md)*

Free-space path loss tells you how much signal disappears in empty air. On real terrain, a single hill can add more loss
than 100 km of distance. The **Irregular Terrain Model (ITM)**, also called **Longley-Rice**, is the standard NTIA/ITS
model for predicting terrain-dependent path loss between 20 MHz and 20 GHz.

Every number in this guide comes from a measured `ridgehop` run over Copernicus GLO-30 (30 m) terrain, saved in
[`docs/launch/runs/article-itm-10-minutes.json`](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/article-itm-10-minutes.json).

## 1. What ITM takes as input

ITM needs two things:

1. **An elevation profile** sampled along the great circle between A and B (ridgehop samples Copernicus GLO-30 every ~30 m
   with bilinear interpolation).
2. **Radio and environment parameters:** frequency (MHz), antenna heights above ground (m), polarization, ground
   permittivity/conductivity, surface refractivity (`N0 = 301`), climate, and reliability fractions (`time = 90%`,
   `situation = 50%` — matching SPLAT! and the Meshtastic Site Planner).

From that profile, ITM computes effective Earth curvature (k = 4/3), horizon distances from each antenna, terrain
irregularity Δh, and selects the dominant propagation mechanism: line of sight, diffraction, or troposcatter.

## 2. Three real paths, three different losses

Run these three commands in Santiago and toward Valparaíso with `meshtastic/ANZ/LONG_FAST` (921.5 MHz, 22 dBm TX,
−131.0 dBm sensitivity, 2 m antennas):

```bash
# Clear hilltop-to-hilltop line of sight
ridgehop check -33.4253,-70.6331 -33.3961,-70.5369 --preset meshtastic/ANZ/LONG_FAST

# Urban path blocked by a 157 m ridge
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST

# 102 km over the Coastal Range
ridgehop check -33.4253,-70.6331 -33.0425,-71.6278 --preset meshtastic/ANZ/LONG_FAST
```

| Path | Distance | Free space | ITM loss | Excess terrain loss | Margin | Verdict |
|---|---:|---:|---:|---:|---:|---|
| San Cristóbal → Cerro Calán | 9.50 km | 111.3 dB | 111.3 dB | 0.0 dB | +43.7 dB | **reachable** |
| Providencia → Lo Barnechea | 12.10 km | 113.4 dB | 175.2 dB | +61.8 dB | −20.1 dB | **unreachable** |
| Santiago → Valparaíso | 101.84 km | 131.9 dB | 213.1 dB | +81.2 dB | −58.1 dB | **unreachable** |

Look at the first two rows: only 2.6 km of extra distance, yet **61.8 dB** of extra loss because a ridge rises 157 m
above the sightline at 8.95 km. Notice also a subtle ITM detail: on Providencia → Lo Barnechea, ITM classifies the
propagation regime as `line of sight` because the computed radio horizon distances sum to more than the path length, even
though geometric line of sight is blocked. Always check both the margin and the geometric obstruction list.

## 3. How ITM becomes a link verdict

ITM returns **path loss** `L_ITM` in dB. The link budget is plain addition:

```text
P_rx   = P_tx + G_a + G_b - L_cable - L_ITM
margin = P_rx - S_rx
```

For `meshtastic/ANZ/LONG_FAST`, `P_tx = 22 dBm`, `G_a = G_b = 2 dBi`, `L_cable = 2 dB`, and `S_rx = -131.0 dBm`, giving
a **155.0 dB** link budget. Subtract 111.3 dB and you get +43.7 dB; subtract 175.2 dB and you get −20.1 dB.

## 4. Frequency matters more over hills than in free space

Keeping the exact same blocked 12.10 km path, TX power (22 dBm), and sensitivity (−131.0 dBm), vary only frequency:

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --freq 433.92
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --freq 2441.75
```

| Frequency | Free space | ITM loss | Excess terrain loss | Margin |
|---|---:|---:|---:|---:|
| 433.92 MHz | 106.9 dB | 162.0 dB | +55.1 dB | −6.9 dB |
| 921.50 MHz | 113.4 dB | 175.2 dB | +61.8 dB | −20.1 dB |
| 2441.75 MHz | 121.9 dB | 192.0 dB | +70.1 dB | −37.0 dB |

Going from 921.5 MHz down to 433.9 MHz saves 6.5 dB in free space and **another 6.7 dB** in diffraction over the ridge
(+13.2 dB total). Going up to 2.4 GHz costs 16.9 dB more. Longer wavelengths bend around ridges more easily.

## 5. What a taller mast can — and cannot — fix

On the same 12.10 km path at 921.5 MHz, raising both antennas from 2 m to 10 m and 30 m:

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --height-a 10 --height-b 10
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --height-a 30 --height-b 30
```

| Both antenna heights | ITM loss | Margin | Verdict |
|---|---:|---:|---|
| 2 m | 175.2 dB | −20.1 dB | unreachable |
| 10 m | 169.4 dB | −14.3 dB | unreachable |
| 30 m | 166.2 dB | −11.1 dB | unreachable |

Raising both masts to 10 m recovers **+5.8 dB** (clearing immediate ground clutter), and 30 m adds **+3.2 dB** more, but
neither clears a 157 m hill. When terrain blocks the path by tens of meters, a repeater on a ridge beats a taller pole.

## 6. What ITM does not model

- **Surface model vs clutter:** Copernicus GLO-30 is a 30 m digital surface model (DSM). ITM does not add separate
  foliage loss, indoor wall loss, or local RF noise.
- **Coordinate precision:** near a low antenna, moving 50 m off a summit can swing ITM loss by tens of dB
  ([docs/accuracy.md](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/accuracy.md)).
- **Thresholds:** ridgehop's 10 dB `reachable` margin is a rule of thumb, not a field calibration. Always confirm
  marginal links with a real range test.
