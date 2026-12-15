import importlib.util
from datetime import datetime, timezone
from pathlib import Path

spec = importlib.util.spec_from_file_location("weekly", Path(__file__).parents[1] / "scripts" / "weekly_report.py")
weekly = importlib.util.module_from_spec(spec)
spec.loader.exec_module(weekly)

NOW = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)
BOT = {"__typename": "Bot", "login": "github-actions"}


def user(login):
    return {"__typename": "User", "login": login}


def at(day, hour=12):
    return f"2026-12-{day:02d}T{hour:02d}:00:00Z"


def pr(number, who, day, state="OPEN", reviews=(), comments=()):
    nodes = lambda key, xs: {"nodes": [{key: t, "author": a} for a, t in xs]}  # noqa: E731
    return {
        "number": number,
        "title": f"PR {number}",
        "state": state,
        "isDraft": False,
        "createdAt": at(day),
        "author": user(who),
        "reviews": nodes("submittedAt", reviews),
        "comments": nodes("createdAt", comments),
    }


def issue(number, who, comments=(), labels=(), body=""):
    return {
        "number": number,
        "title": f"Issue {number}",
        "body": body,
        "createdAt": at(10),
        "author": user(who) if isinstance(who, str) else who,
        "labels": {"nodes": [{"name": n} for n in labels]},
        "comments": {"nodes": [{"author": a} for a in comments]},
    }


FULL = "## Files to touch\n## Acceptance criteria\n## Hint\n## Estimated time\n"
REPO = {
    "open": {
        "nodes": [
            pr(1, "ana", 12, reviews=[(user("owner"), at(12, 18))]),  # reviewed after 6 h
            # bot, self and a review not submitted yet don't count
            pr(2, "bo", 13, reviews=[(user("owner"), None)], comments=[(BOT, at(13, 13)), (user("bo"), at(13, 14))]),
        ]
    },
    "recent": {
        "nodes": [
            pr(1, "ana", 12, reviews=[(user("owner"), at(12, 18))]),
            pr(3, "cy", 1, state="MERGED", comments=[(user("owner"), at(2, 12))]),  # 24 h, a comment counts
            pr(4, "owner", 5, state="MERGED"),  # the owner's own PRs are not measured
            pr(5, "di", 1, state="CLOSED", reviews=[(user("owner"), at(1, 14))]),
        ]
    },
    "issues": {
        "nodes": [
            issue(10, "eve", comments=[BOT]),  # only the welcome bot: unanswered
            issue(11, "fay", comments=[user("owner")]),
            issue(12, "owner"),  # the owner's own issue
            issue(13, BOT),
            issue(14, "gus", comments=[user("gus")]),  # only the author: unanswered
            issue(15, "owner", labels=["good first issue"], body=FULL),
            issue(16, "owner", labels=["good first issue"], body="## Files to touch\n## Hint\n"),
        ]
    },
}


def test_report():
    out = weekly.report(REPO, "owner", NOW)
    assert "### Open PRs (2)" in out
    assert "| #1 | PR 1 | @ana | 2.0 d | 6 h |" in out
    assert "| #2 | PR 2 | @bo | 24 h | waiting 24 h |" in out
    assert "3 reviewed: median 6 h, slowest 24 h. 1 open without a review yet." in out
    assert "### Unanswered issues (2)" in out
    assert "- #10 Issue 10 (@eve, 4.0 d)" in out and "- #14 Issue 14 (@gus, 4.0 d)" in out
    assert "#11 " not in out and "#12 " not in out and "#13 " not in out
    assert "### Good first issues missing a section (1 of 2)" in out
    assert "- #16 Issue 16: Acceptance criteria, Estimated time" in out


def test_empty_repo():
    out = weekly.report({"open": {"nodes": []}, "recent": {"nodes": []}, "issues": {"nodes": []}}, "owner", NOW)
    assert "### Open PRs (0)\n\nNone." in out
    assert "No reviewed PRs from other people in the last 30 days. 0 open without a review yet." in out


def test_says_when_the_30_days_do_not_fit_in_the_query():
    many = {"open": {"nodes": []}, "issues": {"nodes": []}}
    many["recent"] = {"nodes": [pr(n, "ana", 1 + n % 13, state="MERGED") for n in range(weekly.RECENT)]}
    assert "Only the latest 100 PRs were read" in weekly.report(many, "owner", NOW)
    many["recent"]["nodes"][0]["createdAt"] = "2026-10-01T00:00:00Z"
    assert "Only the latest" not in weekly.report(many, "owner", NOW)


def test_owner_login_is_case_insensitive():
    assert weekly.report(REPO, "OWNER", NOW) == weekly.report(REPO, "owner", NOW)
