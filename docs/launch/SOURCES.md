# Where every number in these drafts comes from

Re-check this list before posting if anything changes. Nothing without a source goes in a post.

| Claim | Value | Source |
|---|---|---|
| Version on PyPI | 0.1.0 | `uvx ridgehop --version` → `ridgehop 0.1.0` (2026-12-05); https://pypi.org/project/ridgehop/ |
| Official MCP registry entry | `io.github.Joaquincuevas/ridgehop` 0.1.0, active | https://registry.modelcontextprotocol.io/v0.1/servers?search=ridgehop |
| Providencia → Lo Barnechea, direct | unreachable, −20.1 dB, terrain 157 m above the line at 8.95 km, 12.1 km | `runs/v0.1.0-runs.json` (`link_check`), also `../demo/session.jsonl` |
| Antenna bearings for that link (#68) | 45.4° A→B, 225.4° B→A | `runs/v0.1.0-runs.json` |
| Best single repeater for it | 1,314 m, weakest hop +44.3 dB | `../demo/session.jsonl`, `scripts/smoke_stdio.py` output |
| Santiago (San Cristóbal) → Valparaíso (Cerro Alegre), direct | unreachable, −58.1 dB | `runs/v0.1.0-runs.json` (`suggest_repeater`, `max_repeaters=3`) |
| Same, relay chain | 2 repeaters (1,999 m and 896 m), 3 hops of 36.3, 34.8 and 31.5 km; weakest hop +2.3 dB (marginal) | `runs/v0.1.0-runs.json` |
| ITM vs. SPLAT! (Site Planner engine), real Santiago profiles | within 0.01 dB | `../../tests/README.md` |
| ITM vs. SPLAT!, synthetic profiles | ≤ 0.42 dB over 60 profiles | `../decisions.md` D1, `../../tests/README.md` |
| Documented Meshtastic records | 331, 254, 166 km all predicted viable; ≤ 0.21 dB from SPLAT! | `../accuracy.md` |
| Meshtastic presets | 34 regions × 16 modem presets, from the firmware | `src/ridgehop/presets.yaml`, `tests/test_radio.py` |
| Sensitivity formula | reproduces Meshtastic's published link-budget table | `tests/test_radio.py` |
| Terrain | Copernicus GLO-30, 30 m, ~40 MB per 1°×1° tile, cached in `~/.cache/ridgehop` | `../decisions.md` D2, README |
| Coverage speed | 10 km, 120 radials in ~1 s on a laptop | `tests/test_coverage.py::test_benchmark_10km` (prints the time) |
| Contributors | 4 outside contributors (anjana-cell, Aishk12, SHANNWD, Dokaxz) | `.all-contributorsrc`, release notes of v0.1.0 |
| Good first issues | 25 open on 2026-12-05 | https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue |
| Languages | README in English, Spanish and Brazilian Portuguese | `README.md`, `README.es.md`, `README.pt-BR.md` |

Links used in the drafts:
- PyPI: https://pypi.org/project/ridgehop/
- Release: https://github.com/Joaquincuevas/ridgehop/releases/tag/v0.1.0
- GIF: https://github.com/Joaquincuevas/ridgehop/blob/main/docs/demo/demo.gif
- Repo: https://github.com/Joaquincuevas/ridgehop
