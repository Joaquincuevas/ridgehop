import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_cli_reference_is_up_to_date(tmp_path):
    output = tmp_path / "cli.md"
    subprocess.run([sys.executable, "scripts/gen_cli_reference.py", "--output", output], cwd=ROOT, check=True)
    generated = output.read_text(encoding="utf-8")
    for action in ("fetch", "list", "clear"):
        assert f"## ridgehop tiles {action}\n" in generated
    assert generated == (ROOT / "docs/site/cli.md").read_text(encoding="utf-8"), (
        "Run uv run python scripts/gen_cli_reference.py to update the CLI reference"
    )
