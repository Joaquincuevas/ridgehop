# Launch calendar: ridgehop v0.2.0

Chile is UTC−3 in December and January, US Eastern is UTC−5, so **9:00 ET = 11:00 Chile**. Texts are in this folder;
every number is sourced in [SOURCES.md](SOURCES.md). clarent launches Dec 14–18 and esp32-iot-kit Jan 4–6, so nothing
from ridgehop goes out on those days.

| Day | Chile | ET | Channel | Text |
|---|---|---|---|---|
| Sun Dec 6 | 19:00 | 17:00 | MeshChile (done or pending: check) | [meshchile-es.md](meshchile-es.md) |
| **Tue Dec 8** | 11:00 | 09:00 | Show HN | [show-hn.md](show-hn.md) (stay in the thread for the first 3 hours) |
| **Tue Dec 8** | 11:00 | 09:00 | r/meshtastic (with `docs/demo/mesh.gif`) | [reddit-meshtastic.md](reddit-meshtastic.md) |
| **Wed Dec 9** | 11:00 | 09:00 | Meshtastic forum and Discord | [meshtastic-community.md](meshtastic-community.md) |
| **Wed Dec 9** | 12:00 | 10:00 | awesome-mcp-servers: **blocked** until the Glama listing shows "ridgehop" (PR #21750 is a draft) | [awesome-mcp-servers.md](awesome-mcp-servers.md) |
| **Thu Dec 10** | 10:00 | 08:00 | LinkedIn (Spanish) | [linkedin-es.md](linkedin-es.md) |
| **Thu Dec 10** | 12:00 | 10:00 | Hackaday tip (email to tips@hackaday.com) | [hackaday-tip.md](hackaday-tip.md) |
| **Fri Dec 11** | 10:00 | 08:00 | PyCoder's Weekly, Python Weekly, Console.dev (forms) | [newsletters.md](newsletters.md) |
| **Fri Dec 11** | 19:00 | 17:00 | Chilean emergency and amateur radio groups | [chile-emergencias-es.md](chile-emergencias-es.md) |
| **Tue Dec 22** | 11:00 | 09:00 | r/amateurradio | [reddit-amateurradio.md](reddit-amateurradio.md) |
| **Tue Dec 29** | 11:00 | 09:00 | r/mcp | [reddit-mcp.md](reddit-mcp.md) |
| **Tue Jan 12** | 11:00 | 09:00 | r/ClaudeAI | [reddit-claudeai.md](reddit-claudeai.md) |
| **Tue Jan 19** | 11:00 | 09:00 | r/LoRa | [reddit-lora.md](reddit-lora.md) |

Each subreddit is in a different week. Also ready, not scheduled: [x.md](x.md), [contribute.md](contribute.md) (call
for contributors), [outreach.md](outreach.md) (projects and people for integrations).
Prepared answers for the comments: [RESPONSES.md](RESPONSES.md).

Already open on GitHub (no action needed, just answer reviews): Meshtastic docs
[#2857](https://github.com/meshtastic/meshtastic/pull/2857), awesome-meshtastic
[#83](https://github.com/ShakataGaNai/awesome-meshtastic/pull/83) and
[#11](https://github.com/SignalGap/awesome-meshtastic/pull/11).

## First 3 hours after each post

Most of a launch happens in the first hours. For Show HN and r/meshtastic (Tue Dec 8, 11:00–14:00 Chile /
09:00–12:00 ET) keep these open:

- Prepared answers: [RESPONSES.md](RESPONSES.md) (why ITM, vs. the Site Planner, accuracy, without Claude, privacy).
  Adapt them to the question and never paste them unchanged.
- Number sources, in case someone asks "where does that come from?": [SOURCES.md](SOURCES.md).
- Issues board, to link people who offer help or report bugs:
  - good first issues: https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue
  - field data / calibration: https://github.com/Joaquincuevas/ridgehop/issues/25
  - all open issues: https://github.com/Joaquincuevas/ridgehop/issues
- Turn every bug report or feature idea from the comments into an issue right away, and reply with its link.
- Reply to every top-level comment within ~15 minutes; a short, honest "good point, opened #N" beats silence.

## Checklist before each post

- [ ] CI green on main, `uvx ridgehop --version` → 0.2.0.
- [ ] Re-read the channel's rules (self-promotion, flair, link posts).
- [ ] Never ask for upvotes or stars; ask for feedback, field data and contributors.
- [ ] Be online for 2–3 hours after posting to answer.
