# Records docs/demo/mesh.gif: `ridgehop mesh` on examples/santiago-mesh.json. Run from the repo root: vhs docs/demo/mesh.tape
Output docs/demo/mesh.gif

Set Shell "bash"
Set FontSize 14
Set Width 1200
Set Height 1000
Set Theme "Catppuccin Mocha"
Set Padding 20
Set WindowBar Colorful
Set TypingSpeed 45ms

Hide
Type "alias ridgehop='uv run --quiet ridgehop' && clear" Enter
Sleep 300ms
Show
Type "ridgehop mesh examples/santiago-mesh.json --preset meshtastic/ANZ/LONG_FAST --kml mesh.kml" Sleep 400ms Enter
Sleep 12s
