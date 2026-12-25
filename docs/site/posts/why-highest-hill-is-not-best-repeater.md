---
title: Why the highest hill is not the best repeater site
description: Measured Longley-Rice (ITM) repeater comparison on Copernicus GLO-30 terrain showing why a 2,726 m peak fails while a 1,523 m shoulder delivers +40.7 dB margin.
---

# Why the highest hill is not the best repeater site

*A two-hop relay is only as strong as its weaker hop. On real terrain, the highest peak in a valley often fails completely while a lower ridge 1,100 m below it clears both ends by +41 dB.*

*New to this? Start with [where to put a Meshtastic or MeshCore repeater](where-to-put-a-repeater.md).*

*También disponible en [español](../es/posts/por-que-el-cerro-mas-alto-no-es-el-mejor-repetidor.md). Every number below comes from measured Copernicus GLO-30 runs saved in [`docs/launch/runs/article-highest-hill.json`](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/article-highest-hill.json).*

---

## 1. The broken direct link

Consider an everyday urban mesh problem in Santiago, Chile: connecting **Providencia** (`-33.4261,-70.6106`) to **Lo Barnechea** (`-33.3497,-70.5178`) with `meshtastic/ANZ/LONG_FAST` (921.5 MHz, 22 dBm TX, −131.0 dBm sensitivity, 2 m antennas):

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
```

- Distance: **12.10 km**
- ITM path loss: **175.2 dB** (vs 113.4 dB free space)
- Margin: **−20.1 dB** (**unreachable**)

You need a repeater. Instinct says: climb the highest peak nearby and mount a solar node there. Let's test that instinct with measured terrain.

## 2. Five candidate sites, ranked by weakest hop

Run `ridgehop repeater` over a 10 km search radius around the midpoint, then compare its top candidates against the literal highest terrain point in that same 10 km box, against iconic **Cerro Manquehue**, and against low urban **Cerro Calán**:

```bash
ridgehop repeater -33.4261,-70.6106 -33.3497,-70.5178 \
  --preset meshtastic/ANZ/LONG_FAST --radius 10
```

```bash
# Check any candidate's two hops at a uniform 2 m height (as in the table below),
# or pass --height-b 5 / --height-a 5 to match `ridgehop repeater`'s 5 m mast default:
ridgehop check -33.4261,-70.6106 <lat>,<lon> --preset meshtastic/ANZ/LONG_FAST --height-b 5
ridgehop check <lat>,<lon> -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --height-a 5
```

| Candidate site | Coordinates | Elevation | Hop A → R | Hop R → B | Weakest hop | Verdict |
|---|---|---:|---:|---:|---:|---|
| Highest point in 10 km box | `-33.47773, -70.45661` | **2,726 m** | −38.4 dB (blocked) | +39.5 dB (clear) | **−38.4 dB** | **unreachable** |
| Cerro Manquehue | `-33.35060, -70.58310` | **1,595 m** | +44.4 dB (clear) | −32.2 dB (blocked) | **−32.2 dB** | **unreachable** |
| Cerro Calán (urban hill) | `-33.39610, -70.53690` | **861 m** | +45.6 dB (clear) | +0.9 dB (blocked) | **+0.9 dB** | **marginal** |
| Ridgehop rank #4 | `-33.39349, -70.47260` | **1,523 m** | +40.7 dB (clear) | +47.1 dB (clear) | **+40.7 dB** | **reachable** |
| Ridgehop rank #1 | `-33.41577, -70.48042` | **1,637 m** | +41.5 dB (clear) | +45.1 dB (clear) | **+41.5 dB** | **reachable** |

Look at what happened:

1. **The highest peak (2,726 m) loses by 79.9 dB** to a site 1,089 m lower. It sits behind a foothill ridge that shadows Providencia (−38.4 dB), even though it has a wide-open view of Lo Barnechea (+39.5 dB).
2. **Cerro Manquehue (1,595 m) fails in the opposite direction.** Providencia sees it cleanly (+44.4 dB), but Manquehue's own eastern shoulder blocks Lo Barnechea (−32.2 dB).
3. **A modest 861 m urban hill (Cerro Calán) beats both big peaks by more than 33 dB** on the weakest hop (+0.9 dB vs −32.2 dB and −38.4 dB), simply because its geometry sits closer to both endpoints.
4. **Ridgehop rank #4 (1,523 m) is 72 m lower than Manquehue** yet delivers **+40.7 dB** on the weakest hop — a **+72.9 dB** improvement just by moving onto a shoulder that sees both valleys.

## 3. Why high peaks fool human intuition

Three real-world effects penalize "just pick the tallest mountain":

- **Self-shadowing (the near-field shoulder problem):** High summits often have broad flanks or secondary ridges below the peak. A valley node tucked near the base cannot see past the mountain's own shoulder.
- **Asymmetric two-hop math:** A relay's reliability is `min(margin_A_to_R, margin_R_to_B)`, never the average. Having +44 dB on one side and −32 dB on the other is still a dead link.
- **Shared-channel noise and airtime (beyond terrain):** Even when a 2,700 m peak *does* see both endpoints, it also hears hundreds of distant nodes across the whole basin. On shared LoRa channels (like Meshtastic's default `LONG_FAST`), excessive altitude raises collision rates and channel utilization without helping the local hop.

## 4. A repeatable workflow for picking a site

1. Run `ridgehop repeater A B --preset <preset> --radius <km>` to rank candidate ridges by **weakest-hop margin**, not raw elevation.
2. Inspect the top 3–5 candidates, not just #1. Rank #4 above (`1,523 m`, +40.7 dB) is within 0.8 dB of rank #1 (`1,637 m`, +41.5 dB) and may be far easier to access, power, and maintain.
3. Verify each hop with `ridgehop check` and check local access, buildings, and trees on the ground — ITM models bare terrain (Copernicus GLO-30), not rooftops or land ownership.
