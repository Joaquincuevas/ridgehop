"""Issue claims, run by .github/workflows/claims.yml with the workflow's GITHUB_TOKEN (standard library only).

  claim    on a new comment: "I'd like to take this", "please assign this issue to me" (or /claim) assigns the
           issue to the commenter if it is free.
           Issues labelled `first-timers-only` are only assigned to people with no merged PR in this repository yet.
  release  daily: unassigns anyone with no activity on their issue for 14 days (no comment, no linked PR or commit).
           Maintainers (write access) and assignees with an open PR that references the issue are never released.

Usage: python3 scripts/claims.py claim | release [--dry-run]
"""

import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

STALE = timedelta(days=14)
FIRST_TIMERS_LABEL = "first-timers-only"
CLAIM = re.compile(
    r"(i'?d like to (take|work on) (this|it)|i would like to (take|work on) (this|it)|i'?ll take (this|it)"
    r"|(can|could|may) i (take|work on) (this|it)"
    r"|(please )?assign (this|it)( issue)? to me|(please |can you )?assign me\b"
    r"|^/claim\b)",
    re.I | re.M,
)
ASSIGNED = (
    "It's yours, @{who}! Draft PRs are welcome early; if you get stuck, ask here. The issue is released after 14 days "
    "without activity (a comment or a linked PR is enough). See CONTRIBUTING.md for the first steps."
)
TAKEN = (
    "Thanks, @{who}! This one is assigned to {assignees}. It is released automatically after 14 days without "
    "activity; meanwhile the other `good first issue`s are free."
)
FIRST_TIMERS_ONLY = (
    "Thanks for jumping in, @{who}! `first-timers-only` issues are kept for people making their first contribution "
    "here; you're welcome to take any open [`good first issue`]"
    "(https://github.com/{repo}/issues?q=is%3Aissue+is%3Aopen+no%3Aassignee"
    "+label%3A%22good+first+issue%22+-label%3Afirst-timers-only) or [`help wanted`]"
    "(https://github.com/{repo}/issues?q=is%3Aissue+is%3Aopen+no%3Aassignee"
    "+label%3A%22help+wanted%22+-label%3Afirst-timers-only) issue instead."
)
RELEASED = (
    "Hi @{who}, I've unassigned this after 14 days without activity so someone else can pick it up. No problem at "
    'all: comment "I\'d like to take this" to claim it again.'
)
ACTIVITY = {"commented", "cross-referenced", "referenced", "assigned"}


NEGATED = re.compile(r"\b(don'?t|do not|not|never)\s+(please\s+)?(assign|take|work on)\b", re.I)


def is_claim(body: str | None) -> bool:
    text = body or ""
    return bool(CLAIM.search(text)) and not NEGATED.search(text)


def decide_claim(
    commenter: str,
    assignees: list[str],
    body: str | None,
    first_timers_only: bool = False,
    has_merged_pr: bool = False,
) -> str | None:
    """'assign', 'taken' (someone else has it), 'first_timers_only' (repeat contributor) or None."""
    if not is_claim(body) or commenter in assignees:
        return None
    if assignees:
        return "taken"
    if first_timers_only and has_merged_pr:
        return "first_timers_only"
    return "assign"


def _login(event: dict) -> str | None:
    return (event.get("actor") or event.get("user") or {}).get("login")


def last_activity(assignee: str, events: list[dict]) -> datetime | None:
    """Latest time the assignee was assigned, commented, or referenced the issue from a PR or commit."""
    times = []
    for e in events:
        kind = e.get("event")
        if kind not in ACTIVITY or not e.get("created_at"):
            continue
        who = (e.get("assignee") or {}).get("login") if kind == "assigned" else _login(e)
        if who == assignee:
            times.append(datetime.fromisoformat(e["created_at"].replace("Z", "+00:00")))
    return max(times, default=None)


def has_open_pr(assignee: str, events: list[dict], linked_authors: set[str] = frozenset()) -> bool:
    """An open PR by the assignee that mentions the issue, or is linked to it (including the Development sidebar)."""
    if assignee in linked_authors:
        return True
    for e in events:
        issue = (e.get("source") or {}).get("issue") or {}
        if e.get("event") == "cross-referenced" and issue.get("pull_request") and issue.get("state") == "open":
            if (issue.get("user") or {}).get("login") == assignee:
                return True
    return False


def to_release(
    assignees: list[str],
    events: list[dict],
    now: datetime,
    maintainers: set[str],
    linked_authors: set[str] = frozenset(),
) -> list[str]:
    out = []
    for a in assignees:
        if a in maintainers or has_open_pr(a, events, linked_authors):
            continue
        last = last_activity(a, events)
        if last is None or now - last > STALE:
            out.append(a)
    return out


class GitHub:
    def __init__(self, repo: str, token: str):
        self.repo, self.base, self.token = repo, f"https://api.github.com/repos/{repo}", token

    def call(self, method: str, path: str, data: dict | None = None):
        url = path if path.startswith("https://") else self.base + path
        req = urllib.request.Request(url, method=method, data=json.dumps(data).encode() if data else None)
        req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("Accept", "application/vnd.github+json")
        with urllib.request.urlopen(req) as r:
            body = r.read()
            nxt = re.search(r'<([^>]+)>; rel="next"', r.headers.get("Link", ""))
            return (json.loads(body) if body else None), (nxt.group(1) if nxt else None)

    def pages(self, path: str) -> list:
        items, url = [], path + ("&" if "?" in path else "?") + "per_page=100"
        while url:
            page, url = self.call("GET", url)
            items += page
        return items

    def has_merged_pr(self, login: str) -> bool:
        query = urllib.parse.urlencode({"q": f"repo:{self.repo} is:pr is:merged author:{login}", "per_page": 1})
        data, _ = self.call("GET", f"https://api.github.com/search/issues?{query}")
        return bool(data and data.get("total_count", 0) > 0)

    def linked_pr_authors(self, number: int) -> set[str]:
        owner, name = self.base.rsplit("/", 2)[-2:]
        query = (
            "query($o:String!,$n:String!,$i:Int!){repository(owner:$o,name:$n){issue(number:$i){"
            "closedByPullRequestsReferences(first:20,includeClosedPrs:false){nodes{author{login}}}}}}"
        )
        data, _ = self.call(
            "POST",
            "https://api.github.com/graphql",
            {"query": query, "variables": {"o": owner, "n": name, "i": number}},
        )
        nodes = data["data"]["repository"]["issue"]["closedByPullRequestsReferences"]["nodes"]
        return {(n.get("author") or {}).get("login") for n in nodes}

    def comment(self, number: int, text: str):
        self.call("POST", f"/issues/{number}/comments", {"body": text})


def claim(gh: GitHub, event: dict):
    comment, number = event["comment"], event["issue"]["number"]
    who = comment["user"]["login"]
    if not is_claim(comment.get("body")):
        return
    issue, _ = gh.call("GET", f"/issues/{number}")  # fresh: the event's copy may predate another claim
    assignees = [a["login"] for a in issue.get("assignees") or []]
    labels = {lbl["name"] for lbl in issue.get("labels") or []}
    first_timers_only = FIRST_TIMERS_LABEL in labels
    decision = decide_claim(who, assignees, comment.get("body"))
    if decision == "assign" and first_timers_only:
        try:
            merged = gh.has_merged_pr(who)
        except Exception as err:
            print(f"#{number}: merged PR check failed for @{who}: {err}", file=sys.stderr)
            merged = False
        decision = decide_claim(who, assignees, comment.get("body"), first_timers_only=True, has_merged_pr=merged)
    if decision == "assign":
        gh.call("POST", f"/issues/{number}/assignees", {"assignees": [who]})
        gh.comment(number, ASSIGNED.format(who=who))
    elif decision == "taken":
        gh.comment(number, TAKEN.format(who=who, assignees=", ".join("@" + a for a in assignees)))
    elif decision == "first_timers_only":
        gh.comment(number, FIRST_TIMERS_ONLY.format(who=who, repo=gh.repo))


def release(gh: GitHub, dry_run: bool):
    now = datetime.now(timezone.utc)
    maintainers = {c["login"] for c in gh.pages("/collaborators?permission=push")}
    for issue in gh.pages("/issues?state=open&assignee=*"):
        if issue.get("pull_request"):
            continue
        assignees = [a["login"] for a in issue["assignees"]]
        events = gh.pages(f"/issues/{issue['number']}/timeline")
        linked = gh.linked_pr_authors(issue["number"])
        for who in to_release(assignees, events, now, maintainers, linked):
            print(f"#{issue['number']}: release @{who}{' (dry run)' if dry_run else ''}")
            if not dry_run:
                gh.call("DELETE", f"/issues/{issue['number']}/assignees", {"assignees": [who]})
                gh.comment(issue["number"], RELEASED.format(who=who))


def main(argv: list[str]):
    gh = GitHub(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"])
    if argv[:1] == ["claim"]:
        with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
            claim(gh, json.load(f))
    elif argv[:1] == ["release"]:
        release(gh, "--dry-run" in argv)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
