# Accuracy against documented Meshtastic links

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
check the coordinates before trusting the verdict. A warning for this case is tracked in
[#28](https://github.com/Joaquincuevas/ridgehop/issues/28).

## Limits of this check

- It is three links, all of them successes. That shows ridgehop doesn't miss known-good links; it can't show that a
  `reachable` prediction is never wrong. Failed-link data (and SNR/RSSI) is what's needed next
  ([calibration issue](https://github.com/Joaquincuevas/ridgehop/issues/25)).
- ridgehop and SPLAT! are fed the same GLO-30 profile, so the comparison isolates the propagation model. The Site
  Planner itself uses SRTM terrain, which can differ on near-grazing paths
  ([#24](https://github.com/Joaquincuevas/ridgehop/issues/24)).
