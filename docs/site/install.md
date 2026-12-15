# Install ridgehop

Install ridgehop in under 30 seconds in any MCP client. Every configuration below is checked against each client's
official documentation. All local stdio setups require [uv](https://docs.astral.sh/uv/) (`uvx` runs ridgehop straight
from PyPI with no checkout).

## One-click install

- [![Install in Cursor](https://img.shields.io/badge/Cursor-Install_MCP-000000?logo=cursor&logoColor=white)](https://cursor.com/en/install-mcp?name=ridgehop&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJyaWRnZWhvcCJdfQ%3D%3D)
- [![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_MCP-007ACC?logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect/mcp/install?name=ridgehop&config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22ridgehop%22%5D%7D)
- **Claude Desktop (`.mcpb` bundle):** build `dist/ridgehop.mcpb` with `uv run python scripts/build_mcpb.py` (or
  `mcpb pack` from the repo root) and double-click the `.mcpb` file.

---

## Claude Desktop

Official docs: [Connect local MCP servers](https://modelcontextprotocol.io/docs/develop/connect-local-servers) ·
[Build a desktop extension with MCPB](https://claude.com/docs/connectors/building/mcpb) ·
[MCPB Manifest Spec](https://github.com/modelcontextprotocol/mcpb/blob/main/MANIFEST.md)

**Option 1 — One-click MCPB bundle:** open `ridgehop.mcpb` (built from `manifest.json` with `server.type: "uv"`).

**Option 2 — Manual config (`claude_desktop_config.json`):**

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Linux: `~/.config/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "ridgehop": {
      "command": "uvx",
      "args": ["ridgehop"]
    }
  }
}
```

## Claude Code

Official docs: [Connect Claude Code to tools via MCP](https://code.claude.com/docs/en/mcp)

```bash
claude mcp add ridgehop -- uvx ridgehop
```

## Cursor

Official docs: [Cursor MCP Install Links](https://cursor.com/docs/context/mcp/install-links)

Click the **Install in Cursor** button above, or add to `~/.cursor/mcp.json` (global) or `.cursor/mcp.json` (project):

```json
{
  "mcpServers": {
    "ridgehop": {
      "command": "uvx",
      "args": ["ridgehop"]
    }
  }
}
```

## VS Code

Official docs: [MCP configuration reference](https://code.visualstudio.com/docs/agents/reference/mcp-configuration) ·
[Integrate MCP servers with Copilot](https://code.visualstudio.com/api/extension-guides/ai/mcp)

Click the **Install in VS Code** button above, or add to `~/.copilot/mcp-config.json` (global) or `.mcp.json`
(workspace root):

```json
{
  "mcpServers": {
    "ridgehop": {
      "command": "uvx",
      "args": ["ridgehop"]
    }
  }
}
```

## Cline

Official docs: [MCP — Cline](https://docs.cline.bot/mcp/mcp-overview)

Run `cline mcp` to add the server interactively, or edit `~/.cline/data/settings/cline_mcp_settings.json`
(in the IDE extension: MCP Servers icon → Configure → Configure MCP Servers):

```json
{
  "mcpServers": {
    "ridgehop": {
      "command": "uvx",
      "args": ["ridgehop"]
    }
  }
}
```

## Zed

Official docs: [Model Context Protocol (MCP) in Zed](https://zed.dev/docs/ai/mcp)

Open Settings (`zed: open settings file`) and add under `context_servers`:

```json
{
  "context_servers": {
    "ridgehop": {
      "command": "uvx",
      "args": ["ridgehop"],
      "env": {}
    }
  }
}
```

## Gemini CLI

Official docs: [MCP servers with the Gemini CLI](https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/mcp-server.md)

Add to `~/.gemini/settings.json` (global) or `.gemini/settings.json` (project):

```json
{
  "mcpServers": {
    "ridgehop": {
      "command": "uvx",
      "args": ["ridgehop"]
    }
  }
}
```

## Codex CLI

Official docs: [Codex Configuration — MCP integration](https://github.com/openai/codex/blob/main/docs/config.md)

Add to `~/.codex/config.toml` (global) or `.codex/config.toml` (project):

```toml
[mcp_servers.ridgehop]
command = "uvx"
args = ["ridgehop"]
```
