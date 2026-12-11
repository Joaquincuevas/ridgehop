# Triage

Goal: every new issue or PR gets a human reply within **48 hours** (the Welcome workflow only covers first-timers).

## Labels

| Label | Use it when |
|---|---|
| `good first issue` | Scoped, with files to touch, acceptance criteria and a hint. Someone new can finish it in an afternoon. |
| `help wanted` | Real work the maintainer won't get to soon. |
| `roadmap` | Large item; the design is discussed in the issue before code. |
| `difficulty/easy` · `/medium` · `/hard` | Rough size. |
| `area/*` | Which part of the code it touches. |
| `field-data` | Real-world measurements or reports; no code needed. |
| `documentation` | Docs, examples, translations. |

## Saved replies

Paste these into GitHub's saved replies (Settings → Saved replies) or copy them from here.

**Thanks, triaged**
> Thanks for the report! I can reproduce it and labeled it `<area>`. If you'd like to fix it yourself, the relevant code is in `<path>`. Comment here and I'll assign it to you.

**Need more info**
> Thanks! To dig in I need: the exact command or tool call, the full output or error, and the output of `ridgehop --version` (or `uvx ridgehop --version`). I'll close this in 14 days if we can't reproduce it, and reopen it as soon as there's more info.

**Claiming an issue**
> It's yours, @user! 🎉 I've assigned it to you. If you get stuck, ask here or in Discussions; draft PRs are welcome early. If plans change, just say so and I'll unassign it, no problem.

**Stale claim (after 14 days of silence)**
> Hi @user, are you still working on this? No pressure. If I don't hear back in 7 days I'll unassign it so someone else can pick it up, and you're welcome to reclaim it later.

**Duplicate**
> Thanks! This is tracked in #N, so I'll close this one. Please add any extra details there.

**Out of scope**
> Thanks for the idea! It's outside what this project aims to do (see ROADMAP.md), so I'll close it. It could fit as a separate tool, though, and I'd be happy to link to it from the README.

**PR review: changes requested**
> Thanks a lot for this! A few small things before merging: <list>. Ping me when it's updated. If you're short on time I can push the last fixes to your branch myself.

**PR merged**
> Merged, thank you @user! 🎉 You're now in the contributors table. If you'd like another one, <issue link> is related.
