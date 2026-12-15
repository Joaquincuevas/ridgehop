"""Issue claims, run by .github/workflows/claims.yml with the workflow's GITHUB_TOKEN (standard library only).

  claim    on a new comment: "I'd like to take this" (or /claim) assigns the issue to the commenter if it is free.
  release  daily: unassigns anyone with no activity on their issue for 14 days (no comment, no linked PR or commit).
           Maintainers (write access) and assignees with an open PR that references the issue are never released.

Usage: python3 scripts/claims.py claim | release [--dry-run]
"""

import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

STALE = timedelta(days=14)
CLAIM = re.compile(
    r"(i'?d like to (take|work on) (this|it)|i'?ll take (this|it)|can i (take|work on) (this|it)|^/claim\b)",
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
RELEASED = (
    "Hi @{who}, I've unassigned this after 14 days without activity so someone else can pick it up. No problem at "
    'all: comment "I\'d like to take this" to claim it again.'
)
ACTIVITY = {"commented", "cross-referenced", "referenced", "assigned"}


def is_claim(body: str | None) -> bool:
    return bool(CLAIM.search(body or ""))


def decide_claim(commenter: str, assignees: list[str], body: str | None) -> str | None:
    """'assign', 'taken' (someone else has it) or None (not a claim, or already theirs)."""
    if not is_claim(body) or commenter in assignees:
        return None
    return "taken" if assignees else "assign"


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
        self.base, self.token = f"https://api.github.com/repos/{repo}", token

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
    issue, _ = gh.call("GET", f"/issues/{number}")  # fresh: the event's copy may predate another claim
    assignees = [a["login"] for a in issue.get("assignees") or []]
    decision = decide_claim(who, assignees, comment.get("body"))
    if decision == "assign":
        gh.call("POST", f"/issues/{number}/assignees", {"assignees": [who]})
        gh.comment(number, ASSIGNED.format(who=who))
    elif decision == "taken":
        gh.comment(number, TAKEN.format(who=who, assignees=", ".join("@" + a for a in assignees)))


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
