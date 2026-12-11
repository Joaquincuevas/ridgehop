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

This list does not take pull requests; submit through the form on its website instead.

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

- **Official MCP Registry** (<https://registry.modelcontextprotocol.io>): published automatically by the `mcp-registry` job in `release.yml` (GitHub OIDC) on every `v*` tag, after the PyPI upload. The PyPI README carries `mcp-name: io.github.Joaquincuevas/ridgehop` so the registry can verify ownership. The commands below are the manual fallback if that job fails.
- **Glama** (<https://glama.ai/mcp/servers>): submit `https://github.com/Joaquincuevas/ridgehop`; ownership is verified via `glama.json`.
- **Smithery** (<https://smithery.ai>): submit `https://github.com/Joaquincuevas/ridgehop`; build and config are read from `Dockerfile` and `smithery.yaml`.
- **PulseMCP** (<https://www.pulsemcp.com/servers>) and **MCP.so** (<https://mcp.so>): submit the GitHub URL with the short description from `server.json`.

## Claiming Glama and Smithery (maintainer, once)

**Glama.** The listing was first indexed as "lorascope", the pre-rename name.

1. Open https://glama.ai/mcp/servers/Joaquincuevas/ridgehop and click **Claim**. Glama checks `glama.json`
   (`maintainers: ["Joaquincuevas"]`) against your GitHub login.
2. Rename the listing to ridgehop, sync it from GitHub and keep the Dockerfile build, so Glama can start the server
   and list its six tools.

**Smithery.** Sign in with GitHub, then **Add server → Import from GitHub → Joaquincuevas/ridgehop**. Smithery builds
the `Dockerfile` and starts the server with `smithery.yaml` (stdio; optional `cacheDir` and `offline`). The Tools tab
should list `link_check`, `suggest_repeater`, `coverage`, `elevation_profile`, `mesh_check` and `list_presets`.
