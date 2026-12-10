# Listing ridgehop in MCP registries

| Registry | Files in this repo | What the maintainer does |
|---|---|---|
| Official MCP registry (registry.modelcontextprotocol.io) | `server.json`, `<!-- mcp-name: … -->` in README | Nothing after the first PyPI release: the `mcp-registry` job in `release.yml` publishes on every `v*` tag via GitHub OIDC. |
| Glama (glama.ai/mcp) | `glama.json`, `Dockerfile` | Add/claim the server once (below). |
| Smithery (smithery.ai) | `smithery.yaml`, `Dockerfile` | Connect the repo once (below). |
| PulseMCP, mcp.so, others | — | They index the official registry and GitHub; submit forms only if it doesn't show up within a few days. |

## Official registry

Requirements, all already in place:
- `server.json` named `io.github.Joaquincuevas/ridgehop` (GitHub auth ⇒ the name must start with
  `io.github.<owner>/`).
- The PyPI package description (our README) contains `mcp-name: io.github.Joaquincuevas/ridgehop`, so the registry
  can verify that the PyPI package belongs to that name.
- The package must exist on PyPI first, so the job runs after `publish`.

Manual fallback (e.g. if the job fails):

```bash
brew install mcp-publisher        # or download from github.com/modelcontextprotocol/registry/releases
mcp-publisher login github        # device flow in the browser
mcp-publisher publish             # from the repo root, after bumping versions in server.json
curl "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.Joaquincuevas/ridgehop"
```

## Glama

1. Go to https://glama.ai/mcp/servers and use **Add server** with `https://github.com/Joaquincuevas/ridgehop`
   (Glama often indexes public MCP repos on its own; if it already appears, open it).
2. On the server page click **Claim**. Glama reads `glama.json` (`maintainers: ["Joaquincuevas"]`) and verifies
   your GitHub login.
3. In the server settings, keep the Dockerfile build so Glama can start the server and list its 6 tools.

## Smithery

1. Sign in at https://smithery.ai with GitHub and choose **Add server → Import from GitHub** → `Joaquincuevas/ridgehop`.
2. Smithery builds `Dockerfile` and starts the server with `smithery.yaml` (stdio, no config).
3. Check the "Tools" tab lists `link_check`, `suggest_repeater`, `coverage`, `elevation_profile`.

The Docker image was tested locally: `docker build -t ridgehop . && docker run -i ridgehop` answers `initialize`
and `tools/list` over stdio.
