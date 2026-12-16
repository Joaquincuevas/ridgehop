## Field report

<!-- Two real nodes, and whether they talked. Link the issue if there is one: Closes #N -->

Where and when: <!-- e.g. "Valparaíso harbour to Cerro Alegre, 2026-12-01" -->
Hardware and antennas: <!-- e.g. "Heltec V3, stock 2 dBi whip, 1.5 m above the ground" -->

## Checklist

- [ ] If this closes an issue: I claimed it and it was assigned to me before I started; if it is `first-timers-only`,
  this is my first contribution to ridgehop
- [ ] One JSON file per link in `data/field-reports/`, named after its `id`, as described in `docs/field-reports.md`
- [ ] Heights are above the ground (not above sea level); every value you guessed is listed in `estimated`
- [ ] `observed.worked` is what you saw; RSSI and SNR only if your device showed them
- [ ] `source.license` is `own-measurement` for your own data, otherwise the source's license
- [ ] `uv run python scripts/validate_reports.py` and `uv run pytest -m "not network"`
- [ ] CHANGELOG `[Unreleased]` has a line with your handle
