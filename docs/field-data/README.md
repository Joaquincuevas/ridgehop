# Field data

Real links, tried on the ground: two nodes, where they were, and whether they talked. This is what ridgehop's
predictions are checked against ([#25](https://github.com/Joaquincuevas/ridgehop/issues/25)), so one honest row is
worth more than a polished one.

Add one row per link to [`links.csv`](links.csv) and open the PR with the field report template
([how to pick a template](../../CONTRIBUTING.md#pr-templates)).
`tests/test_field_data.py` validates every row offline.

| Column | Required | Meaning |
|---|---|---|
| `id` | yes | Short unique name, e.g. `valparaiso-cerro-alegre-1` |
| `date` | yes | Day of the test, `YYYY-MM-DD` |
| `a_lat`, `a_lon`, `b_lat`, `b_lon` | yes | Antenna positions, decimal degrees |
| `a_height_m`, `b_height_m` | yes | Antenna height above the ground, metres |
| `preset` | yes | ridgehop preset name, e.g. `meshtastic/EU_868/LONG_FAST` |
| `tx_power_dbm`, `antenna_gain_dbi` | no | If different from the preset defaults |
| `outcome` | yes | `works`, `intermittent` or `no` |
| `snr_db`, `rssi_dbm` | no | As shown by the receiving device |
| `hardware` | no | Board and antenna, e.g. `Heltec V3, stock whip` |
| `source` | yes | `own` for your own test, otherwise a link (paper, dataset, post) |
| `license` | yes | `CC-BY-4.0` for your own data, otherwise the source's license |
| `contributor` | yes | Your GitHub handle, e.g. `@octocat` |
