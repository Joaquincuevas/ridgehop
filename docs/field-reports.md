# Field reports

**English** · [Español](field-reports.es.md) · [Português](field-reports.pt-BR.md)

A field report is one observed link between two points: where both antennas were, how high, which radio settings, and
whether packets got through. ridgehop compares its prediction for each report with what happened, so failed links
matter as much as successful ones.

Every report is one JSON file in [`data/field-reports/`](../data/field-reports/), checked against
[`schema.json`](../data/field-reports/schema.json).

## Add a report

1. Copy an existing file, for example
   [`meshtastic-254km-hailstone-west-butte.json`](../data/field-reports/meshtastic-254km-hailstone-west-butte.json),
   and rename it. The file name (without `.json`) must equal its `id`: lowercase letters, digits and dashes.
2. Fill in the fields below.
3. Run `uv run python scripts/validate_reports.py` and open a PR. CI runs the same check on every file.

`ridgehop evaluate data/field-reports` compares every report with ridgehop's prediction (it downloads terrain). The
[accuracy report](accuracy-report.md) is its output; a nightly workflow checks that it is current.

No git? Open a [field report issue](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml)
and a maintainer turns it into a file.

## Import a Meshtastic Range Test

For your own direct-link measurements, use one ESP32 [Range Test](https://meshtastic.org/docs/configuration/module/range-test/)
`rangetest.csv` per receiver, in recording order. Supply the actual preset and antenna heights in metres above ground
(`rx elevation` is altitude, not antenna height). Pick a unique campaign slug and a new directory:

```bash
uv run python scripts/rangetest_to_reports.py rangetest.csv --out reports --campaign hill-test \
  --preset meshtastic/US/LONG_FAST --sender-height 3 --rx-height 1.5
uv run python scripts/validate_reports.py reports
```

Each row joins the first link whose **sender and receiver** are each within `evaluate.SAME_SITE_M` (500 m) of that
link's first recorded positions. Otherwise it starts a new link. Missing `(0, 0)` fixes are skipped with a warning.
Each report counts received packets and gives median RSSI and SNR. For each `from` node, `seq 10` then `seq 12`
at the same stop count as three sent. A change of link starts a new count, even on return. Missing, repeated or
decreasing sequences within a visit leave `packets_sent` out of that report.

The log only shows successes. Add known failed links separately. Check the coordinates before sharing the JSON
files as `own-measurement`; they can reveal private locations.

## Fields

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Same as the file name. |
| `a`, `b` | yes | `lat`, `lon` in decimal degrees, `height_m` above the ground, optional `name`. |
| `radio.preset` | yes | A name from `ridgehop presets`. Other `radio` fields override the preset: `frequency_mhz`, `tx_power_dbm`, `antenna_gain_a_dbi`, `antenna_gain_b_dbi`, `cable_loss_db`, `sensitivity_dbm`. |
| `observed.worked` | yes | `true` if at least one packet was decoded over the direct link, with no relay in between. |
| `observed.*` | no | `direction` (`a_to_b`, `b_to_a`, `both`), `packets_sent`, `packets_received`, `rssi_dbm`, `snr_db`. |
| `source.url`, `source.license` | yes | Where the facts come from, and that page's license. |
| `source.archive_url`, `source.attribution` | no | An archived copy, and who to credit. |
| `date`, `campaign`, `estimated`, `notes` | no | See below. |

The validator also checks that `a` and `b` differ, that `packets_received ≤ packets_sent`, that `worked` agrees with
`packets_received`, that a failed link has no RSSI or SNR, that the preset exists, that the date is not in the future,
and that the same link is not reported twice (same endpoints, date and preset, with A→B and B→A counted as the same
link).

## Rules

- **Facts only.** Coordinates, heights, settings, result and readings. Do not copy text, photos or maps from the source;
  `notes` is for a short line in your own words.
- **Cite and license every report.** `source.license` is the SPDX id of the source's license (`CC-BY-4.0`, …),
  `not-stated` when the page gives none, or `own-measurement` for your own data, which is then published under this
  repository's license. `source.url` is required unless the data is your own measurement.
- **Say what you guessed.** If a value is not stated by the source (a height read from a photo, a position placed on a
  map), list it in `estimated`, for example `["a.height_m", "radio.tx_power_dbm"]`. Fields you leave out of `radio`
  take the preset value. A report with an estimated position (`a.lat`, `a.lon`, `b.lat` or `b.lon`) is listed in the
  accuracy report but does not count in its numbers until the position is confirmed.
- **One file per link.** Reports from the same campaign or network share a `campaign` slug.

## Sources in the dataset

| Campaign | Reports | License | How they were picked |
|---|---|---|---|
| Meshtastic range record, Alberta–Montana | 1 | not stated | The record listed in the Meshtastic range-test docs. Heights are estimated. |
| [Funchal, Madeira](https://doi.org/10.17632/79vh7wnwhg.2) (Azevedo and Mendonça, Universidade da Madeira) | 15 | CC BY 4.0 | [`scripts/import_funchal.py`](../scripts/import_funchal.py): per gateway, the uplink locations at the 10th, 30th, 50th, 70th and 90th distance percentile. |

The Funchal links use SF12 at 125 kHz, so they take the `lorawan/AU915/DR0` preset (same spreading factor and
bandwidth) with the campaign's frequency and 14 dBm power; ridgehop has no EU868 preset yet (#49). The reports are a
fixed sample of the campaign, converted to this format; each gateway link counts 8 packets, and RSSI and SNR are the
medians of the packets received.
