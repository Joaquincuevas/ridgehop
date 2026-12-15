# Call for first-time contributors

Drafts for the `first-timers-only` batch. **Nothing here has been posted.** Post as yourself, say you maintain the
project, and answer comments the same day if you can. Check each community's rules right before posting; they change.

Links used below:

- First-timers-only issues: https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only
- Good first issues: https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue
- Walkthrough: https://github.com/Joaquincuevas/ridgehop/blob/main/CONTRIBUTING.md#your-first-contribution-in-10-minutes

Before posting anywhere, open the first-timers-only link and check that at least 5 issues are still unassigned.

## r/meshtastic

**Before posting:** read https://www.reddit.com/r/meshtastic/about/rules and the sidebar. Use the
"Self-Promotion" flair if the subreddit still has it. Don't post in the same week as another ridgehop post there.

**Steps:** https://www.reddit.com/r/meshtastic/submit → Text → paste the title and body → flair → Post.

**Title**

```
Looking for first-time contributors: add your region's presets or a translation to ridgehop (open-source link planner)
```

**Body**

```markdown
I maintain **ridgehop**, a free, MIT-licensed tool that checks whether a Meshtastic/LoRa link works over real terrain
(Longley-Rice / ITM on Copernicus 30 m elevation) and suggests repeater sites. It runs as a CLI, a Python library or an
MCP server.

Some of the most useful contributions so far came from people who had never sent a pull request: a regional preset, a
real link from their area, a translated README. I have opened a batch of small issues for exactly that:

- **Radio presets** for regions ridgehop doesn't cover yet (each issue links the official source to copy from)
- **Translations** of the contributing guide and the field report guide
- **Docs and tests**: small, self-contained, with the exact files to touch

Each issue has the files to edit, an existing file to copy, step-by-step instructions and a checklist. Most need only
a browser. Issues labelled first-timers-only are reserved for people with no merged PR in the project yet, one each.
Comment on one and it is assigned to you.

First-timers-only: https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only
How to send your first PR: https://github.com/Joaquincuevas/ridgehop/blob/main/CONTRIBUTING.md#your-first-contribution-in-10-minutes

Not a coder? A real link report (two points, your preset, whether it worked) helps calibrate the model too.
```

## r/LoRa

**Before posting:** read https://www.reddit.com/r/LoRa/about/rules. The subreddit is small and technical: lead with
the radio work, not the project.

**Steps:** https://www.reddit.com/r/LoRa/submit → Text → paste → Post.

**Title**

```
Small open-source tasks for LoRa folks: LoRaWAN regional presets (RU864, EU433, CN470) for a terrain link planner
```

**Body**

```markdown
ridgehop is an MIT-licensed planner that predicts LoRa link margin over real terrain (ITM / Longley-Rice, Copernicus
GLO-30) for Meshtastic, MeshCore and LoRaWAN radios.

Its LoRaWAN presets cover AU915, US915, KR920 and IN865 today. I have opened small issues to add more regional plans
from the LoRa Alliance Regional Parameters and The Things Stack frequency plans: each one says which table to read,
which YAML block to copy and how to check it with the tests. They take about an hour if you know the band.

Issues: https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue
Some are reserved for people sending their first ever PR: https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only

If you spot a wrong value in the existing presets, an issue with the source is just as welcome.
```

## r/opensource

**Before posting:** read https://www.reddit.com/r/opensource/about/rules and the sidebar. Use the "Promotional" flair
if required, and keep the post about contributing, not about the product.

**Steps:** https://www.reddit.com/r/opensource/submit → Text → paste → flair → Post.

**Title**

```
First PR ever? A small Python/radio project with issues reserved for first-timers, each with step-by-step instructions
```

**Body**

```markdown
I maintain ridgehop (MIT, Python), a tool that predicts whether two radios can reach each other over real terrain. It is
used by people who build Meshtastic and LoRa networks.

I want the project to be a good place for a first open-source contribution, so I have opened a batch of issues labelled
**first-timers-only**: reserved for people with no merged PR in the project yet, one per person. Each issue lists:

- why it matters, in one or two lines
- the exact files to touch and an existing file to copy
- step-by-step instructions and a checklist
- the commands to run the tests locally (CI runs them too)

They cover translations (French, German, Chinese, Hindi, Spanish, Portuguese), docs, small tests and radio presets.
Many need only a browser: the contributing guide walks you through editing on GitHub and opening the PR.

Issues: https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only
Walkthrough: https://github.com/Joaquincuevas/ridgehop/blob/main/CONTRIBUTING.md#your-first-contribution-in-10-minutes

Every contributor goes in the README's contributors table and the CHANGELOG. Reviews usually happen within a few days,
and questions in the PR are welcome.
```

## Meshtastic Discord

**Before posting:** join from https://meshtastic.org (Community → Discord). Read the rules channel and post in the
channel meant for community projects or self-promotion (check the channel list; don't post in support channels).

**Steps:** open the channel → paste the message → send. Don't cross-post to several channels.

```markdown
Hi all! I maintain **ridgehop**, an open-source (MIT) tool that checks Meshtastic links over real terrain and suggests
repeater sites.

I've opened a batch of small, well-described issues for people who'd like to make their first open-source
contribution: regional presets, translations, docs and tests. Each one says which file to edit, what to copy and how
to check it; most need only a browser. Issues labelled first-timers-only are kept for people with no merged PR yet.

https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only

A real link report from your area (two points, preset, worked or not) is also a great first contribution. Happy to
help anyone through their first PR here or in the issue.
```

## goodfirstissue.dev

Lists repositories that meet its criteria and shows their beginner issues.

**Criteria** (from https://github.com/deepsourcelabs/good-first-issue#adding-a-new-project): at least 3 open issues
with beginner labels, **at least 10 contributors**, a README with setup instructions, a CONTRIBUTING.md, recent
activity and an open-source license. ridgehop has 11 people with commits on `main`, a README, CONTRIBUTING.md and an
MIT license.

**Steps**

1. Open the submission form linked from the project README:
   https://docs.google.com/forms/d/e/1FAIpQLSfHSt8UHvACokWv8uwiImidTIhuSCAUXnvSGs-TULshdLl9Qw/viewform?usp=header
2. Repository: `Joaquincuevas/ridgehop` (URL: https://github.com/Joaquincuevas/ridgehop).
3. If the form asks for a description, use: *Plan LoRa and Meshtastic links over real terrain with a validated
   propagation model (CLI, Python library and MCP server).*
4. Submit. Approval is manual; once listed, issues labelled `good first issue` show up automatically.

## up-for-grabs.net

Lists projects through a pull request to its repository. Steps from
https://github.com/up-for-grabs/up-for-grabs.net/blob/gh-pages/docs/list-a-project.md:

1. Signed in to GitHub, open https://github.com/up-for-grabs/up-for-grabs.net/tree/gh-pages/_data/projects
2. Click **Add file → Create new file** and name it `ridgehop.yml`.
3. Paste:

   ```yaml
   name: ridgehop
   desc: Plan LoRa and Meshtastic radio links over real terrain with the Longley-Rice (ITM) propagation model. CLI, Python library and MCP server.
   site: https://github.com/Joaquincuevas/ridgehop
   tags:
     - python
     - lora
     - meshtastic
     - radio
     - gis
     - mcp
     - documentation
     - translation
   upforgrabs:
     name: good first issue
     link: https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue
   ```

4. Click **Commit changes… → Propose changes**, then **Create pull request** with the title `Add ridgehop`.
5. Their CI validates the file (tags lowercase, no spaces; the label must exist). Answer review comments in that PR.

## firsttimersonly.com

The site has no submission form or project list. It asks maintainers to label a few issues `first-timers-only`,
advertise them and add its badge to the README. All three are done in the onboarding PR, so:

1. Keep at least a few `first-timers-only` issues open and unassigned (open new ones as they get taken).
2. Mention the label when you post the drafts above; GitHub search for `label:first-timers-only` is how people
   following the movement find issues.
3. Optional: when a first-timer's PR is merged, thank them publicly (the CHANGELOG and contributors table already do).
