#!/usr/bin/env bash
# Weekly health report for the maintainer's three repos (see docs/MAINTAINING.md).
# Needs: gh (logged in; push access for the traffic API, otherwise those columns show "-"), jq and python3.
# Usage: scripts/weekly_report.sh [owner] [repo ...]
# Prints Markdown: the summary table, then open PRs, time to first review, unanswered issues and good first issues
# missing a section for each repo (scripts/weekly_report.py). .github/workflows/weekly-report.yml posts it to the
# pinned "Weekly report" issue every Monday.
set -euo pipefail
owner="${1:-Joaquincuevas}"; shift || true
repos=("$@"); [[ ${#repos[@]} -gt 0 ]] || repos=(ridgehop clarent esp32-iot-kit)
since=$(date -u -v-7d +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || date -u -d '7 days ago' +%Y-%m-%dT%H:%M:%SZ)

echo '```'
printf '%-15s %6s %6s %8s %8s %8s %9s %8s\n' repo stars forks contrib ext_open ext_7d_cl views_14d uniq_14d
for repo in "${repos[@]}"; do
  r="$owner/$repo"
  read -r stars forks < <(gh api "repos/$r" -q '"\(.stargazers_count) \(.forks_count)"')
  contrib=$(gh api "repos/$r/contributors?per_page=100&anon=1" --paginate -q '.[] | select(.type != "Bot") | .login // .email' | wc -l | tr -d ' ')
  # External = PRs whose author is not the owner and not a bot.
  ext_open=$(gh pr list -R "$r" --state open --limit 200 --json author \
    -q "[.[] | select(.author.login != \"$owner\" and (.author.is_bot | not))] | length")
  ext_closed=$(gh pr list -R "$r" --state closed --limit 200 --json author,closedAt \
    -q "[.[] | select(.author.login != \"$owner\" and (.author.is_bot | not) and .closedAt >= \"$since\")] | length")
  traffic=$(gh api "repos/$r/traffic/views" -q '"\(.count) \(.uniques)"' 2>/dev/null) || traffic="- -"
  read -r views uniques <<<"$traffic"
  printf '%-15s %6s %6s %8s %8s %8s %9s %8s\n' "$repo" "$stars" "$forks" "$contrib" "$ext_open" "$ext_closed" \
    "$views" "$uniques"
done
echo
echo "Top referrers (14 days):"
for repo in "${repos[@]}"; do
  refs=$(gh api "repos/$owner/$repo/traffic/popular/referrers" -q ".[:3][] | \"  $repo: \(.referrer) (\(.uniques) uniques)\"" \
    2>/dev/null) || refs="  $repo: - (needs push access)"
  echo "$refs"
done
echo '```'

query='query($o: String!, $n: String!) { repository(owner: $o, name: $n) {
  open: pullRequests(states: OPEN, first: 100) { ...pr }
  recent: pullRequests(last: 100, orderBy: {field: CREATED_AT, direction: ASC}) { ...pr }
  issues(states: OPEN, first: 100) { nodes {
    number title body createdAt author { __typename login } labels(first: 20) { nodes { name } }
    comments(first: 30) { nodes { author { __typename login } } } } } } }
fragment pr on PullRequestConnection { nodes {
  number title state isDraft createdAt author { __typename login }
  reviews(first: 20) { nodes { submittedAt author { __typename login } } }
  comments(first: 20) { nodes { createdAt author { __typename login } } } } }'
for repo in "${repos[@]}"; do
  echo; echo "## $repo"; echo
  gh api graphql -f query="$query" -f o="$owner" -f n="$repo" | python3 "$(dirname "$0")/weekly_report.py" "$owner"
done
