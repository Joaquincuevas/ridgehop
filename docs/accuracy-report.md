# Accuracy report (preliminary)

> **Preliminary.** 16 reports from 2 independent sites; at least 30 are needed before these numbers say anything firm. The default thresholds (reachable ≥ +10 dB, marginal ≥ +0 dB) stay unchanged until then.

ridgehop 0.3.0 against 16 [field reports](../data/field-reports) (13 worked, 3 failed) from 2 sources. Regenerate with:

```bash
ridgehop evaluate data/field-reports --report docs/accuracy-report.md --png docs/accuracy-report.png
```

Intervals are 95% Wilson score intervals. Links that share an endpoint (within 500 m) count as one independent site. Terrain: Copernicus GLO-30.

![Observed success rate against predicted margin, with 95% Wilson intervals](<accuracy-report.png>)

Blue: share of links that worked per margin bin, with its 95% interval. Ticks: each report, at the top if it worked and at the bottom if it failed. Dashed lines: the marginal (0 dB) and reachable thresholds.

## Verdict vs outcome

| verdict | links that worked |
|---|---|
| reachable | 91% (62%–98%, n=11) |
| marginal | 75% (30%–95%, n=4) |
| unreachable | 0% (0%–79%, n=1) |

## Confusion matrix by threshold

A link is predicted to work when its margin is at least the threshold.

| threshold | TP | FP | FN | TN | accuracy | worked links predicted | failed links predicted |
|---|---|---|---|---|---|---|---|
| -10 dB | 13 | 3 | 0 | 0 | 81% (57%–93%, n=16) | 100% (77%–100%, n=13) | 0% (0%–56%, n=3) |
| -5 dB | 13 | 3 | 0 | 0 | 81% (57%–93%, n=16) | 100% (77%–100%, n=13) | 0% (0%–56%, n=3) |
| +0 dB | 13 | 2 | 0 | 1 | 88% (64%–97%, n=16) | 100% (77%–100%, n=13) | 33% (6%–79%, n=3) |
| +5 dB | 11 | 2 | 2 | 1 | 75% (51%–90%, n=16) | 85% (58%–96%, n=13) | 33% (6%–79%, n=3) |
| +10 dB | 10 | 1 | 3 | 2 | 75% (51%–90%, n=16) | 77% (50%–92%, n=13) | 67% (21%–94%, n=3) |
| +15 dB | 9 | 1 | 4 | 2 | 69% (44%–86%, n=16) | 69% (42%–87%, n=13) | 67% (21%–94%, n=3) |
| +20 dB | 8 | 0 | 5 | 3 | 69% (44%–86%, n=16) | 62% (36%–82%, n=13) | 100% (44%–100%, n=3) |

## Calibration

| predicted margin | links that worked |
|---|---|
| -10 to +0 dB | 0% (0%–79%, n=1) |
| +0 to +10 dB | 75% (30%–95%, n=4) |
| +10 to +20 dB | 67% (21%–94%, n=3) |
| +20 to +30 dB | 100% (21%–100%, n=1) |
| ≥ +30 dB | 100% (65%–100%, n=7) |

## RSSI

Measured RSSI minus predicted received power over 12 reports: mean -3.3 dB, median absolute 20.6 dB.

## SNR

Measured SNR minus predicted SNR over 12 reports: mean -24.2 dB, median absolute 31.0 dB.

## Reports

1 report(s) with an estimated position (`lat` or `lon` in the last column) are listed here but left out of everything above: near a hilltop, a few metres can change the margin by tens of dB.

| report | km | margin | verdict | observed | RSSI | SNR | estimated |
|---|---|---|---|---|---|---|---|
| [funchal-ga-0111](https://doi.org/10.17632/79vh7wnwhg.2) | 0.8 | +61.2 dB | reachable | worked | -97.0 dBm | -4.0 dB |  |
| [funchal-ga-0195](https://doi.org/10.17632/79vh7wnwhg.2) | 0.4 | +57.8 dB | reachable | worked | -95.0 dBm | -6.0 dB |  |
| [funchal-ga-0314](https://doi.org/10.17632/79vh7wnwhg.2) | 1.5 | +43.0 dB | reachable | worked | -102.0 dBm | -8.0 dB |  |
| [funchal-ga-0546](https://doi.org/10.17632/79vh7wnwhg.2) | 1.2 | +7.2 dB | marginal | worked | -104.0 dBm | -13.5 dB |  |
| [funchal-ga-1007](https://doi.org/10.17632/79vh7wnwhg.2) | 2.4 | +16.9 dB | reachable | failed |  |  |  |
| [funchal-gb-0535](https://doi.org/10.17632/79vh7wnwhg.2) | 1.2 | +2.5 dB | marginal | worked | -107.0 dBm | -12.5 dB |  |
| [funchal-gb-0601](https://doi.org/10.17632/79vh7wnwhg.2) | 0.5 | +38.1 dB | reachable | worked | -106.0 dBm | -7.0 dB |  |
| [funchal-gb-0698](https://doi.org/10.17632/79vh7wnwhg.2) | 0.9 | +14.8 dB | reachable | worked | -106.0 dBm | -11.0 dB |  |
| [funchal-gb-1022](https://doi.org/10.17632/79vh7wnwhg.2) | 2.2 | +52.3 dB | reachable | worked | -105.0 dBm | -11.0 dB |  |
| [funchal-gb-1198](https://doi.org/10.17632/79vh7wnwhg.2) | 1.6 | +20.2 dB | reachable | worked | -109.0 dBm | -14.0 dB |  |
| [funchal-gc-0004](https://doi.org/10.17632/79vh7wnwhg.2) | 1.0 | -1.9 dB | unreachable | failed |  |  |  |
| [funchal-gc-0047](https://doi.org/10.17632/79vh7wnwhg.2) | 0.7 | +60.2 dB | reachable | worked | -97.0 dBm | +6.5 dB |  |
| [funchal-gc-0116](https://doi.org/10.17632/79vh7wnwhg.2) | 1.9 | +18.2 dB | reachable | worked | -115.0 dBm | -12.5 dB |  |
| [funchal-gc-0189](https://doi.org/10.17632/79vh7wnwhg.2) | 1.4 | +9.8 dB | marginal | failed |  |  |  |
| [funchal-gc-0629](https://doi.org/10.17632/79vh7wnwhg.2) | 0.3 | +69.6 dB | reachable | worked | -89.5 dBm | +7.5 dB |  |
| [meshtastic-254km-hailstone-west-butte](https://meshtastic.discourse.group/t/practical-range-test-results/692/137) | 254.1 | +3.2 dB | marginal | worked |  |  | a.height_m, b.height_m |
| [new-zealand-altimarloch-manawatu](https://zl2vh.nz/assets/pdf/newsletter/0179_zl2vh_Newsletter_Mar_25.pdf#page=5) | 255.0 | -70.9 dB | unreachable | worked |  |  | a.lat, a.lon, a.height_m, b.lat, b.lon, b.height_m, radio.preset |
