---
title: "Meshtastic range calculator: how it works and what it ignores"
description: What a Meshtastic range calculator adds up, one worked example over Portland, Oregon, and the things it can't see. Free, no account, nothing to install.
---

# Meshtastic range calculator: how it works and what it ignores

A range calculator answers one question: with these two radios in these two places, is there enough signal left at the
other end? It can't give you one number for "Meshtastic range", because the ground in between changes the answer.

**[Try it with your own two places](../playground/index.html)**. There's no account and nothing to install.

## What it adds up

Take a radio on Mount Tabor in Portland, Oregon, and another one downtown, 6.6 km away. Both use Meshtastic `LONG_FAST`,
the US band, 22 dBm, and stand 2 m above the ground.

| Step | Value |
|---|---:|
| Transmit power | 22 dBm |
| Two 2 dBi antennas | +4 dB |
| Cables and connectors | −2 dB |
| Lost on the way | −108.1 dB |
| **Signal that arrives** | **−84.1 dBm** |
| Weakest signal `LONG_FAST` can decode | −131.0 dBm |
| **Margin** | **+46.9 dB** |

The margin is what matters. At 0 dB the link is right on the edge. ridgehop calls a link reachable from +10 dB, which is
a rule of thumb and leaves some room for what the model can't see.

Everything in that table comes from the radio settings except one line, the loss on the way. That's the hard part.

## Why the ground decides

Now move the second radio to Beaverton, 16.6 km away. The West Hills are in between, and they stand 214 m above the
straight line.

| Mount Tabor to Beaverton | Margin |
|---|---:|
| `LONG_FAST`, 22 dBm | −15.0 dB |
| `LONG_SLOW` | −9.5 dB |
| 1 W | −7.0 dB |
| `LONG_SLOW` and 1 W | −1.5 dB |

None of them gets through. A third radio on the West Hills does. With its antenna 5 m up, both hops get a margin above +44 dB.

A calculator that only asks for power, antennas and preset can't tell you this. To it, Beaverton is just a bit farther
than downtown. ridgehop reads the terrain between the two points and runs it through the Longley-Rice model, the same one
behind the official [Meshtastic Site Planner](https://site.meshtastic.org/).

[See the Beaverton link on the map](../playground/index.html#a=45.5118,-122.5936&b=45.4871,-122.8037&preset=meshtastic/US/LONG_FAST&ha=2&hb=2).

## What it ignores

- **Being indoors.** The calculator assumes both antennas are outside. Take off about 12 dB for an older house and 28 dB
  for a modern, well insulated one.
- **Buildings and trees near you.** Large blocks and woods show up as height in the terrain data. What the signal loses
  going through them isn't counted. With the experimental `--clutter` option, the downtown link drops from +46.9 to
  +29.5 dB.
- **Noise.** A busy city has more of it than the model assumes.
- **Other people's radios.** A link can have plenty of margin and still lose messages when the channel is crowded.
- **Your antenna.** If it's bad, or made for another band, the real number is lower than the one you typed.

## How much to trust it

Trust a big number more than a small one. At +40 dB, a wall or some trees won't change the answer. At +5 dB, go and test it.

So far we've compared ridgehop with 16 measured links. It called 11 of them reachable, and 10 of those worked. They come
from only two places, so more tests help a lot. If you try yours,
[tell us how it went](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml), above all if the map
was wrong.

If your link doesn't reach, read [why is my Meshtastic range so short?](why-is-my-meshtastic-range-so-short.md) or
[where to put a repeater](where-to-put-a-repeater.md).

*Every figure is saved in
[`article-meshtastic-range-calculator.json`](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/article-meshtastic-range-calculator.json),
with the coordinates and the settings. Terrain: Copernicus GLO-30. Model: Longley-Rice (ITM), explained in
[ITM in 10 minutes](itm-in-10-minutes.md). The map uses different terrain data, so expect small differences.*
