# Contributing to ridgehop

**English** · [Português](CONTRIBUTING.pt-BR.md) · [हिन्दी](CONTRIBUTING.hi.md) · [简体中文](CONTRIBUTING.zh-CN.md)

Thanks for helping! ridgehop answers "will this LoRa link reach, and if not, where do I hop?" with real terrain and
a real propagation model. Code, docs, translations, presets and **field measurements** all count, and every kind of
contribution goes in the contributors table in the README.

## Your first contribution in 10 minutes

Never sent a pull request? Start here. Translation, docs and preset issues need nothing installed: you do everything
in the browser, and CI runs the checks for you.

1. **Pick an issue.** Open the
   [first-timers-only](https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only) list (only for people who
   have never contributed to ridgehop), or [good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue)
   if that list is empty. **Claim it before you start:** comment *"I'd like to take this"* and it is assigned to you.
   One first-timers-only issue per person, so there are some left for the next newcomer.
2. **Open the file in the browser.** Click the file named under "Files to touch", then the pencil icon (or press `.`
   for the web editor). GitHub forks the repository for you.
3. **Make the change** the issue describes. Keep commands, file names and links exactly as they are.
4. **Commit.** Click "Commit changes…" (on your fork GitHub may call it "Propose changes") and write a short
   [Conventional Commits](https://www.conventionalcommits.org/) message, e.g. `docs: translate CONTRIBUTING to
   French`. GitHub puts it on a new branch of your fork.
5. **Open the pull request.** GitHub offers it right after the commit. Write `Closes #N` (the issue number) in the
   description and submit. CI runs Ruff and the offline tests; if something fails, the log says what, and we help in
   the PR.

Issues that change Python code or tests are easier with a local setup: follow the next section.

## From zero to your first PR in 15 minutes

The commands below take **16 seconds** on a machine with nothing installed (measured from a clean clone with an empty
home directory: [run log](docs/launch/runs/2026-12-11-first-pr-walkthrough.txt), re-run it with
`scripts/first_pr_walkthrough.sh`). The rest of the 15 minutes is for you: reading the issue and making the change.
Downloads are about 350 MB the first time (Python and the dependencies), so a slow connection adds a few minutes.

| Step | What you do | Budget |
|---|---|---|
| 1 | Pick an issue and claim it | 3 min |
| 2 | Fork, clone, `uv sync` | 2 min |
| 3 | Run the offline tests | 1 min |
| 4 | Make the change and run the checks | 7 min |
| 5 | Push and open the PR | 2 min |

1. **Pick an issue.** Browse [good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue).
   Each one lists the files to touch, acceptance criteria, a hint and an estimated time. **Claim it before you start:**
   comment *"I'd like to take this"* and it's yours. A bot assigns it right away, so no need to wait for a maintainer.
2. **Get a dev environment.** Pick one:
   - **Codespaces / devcontainer (nothing to install):**
     [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/ridgehop?quickstart=1)
     The container installs [uv](https://docs.astral.sh/uv/) and the dependencies, then runs the offline tests.
   - **Local:** fork the repo on GitHub (or `gh repo fork Joaquincuevas/ridgehop --clone`), then
     ```bash
     curl -LsSf https://astral.sh/uv/install.sh | sh                # skip if you already have uv
     git clone https://github.com/<you>/ridgehop && cd ridgehop     # your fork
     uv sync                                                         # also downloads Python if you need it
     ```
     Optional: to run Ruff before each commit, install the pre-commit hooks:

     ```bash
     uvx pre-commit install
     ```

3. **Run the tests: one command.**
   ```bash
   uv run pytest -m "not network"   # ~6 s, no downloads
   uv run pytest                    # everything; the first run downloads ~80 MB of terrain to ~/.cache/ridgehop
   ```
4. **Make the change** on a branch (`git switch -c fix/short-name`), add or adjust a test, then run what CI runs:
   ```bash
   uv run ruff check . && uv run ruff format --check . && uv run pytest -m "not network"
   uv run python scripts/smoke_stdio.py   # if a tool's inputs/outputs changed: runs the real MCP server over stdio
   ```
   `uv run ruff format .` fixes the formatting for you.
5. **Open the PR.** `git push -u origin fix/short-name`, then open the PR against `main`. Use
   [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`) and write
   `Closes #N` in the description. CI runs ruff, pytest on Python 3.10–3.13 and the stdio smoke test. You'll get a
   review within 48 hours.

Stuck? Ask in the issue or in [Discussions → Q&A](https://github.com/Joaquincuevas/ridgehop/discussions/categories/q-a).
Questions are contributions too.

## Contribute in Rust

Python-only contributors do not need Rust, and Rust-only contributors do not need Python. The Rust workspace lives in
`rust/` (`ridgehop-core`, pure Rust, no runtime dependencies, `#![forbid(unsafe_code)]`) and is tested against shared
JSON vectors in `tests/vectors/`.

1. **Install Rust** via [rustup](https://rustup.rs/) (stable toolchain with `rustfmt` and `clippy`).
2. **Run the checks:**
   ```bash
   cd rust && cargo fmt --check && cargo clippy --all-targets -- -D warnings && cargo test
   ```
3. **Finish a stub:** open the module listed in the issue (`rust/core/src/{geo,link,radio,repeater}.rs`), replace the
   `todo!()` body with your implementation (matching the Python function named in the doc comment), remove the
   `#[ignore = "not implemented yet"]` attribute from its vector test in the same file, and run `cargo test`.

## Architecture in one page

```
MCP client (Claude, Cursor, …)
        │ JSON-RPC over stdio
        ▼
cli.py ──── subcommands (check, repeater, coverage, profile, presets, mesh); no command → MCP server
server.py ── 6 tools: elevation_profile · link_check · suggest_repeater · coverage · mesh_check · list_presets
   │           (pydantic-validated inputs; ValueError → readable ToolError)
   ├── link.py       link_check(): profile → ITM loss → margin → verdict; geometry(): line of sight + Fresnel
   ├── repeater.py   suggest_repeater(): grid of high points around A–B, 1 repeater or a chain (widest-path search)
   ├── coverage.py   coverage(): radial ITM sweep → margin grid → GeoJSON bands + optional PNG (stdlib zlib)
   ├── mesh.py       mesh_check(): every pair of nodes → groups (union-find) → repeaters between groups
   └── export.py     KML and Meshtastic Site Planner links
            │
            ├── radio.py + presets.yaml   preset name + overrides → frequency, TX power, gains, sensitivity
            ├── terrain.py                Copernicus GLO-30 tiles from AWS (cached in ~/.cache/ridgehop), bilinear
            │                             sampling, great-circle profiles
            └── itm.py                    Longley-Rice / ITM point-to-point (itmlogic), with SPLAT!'s conventions
```

- **Everything is a pure function of (terrain, radio, geometry).** No global state besides the tile cache, so most
  features can be tested with a synthetic profile and no network (see `tests/test_link.py` and the `flat_terrain`
  fixture in `tests/test_coverage.py`).
- **Presets are data.** Adding a region or modem preset means editing `presets.yaml`, citing the source, and adding a
  line to `tests/test_radio.py`.
- **The model is validated, not assumed.** `tests/reference/` compiles SPLAT! (the Meshtastic Site Planner engine) and
  NTIA's reference ITM locally and stores their results; `tests/test_itm.py` and `tests/test_accuracy.py` keep
  ridgehop within tolerance of both. See [docs/accuracy.md](docs/accuracy.md).
- **Tool outputs are read by an agent.** Keep them compact and put big data (GeoJSON, PNG) in files.

| You want to… | Start in |
|---|---|
| add a region / modem / LoRaWAN data rate | `src/ridgehop/presets.yaml`, `tests/test_radio.py` |
| change what a tool returns or accepts | `src/ridgehop/server.py` + the module it calls, `scripts/smoke_stdio.py` |
| improve repeater search | `src/ridgehop/repeater.py`, `tests/test_repeater.py` |
| new output format (KML, Site Planner link…) | `src/ridgehop/coverage.py` / `link.py` |
| terrain sources or caching | `src/ridgehop/terrain.py`, `tests/test_terrain.py` |
| the web map in the browser | `docs/site/playground/` (`app.js`, `core.js`), `src/ridgehop/webmap.py`; run `scripts/build_web_map.sh`, then `mkdocs serve` (see `.github/workflows/pages.yml`); tests: `tests/test_webmap.py`, `node --test tests/js/*.test.mjs` |
| docs, translations, examples | `README*.md`, `docs/` |
| atlas case / field report | `docs/atlas/cases.yaml`, `data/field-reports/` |

## Not a coder? Very welcome

- **Field reports.** Two nodes, known positions and antenna heights, and whether they talk (SNR/RSSI if you have it).
  Open a [field report issue](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml) or add a
  JSON file as described in [docs/field-reports.md](docs/field-reports.md). This is the most valuable thing for
  calibrating ridgehop.
- **Translations.** Spanish and Brazilian Portuguese READMEs exist; open
  [translation issues](https://github.com/Joaquincuevas/ridgehop/labels/translation) cover CONTRIBUTING, the field
  report guide and more languages. No issue for your language? Use the
  [translation form](https://github.com/Joaquincuevas/ridgehop/issues/new?template=translation.yml).
- **Preset checks.** Is your region right? Every value in `presets.yaml` cites a source you can verify.

### PR templates

The default template fits code changes. For the four kinds below, open the PR from GitHub's compare page and add
`&template=<file>` to its URL, e.g.
`https://github.com/Joaquincuevas/ridgehop/compare/main...you:your-branch?expand=1&template=preset.md`.

| Your PR | Template | Label |
|---|---|---|
| a region or modem preset | [`preset.md`](.github/PULL_REQUEST_TEMPLATE/preset.md) | `region-preset` |
| an atlas case | [`atlas-case.md`](.github/PULL_REQUEST_TEMPLATE/atlas-case.md) | `atlas-case` |
| a field report | [`field-report.md`](.github/PULL_REQUEST_TEMPLATE/field-report.md) | `field-data` |
| a translation | [`translation.md`](.github/PULL_REQUEST_TEMPLATE/translation.md) | `translation` |

## Ground rules

- **Cite your sources.** Every radio value in `presets.yaml` names where it comes from. If you can't find a source, mark
  it `TODO` instead of guessing.
- **Don't break the model validation.** If you touch `itm.py`, regenerate the references with
  `uv run python tests/reference/make_reference.py` (needs git and a C++ compiler) and explain any change.
- Tests that download terrain are marked `@pytest.mark.network`.
- **Never write to stdout** from library code: the MCP server talks JSON-RPC over stdio. Log to stderr.
- **No GPL code in the package.** SPLAT! is only compiled locally by the reference script.
- **Claim an issue before you work on it.** Comment "I'd like to take this" (or `/claim`) on a free issue and it is
  assigned to you right away. Don't start on an issue that isn't assigned to you: if someone already has it, pick
  another one or ask on the issue. A claim with no activity for 14 days (no comment, no linked PR) is released so
  someone else can take it; you can claim it again any time. An open PR that references the issue keeps the claim.
  See `scripts/claims.py`.
- **AI tools are fine, with disclosure.** If an AI tool wrote a meaningful part of your PR, say so in the
  description. You need to understand every line and have run the tests yourself: reviewers will ask. PRs with
  unrelated changes, invented sources or APIs, or tests that only check mocks are closed with a short note.
- **first-timers-only issues are only for first-time contributors.** If you have already contributed to ridgehop (a
  merged PR, or a row in the contributors table), please leave them for newcomers and take a good first issue or any
  other issue instead. The claims bot checks for merged PRs and will not assign a `first-timers-only` issue if you
  already have one.

## Recognition

Every contribution gets you a row in the [contributors table](README.md#contributors) via
[all-contributors](https://allcontributors.org): code, docs, data, translations, and also ideas and bug reports that
shaped an issue or a fix, even without a PR. The CHANGELOG names the author of every change and each release lists
everyone who helped. `tests/test_contributors.py` checks that everyone named in the CHANGELOG has a row in the three
READMEs.

By participating you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).
