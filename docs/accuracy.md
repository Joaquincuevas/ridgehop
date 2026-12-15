# Accuracy against documented Meshtastic links

>[Español](accuracy.es.md) | [Português](accuracy.pt-BR.md)

ridgehop implements the Longley-Rice / ITM model on its own (itmlogic, run with SPLAT!'s conventions) and is checked
against the engine of the [Meshtastic Site Planner](https://site.meshtastic.org)
(SPLAT!'s `point_to_point_ITM`). This page checks two things on real, publicly documented links:

1. **Agreement with the Site Planner's engine:** ridgehop and SPLAT! give the same path loss on the same terrain profile.
2. **Agreement with the field:** these links worked in reality, so ridgehop must not call them `unreachable`.

The three links are the ground-to-ground records listed in Meshtastic's official
[Range Tests](https://meshtastic.org/docs/overview/range-tests/) page
([source](https://github.com/meshtastic/meshtastic/blob/master/docs/about/overview/range-test.mdx)).
The automated check is [`tests/test_accuracy.py`](../tests/test_accuracy.py). The profiles are stored in
[`tests/reference/field_links.json`](../tests/reference/field_links.json) and regenerated with
`uv run python tests/reference/make_reference.py field`.

## Results

| Record | Documented | ridgehop distance | ridgehop ITM loss | SPLAT! ITM loss | Difference | ridgehop margin | Verdict | Reality |
|---|---|---|---|---|---|---|---|---|
| XARC (Apennines, IT) → Snežnik (SI), 868 MHz SF12/62.5 kHz | 331 km | 330.5 km | 157.8 dB | 157.9 dB | −0.05 dB | +5.7 dB | marginal | worked |
| Hailstone Butte (AB, CA) → West Butte (MT, US), 915 MHz LongFast | 254 km | 253.6 km | 154.5 dB | 154.2 dB | +0.21 dB | +4.4 dB | marginal | worked |
| Karioi slopes → Taranaki slopes (NZ), 868 MHz SF12/125 kHz | 166 km | 166.5 km | 140.0 dB | 139.9 dB | +0.15 dB | +27.5 dB | reachable | worked |

All three differ from SPLAT! by **≤ 0.21 dB**, well under the 6 dB tolerance. All three predictions are positive
(no false "unreachable"). The two longest records come out `marginal`: only a few dB above sensitivity. That fits
links that were record attempts at the edge of what works.

## GLO-30 vs SRTM: how much does the terrain source alone change the answer?

The Site Planner gets its terrain from SRTM (AWS Terrain Tiles), while ridgehop uses Copernicus GLO-30. The
previous section feeds the same GLO-30 profile to every engine, so it validates the propagation model, not the
terrain source. This section swaps only the elevation array: same great-circle points, same ITM parameters, same
radio and antenna heights.

**Method** ([`tests/reference/compare_terrain_sources.py`](../tests/reference/compare_terrain_sources.py)):

1. The GLO-30 profiles are the stored arrays in
   [`reference.json`](../tests/reference/reference.json) (the five Santiago links) and
   [`field_links.json`](../tests/reference/field_links.json) (the three records).
2. SRTM is sampled at the exact same points from the AWS Terrain Tiles "terrarium" PNG layer,
   `https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png` (zoom 12, ~30 m, bilinear
   interpolation; elevation is `(R·256 + G + B/256) − 32768` m). Tiles are cached in `~/.cache/ridgehop/terrarium`.
3. Both profiles go through `ridgehop.itm.path_loss` with the Site Planner defaults. The Santiago links use
   915 MHz and their stored antenna heights; margins use the default US LongFast radio. The records use the radio
   stored in `field_links.json` (TX power, gains, cable loss, sensitivity), as in the table above.
4. Reproduce with `uv run python tests/reference/compare_terrain_sources.py` (network needed; it is **not** part of
   the pytest run). `--zoom 13` repeats the sampling at ~15 m, `--out results.json` saves the numbers.

**Results (zoom 12, 2026-12-11):**

| Link | km | GLO-30 loss | SRTM loss | Δ loss | GLO-30 margin | SRTM margin |
|---|---|---|---|---|---|---|
| san_cristobal_manquehue | 9.5 | 111.3 dB | 111.3 dB | +0.0 | +43.7 dB | +43.7 dB |
| providencia_lo_barnechea | 12.1 | 175.0 dB | 175.5 dB | +0.5 | −20.0 dB | −20.5 dB |
| san_cristobal_calan | 9.5 | 111.3 dB | 111.3 dB | +0.0 | +43.7 dB | +43.7 dB |
| manquehue_el_plomo | 36.5 | 162.7 dB | 186.4 dB | **+23.7** | −7.7 dB | −31.4 dB |
| san_cristobal_valparaiso | 101.8 | 221.7 dB | 221.8 dB | +0.1 | −66.7 dB | −66.8 dB |
| record_331km_xarc_sneznik | 330.5 | 157.8 dB | 157.8 dB | −0.0 | +5.7 dB | +5.7 dB |
| record_254km_hailstone_westbutte | 253.6 | 154.5 dB | 155.0 dB | +0.6 | +4.4 dB | +3.8 dB |
| record_166km_karioi_taranaki | 166.5 | 140.0 dB | 140.9 dB | +0.8 | +27.5 dB | +26.7 dB |

**What this shows:**

- For 7 of the 8 links the terrain source changes the loss by **≤ 0.8 dB**, and no verdict changes. On these paths
  GLO-30 and SRTM agree well enough that the choice of terrain does not explain a Site Planner/ridgehop mismatch.
- `manquehue_el_plomo` is the exception: **+23.7 dB**. Its antenna sits on the El Plomo summit, and SRTM puts the
  endpoint ~12 m higher than GLO-30. With a 2 m antenna and the obstruction right at the receiver, ITM diffraction
  is extremely sensitive to those metres (the same effect as the site-placement lesson above). Zoom 13 gives
  +22.6 dB, so it is not a tile-resolution artifact.
- Mean absolute terrain difference is 1–8 m per link (max 36 m). Around Santiago SRTM runs ~6 m higher on average
  (the two DEMs use different vertical references and GLO-30 is a DSM with vegetation/buildings); on the long
  records the bias is under 1.5 m.

**Caveats:** terrarium is a global mosaic (SRTM plus other sources outside its coverage), and the Site Planner
downsamples SRTM to 90 m by default before SPLAT! sees it, so its terrain is smoother than the ~30 m sampled here.
This comparison isolates the terrain source; it does not reproduce the Site Planner's full pipeline.

## How the sites were located

The record pages give place names and map images, not coordinates. Each endpoint was placed like this:

- **331 km:** the record map (`MartinR7-map.webp`) labels the ends "XARC", on the Apennine ridge by Monte Cimone /
  Lago di Pratignano, and "Snežnik" (Slovenia). Each endpoint is the highest GLO-30 point within ~400 m of the
  labelled spot. The resulting 330.5 km matches the documented 331 km. The official Radio Mobile profile
  (`MartinR7-path.webp`) shows line of sight, and so does ridgehop.
- **254 km:** the map (`kboxlabs_map.webp`) names Hailstone Butte and West Butte. Their summits are found the same
  way (253.6 km vs 254 km documented).
- **166 km:** the heywhatsthat screenshot (`topographical_map.webp`) prints the far end
  (39.269758 S, 174.095919 E, 944 m; GLO-30 gives 937 m), the bearing (201°) and the distance (166 km). The near end
  is the point on that bearing and distance whose elevation matches the profile's start (~375 m).

**Assumed, because the records don't say:**
- Antenna heights of 2 m.
- 22 dBm TX power (the RAK4631 / SX1262 maximum).
- 2 dBi when the antenna gain isn't given.
- 2 dB cable loss.

Documented antenna gains are used as given (5.8/2, 5/6 dBi). Sensitivity follows ridgehop's usual formula for the
documented SF and bandwidth.

## What we learned: site placement matters more than the model

In a first pass, the 331 km endpoint was snapped to the highest point on a ~50 m grid. That left the "antenna" on a
slope with a spot 12 m higher only 80 m away, and the link came out **unreachable at −52 dB**. Moving it ~60 m to
the real summit (a 10 m grid) gives +5.7 dB. ITM is very sensitive to obstacles right next to a low antenna, so a
few tens of meters of position error can swing the result by tens of dB.

Take-away for users: give real coordinates for the antenna. If the main obstruction is within ~100 m of an endpoint,
check the coordinates before trusting the verdict. `link_check` warns about this case
([#28](https://github.com/Joaquincuevas/ridgehop/issues/28)).

## Limits of this check

- It is three links, all of them successes. That shows ridgehop doesn't miss known-good links; it can't show that a
  `reachable` prediction is never wrong. Failed-link data (and SNR/RSSI) is what's needed next
  ([calibration issue](https://github.com/Joaquincuevas/ridgehop/issues/25)).
- ridgehop and SPLAT! are fed the same GLO-30 profile, so the comparison isolates the propagation model. The
  terrain-source effect (GLO-30 vs the Site Planner's SRTM) is measured separately above and is ≤ 0.8 dB except on
  one summit-to-summit link.
