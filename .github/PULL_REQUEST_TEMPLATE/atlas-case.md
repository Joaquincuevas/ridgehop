## Atlas case

<!-- One real link, one question. Link the issue: Closes #N -->

Link and question: <!-- e.g. "Do two nodes 12 km apart in Santiago talk directly?" -->

## Checklist

- [ ] If this closes an issue: I claimed it and it was assigned to me before I started; if it is `first-timers-only`,
  this is my first contribution to ridgehop
- [ ] One new entry in `docs/atlas/cases.yaml`, with the fields described at the top of that file
- [ ] `source` (and `source_url` if there is one) says where the coordinates come from
- [ ] `reality` is only set if someone tried the link on the ground (`worked` or `failed`); otherwise `untested`
- [ ] `uv run python scripts/build_atlas.py` ran, and its saved run under `docs/launch/runs/atlas/` is in the PR
- [ ] `uv run ruff check . && uv run ruff format --check . && uv run pytest -m "not network"`
- [ ] CHANGELOG `[Unreleased]` has a line with your handle
