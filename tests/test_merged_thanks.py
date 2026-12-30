import importlib.util
from pathlib import Path

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("merged_thanks", ROOT / "scripts" / "merged_thanks.py")
mt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mt)


def pr(merged=True, kind="User", assoc="CONTRIBUTOR"):
    return {"merged": merged, "user": {"login": "ana", "type": kind}, "author_association": assoc}


def test_only_merged_outside_prs_are_thanked():
    assert mt.should_thank(pr())
    assert mt.should_thank(pr(assoc="FIRST_TIME_CONTRIBUTOR"))
    assert not mt.should_thank(pr(merged=False))
    assert not mt.should_thank(pr(kind="Bot"))
    for assoc in ("OWNER", "MEMBER", "COLLABORATOR"):
        assert not mt.should_thank(pr(assoc=assoc))


def test_star_ask_only_on_a_first_merge_without_a_star():
    first = mt.message("ana", "o/r", 1, starred=False)
    assert "first contribution" in first and "⭐" in first
    assert "⭐" not in mt.message("ana", "o/r", 1, starred=True)
    later = mt.message("ana", "o/r", 3, starred=False)
    assert "3 merged PRs" in later and "⭐" not in later


def test_links_point_to_free_issues_of_this_repo():
    text = mt.message("ana", "Joaquincuevas/ridgehop", 1, starred=True)
    assert "github.com/Joaquincuevas/ridgehop/issues?q=" in text
    assert "no%3Aassignee" in text and "-label%3Afirst-timers-only" in text


def test_workflow_runs_the_base_branch_script_only():
    wf = (ROOT / ".github" / "workflows" / "merged-thanks.yml").read_text(encoding="utf-8")
    assert "pull_request_target" in wf and "scripts/merged_thanks.py" in wf
    assert "ref:" not in wf and "head.sha" not in wf  # never check out PR code


def test_unreadable_stargazers_skip_the_star_ask(monkeypatch):
    def boom(*_):
        raise mt.urllib.error.HTTPError("u", 403, "Forbidden", None, None)

    monkeypatch.setattr(mt, "_in_stargazers", boom)
    assert mt.has_starred("o/r", "ana") is None
