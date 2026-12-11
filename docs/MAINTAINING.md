# Maintaining ridgehop

The goal is **20+ contributors**. People come back to projects that answer fast, keep easy work available and ship
often. This is the routine that does that, in about 2 hours a week.

## Every day (5 minutes)

- Open https://github.com/notifications and reply to anything new in ridgehop. Target: **first human reply in under
  48 hours**. A short "thanks, looking at it this weekend" counts. Saved replies: [TRIAGE.md](TRIAGE.md).
- Fork PRs need a click to run CI (**Actions → Approve and run**). Review the diff first: workflows from forks run
  with read-only tokens, but don't approve anything that touches `.github/` without reading it.

## Every week (Monday, ~1.5 h)

1. **Report.** Read the pinned `weekly-report` issue, which `.github/workflows/weekly-report.yml` updates every
   Monday: open PRs with how long their first review took, the median time to first review for other people's PRs
   (last 30 days), issues nobody has answered, and good first issues missing a section. Run
   `scripts/weekly_report.sh` locally for the traffic columns too (they need push access).
2. **Zero unanswered.** Every issue or PR from someone else has a reply. Stale claims (14 days of silence) are
   released by the Claims workflow.
3. **Three new good first issues.** Each one has: context, files to touch, acceptance criteria and a hint (copy the
   format of an existing one). Labels: `good first issue` + `difficulty/easy` + an `area/*`. Keep at least 15 open.
   Good sources: TODO/`ponytail:` comments, things you postponed, docs and translations, field data.
4. **Review PRs.** Merge locally with `git merge --no-ff` once CI is green. Thank the author in the PR, and add them
   to the README's contributors table (`npx @all-contributors/cli add <user> <type>`, or comment
   `@all-contributors please add @user for code` if the bot app is installed).

## Merging external PRs without asking

An external PR can be merged by whoever runs this routine (Joaquín or an assistant acting for him) **only if all of
these hold**. Check each one against the diff, not the description:

| # | Rule | How to check |
|---|---|---|
| 1 | CI is green on every job | `gh pr checks <N>` |
| 2 | It closes an existing issue | `Closes #N` in the body, and #N was open before the PR |
| 3 | It only touches the files in that issue's scope | `gh pr diff <N> --name-only` vs the issue's "Files to touch" |
| 4 | It doesn't change `src/ridgehop/itm.py` or the verdict thresholds | no diff in `itm.py`; `MARGIN_OK_DB`, `FRESNEL_OK` and the coverage `BANDS` unchanged |
| 5 | It adds no dependency | no change to `[project] dependencies` / `optional-dependencies` in `pyproject.toml` |
| 6 | It brings tests if it changes code | a change under `src/` comes with a change under `tests/` |

How to merge: fetch the PR into a local branch, `git merge --no-ff` into `main` (never squash, never `--admin`), push.
The contributor stays the author of their commits.

Then, every time:
1. **Thank them in the PR** with something specific: what the change makes possible, not just "thanks!".
2. **Credit them** in the same follow-up commit: `.all-contributorsrc` (+ `npx @all-contributors/cli generate`,
   which updates the three READMEs) and a line under `## [Unreleased]` in `CHANGELOG.md` with `(#N, @user)`.

**Anything that fails a rule is not merged.** Leave a review comment that says which rule and what would fix it (be
kind; most fixes are small), and list the PR for Joaquín in the weekly report. Changes to `itm.py`, thresholds,
dependencies, workflows (`.github/`) or the release process always need his review.

## Every two weeks: release

Even a small release gives new contributors something to point at.

1. Update `CHANGELOG.md`: move "Unreleased" under the new version and **name every contributor** of the release
   (`@user`).
2. Bump the version, tag `vX.Y.Z`, push the tag. The `Release` workflow publishes to PyPI and the MCP registry (see [RELEASING.md](../RELEASING.md)).
3. Check the GitHub release: the notes are generated from merged PRs (`.github/release.yml`) and GitHub adds a
   "New Contributors" section on its own. Add a one-line thank-you at the top.
4. Post a short "what's new + thanks @…" in Discussions → Announcements.

## Every month

- Re-read [ROADMAP.md](../ROADMAP.md); close or relabel issues that no longer fit.
- Look at the traffic referrers in the weekly report: they show which channels actually bring people. Do more of
  what works.
- Invite repeat contributors (2+ merged PRs) to triage: GitHub lets you give the Triage role without write access.

## Numbers to watch

| Metric | Where | Healthy |
|---|---|---|
| Time to first reply | weekly report, "unanswered" | 0 issues waiting > 48 h |
| Open good first issues | label page | ≥ 15 |
| External PRs merged / month | weekly report | growing |
| Contributors | README table, `gh api repos/Joaquincuevas/ridgehop/contributors` | +2 per month gets to 20 in a year |
