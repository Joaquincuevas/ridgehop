---
title: Where to put a Meshtastic or MeshCore repeater
description: How to pick a repeater spot in hills, on flat land or on a roof, with signal margins computed over real terrain, and how to test it before you climb.
---

# Where to put a Meshtastic or MeshCore repeater

*Not sure you need one yet? Read [why is my Meshtastic range so short](why-is-my-meshtastic-range-so-short.md) first.*

Put it where the terrain leaves a clear path to every place you want to connect. In hills that comes down to the exact
spot on the ridge: 100 m to one side can cut off a whole town. On flat land there is no ridge to use, so you gain range
by raising the antenna.

Check the spot on a map, then go there with a radio in your hand. Leave the drilling for last.

**[Open the map and try your own two places](../playground/index.html)**. It's free, there's no account, and nothing to
install.

!!! note "About the numbers on this page"
    They come from ridgehop, which runs a radio model over real terrain data. Nobody measured these links on the air.

    Each figure is a **margin**: how far the signal is above the weakest one the radio can still decode. At 0 dB the
    link is right on the edge. ridgehop calls a link reachable from +10 dB.

    Unless a table says otherwise: Meshtastic `LONG_FAST`, US band, 22 dBm, 2 dBi antennas, 2 m above the ground.

## Start with who has to hear it

Write down the two or three places that matter. Your house, a friend's house, the trailhead where you always lose the
mesh.

Then judge every spot by its worst side. A hill with +50 dB towards you and nothing towards your friend connects nobody.

## In hills, stay on the crest

Hollywood and Burbank, in Los Angeles, are 9.1 km apart with the Hollywood Hills in between. From one street to the
other the model gives −27.7 dB, because the ridge stands about 350 m above the straight line. Going from 22 to 30 dBm
adds 8 dB, and the link is still dead.

So we tried a repeater on the hills, with a 2 m antenna:

| Repeater at | To Hollywood | To Burbank |
|---|---:|---:|
| Griffith Observatory | +53.6 dB | −19.1 dB |
| **1.** 100 m south of the crest | +37.9 dB | −32.9 dB |
| **2. On the crest, near Mount Lee** | **+50.0 dB** | **+48.7 dB** |
| **3.** 100 m north of the crest | −35.2 dB | +48.9 dB |

Only the crest connects both.

![Cross-section of the ridge between Hollywood and Burbank with three repeater spots. Only the one on the crest sees both sides.](../assets/guides/ridge-crest-repeater.svg)

The observatory looks perfect when you stand there, with all of Hollywood at your feet. The ridge behind it hides
Burbank. A 30 m mast at the observatory doesn't fix that either: −19.7 dB.

Spots 1 and 3 are only 100 m from spot 2, and each of them loses a town. Even 50 m off the crest is too much here.

What to take from it:

- **Look for the ridge that both places can see.** It's often not the highest one around. We worked through a case where
  [the highest hill was the worst choice](why-highest-hill-is-not-best-repeater.md).
- **Mount it on the crest itself,** not on the flat bit just below where the car fits.
- **Pick the easy spot when several work.** For these two places the map lists four within 2 dB of each other. You'll be
  back to change a battery or a broken antenna, so the one with a path wins.

[See this example on the map](../playground/index.html#a=34.1017,-118.3267&b=34.1819,-118.309&preset=meshtastic/US/LONG_FAST&ha=2&hb=2&spot=2).
It's here to show how terrain works. That summit is a
[city communications site, closed to the public](https://en.wikipedia.org/wiki/Mount_Lee), so please don't plan a node on it.

## How high? On flat land, as high as you can

With no hills, the ground itself gets in the way after a few kilometres. This is farmland west of Fargo, North Dakota,
with a repeater at different heights and someone holding a radio at 2 m. Each figure is the median of 12 directions:

| Repeater antenna | At 10 km | At 20 km |
|---|---:|---:|
| 2 m, a fence post | +5.4 dB | −9.3 dB |
| 5 m, a low roof | +13.0 dB | −2.6 dB |
| 10 m, a tall roof | +19.5 dB | +2.2 dB |
| 20 m, a silo or a tower | +26.1 dB | +9.7 dB |

At 5 km all four are fine. At 10 km, going from 2 m to 10 m adds 14 dB. Going from 22 to 30 dBm adds 8 dB, and only in
one direction, since the other radio still has to answer you.

That's why flat-land groups talk so much about grain elevators and water towers. If you know who runs one, ask.

## In town, clear your own roof first

The map can't tell you much about a single street. Its terrain data has one height every 30 m or so, which is too coarse
for the chimney next to your antenna.

What's close to the antenna matters more than you'd think. Move the Burbank end of the example 140 m, to City Hall, and
the terrain data puts something about 3 m above the line, some 30 m in front of the antenna. The margin drops from +48.7
to +2.5 dB. Raise that antenna from 2 m to 10 m and the +48.7 dB comes back.

So in town:

- Put the antenna outside, above your own roof line, with nothing right in front of it.
- Keep it away from metal: roof sheets, water tanks, solar panels.
- Keep the coax short. Every dB lost in the cable comes straight off the margin.

## Check your spot on the map

1. Open the [web map](../playground/index.html) and click your first place, then the second one. You can also type the
   coordinates.
2. Choose the preset for your region and press **Check link**. If it says reachable, you may not need a repeater at all.
3. If it doesn't reach, press **Find a spot**. It tries the high points around both places and lists up to five, with the
   margin to each side.
4. If you already have a roof or a hill in mind, put it in as one of the two points and check it against each place.

Look at the line that says how many points 40 m away also connect. If few of them do, the spot is a narrow crest like the
one above, and you'll need to be exact when you get there.

In a terminal, the same search is:

```bash
uvx ridgehop repeater 34.1017,-118.3267 34.1819,-118.309 --preset meshtastic/US/LONG_FAST --repeater-height 2
```

The map and the command use different terrain data, so expect small differences, and bigger ones near a crest.

## Test it before you drill

Take the repeater up with its real antenna and tie it to a pole. Leave someone at each place with a radio, and send
messages both ways for a while. On Meshtastic, the
[range test module](https://meshtastic.org/docs/configuration/module/range-test/) can send them for you.

If it only just works on a clear day with nobody around, keep looking. Wet leaves and a busier channel will take some of
that margin away.

Then [tell us how it went](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml), above all if
the map was wrong. So far we've compared ridgehop with 16 measured links. It called 11 of them reachable, and 10 of those
worked. They come from only two places, so [every new one counts](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/accuracy-report.md).

## Meshtastic or MeshCore?

A good spot is good for both. Two things change.

**The role.** On MeshCore, companion radios [don't repeat](https://docs.meshcore.io/faq/), so the node you leave up there
needs the repeater firmware. On Meshtastic every normal node already helps to repeat. Their advice is to stay on
[`CLIENT` when in doubt](https://meshtastic.org/blog/choosing-the-right-device-role/) and keep `ROUTER` for places like a
tower on a mountain. A strong node on your own roof can be `CLIENT_BASE`.

**The settings.** MeshCore's recommended USA/Canada preset (SF7, 62.5 kHz) needs about 4 dB more signal than `LONG_FAST`,
by the same formula ridgehop uses for every preset. At the same power, take 4 dB off the tables above.

## What the map can't tell you

- **Trees and walls.** Big woods and blocks of buildings show up as height in the terrain data. The signal lost going
  through leaves or a wall isn't counted, so expect less than the number when there are any in the way.
- **Noise.** A hilltop full of other antennas can drown a weak signal.
- **Permission.** Find out who owns the place before you leave anything there.

*Every figure is saved in
[`article-where-to-put-a-repeater.json`](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/article-where-to-put-a-repeater.json),
with the coordinates and the settings. Terrain: Copernicus GLO-30. Model: Longley-Rice (ITM), explained in
[ITM in 10 minutes](itm-in-10-minutes.md).*
