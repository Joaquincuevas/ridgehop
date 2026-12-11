# MCP Registries and Directory Entries

This document tracks the aligned registry manifests in this repository and ready-to-submit entries for external MCP directories and awesome lists.

## Repository manifests

| Registry | File | Key fields |
|---|---|---|
| Official MCP Registry | `server.json` | `io.github.Joaquincuevas/ridgehop`, PyPI (`uvx`), `RIDGEHOP_CACHE`, `RIDGEHOP_OFFLINE` |
| Smithery | `smithery.yaml` | `stdio` start command, optional `cacheDir` (`RIDGEHOP_CACHE`) and `offline` (`RIDGEHOP_OFFLINE`) |
| Glama | `glama.json` | `maintainers: ["Joaquincuevas"]` (validated against `https://glama.ai/mcp/schemas/server.json`) |

Keep `server.json` (`version` and PyPI `version`) aligned with `pyproject.toml` on every release. `tests/test_registries.py` checks this automatically. Once the GHCR image is publicly published with the `io.modelcontextprotocol.server.name` OCI label, an `oci` package entry can be added to `server.json`.

## Awesome-MCP lists (one-line entries)

### `punkpeye/awesome-mcp-servers`

- Repo: <https://github.com/punkpeye/awesome-mcp-servers>
- Suggested category: **Location Services**
- Entry:
  ```markdown
  - [Joaquincuevas/ridgehop](https://github.com/Joaquincuevas/ridgehop) 🐍 🏠 - LoRa / Meshtastic RF link planning, repeater placement, coverage maps, and mesh analysis over real Copernicus GLO-30 terrain with ITM (Longley-Rice).
  ```

### `wong2/awesome-mcp-servers`

- Repo: <https://github.com/wong2/awesome-mcp-servers>
- Suggested category: **Location & Mapping**
- Entry:
  ```markdown
  - **[ridgehop](https://github.com/Joaquincuevas/ridgehop)** - Predict LoRa and Meshtastic links, repeater sites, coverage polygons, and whole-mesh connectivity over Copernicus GLO-30 terrain using ITM.
  ```

### `appcypher/awesome-mcp-servers`

- Repo: <https://github.com/appcypher/awesome-mcp-servers>
- Suggested category: **Location Services**
- Entry:
  ```markdown
  - [ridgehop](https://github.com/Joaquincuevas/ridgehop) - LoRa / Meshtastic radio link planning, repeater search, and coverage over real Copernicus GLO-30 terrain with ITM.
  ```

### `modelcontextprotocol/servers` (Community Servers)

- Repo: <https://github.com/modelcontextprotocol/servers>
- Suggested section: **Community Servers**
- Entry:
  ```markdown
  - **[ridgehop](https://github.com/Joaquincuevas/ridgehop)** - LoRa and Meshtastic RF link checking, repeater placement, radial coverage, and mesh analysis over Copernicus GLO-30 terrain using the Longley-Rice (ITM) model.
  ```

## Web directories

- **Official MCP Registry** (<https://registry.modelcontextprotocol.io>): publish via `mcp-publisher publish` using `server.json` after tagging a release on PyPI and GHCR.
- **Glama** (<https://glama.ai/mcp/servers>): submit `https://github.com/Joaquincuevas/ridgehop`; ownership is verified via `glama.json`.
- **Smithery** (<https://smithery.ai>): submit `https://github.com/Joaquincuevas/ridgehop`; build and config are read from `Dockerfile` and `smithery.yaml`.
- **PulseMCP** (<https://www.pulsemcp.com/servers>) and **MCP.so** (<https://mcp.so>): submit the GitHub URL with the short description from `server.json`.
