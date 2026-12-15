"""Check field reports against data/field-reports/schema.json.

Usage: uv run python scripts/validate_reports.py [DIR_OR_FILE ...]   (default: data/field-reports)
"""

import sys
from pathlib import Path

from ridgehop import reports

DEFAULT = Path(__file__).resolve().parent.parent / "data" / "field-reports"


def main(argv: list[str]) -> int:
    n, errs = 0, []
    for p in argv or [DEFAULT]:
        ok, bad = reports.load(p)
        n, errs = n + len(ok), errs + bad
    for e in errs:
        print(f"error: {e}", file=sys.stderr)
    print(f"{n} valid report(s), {len(errs)} error(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
