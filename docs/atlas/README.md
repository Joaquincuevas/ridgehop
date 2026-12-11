# Atlas

Real places, one question each, answered with ridgehop. Every case shows the exact command and links to the full saved
output, so anyone can re-run it and get the same numbers.

| Case | Question | Answer |
|---|---|---|
| [Providencia → Lo Barnechea](providencia-lo-barnechea.md) | Do two nodes 12 km apart in Santiago talk directly? | No: a ridge blocks the line |

## Add a case

1. Pick a place you know, or an issue labelled [`atlas-case`](https://github.com/Joaquincuevas/ridgehop/labels/atlas-case).
2. Run the command with `--json` and save the output as `docs/atlas/runs/<slug>.json`:

   ```bash
   uv run ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --json \
     > docs/atlas/runs/<slug>.json
   ```

3. Write `docs/atlas/<slug>.md` with these sections, in this order:
   - `## Question`: one sentence.
   - `## Command`: the exact command, in a code block.
   - `## Result`: the numbers, each one copied from the saved output.
   - `## Reading`: what it means for someone putting up a node there, in a few sentences.
   - `Run:` a link to the saved output.
4. Add a row to the table above and open the PR with the atlas case template
   ([how to pick a template](../../CONTRIBUTING.md#pr-templates)).

`tests/test_atlas.py` checks that every case has the sections and that its `Run:` link points to a file in the repo.
A case is a model prediction, not a measurement: if you also tried it on the ground, add a
[field report](../field-data/README.md).
