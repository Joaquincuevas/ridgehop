import json
import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
RC = json.loads((ROOT / ".all-contributorsrc").read_text(encoding="utf-8"))
LOGINS = {c["login"] for c in RC["contributors"]}
READMES = ["README.md", "README.es.md", "README.pt-BR.md"]
# https://allcontributors.org/docs/en/emoji-key
TYPES = {
    "a11y", "audio", "blog", "bug", "business", "code", "content", "data", "design", "doc", "eventOrganizing",
    "example", "financial", "fundingFinding", "ideas", "infra", "maintenance", "mentoring", "platform", "plugin",
    "projectManagement", "promotion", "question", "research", "review", "security", "talk", "test", "tool",
    "translation", "tutorial", "userTesting", "video",
}  # fmt: skip


def changelog_logins() -> set[str]:
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return set(re.findall(r"(?<![\w/])@([A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)", text))


def table(readme: str) -> str:
    text = (ROOT / readme).read_text(encoding="utf-8")
    return text.split("<!-- ALL-CONTRIBUTORS-LIST:START")[1].split("<!-- ALL-CONTRIBUTORS-LIST:END")[0]


def test_everyone_in_the_changelog_has_a_row():
    assert changelog_logins() - LOGINS == set()


def test_every_row_is_named_in_the_changelog():
    assert LOGINS - changelog_logins() == set()


def test_every_readme_table_has_every_contributor():
    for readme in READMES:
        rows = set(re.findall(r'<a href="https://github.com/([^"/]+)"><img', table(readme)))
        assert rows == LOGINS, readme


def test_badge_counts_everyone():
    for readme in READMES:
        text = (ROOT / readme).read_text(encoding="utf-8")
        assert f"all_contributors-{len(LOGINS)}-" in text, readme


def test_contribution_types_are_known():
    for c in RC["contributors"]:
        assert c["contributions"] and set(c["contributions"]) <= TYPES, c["login"]
