## Atlas case

<!-- One real place, one question. Link the issue: Closes #N -->

Place and question: <!-- e.g. "Can two hilltops 40 km apart talk on LONG_FAST?" -->

## Checklist

- [ ] New file `docs/atlas/<slug>.md` following [docs/atlas/README.md](../../docs/atlas/README.md)
- [ ] The exact command is in the case, and its full output is saved in `docs/atlas/runs/<slug>.json`
- [ ] Every number in the case appears in that output (no rounding beyond one decimal, no numbers from memory)
- [ ] The case is linked from the table in `docs/atlas/README.md`
- [ ] `uv run pytest -m "not network"` (`tests/test_atlas.py` checks the links)
- [ ] CHANGELOG `[Unreleased]` has a line with your handle
