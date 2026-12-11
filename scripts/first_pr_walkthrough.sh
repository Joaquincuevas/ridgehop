#!/usr/bin/env bash
# Times CONTRIBUTING.md's "From zero to your first PR" on a machine with nothing installed: an empty HOME (no uv, no
# Python from uv, no caches), a clean clone, the offline tests, a one-line change, the CI checks and a commit.
# It never pushes. Usage: scripts/first_pr_walkthrough.sh [empty-workdir] [repo-url]
set -euo pipefail
work="${1:-$(mktemp -d)}"
url="${2:-https://github.com/Joaquincuevas/ridgehop}"
mkdir -p "$work"
if [ -n "$(ls -A "$work")" ]; then echo "workdir $work is not empty" >&2; exit 1; fi
export HOME="$work/home"
mkdir "$HOME"
export PATH="/usr/local/bin:/usr/bin:/bin"
export GIT_AUTHOR_NAME="New Contributor" GIT_AUTHOR_EMAIL="new@example.com"
export GIT_COMMITTER_NAME="New Contributor" GIT_COMMITTER_EMAIL="new@example.com"
t0=$(date +%s)
step() { echo "### [$(($(date +%s) - t0)) s] $*"; }

step "start $(date -u +%Y-%m-%dT%H:%M:%SZ), $(uname -sm), $(nproc) CPUs"
step "install uv"
curl -LsSf https://astral.sh/uv/install.sh | sh -s -- --quiet
export PATH="$HOME/.local/bin:$PATH"
uv --version
step "clone"
git clone -q "$url" "$HOME/ridgehop"
cd "$HOME/ridgehop"
git log -1 --format='main at %h'
step "uv sync (downloads Python if needed and every dependency)"
uv sync 2>&1 | grep -E '^(Using|Installed|Resolved)' || true
step "offline tests"
uv run pytest -m "not network" -q 2>&1 | tail -1
step "branch, one-line change, CI checks"
git switch -q -c docs/first-pr
echo "" >>docs/accuracy.md
uv run ruff check .
uv run ruff format --check .
uv run pytest -m "not network" -q 2>&1 | tail -1
step "commit"
git commit -qam "docs: first PR walkthrough"
git log -1 --oneline
step "done: next is git push to your fork and opening the PR on GitHub"
