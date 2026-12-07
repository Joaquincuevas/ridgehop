# r/LoRa: Tue Jan 19, 9:00 ET (11:00 Chile)

Small sub: check that it's active and its rules on the day. Numbers: SOURCES.md.

**Title**

```
Free CLI to check a LoRa link over real terrain (ITM), find repeater sites and analyse a whole network
```

**Body**

```markdown
ridgehop (MIT, Python, `uvx ridgehop`) answers "will this LoRa link reach?" with Copernicus 30 m terrain and the
Longley-Rice / ITM model:

- `ridgehop check A B --preset lorawan/AU915/DR2` → margin, obstruction, Fresnel clearance, antenna bearings; exit
  code 0/1/2 for reachable/marginal/unreachable.
- `ridgehop repeater A B` → ranked repeater sites, or a relay chain with `--max-repeaters`.
- `ridgehop coverage P --radius 10 --kml out.kml` → coverage bands for Google Earth.
- `ridgehop mesh nodes.csv` → every pair in your network, isolated nodes, repeaters to join groups.

Presets: Meshtastic (all regions and modem presets), LoRaWAN AU915 DR0–DR6, MeshCore; or set `--freq`, `--power` and
gains yourself. EU868/US915/AS923 LoRaWAN presets are open good first issues if you want to add your band.

https://github.com/Joaquincuevas/ridgehop
```
