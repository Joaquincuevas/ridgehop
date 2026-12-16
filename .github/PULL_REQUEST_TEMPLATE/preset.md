## Preset

<!-- Which preset or region does this add or fix? Link the issue: Closes #N -->

Preset name(s): `meshtastic/<REGION>/<MODEM_PRESET>` or `lorawan/<REGION>/<DR>`

| Value | Old | New | Source |
|---|---|---|---|
| e.g. `freq_start` | | | e.g. `[MT-FW-REGION]` |

## Checklist

- [ ] If this closes an issue: I claimed it and it was assigned to me before I started; if it is `first-timers-only`,
  this is my first contribution to ridgehop
- [ ] Every new or changed value in `src/ridgehop/presets.yaml` names its source (a tag from the header, or a new tag
      with a link, file and commit or version). Values without a source are marked `TODO`.
- [ ] `tests/test_radio.py` has a line for the new preset (frequency, power or sensitivity)
- [ ] `uv run ridgehop presets` lists it and `uv run ridgehop check ... --preset <name>` runs
- [ ] `uv run ruff check . && uv run ruff format --check . && uv run pytest -m "not network"`
- [ ] CHANGELOG `[Unreleased]` has a line with your handle
