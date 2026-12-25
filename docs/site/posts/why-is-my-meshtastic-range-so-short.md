---
title: Why is my Meshtastic range so short?
description: Walls, hills and a low antenna cut Meshtastic range, and more power rarely makes up for it. What each one costs in km over real terrain, and what to fix first.
---

# Why is my Meshtastic range so short?

Usually because the radio is indoors, close to the ground, or has a hill in the way. A stronger radio rarely makes up for
any of the three.

If you only get a few blocks, that's normal. The Minneapolis–St. Paul group tells newcomers to expect
[a few blocks at most](https://mspmesh.org/myths/) from a pocket radio used indoors. The good news is that the first
things to try are free.

**[Check your own two places on the map](../playground/index.html)**. There's no account and nothing to install.

!!! note "About the numbers on this page"
    They come from ridgehop, which runs a radio model over real terrain data. Nobody measured these links on the air.

    Each **margin** is how far the signal is above the weakest one the radio can still decode. At 0 dB the link is right
    on the edge. ridgehop calls a link reachable from +10 dB.

    Unless a line says otherwise: Meshtastic `LONG_FAST`, US band, 22 dBm, 2 dBi antennas, 2 m above the ground.

## First, make sure it's a range problem

Take two of your radios outside, about 500 m apart, where you can see one from the other. On flat ground the model leaves
more than 50 dB to spare there. If messages don't get through, look at the radios, because distance isn't the cause:

- **Region and preset.** Both have to be the same on every radio. Two radios on different presets have
  [no link at all, at any distance](https://meshtastic.org/blog/finding-your-local-mesh/). Check this one even if you
  never touched it: since version 2.8, choosing the US region on the device's own screen starts it on Long Turbo, while
  choosing it from the app leaves it on Long Fast.
- **Frequency slot.** [It has to match too](https://meshtastic.org/docs/configuration/radio/lora).
- **The antenna plug.** The tiny connector on the board can look seated and be loose. One group's troubleshooting guide
  [puts it first on the list](https://nepamesh.com/meshtastic-troubleshooting-guide/). Turn the radio off before you
  touch it: transmitting with no antenna [can damage it](https://meshtastic.org/docs/hardware/antennas/antenna-testing/).
- **The antenna's band.** An 868 MHz antenna looks just like a 915 MHz one. Use the one for your region.

If they talk fine at 500 m, the radios work, and the rest of this page is for you.

## What each thing costs you

This is flat, open farmland west of Fargo, North Dakota. The table shows how far apart the two radios can be before the
margin drops under +10 dB. Each distance is the median of 12 directions.

| The two radios | Reach |
|---|---:|
| Both inside modern, well insulated houses | under 0.5 km |
| One inside a modern house, the other outside | 1.5 km |
| Both inside older houses | 2 km |
| One inside an older house, the other outside | 4 km |
| **Both outside, 2 m up** | **9 km** |
| Outside, with a 6 dBi antenna on one | 10 km |
| Outside, on `LONG_SLOW` | 11 km |
| Outside, both at 1 W instead of 0.16 W | 12 km |
| Outside, one antenna raised to 10 m | 13 km |
| Outside, both antennas raised to 10 m | 24 km |

Your numbers will be lower, because your street has houses and trees and this field doesn't. What carries over is the
order: going outside comes first, and raising one antenna does a bit more than six times the power.

For the walls we took the median loss in
[ITU-R P.2109](https://www.itu.int/dms_pubrec/itu-r/rec/p/R-REC-P.2109-1-201908-S!!PDF-E.pdf): about 12 dB for older
buildings and 28 dB for thermally efficient ones, the kind with metal-coated glass and foil in the insulation. Houses
vary a lot, so read yours as "somewhere around there".

## A hill matters more than any of that

Here is one radio in Mission Dolores Park, San Francisco, and two others:

| From the park to | Distance | Margin |
|---|---:|---:|
| The Sunset, 19th Avenue and Noriega | 4.4 km | −17.7 dB |
| **The Berkeley Hills, near Grizzly Peak** | **21.8 km** | **+36.3 dB** |

![Cross-section from the Sunset to the Berkeley Hills. Hills block the short path west of the park, while the long path east is clear.](../assets/guides/same-radio-two-directions.svg)

The Berkeley Hills are five times as far away, and that's the link that works. Towards the Sunset, the hills around Twin
Peaks stand about 170 m above the straight line.

Going to 1 W leaves it at −9.7 dB. A 6 dBi antenna leaves it at −13.7 dB. Neither one gets a message over that hill.

[See this example on the map](../playground/index.html#a=37.7583,-122.4275&b=37.754,-122.477&preset=meshtastic/US/LONG_FAST&ha=2&hb=2),
then move the points to your own street and your friend's.

So "how far does Meshtastic reach?" has no single answer. It depends on what's between the two antennas, and it changes
with the direction you look.

## What to try, in this order

1. **Take it outside.** Walk out with the radio, hold it up, and send the same message again. If that fixes it, the walls
   were the problem. If you can't leave it outside, try a few windows. Coated modern glass can block as much as a wall, so
   some will be much better than others.
2. **Raise the antenna.** A balcony, a gutter, a pole in the garden. Get it above your own roof if you can, with nothing
   right in front. Keep the cable short, because a long thin one eats what you gained.
3. **Change a bad antenna.** Many that come in the box are poor. Get one made for your band from a seller who shows
   measurements. If yours loses 5 dB, and so does your friend's, the 9 km in the table become about 5.
4. **Check the path.** Put both places on the [map](../playground/index.html). If there's a hill in between, stop buying
   things for those two radios. You need a third one that both can hear.
5. **Leave power and slower presets for last.** They help when a link almost works. Check the power limit where you live, since
   1 W isn't legal everywhere. A slower preset has to be changed on every radio you want to talk to, or you'll lose the
   rest of the mesh.

## You may only need to reach one good node

On a mesh your message doesn't have to get to your friend directly. It has to get to a node that passes it on, and by
default it can be [passed on up to three times](https://meshtastic.org/docs/configuration/radio/lora).

One radio on a roof or a hill near you will do more for you than any change to the one in your pocket. Ask your local
group where theirs are, and check your house against them on the map. If there isn't one, here is
[where to put it](where-to-put-a-repeater.md).

If you see plenty of nodes but nobody answers, that's common too. A node on a hilltop has a clear path to you, but it also
hears every other radio around, and yours can get lost in that noise.

## Does this apply to MeshCore?

Yes, walls and hills treat both the same. MeshCore's recommended USA/Canada preset (SF7, 62.5 kHz) needs about 4 dB more
signal than `LONG_FAST`, so the 9 km in the table become about 7.

## What these numbers leave out

- **Trees and houses along the way.** Big woods and blocks of buildings show up as height in the terrain data. The signal
  lost going through leaves or walls isn't counted, and the map doesn't know if you're indoors. If you are, take 12 dB
  off its margin for an older house and 28 dB for a modern one.
- **Noise.** A busy city has more of it than the model assumes.
- **Your body, your pocket, your car.** All of them take some signal.

So far we've compared ridgehop with 16 measured links. It called 11 of them reachable, and 10 of those worked. They come
from only two places, so if you test yours, [tell us how it went](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml),
above all if the map was wrong.

*Every figure is saved in
[`article-why-is-my-range-so-short.json`](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/article-why-is-my-range-so-short.json),
with the coordinates and the settings. Terrain: Copernicus GLO-30. Model: Longley-Rice (ITM), explained in
[ITM in 10 minutes](itm-in-10-minutes.md). The map uses different terrain data, so expect small differences.*
