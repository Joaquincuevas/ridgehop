import importlib.util
from datetime import datetime, timezone
from pathlib import Path

spec = importlib.util.spec_from_file_location("claims", Path(__file__).parents[1] / "scripts" / "claims.py")
claims = importlib.util.module_from_spec(spec)
spec.loader.exec_module(claims)

NOW = datetime(2026, 12, 30, tzinfo=timezone.utc)


def ev(kind, who, day, **extra):
    return {"event": kind, "actor": {"login": who}, "created_at": f"2026-12-{day:02d}T12:00:00Z", **extra}


def assigned(who, day):
    return ev("assigned", "bot", day, assignee={"login": who})


def pr_ref(who, day, state):
    issue = {"pull_request": {"url": "pr"}, "state": state, "user": {"login": who}}
    return ev("cross-referenced", who, day, source={"issue": issue})


def test_claim_phrases():
    for body in [
        "I'd like to take this",
        "Hi! id like to work on this one",
        "Can I take it?",
        "/claim",
        "I'll take this",
    ]:
        assert claims.is_claim(body), body
    for body in ["Nice idea", "I'd like this feature too", "not /claim here", None]:
        assert not claims.is_claim(body), body


def test_decide_claim():
    assert claims.decide_claim("ana", [], "I'd like to take this") == "assign"
    assert claims.decide_claim("ana", ["bo"], "I'd like to take this") == "taken"
    assert claims.decide_claim("ana", ["ana"], "I'd like to take this") is None
    assert claims.decide_claim("ana", [], "looks good") is None


def test_release_after_14_days_without_activity():
    events = [assigned("ana", 1), ev("commented", "ana", 10), ev("commented", "someone", 29)]
    assert claims.to_release(["ana"], events, NOW, set()) == ["ana"]  # 20 days since ana's last comment
    events.append(ev("commented", "ana", 20))
    assert claims.to_release(["ana"], events, NOW, set()) == []  # 10 days


def test_assignment_counts_as_activity():
    assert claims.to_release(["ana"], [assigned("ana", 20)], NOW, set()) == []
    assert claims.to_release(["ana"], [assigned("bo", 20)], NOW, set()) == ["ana"]


def test_open_pr_and_maintainers_are_never_released():
    assert claims.to_release(["ana"], [assigned("ana", 1), pr_ref("ana", 2, "open")], NOW, set()) == []
    assert claims.to_release(["ana"], [assigned("ana", 1), pr_ref("ana", 2, "closed")], NOW, set()) == ["ana"]
    assert claims.to_release(["owner"], [], NOW, {"owner"}) == []


def test_pr_linked_in_the_sidebar_keeps_the_claim():
    assert claims.to_release(["ana"], [assigned("ana", 1)], NOW, set(), {"ana"}) == []
    assert claims.to_release(["ana"], [assigned("ana", 1)], NOW, set(), {"bo"}) == ["ana"]


class FakeGitHub:
    def __init__(self, assignees):
        self.assignees, self.calls = assignees, []

    def call(self, method, path, data=None):
        self.calls.append((method, path))
        return {"assignees": [{"login": a} for a in self.assignees]}, None

    def comment(self, number, text):
        self.calls.append(("COMMENT", text))


def test_claim_reads_current_assignees_not_the_event_copy():
    event = {"issue": {"number": 7, "assignees": []}, "comment": {"user": {"login": "bo"}, "body": "/claim"}}
    gh = FakeGitHub(["ana"])  # ana claimed after this event was created
    claims.claim(gh, event)
    assert ("POST", "/issues/7/assignees") not in gh.calls
    assert gh.calls[-1][0] == "COMMENT" and "@ana" in gh.calls[-1][1]
