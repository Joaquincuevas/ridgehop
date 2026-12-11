## Field report

<!-- Two (or more) real nodes, and whether they talked. Link the issue if there is one: Closes #N -->

Where and when: <!-- e.g. "Valparaíso harbour to Cerro Alegre, 2026-12-01" -->
Hardware and antennas: <!-- e.g. "Heltec V3, stock 2 dBi whip, 1.5 m above the ground" -->

## Checklist

- [ ] One row per link in `docs/field-data/links.csv`, columns as in [docs/field-data/README.md](../../docs/field-data/README.md)
- [ ] Positions are where the antennas were, with heights above the ground (not above sea level)
- [ ] `outcome` is what you saw (`works`, `intermittent` or `no`); SNR and RSSI only if your device showed them
- [ ] The data is yours, or `source` and `license` say where it comes from and allow reuse
- [ ] `uv run pytest -m "not network"` (`tests/test_field_data.py` validates the file)
- [ ] CHANGELOG `[Unreleased]` has a line with your handle
