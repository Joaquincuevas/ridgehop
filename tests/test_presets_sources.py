"""Line-based provenance checks for presets.yaml (YAML parsers drop comments)."""

import re
from pathlib import Path

PRESETS = Path(__file__).parents[1] / "src" / "ridgehop" / "presets.yaml"
TAG = r"[A-Z0-9-]+"
DEFINED_TAG_RE = re.compile(rf"^#\s*\[({TAG})\]", re.MULTILINE)
USED_TAG_RE = re.compile(rf"\[({TAG})\]")
NUMERIC_VALUE_RE = re.compile(r":\s*-?\d+(?:\.\d+)?(?=\s|,|}|$)")


def _header_end(lines: list[str]) -> int:
    for index, line in enumerate(lines):
        if line.strip() and not line.lstrip().startswith("#"):
            return index
    return len(lines)


def _provenance(text: str) -> tuple[set[str], set[str]]:
    """Return defined tags and references, excluding each definition's own marker."""
    lines = text.splitlines()
    header_end = _header_end(lines)
    header = "\n".join(lines[:header_end])
    defined = set(DEFINED_TAG_RE.findall(header))
    # A source may also be referenced later in the descriptive header; only the
    # marker at the start of its own definition is removed from the usage scan.
    without_definitions = DEFINED_TAG_RE.sub("", header)
    used = set(USED_TAG_RE.findall(without_definitions + "\n" + "\n".join(lines[header_end:])))
    return defined, used


def _missing_value_sources(text: str) -> list[str]:
    """Check numeric mapping values and inherit tags from lower-indent parents.

    An inline mapping such as ``US: {freq_start_mhz: 902.0, ...}`` is covered by
    the source comment on its ``regions:`` block. The same inheritance applies
    to a block-level ``TODO``. A value's own trailing marker always takes
    precedence and is also accepted for its children.
    """
    active: dict[int, str] = {}
    missing = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        active = {level: marker for level, marker in active.items() if level < indent}
        data = line.split("#", 1)[0]
        comment = line[len(data) :]
        own = "TODO" if "TODO" in comment else ""
        tags = USED_TAG_RE.findall(comment)
        if tags:
            own = tags[-1]
        inherited = next((marker for level, marker in sorted(active.items(), reverse=True)), "")
        marker = own or inherited
        if NUMERIC_VALUE_RE.search(data) and not marker:
            missing.append(f"{number}: {line.strip()}")
        if not data.rstrip().endswith(","):
            active[indent] = own or inherited
    return missing


def test_every_numeric_preset_value_has_a_source_or_todo():
    missing = _missing_value_sources(PRESETS.read_text())
    assert missing == [], "numeric preset values without provenance:\n" + "\n".join(missing)


def test_every_source_tag_is_defined_and_every_definition_is_used():
    defined, used = _provenance(PRESETS.read_text())
    assert used <= defined, f"undefined source tags: {sorted(used - defined)}"
    assert defined <= used, f"defined but unused source tags: {sorted(defined - used)}"


def test_block_source_inheritance_and_missing_line_detection():
    sample = """regions:  # [MT-FW-REGION]
  US: {start: 902.0, end: 928.0}
  EU:
    start: 869.4
    power: 27  # [MT-FW-POWER]
uncovered:
  value: 12.5
"""
    assert _missing_value_sources(sample) == ["7: value: 12.5"]
