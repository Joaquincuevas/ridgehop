"""Markdown sections of the weekly report, from the JSON of the GraphQL query in scripts/weekly_report.sh.

Usage: gh api graphql ... | python3 scripts/weekly_report.py OWNER [--now 2026-12-14T00:00:00Z]

- Open PRs, with their age and how long the first review took (or how long they have been waiting).
- Time to first review for PRs from other people opened in the last 30 days: the first review or comment by a person
  who is not the author (bots don't count).
- Unanswered issues: open issues from other people with no comment from anyone else (bots don't count).
- Good first issues missing a section (files to touch, acceptance criteria, hint, estimated time).
"""

import json
import statistics
import sys
from datetime import datetime, timedelta

WINDOW = timedelta(days=30)
RECENT = 100  # PRs read by the `recent` query in weekly_report.sh
SECTIONS = ("Files to touch", "Acceptance criteria", "Hint", "Estimated time")


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def human(actor: dict | None) -> str | None:
    """Login of a person, or None for bots and deleted accounts."""
    if not actor or actor.get("__typename") == "Bot":
        return None
    return actor.get("login")


def first_review(pr: dict) -> datetime | None:
    author = human(pr.get("author"))
    nodes = [(n.get("submittedAt"), n) for n in pr["reviews"]["nodes"]]  # a pending review has no submittedAt
    nodes += [(n["createdAt"], n) for n in pr["comments"]["nodes"]]
    times = [ts(t) for t, n in nodes if t and human(n.get("author")) not in (None, author)]
    return min(times, default=None)


def hours(d: timedelta) -> str:
    h = d.total_seconds() / 3600
    return f"{h:.0f} h" if h < 48 else f"{h / 24:.1f} d"


def external(item: dict, owner: str) -> bool:
    login = human(item.get("author"))
    return login is not None and login.lower() != owner.lower()  # logins are case-insensitive


def report(repo: dict, owner: str, now: datetime) -> str:
    prs = list({p["number"]: p for p in repo["open"]["nodes"] + repo["recent"]["nodes"]}.values())
    out = [f"### Open PRs ({sum(p['state'] == 'OPEN' for p in prs)})", ""]
    rows = []
    for p in prs:
        if p["state"] != "OPEN":
            continue
        first = first_review(p)
        review = hours(first - ts(p["createdAt"])) if first else f"waiting {hours(now - ts(p['createdAt']))}"
        who = (p.get("author") or {}).get("login", "ghost")
        draft = " (draft)" if p["isDraft"] else ""
        rows.append(f"| #{p['number']} | {p['title']}{draft} | @{who} | {hours(now - ts(p['createdAt']))} | {review} |")
    out += ["| PR | Title | Author | Age | First review |", "|---|---|---|---|---|", *rows] if rows else ["None."]

    waits = []
    for p in prs:
        if external(p, owner) and now - ts(p["createdAt"]) <= WINDOW:
            first = first_review(p)
            if first:
                waits.append(first - ts(p["createdAt"]))
    pending = sum(1 for p in prs if p["state"] == "OPEN" and external(p, owner) and not first_review(p))
    out += ["", "### Time to first review (PRs from other people, last 30 days)", ""]
    if waits:
        out.append(
            f"{len(waits)} reviewed: median {hours(statistics.median(waits))}, slowest {hours(max(waits))}. "
            f"{pending} open without a review yet."
        )
    else:
        out.append(f"No reviewed PRs from other people in the last 30 days. {pending} open without a review yet.")
    recent = repo["recent"]["nodes"]
    if len(recent) >= RECENT and now - min(ts(p["createdAt"]) for p in recent) < WINDOW:
        out.append(f"Only the latest {RECENT} PRs were read, so older PRs from the last 30 days are missing.")

    issues = repo["issues"]["nodes"]
    unanswered = [
        i
        for i in issues
        if external(i, owner)
        and not any(human(c.get("author")) not in (None, human(i["author"])) for c in i["comments"]["nodes"])
    ]
    out += ["", f"### Unanswered issues ({len(unanswered)})", ""]
    out += [
        f"- #{i['number']} {i['title']} (@{i['author']['login']}, {hours(now - ts(i['createdAt']))})"
        for i in unanswered
    ]
    out += [] if unanswered else ["None."]

    gfi = [i for i in issues if "good first issue" in {label["name"] for label in i["labels"]["nodes"]}]
    missing = [(i, [s for s in SECTIONS if f"## {s}".lower() not in (i["body"] or "").lower()]) for i in gfi]
    missing = [(i, m) for i, m in missing if m]
    out += ["", f"### Good first issues missing a section ({len(missing)} of {len(gfi)})", ""]
    out += [f"- #{i['number']} {i['title']}: {', '.join(m)}" for i, m in missing] or ["None."]
    return "\n".join(out) + "\n"


def main(argv: list[str]):
    owner = argv[0]
    now = ts(argv[argv.index("--now") + 1]) if "--now" in argv else datetime.now().astimezone()
    print(report(json.load(sys.stdin)["data"]["repository"], owner, now))


if __name__ == "__main__":
    main(sys.argv[1:])
