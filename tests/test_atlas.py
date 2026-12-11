import re
from pathlib import Path

import pytest

ATLAS = Path(__file__).parents[1] / "docs" / "atlas"
SECTIONS = ["## Question", "## Command", "## Result", "## Reading"]
CASES = sorted(p for p in ATLAS.glob("*.md") if p.name != "README.md")


def test_atlas_has_cases_and_index_lists_them():
    index = (ATLAS / "README.md").read_text(encoding="utf-8")
    assert CASES
    for case in CASES:
        assert f"]({case.name})" in index, f"{case.name} is not in docs/atlas/README.md"


@pytest.mark.parametrize("case", CASES, ids=lambda p: p.stem)
def test_atlas_case_has_sections_and_saved_run(case):
    text = case.read_text(encoding="utf-8")
    positions = [text.find(s) for s in SECTIONS]
    assert -1 not in positions and positions == sorted(positions), f"{case.name}: sections {SECTIONS} in order"
    run = re.search(r"^Run: \[[^\]]+\]\(([^)]+)\)", text, re.MULTILINE)
    assert run, f"{case.name}: no 'Run: [..](..)' line"
    assert (case.parent / run.group(1)).resolve().is_file(), f"{case.name}: {run.group(1)} does not exist"
