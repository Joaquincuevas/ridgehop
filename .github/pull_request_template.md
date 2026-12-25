<!-- Preset, atlas case, field report or translation? There is a template for each: CONTRIBUTING.md#pr-templates -->

## What and why

<!-- What does this change and why? Link the issue: Closes #N -->

## How it was checked

- [ ] If this closes an issue: I claimed it and it was assigned to me before I started; if it is `first-timers-only`,
  this is my first contribution to ridgehop
- [ ] `uv run pytest` (or `-m "not network"` and CI for the rest)
- [ ] `uv run ruff check . && uv run ruff format --check .`
- [ ] `uv run python scripts/smoke_stdio.py` if a tool's inputs or outputs changed
- [ ] New or changed preset values cite their source in `presets.yaml`
- [ ] If `itm.py` changed: reference regenerated (`tests/reference/make_reference.py`) and differences explained

## How did you find ridgehop? (optional)

<!-- GitHub issue search, up-for-grabs, Reddit, Instagram, a friend, an AI agent picked it, another project... One line is enough. -->
