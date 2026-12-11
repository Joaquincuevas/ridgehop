# Providencia → Lo Barnechea

## Question

Do two Meshtastic nodes 12 km apart in Santiago, Chile, one in Providencia and one in Lo Barnechea, talk directly
with stock radios and antennas 2 m above the ground?

## Command

```bash
uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --json
```

## Result

- Verdict **unreachable**, margin **−20.1 dB** over 12.1 km.
- No line of sight: the terrain is 156.9 m above the line at 8.95 km from Providencia (938.5 m ground elevation).
- ITM loss 175.2 dB, against 113.4 dB of free-space loss.
- Radio: 921.5 MHz, SF11, 250 kHz, 22 dBm, 2 dBi antennas, 2 dB cable loss, sensitivity −131.0 dBm.

## Reading

The ridge between the two neighbourhoods takes about 62 dB more than free space, far beyond what a taller mast at
either end can recover. A repeater on a hilltop that sees both ends is the way to connect them
(`ridgehop repeater` with the same two points).

Run: [v0.2.0-check-providencia-lo-barnechea.json](../launch/runs/v0.2.0-check-providencia-lo-barnechea.json)
(ridgehop 0.2.0, command log in [v0.2.0-pypi-verify.txt](../launch/runs/v0.2.0-pypi-verify.txt))
