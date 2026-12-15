# Releasing

Releases go to PyPI through **Trusted Publishing** (OIDC), so the repo holds no PyPI token. Pushing a `v*` tag runs
[`.github/workflows/release.yml`](.github/workflows/release.yml): build → PyPI → MCP registry → GitHub release.

## One-time setup (maintainer, on pypi.org)

1. Sign in at https://pypi.org (enable 2FA if it isn't on).
2. Go to **Your account → Publishing → Add a new pending publisher** (https://pypi.org/manage/account/publishing/)
   and fill in:

   | Field | Value |
   |---|---|
   | PyPI project name | `ridgehop` |
   | Owner | `Joaquincuevas` |
   | Repository name | `ridgehop` |
   | Workflow name | `release.yml` |
   | Environment name | `pypi` |

3. The GitHub environment `pypi` already exists in the repo (Settings → Environments). Optionally add yourself as a
   required reviewer there, so every publish waits for a click.

The pending publisher turns into a normal one the first time the workflow uploads `ridgehop`.

## Every release

```bash
git switch main && git pull
uv version --bump patch            # or minor / major; edits pyproject.toml
uv lock
# server.json, manifest.json: set the new version (tests/test_registries.py and tests/test_mcpb.py check it)
# docs/accuracy-report.md names the ridgehop version: re-run the "Accuracy report" workflow after the tag,
# or regenerate it locally, so the nightly check stays green:
uv run ridgehop evaluate data/field-reports --report docs/accuracy-report.md --png docs/accuracy-report.png \
  --json | python -m json.tool --compact > docs/launch/runs/field-reports-accuracy.json
git commit -am "chore: publicar v$(uv version --short)"
git push
git tag "v$(uv version --short)" && git push origin "v$(uv version --short)"
```

The workflow refuses to publish if the tag doesn't match the version in `pyproject.toml`.

Then check:

```bash
uv run python scripts/smoke_stdio.py --from ridgehop   # runs the published package with uvx
```

## MCP registry

The `mcp-registry` job sets the tag version in `server.json` and publishes to the official MCP registry with GitHub
OIDC, after PyPI. Glama and Smithery are one-time manual steps: see [`docs/registries.md`](docs/registries.md).
