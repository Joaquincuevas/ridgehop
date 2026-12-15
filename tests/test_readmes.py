import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
READMES = sorted(ROOT.glob("README*.md"))


@pytest.mark.parametrize("readme", READMES, ids=lambda path: path.name)
def test_readme_language_switcher(readme):
    lines = readme.read_text(encoding="utf-8").splitlines()[:10]
    switcher = next((line for line in lines if "·" in line), None)
    assert switcher is not None, f"{readme.name}: missing language switcher"

    entries = [entry.strip() for entry in switcher.split("·")]
    bold = [entry for entry in entries if re.fullmatch(r"\*\*[^*]+\*\*", entry)]
    assert len(bold) == 1, f"{readme.name}: expected one bold current language"

    pattern = re.compile(r"\[[^\]]+\]\((README[^/()]*\.md)\)")
    targets = [match.group(1) for entry in entries if (match := pattern.fullmatch(entry))]
    expected = {path.name for path in READMES if path != readme}
    assert readme.name not in targets, f"{readme.name}: links to itself"
    missing = sorted(expected - set(targets))
    unexpected = sorted(set(targets) - expected)
    assert set(targets) == expected, f"{readme.name}: missing {missing}; unexpected {unexpected}"
    assert len(targets) == len(expected), f"{readme.name}: duplicate language links"
