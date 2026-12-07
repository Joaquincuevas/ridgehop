# Records docs/demo/cli.gif: the v0.2.0 command line on real Santiago terrain. Run from the repo root: vhs docs/demo/cli.tape
Output docs/demo/cli.gif

Set Shell "bash"
Set FontSize 16
Set Width 1200
Set Height 820
Set Theme "Catppuccin Mocha"
Set Padding 22
Set WindowBar Colorful
Set TypingSpeed 45ms

Hide
Type "alias ridgehop='uv run --quiet ridgehop' && clear" Enter
Sleep 300ms
Show
Type "ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST" Sleep 400ms Enter
Sleep 4s
Type "echo exit code $?" Enter
Sleep 2500ms
Type "clear" Enter
Type "ridgehop repeater -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST" Sleep 400ms Enter
Sleep 9s
