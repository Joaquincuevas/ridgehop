"""Thank outside contributors when their PR is merged, run by .github/workflows/merged-thanks.yml (standard library
only, with the workflow's GITHUB_TOKEN).

The comment points to the next issue to take and, on someone's first merge only, asks once for a star if they
haven't starred the repo yet. Nothing is ever gated on starring. Maintainers' own PRs and bots get no comment.

Usage: python3 scripts/merged_thanks.py   (reads the pull_request event from GITHUB_EVENT_PATH)
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request

TEAM = {"OWNER", "MEMBER", "COLLABORATOR"}
SEARCH = "https://github.com/{repo}/issues?q=is%3Aissue+is%3Aopen+no%3Aassignee+label%3A%22{label}%22"


def should_thank(pr: dict) -> bool:
    user = pr.get("user") or {}
    return bool(pr.get("merged")) and user.get("type") != "Bot" and pr.get("author_association") not in TEAM


def message(who: str, repo: str, merged: int, starred: bool) -> str:
    gfi = SEARCH.format(repo=repo, label="good+first+issue") + "+-label%3Afirst-timers-only"
    hw = SEARCH.format(repo=repo, label="help+wanted")
    if merged <= 1:
        lines = [
            f"Merged, thanks @{who}! That's your first contribution to ridgehop. You'll get a row in the contributors "
            "table and your name in the CHANGELOG.",
            "",
            f"Want another one? Try a [help wanted]({hw}) issue, or a [good first issue]({gfi}) if you'd like "
            "something small. Comment \"I'd like to take this\" and it's yours.",
        ]
        if not starred:
            lines += ["", "If you enjoyed it, a ⭐ on the repo helps other LoRa and Meshtastic folks find ridgehop."]
    else:
        lines = [
            f"Merged, thanks @{who}! That's {merged} merged PRs here.",
            "",
            f"Up for something bigger next? The [help wanted]({hw}) issues are where the interesting work is.",
        ]
    return "\n".join(lines)


def call(method: str, url: str, token: str | None, data: dict | None = None):
    req = urllib.request.Request(url, method=method, data=json.dumps(data).encode() if data else None)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    with urllib.request.urlopen(req) as r:
        body = r.read()
        return json.loads(body) if body else None


def merged_count(repo: str, who: str, token: str) -> int:
    q = urllib.parse.urlencode({"q": f"repo:{repo} is:pr is:merged author:{who}", "per_page": 1})
    return call("GET", f"https://api.github.com/search/issues?{q}", token).get("total_count", 1)


def has_starred(repo: str, who: str) -> bool | None:
    """True or False from the public stargazer list, or None if GitHub won't say (the ask is then skipped).

    Asked without the workflow token: the GITHUB_TOKEN of a pull_request_target run gets 403 on this endpoint.
    """
    try:
        return _in_stargazers(repo, who)
    except (urllib.error.URLError, ValueError) as e:
        print(f"could not read stargazers ({e}); skipping the star ask")
        return None


def _in_stargazers(repo: str, who: str) -> bool:
    page = 1
    while True:
        users = call("GET", f"https://api.github.com/repos/{repo}/stargazers?per_page=100&page={page}", None)
        if any(u.get("login", "").lower() == who.lower() for u in users):
            return True
        if len(users) < 100:
            return False
        page += 1


def main():
    repo, token = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        pr = json.load(f)["pull_request"]
    if not should_thank(pr):
        print("nothing to do")
        return
    who = pr["user"]["login"]
    starred = has_starred(repo, who)
    body = message(who, repo, merged_count(repo, who, token), starred is not False)
    call("POST", f"https://api.github.com/repos/{repo}/issues/{pr['number']}/comments", token, {"body": body})
    print(f"#{pr['number']}: thanked @{who}")


if __name__ == "__main__":
    main()
