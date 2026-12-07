# r/amateurradio: Tue Dec 22, 9:00 ET (11:00 Chile)

**Rules first:** read https://www.reddit.com/r/amateurradio/about/rules (self-promotion limits, flairs). Lead with the
RF, not the AI. Numbers: SOURCES.md.

**Title**

```
Open-source Longley-Rice (ITM) point-to-point and coverage CLI for LoRa, checked against SPLAT! and NTIA
```

**Body**

```markdown
I built ridgehop for Meshtastic/LoRa planning, but the core is plain ITM: Copernicus GLO-30 terrain (30 m), itmlogic
(pure-Python port of Longley-Rice) run with SPLAT!'s conventions (mdvar 12, mean-elevation zsys), and a link budget.

Validation, since that's the part I'd want to see: I compiled SPLAT!'s `point_to_point_ITM` and NTIA's reference C++
and fed all three the same profiles. ridgehop is within 0.01 dB on real Santiago links and ≤ 0.42 dB over 60 synthetic
profiles (LOS, one and two horizons, diffraction, troposcatter). On three documented 166–331 km LoRa contacts it
predicts all three as viable, within 0.21 dB of SPLAT!. Method and data: tests/README.md and docs/accuracy.md.

`ridgehop check A B --freq 433 --power 20 --gain-a 6 --height-a 10` works for any frequency in ITM's 20 MHz–20 GHz
range; the presets are LoRa-specific. It also finds repeater sites and plans relay chains.

Honest limits: no clutter model yet, surface model rather than bare earth, verdict thresholds not calibrated.
Feedback from people who've used Radio Mobile or SPLAT! for real paths is very welcome.

https://github.com/Joaquincuevas/ridgehop · `uvx ridgehop` · MIT
```
