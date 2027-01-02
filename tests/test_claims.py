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
        "please assign this issue to me",
        "Please assign this issue to me.",
        "Hi, can you assign me?",
        "I would like to work on this issue",
        "Could I work on this?",
    ]:
        assert claims.is_claim(body), body
    for body in [
        "Nice idea",
        "I'd like this feature too",
        "not /claim here",
        "Please don't assign me",
        "who should I assign this to?",
        None,
    ]:
        assert not claims.is_claim(body), body


def test_decide_claim():
    assert claims.decide_claim("ana", [], "I'd like to take this") == "assign"
    assert claims.decide_claim("ana", ["bo"], "I'd like to take this") == "taken"
    assert claims.decide_claim("ana", ["ana"], "I'd like to take this") is None
    assert claims.decide_claim("ana", [], "looks good") is None
    assert claims.decide_claim("ana", [], "/claim", first_timers_only=True, has_merged_pr=True) == "first_timers_only"
    assert claims.decide_claim("ana", [], "/claim", first_timers_only=True, has_merged_pr=False) == "assign"
    assert claims.decide_claim("ana", [], "/claim", first_timers_only=False, has_merged_pr=True) == "assign"
    assert claims.decide_claim("ana", ["bo"], "/claim", first_timers_only=True, has_merged_pr=True) == "taken"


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


class FakeGitHub(claims.GitHub):
    def __init__(self, assignees, labels=(), merged_prs=0, search_error=None):
        super().__init__("Joaquincuevas/ridgehop", "token")
        self.assignees = assignees
        self.labels = labels
        self.merged_prs = merged_prs
        self.search_error = search_error
        self.calls = []

    def call(self, method, path, data=None):
        self.calls.append((method, path))
        if path.startswith("https://api.github.com/search/issues?"):
            if self.search_error is not None:
                raise self.search_error
            return {"total_count": self.merged_prs, "items": []}, None
        if method == "GET":
            return {
                "assignees": [{"login": a} for a in self.assignees],
                "labels": [{"name": lbl} for lbl in self.labels],
            }, None
        return None, None

    def comment(self, number, text):
        self.calls.append(("COMMENT", text))


def _claim_event(who="bo", body="/claim", number=7):
    return {"issue": {"number": number, "assignees": []}, "comment": {"user": {"login": who}, "body": body}}


def _search_calls(gh):
    return [path for method, path in gh.calls if method == "GET" and "/search/issues?" in path]


def test_claim_reads_current_assignees_not_the_event_copy():
    gh = FakeGitHub(["ana"])  # ana claimed after this event was created
    claims.claim(gh, _claim_event())
    assert ("POST", "/issues/7/assignees") not in gh.calls
    assert gh.calls[-1][0] == "COMMENT" and "@ana" in gh.calls[-1][1]
    assert not _search_calls(gh)


def test_repeat_contributor_cannot_claim_first_timers_only_issue():
    gh = FakeGitHub([], labels=("first-timers-only",), merged_prs=2)
    claims.claim(gh, _claim_event(who="Joaquincuevas"))
    assert ("POST", "/issues/7/assignees") not in gh.calls
    searches = _search_calls(gh)
    assert len(searches) == 1
    assert "repo%3AJoaquincuevas%2Fridgehop+is%3Apr+is%3Amerged+author%3AJoaquincuevas" in searches[0]
    comments = [text for kind, text in gh.calls if kind == "COMMENT"]
    assert len(comments) == 1
    assert "@Joaquincuevas" in comments[0]
    assert "first-timers-only" in comments[0]
    assert "good+first+issue" in comments[0] and "help+wanted" in comments[0]
    assert comments[0].count("-label%3Afirst-timers-only") == 2
    assert comments[0].count("no%3Aassignee") == 2


def test_newcomer_can_claim_first_timers_only_issue():
    gh = FakeGitHub([], labels=("first-timers-only",), merged_prs=0)
    claims.claim(gh, _claim_event(who="newcomer"))
    assert ("POST", "/issues/7/assignees") in gh.calls
    assert len(_search_calls(gh)) == 1
    comments = [text for kind, text in gh.calls if kind == "COMMENT"]
    assert comments == [claims.ASSIGNED.format(who="newcomer")]


def test_repeat_contributor_can_claim_normal_issue_without_search():
    gh = FakeGitHub([], labels=("good first issue",), merged_prs=5)
    claims.claim(gh, _claim_event(who="veteran"))
    assert ("POST", "/issues/7/assignees") in gh.calls
    assert not _search_calls(gh)
    comments = [text for kind, text in gh.calls if kind == "COMMENT"]
    assert comments == [claims.ASSIGNED.format(who="veteran")]


def test_already_assigned_first_timers_only_issue_skips_search():
    gh = FakeGitHub(["ana"], labels=("first-timers-only",), merged_prs=3)
    claims.claim(gh, _claim_event(who="bo"))
    assert ("POST", "/issues/7/assignees") not in gh.calls
    assert not _search_calls(gh)
    comments = [text for kind, text in gh.calls if kind == "COMMENT"]
    assert comments == [claims.TAKEN.format(who="bo", assignees="@ana")]


def test_non_claim_comment_skips_search():
    gh = FakeGitHub([], labels=("first-timers-only",), merged_prs=3)
    claims.claim(gh, _claim_event(who="bo", body="looks good"))
    assert not gh.calls


def test_search_failure_assigns_and_prints_error(capsys):
    gh = FakeGitHub([], labels=("first-timers-only",), search_error=RuntimeError("503 Service Unavailable"))
    claims.claim(gh, _claim_event(who="newcomer"))
    assert ("POST", "/issues/7/assignees") in gh.calls
    comments = [text for kind, text in gh.calls if kind == "COMMENT"]
    assert comments == [claims.ASSIGNED.format(who="newcomer")]
    assert "503 Service Unavailable" in capsys.readouterr().err
