# Changelog

All notable changes are listed here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[SemVer](https://semver.org/). Every release names the people who contributed to it.

## [Unreleased]

### Added

- WebAssembly (`wasm32-unknown-unknown`) build of `ridgehop-core::itm` (`rust/wasm/`, 54 KB raw / 23 KB gzipped, zero
  new crates) for the browser web map (`docs/site/playground/wasm.js` + `sys.modules["ridgehop_native"]` bridge in
  `app.js`). `scripts/build_web_map.sh` builds it into `docs/site/playground/wasm/` when Rust is present and falls back
  silently to Python `itmlogic` when absent, blocked or unsupported; cuts 10 km browser coverage around Cerro San
  Cristóbal from 4.86 s to 0.23 s (22.84 s to 1.00 s at 4× CPU throttle) with identical results.
- Pure-Rust point-to-point ITM port (`rust/core/src/itm/`, `path_loss` and `path_loss_radial`, derived from
  `itmlogic`) and optional PyO3 `cp310-abi3` accelerator (`rust/python/`, module `ridgehop_native`). `itm.py`,
  `coverage.py` and `webmap.CoverageSweep` use it automatically when importable (`RIDGEHOP_NATIVE=0` disables it)
  while keeping the pure-Python wheel and `itmlogic` fallback unchanged; see `docs/decisions.md` D12,
  `scripts/compare_itm_native.py` and the `rust-native` CI job.
- Rust workspace in `rust/` (`ridgehop-core`, pure Rust, `#![forbid(unsafe_code)]`) with `geo::distance_m`,
  documented contributor stubs and shared Python/Rust test vectors in `tests/vectors/` (`scripts/make_vectors.py`,
  `tests/test_vectors.py`), plus a `rust` CI job and a "Contribute in Rust" section in `CONTRIBUTING.md`.
- Guide *"Meshtastic range calculator: how it works and what it ignores"*
  (`docs/site/posts/meshtastic-range-calculator.md`): the link budget line by line on one example, why the terrain
  decides, and what the model cannot see, with the runs saved in
  `docs/launch/runs/article-meshtastic-range-calculator.json`.
- `ridgehop check --geojson FILE`: the link and its main obstruction as GeoJSON, to open in QGIS or geojson.io (#367,
  @Smaran1202).
- Rust core: `geo::bearing_deg`, the initial great-circle bearing from A to B, matching the Python version on the shared
  test vectors (#392, @CODEwthJit).
- Brazilian Portuguese translation of the field-reports guide (`docs/field-reports.pt-BR.md`, #172, @MarcoBraanco).

### Contributors
@CODEwthJit, @MarcoBraanco, @Smaran1202

## [0.3.0] - 2026-12-27

- Check a link in your browser at [ridgehop.org/playground/](https://ridgehop.org/playground/), find a spot for a third
  radio, or see how far one radio reaches, with nothing to install.
- Plan your mesh: `ridgehop mesh --plan` suggests where to add the next nodes and names the nodes and links it cannot
  lose.
- See where your whole mesh reaches on one map with `ridgehop mesh --coverage`, and how tall a mast needs to be with
  `ridgehop check --min-height`.
- Open every result as an HTML map, KML/KMZ, GeoJSON, SVG or SPLAT! file, and work in the field without a connection
  (`ridgehop tiles fetch`, `--offline`).
- See how close the predictions come to real links with `ridgehop evaluate` and the accuracy report.
- More presets (LoRaWAN EU868, US915, KR920, IN865, AS923), Maidenhead locators, and an HTTP transport for the MCP
  server.

### Added

**Web map**

- Web map at [ridgehop.org/playground/](https://ridgehop.org/playground/): click two points (or type them), pick a
  preset and heights, and get the verdict, margin, main obstruction and terrain profile with ridgehop's own model
  running in the browser (Pyodide). Every check is a share link (`#a=LAT,LON&b=LAT,LON&preset=NAME&ha=M&hb=M`).
  Terrain comes from AWS Terrain Tiles, not GLO-30; see `docs/decisions.md` D7 (#229, #230, #233, #234, #237).
- Web map: an example link to try, height suggestions, and your last eight checks kept in the browser so you can come
  back to them. Nothing is sent anywhere.
- Web map: **Find a spot** searches where a third radio connects A and B, with the same search and model as
  `ridgehop repeater` running in the browser. It lists up to five spots with the margin of each hop, says how many of
  the points 40 m around each one also connect, and has its own share link (`&spot=M`, the third radio's antenna height,
  2 m by default). See `docs/decisions.md` D8.
- Web map: **Go to a place** moves the map to a town, a hill or a `lat, lon`, so you no longer have to pan the world to
  find your ridge. Names are looked up in OpenStreetMap (Nominatim) only when you press Search; the request carries the
  name and nothing about the map, A or B, and anything that looks like coordinates is never sent. See
  `docs/decisions.md` D9.
- Web map: **See how far A reaches** colours the map where another radio would connect with A, with no second point. It
  is the sweep of `ridgehop coverage` running in the browser, up to 30 km; the colours show while it works, a click on
  them places B, and it has its own share link (`&cover=KM`). See `docs/decisions.md` D10.
- CI runs the web map in a real browser (`scripts/smoke_web_map.py`): type a link, check it, come back to it.
- `terrain.elevation_source()`: run any part of ridgehop on terrain you provide instead of GLO-30.
- `terrain.sample_points()`: the points `terrain.profile()` samples, so other elevation sources can use the same spacing.
- Web map: optional **Relief** hillshade overlay drawn in the browser from the Terrarium terrain tiles, off by default,
  with terrain source attribution shown while on (#317).
- The web map can show OpenTopoMap instead of OpenStreetMap, to see ridges and valleys while you place A and B
  (#316, @Kartikey22196).

**Brand**

- New ridgehop logo (a ridge with a link hopping over it) as SVG and PNG in `docs/site/assets/brand/`: mark, mark + wordmark, light and dark variants, app icon and favicons. Used in the READMEs, the docs site header, favicon and landing page, the HTML map viewer, the repository social preview, the Open Graph cards, the MCP bundle icon and the demo video. Guide in `docs/brand.md`.

**Planning and radio**

- Vectorized tile grouping in `terrain.elevation`, batched `terrain.profiles_batch`, and a compact symmetric LRU profile cache in `mesh_check`, with measured 50/200/500-node benchmarks in `docs/launch/runs/mesh-scale-benchmark.json`.
- Offline field workflow and tile cache management: `ridgehop tiles fetch --around LAT,LON --radius KM`,
  `ridgehop tiles list`, `ridgehop tiles clear [--older-than DAYS]`, and `--offline` / `RIDGEHOP_OFFLINE=1`.
- Visibility-aware candidate scoring for repeater and relay-chain search, plus brute-force quality benchmarks in `docs/launch/runs/repeater-chain-benchmark.json` (#18).
- Per-site antenna heights via `suggest_repeater(..., candidates=[{lat, lon, height_m?, name?}])` (#15).
- Experimental, off-by-default terminal clutter loss (`link_check(..., clutter=True)` / `ridgehop check --clutter`) backed by ESA WorldCover 10 m v200 (CC BY 4.0) (#16).
- `link_check` warns when the main obstruction is within 100 m of A or B and blocks the line or the first Fresnel zone, a sign of misplaced coordinates or a low antenna (#28, @ktwu1997).
- Next-node mesh planning via `ridgehop mesh --plan --max-new N --explain` and `mesh_check(plan_new=..., explain=...)`, ranking candidate sites by connected nodes and new covered area with reproducible justifications.
- `mesh_check` reports the single points of failure: `critical_nodes` and `critical_links` whose loss splits the mesh, named
  in the summary, flagged `critical` in the GeoJSON and listed by `ridgehop mesh` (#247, @lumen482).
- `ridgehop presets --details`: frequency, SF, bandwidth, TX power and sensitivity per preset (#91, @maoji-y).
- `ridgehop presets --search TEXT`: only the presets whose name contains the text, ignoring case; works with `--region`
  and `--details` (#345, @deepankarokade).
- `list_presets` MCP tool to discover preset names (#90, @ktwu1997).
- `link_check` accepts `cable_loss_db` and `sensitivity_dbm` overrides (#89, @ktwu1997).
- CLI points accept 4-, 6- and 8-character Maidenhead locators and use the centre of the square (#293, @KangW1201).
- `ridgehop profile --csv FILE`: one row per terrain sample with distance, coordinates and elevation (#333, @VENKATESH7569).
- `ridgehop profile --units imperial`: distance in miles and elevations in feet in the text output; `--json` and `--csv`
  stay metric (#375, @RohaibRazzaq).
- `ridgehop check --help` ends with a full example command (#291, @anaydev29).
- `--no-color` flag on every CLI subcommand (#88, @ktwu1997).
- `mesh` accepts `latitude`, `longitude` and `lng` as coordinate aliases in CSV and JSON (#87, @TheNinoDev).
- LoRaWAN EU868 presets, DR0–DR6 (#49, @ktwu1997).
- LoRaWAN US915 presets, uplink DR0–DR4 (#86, @mir-ashiq).
- LoRaWAN KR920 presets, DR0–DR5 (#113, @ktwu1997).
- LoRaWAN IN865 presets, DR0–DR5 (#112, @ktwu1997).
- LoRaWAN AS923 presets for groups 1–4 (`AS923_1`…`AS923_4`), DR0–DR5 (#51, @ktwu1997).
- `mesh_check` returns a `site_planner_url` for every node (its preset and height, range out to its farthest
  neighbour), and `ridgehop mesh --site-planner-url` prints one link per node (#82, @ktwu1997).
- `ridgehop mesh --port/--host` without `--preset` uses the device's own LoRa region and modem preset (`Config.LoRaConfig` in Meshtastic's `config.proto`), falling back to the default preset with a warning when `use_preset` is off, the region is unset or ridgehop has no preset for the combination (#84, @ktwu1997).
- A country code works as a Meshtastic region (`meshtastic/CL/LONG_FAST` resolves to `meshtastic/ANZ/LONG_FAST`), from Meshtastic's region-by-country table (#34, @ktwu1997).
- `ridgehop check --min-height {a,b,both}` (up to `--max-height`, default 30 m) and `link.find_min_height()` to find the
  lowest antenna height that makes a link reachable or marginal on the already sampled terrain profile (#307).
- `ridgehop mesh --coverage` (`--coverage-radius KM`, default 10): one map with the combined coverage of the nodes and
  the best node for each area, in the text and JSON output and in `--html`, `--geojson` and `--kml` (#65).
- `ridgehop check --oneline`: one line per link with the verdict, margin, distance and both points, for scripts and
  logs (#354, @saftman).

**Maps, server and install**

- `ridgehop coverage --kmz FILE`: one Google Earth file with the coverage image draped on the terrain
  (`GroundOverlay`) and the clickable coverage bands (#256, @YJuDeAd).
- `plan_network` MCP prompt: paste a list of sites and it asks the model to run `mesh_check` with `plan_new=3` and explain
  failing links, groups, isolated nodes and suggested new nodes (#257, @aetsr).
- `link_check(..., svg=True)` writes an SVG terrain profile chart (terrain with Earth bulge, line of sight, 60 % of the first Fresnel zone, main obstruction, axes in km and m) next to the coverage outputs and returns `svg_path`; standard library only (#63, @ktwu1997).
- `ridgehop check --kml FILE`: the A→B link styled by verdict, plus a point on the path at the main obstruction (distance from A, metres above the line) (#81, @ktwu1997).
- `ridgehop repeater --geojson FILE`: the endpoints, the candidate sites and the hops of the best one, plus the relay
  chain if there is one, to open in QGIS or geojson.io (#335, @KangW1201).
- `ridgehop check --units imperial` shows distances in miles and heights in feet in the text output; `--json` stays
  metric (#294, @maxlongartist).
- `ridgehop check --qth DIR` writes `A.qth` and `B.qth` site files for SPLAT! (#295, @zigma51).
- `ridgehop check --gpx FILE`: both ends of the link as GPX 1.1 waypoints, with their ground elevation, to carry on a
  phone or a handheld GPS (#346, @Onkar-stac).
- Custom coverage margin bands via `coverage(..., bands_db=[20, 10, 0, -10])`, and a legend in the coverage PNG; the default bands stay reachable (≥10 dB) and marginal (0–10 dB) (#44, @ktwu1997).
- Aligned MCP registry metadata across `server.json` (PyPI `uvx`, `RIDGEHOP_CACHE`, `RIDGEHOP_OFFLINE`),
  `smithery.yaml`, and `glama.json`, plus directory and awesome-MCP entries in `docs/registries.md`.
- Stable top-level Python library API (`import ridgehop`: `check_link`, `suggest_repeater`, `coverage_map`, `check_mesh`),
  auto-generated API reference (`mkdocstrings`), and 3 Colab-ready notebooks in `notebooks/`.
- Streamable HTTP MCP transport via `ridgehop --transport http --port N` (and `--http` shorthand), bound to `127.0.0.1` by default (#46).
- Multi-arch Docker image workflow publishing to GHCR on `v*` tags, with Docker stdio and HTTP run instructions (#61).
- MCPB bundle manifest (`manifest.json`) and builder (`scripts/build_mcpb.py`) for one-click Claude Desktop install.
- The PyPI page now lists classifiers (Python 3.10–3.13, MIT, Ham Radio, GIS, console), keywords and project links
  (Homepage, Documentation, Repository, Issues, Changelog) from `pyproject.toml` (#305, @Prabhhx07).
- Verified multi-client Install guide (`docs/site/install.md`) for Claude Desktop, Claude Code, Cursor, VS Code, Cline, Zed, Gemini CLI, and Codex CLI, plus one-click install buttons in READMEs (#55).
- Self-contained interactive HTML map viewer (`--html FILE` on `check`, `repeater`, `coverage` and `mesh`; `html_path` returned by MCP tools) with vendored Leaflet (BSD-2), elevation/Fresnel profile, dark mode, configurable `RIDGEHOP_TILES`, and Meshtastic Site Planner link (#48).
- HTML maps show a note when the basemap does not load (after 3 failed tile requests) and point to `RIDGEHOP_TILES`
  (#318, @KangW1201).
- Optional `screenshots` extra (`playwright`, Apache-2.0) and `scripts/capture_maps.py` for reproducible map captures.
- Three interactive example maps in `docs/site/maps/` linked from the READMEs.

**Field data and accuracy**

- New Zealand field report for the 254 km direct Altimarloch–Manawatu Meshtastic link (#135, @priyanshiranawat15).
- Field-report validator: reject a `date` in the future (#174, @lumen482).
- Offline property tests (`tests/test_properties.py`) covering link reciprocity/symmetry and antenna-height monotonicity, plus regression pins against the `docs/accuracy.md` results table (`tests/test_accuracy.py`).
- Field reports: one JSON file per observed link in `data/field-reports/`, a schema, `scripts/validate_reports.py`
  (run in CI), a field report issue form and a guide in `docs/field-reports.md` (#39).
- `ridgehop evaluate`: predicted vs observed over the field reports, with a confusion matrix per margin threshold,
  95% Wilson intervals, calibration by margin and RSSI error; `--report` writes the Markdown accuracy report and `--png`
  a calibration chart (#25).
- 15 field reports from the Funchal LoRa measurement campaign (Universidade da Madeira, CC BY 4.0), 12 worked and
  3 failed, picked by distance percentile with `scripts/import_funchal.py` (#39).
- Accuracy report in `docs/accuracy-report.md` (preliminary, 16 reports from 2 independent sites), regenerated on real
  terrain by a nightly and manual workflow; the README links it (#25).
- The accuracy report compares predicted and measured SNR: rows carry `predicted_snr_db`, the summary has
  `snr_residual_db` and the Markdown report an SNR section; the noise floor moved to `radio.noise_floor_dbm()` (#251, @YJuDeAd).
- GLO-30 vs SRTM terrain-source comparison in `docs/accuracy.md`, with a reproducible script (#144, @flaviomartil).
- Field-report validator rejects the same link reported twice, including swapped endpoints (#175, @flaviomartil).
- `scripts/rangetest_to_reports.py` turns a Meshtastic Range Test CSV into validated field reports: median RSSI and SNR
  per link, packets sent from sequence numbers per visit (#252, @exitliqllm).

**Site and docs**

- Landing page at the site root (`docs/site/overrides/home.html`, `home.css`, `home.js`), always dark: a short terminal boot screen, a point-cloud terrain that draws the blocked link and the hop over a peak (hold to raise it), giant staggered type, scrambled mono labels, a copyable one-command try for the terminal or an AI agent, the animated terrain profile, the demo, six things ridgehop answers, live stars, forks and contributors, and how to contribute. Motion is off under `prefers-reduced-motion`; the rest of the site now opens in dark mode with a toggle to light.
- CLI reference page on the docs site, generated from argparse by `scripts/gen_cli_reference.py`, with a test that
  fails when it is out of date (#296, @KangW1201).
- Spanish translation of the accuracy page (`docs/accuracy.es.md`, #115, @aetsr).
- Spanish translation of the field-reports guide (`docs/field-reports.es.md`, #163, @gardemia-desing).
- Reproducible link atlas generator (`scripts/build_atlas.py`, `docs/atlas/cases.yaml`) with PNG profiles, GeoJSON exports, en/es/pt-BR indices, and automatic GitHub Pages builds.
- 18 cited link-atlas cases across CL, US, EU, ANZ, BR, and IN (including the three Meshtastic ground range records) with measured JSON runs in `docs/launch/runs/atlas/`.
- Per-page Open Graph social cards (1200×630), canonical/Twitter meta tags, `robots.txt` sitemap pointer, and a Portuguese site landing page (`docs/site/pt-BR/index.md`).
- Bilingual guide "ITM in 10 minutes" / "ITM en 10 minutos" with measured runs in `docs/launch/runs/article-itm-10-minutes.json`.
- Bilingual guide *"Why the highest hill is not the best repeater site"* (`docs/site/posts/why-highest-hill-is-not-best-repeater.md` and `docs/site/es/posts/por-que-el-cerro-mas-alto-no-es-el-mejor-repetidor.md`) backed by measured Copernicus GLO-30 runs in `docs/launch/runs/article-highest-hill.json`.
- Bilingual guide *"LoRa range myths vs terrain"* (`docs/site/posts/lora-range-myths-vs-terrain.md` and `docs/site/es/posts/mitos-alcance-lora-vs-terreno.md`) backed by measured Copernicus GLO-30 runs in `docs/launch/runs/article-lora-range-myths.json`.
- Guide *"Where to put a Meshtastic or MeshCore repeater"* (`docs/site/posts/where-to-put-a-repeater.md`) for people who install radios: hills, flat land, roofs and how to test a spot, with every margin saved in `docs/launch/runs/article-where-to-put-a-repeater.json`.
- Guide *"Why is my Meshtastic range so short?"* (`docs/site/posts/why-is-my-meshtastic-range-so-short.md`): what walls, antenna height, power and hills cost in km, and what to fix first, with the runs saved in `docs/launch/runs/article-why-is-my-range-so-short.json`.

**Contributors and repo**

- Reproducible 1280×640 repository social preview image (`docs/assets/social-preview.png` via `scripts/build_repo_social.py`) and "Add your region" issue form (`.github/ISSUE_TEMPLATE/add_region.yml`) pointing to `docs/atlas/cases.yaml`.
- The bug report form asks for the `ridgehop --version` output (#145, @sharvilshimpi27-gif).
- `CITATION.cff` (CFF 1.2.0), so GitHub shows "Cite this repository" (#40, @ktwu1997).
- Hindi translation of CONTRIBUTING (`CONTRIBUTING.hi.md`), linked from a language line at the top of
  `CONTRIBUTING.md` (#171, @pkray2012).
- Simplified Chinese translation of CONTRIBUTING (`CONTRIBUTING.zh-CN.md`), linked from a language line at the top of
  `CONTRIBUTING.md` (#170, @FuzzyLogic112).
- Brazilian Portuguese translation of CONTRIBUTING (`CONTRIBUTING.pt-BR.md`), linked from the English guide and the
  Portuguese README (#114, @priyanshiranawat15).
- CONTRIBUTING: zero to first PR in 15 minutes, with a step budget and `scripts/first_pr_walkthrough.sh`, which
  times the commands from a clean clone (16 s measured, [run log](docs/launch/runs/2026-12-11-first-pr-walkthrough.txt)).
- PR templates for presets, atlas cases, field reports and translations, listed in CONTRIBUTING with the label each
  one gets.
- Claims workflow: "I'd like to take this" assigns a free issue; claims with no activity for 14 days are released.
  The welcome message for first issues and PRs now points to CONTRIBUTING. Uses only `GITHUB_TOKEN`.
- Contributors table: @suirindo (ideas: the Madeira measurement campaign for calibration, #25) and @upasanaraut07
  (bug: claims were not assigned automatically, #61). A test checks that everyone named here has a row in the three
  READMEs and that the badge count matches.
- Weekly report in a pinned issue, updated every Monday by `.github/workflows/weekly-report.yml` with only
  `GITHUB_TOKEN`: `scripts/weekly_report.sh` now also lists open PRs, time to first review, unanswered issues (bot
  replies don't count) and good first issues missing a section.
- First-timers onboarding: a `first-timers-only` label for people with no merged PR yet, "Your first contribution in
  10 minutes" in CONTRIBUTING (browser only, nothing to install), issue forms for presets and translations, and
  first-timers-only and GitHub contributors badges in the three READMEs. The welcome message links the walkthrough.
- Tests for the KML export and the Meshtastic Site Planner links: geometries, escaped names, watts and range limits
  (#166, @jeremyjpj0916).
- A test checks that each README's language switcher links the other translations (#177, @amirplop).
- A test checks that `ridgehop mesh` with no nodes file, `--port` or `--host` exits with code 3, prints nothing
  on stdout and says what to give on stderr (#200, @atom2558).
- Tests check that `scripts/validate_reports.py` exits 0 on the shipped reports, exits 1 with the field path on an
  invalid report, and adds up the counts in its summary line across several paths (#167, @kristianalbertyn-svg).
- Tests check that `terrain.profiles_batch` rejects a link whose two ends are the same point and that `terrain.profile`
  rejects `samples` outside 3–10000 (#195, @SHANNWD).
- A test checks that `terrain.clear_cache` rejects a negative, NaN or infinite `older_than_days` and leaves the cached
  tiles untouched (#196, @RamiNoodle733).
- Tests check that `terrain.elevation` returns an empty array for empty input, rejects coordinates past ±90/±180
  before reading any tile, and accepts the exact bounds (#194, @lumen482).
- Tests check that `reports.files` rejects a missing path, accepts a single report, and lists only the reports in a
  directory in sorted order (#199, @k48561276-a11y).
- Tests check that `mesh.normalize` rejects coordinates past ±90/±180, names the bad node by its number, and rejects
  duplicate node names (#193, @mrorobot).
- Tests for the land-cover tiles of the clutter model: a downloaded tile is reused, a tile that does not exist is
  remembered, other HTTP errors are raised, and points outside a tile read as unknown (#306, @omerdeb).
- A test checks that every numeric value in `presets.yaml` cites a source tag (or `TODO`), on its line or on a parent
  block, and that every source tag is defined and used (#57, @NginxL).
- `typecheck` CI job: pyright (pinned, basic mode, settings in `pyproject.toml`) over `src/`, with the errors it found fixed (#45, @ktwu1997).

### Changed
- The claims bot (`scripts/claims.py`) now checks for prior merged PRs before assigning `first-timers-only` issues and
  points repeat contributors to open `good first issue` and `help wanted` issues instead.
- ROADMAP marks v0.1 and v0.2 as done and lists what is in `main` but not released yet; the READMEs no longer
  say multi-hop chains are planned (they shipped in v0.1).
- The library API is `check_link`, `suggest_repeater`, `coverage_map` and `check_mesh`, so `ridgehop.coverage` and
  `ridgehop.mesh` stay the modules of the same name.
- `terrain.py` docstrings, comments and its tile download log message (`downloading %s`) are in English (#54, @ktwu1997).
- `terrain` and `clutter` import rasterio only when they open or read a tile, so `ridgehop.link` imports without it
  (needed for the browser map) (#227, @qiaobochi040726-source).
- CONTRIBUTING (all three languages), the READMEs and the PR templates say to claim an issue before working on it,
  and that `first-timers-only` issues are only for people who have never contributed to ridgehop.
- ROADMAP links the tracking issues and sub-issues for pillars 2 to 4 (#241–#257) and marks the ones already done.
- The READMEs (all three languages) open with what ridgehop answers and a one-command try with its real result, and
  show the contributors badge next to the license.
- `ridgehop tiles clear --older-than DAYS` removes tiles not used in that time (last access, or the modification time
  where the file system does not record access), and `cache_info()` (also in `ridgehop tiles list --json`) counts the
  coverage files (#64, @lumen482).
- `ridgehop evaluate` lists field reports with an estimated position (`a.lat`, `a.lon`, `b.lat` or `b.lon` in
  `estimated`) but leaves them out of the totals; `not_located` in the JSON counts them.

### Fixed
- Fall back to Copernicus GLO-90 (~90 m) when a Copernicus GLO-30 tile is not public (403/404) instead of treating the
  land as sea at 0 m, reporting fallback tiles in `terrain_fallback`, a one-line warning, and GLO-90 attribution. If you
  fetched coastal tiles before this change, run `ridgehop tiles fetch` again before going offline (#314).
- The preview image of every site page prints `ridgehop.org`. It still showed the old GitHub Pages address.
- Web map: "Check link" works with one click right after typing B. The hint above the form disappeared under the pointer
  and moved the button, so the first click was lost.
- `check`, `repeater` and `profile` help shows A and B as `lat,lon` in decimal degrees with an example, and
  `coverage` help does the same for `point` (#203, @mahdi-taghi).
- `repeater` help gives units and defaults for `--height-a`, `--height-b` and `--repeater-height`, `coverage` help gives the
  range of `--radials`, and `mesh` help gives the default of `--max-nodes` (#204, @mahdi-taghi).
- `ridgehop evaluate --report` writes the chart link with forward slashes on Windows too, so it shows on GitHub
  (#265, @Kadafimuamar).
- `ridgehop mesh` and `mesh_check` report the node number and the bad value when a node's `height_m` is not a
  number (`node 2: height_m must be a number, got 'abc'`) instead of Python's generic conversion error (#201, @aarithooda).
- A typo in `--preset` or in `ridgehop presets --region` now suggests the closest names via `difflib` (for example
  `meshtastic/EU868/LONG_FAST` suggests `meshtastic/EU_868/LONG_FAST`, and `--region anx` suggests `ANZ`), keeping
  the examples for nonsense input (#176, @flaviomartil).
- `ridgehop evaluate` rounds its numbers to 6 decimals, so the nightly accuracy run no longer fails on float noise
  between machines (around 1e-10 dB). Verdicts, confusion matrices and calibration use the rounded margin, so they
  match the published rows.
- The HTTP server's `--host`/`--port` no longer clash with `ridgehop mesh --host/--port` (Meshtastic device).
- HTML map cache keys include every input (frequency, clutter, candidates, planning), and the mesh map shows the
  suggested next nodes.
- `ridgehop repeater` no longer suggests a site in the sea (#371, @Kartikey22196).
- The KML and GeoJSON files of `ridgehop mesh`, `coverage` and `mesh_check` are always written as UTF-8. On Windows they
  used the system encoding, so a node name like `San Cristóbal` made a KML that does not open, and a name in Cyrillic or
  Chinese stopped the command with an error (#304, @Amaann190).
- The test of the HTML maps reads them as UTF-8, so it no longer fails on Windows (#348, @deepankarokade).

### Contributors
@Joaquincuevas, @ktwu1997, @TheNinoDev, @mir-ashiq, @maoji-y, @flaviomartil, @sharvilshimpi27-gif, @suirindo, @upasanaraut07, @pkray2012, @priyanshiranawat15, @aarithooda, @amirplop, @YJuDeAd, @aetsr, @qiaobochi040726-source, @exitliqllm, @atom2558, @Kadafimuamar, @mahdi-taghi, @kristianalbertyn-svg, @gardemia-desing, @RamiNoodle733, @NginxL, @FuzzyLogic112, @k48561276-a11y, @mrorobot, @maxlongartist, @zigma51, @KangW1201, @lumen482, @SHANNWD, @jeremyjpj0916, @VENKATESH7569, @anaydev29, @deepankarokade, @Onkar-stac, @saftman, @Kartikey22196, @Amaann190, @Prabhhx07, @omerdeb, @RohaibRazzaq

## [0.2.0] - 2026-12-07

### Added
- Command line: `ridgehop check`, `repeater`, `coverage`, `profile` and `presets`, with coloured tables, `--json` and
  exit codes that follow the verdict (0 reachable, 1 marginal, 2 unreachable, 3 error). `ridgehop` with no arguments
  still starts the MCP server.
- Your mesh: `ridgehop mesh` and the `mesh_check` tool check every pair of nodes from a JSON/CSV file or a Meshtastic
  device (`ridgehop[meshtastic]`), report the connected groups and isolated nodes, and find the repeater that joins each
  pair of groups. GeoJSON, KML and PNG export; example in `examples/santiago-mesh.json`.
- KML export for coverage (#19).
- `site_planner_url` in `link_check` and `coverage` (and `--site-planner-url` in the CLI) opens the same site in the
  Meshtastic Site Planner (#20).

### Fixed
- Terrain sampling interpolates across tile boundaries instead of clamping to the edge pixel (#75, @maoji-y).

### Contributors
@Joaquincuevas, @maoji-y

## [0.1.0] - 2026-12-05

First public release. Thanks to the first contributors: @SHANNWD, @Aishk12, @Dokaxz and @anjana-cell.

### Added
- MCP tools: `link_check` (verdict, margin, Fresnel clearance, obstructions; the preset gives defaults and explicit
  parameters override them), `suggest_repeater` (best single repeater, or a chain of repeaters when one isn't enough),
  `coverage` (radial ITM sweep → GeoJSON bands + optional PNG) and `elevation_profile`.
- Presets for every Meshtastic region and modem preset (from the firmware), LoRaWAN AU915 DR0–DR6 and the MeshCore
  firmware default, each value with its source.
- Copernicus GLO-30 terrain with a local tile cache; ITM via itmlogic with SPLAT!'s conventions.
- Validation: within 0.01 dB of SPLAT! and NTIA on Santiago profiles, and all three documented Meshtastic ground
  range records predicted as viable ([docs/accuracy.md](docs/accuracy.md)).
- PyPI Trusted Publishing and MCP registry release workflow; Glama/Smithery metadata and Dockerfile.
- Contributor setup: devcontainer / Codespaces, CONTRIBUTING with an architecture page, ROADMAP, a welcome workflow
  for first issues and PRs, all-contributors table, triage and maintenance guides.
- `link_check` reports the antenna bearings in both directions, `bearing_a_to_b_deg` and `bearing_b_to_a_deg` (#68, @SHANNWD).
- `ridgehop --version` and `ridgehop --help`; running `ridgehop` with no arguments still starts the stdio server (#70, @Aishk12).
- Brazilian Portuguese README (`README.pt-BR.md`) with `BR_902` examples (#69, @Dokaxz).
- Optional pre-commit hooks with the official Ruff hooks, documented in CONTRIBUTING (#71, @anjana-cell).

### Contributors
@Joaquincuevas, @SHANNWD, @Aishk12, @Dokaxz, @anjana-cell

[Unreleased]: https://github.com/Joaquincuevas/ridgehop/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/Joaquincuevas/ridgehop/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Joaquincuevas/ridgehop/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Joaquincuevas/ridgehop/releases/tag/v0.1.0
