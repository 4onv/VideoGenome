# Compare stories before making a film

The [garden brief](../examples/planning/garden.txt) describes a bare schoolyard
that became a garden. A side-by-side comparison makes the change obvious. A
shorter film might save the new garden for a reveal. Both can end with the
same invitation.

In **Studio**, open **No template tells your story?**, paste the brief, choose
a delivery shape and press **Compare stories**. The first suggestion is
selected. Compare the beats and timings, select the story you want, then
choose a look. **Open in editor** makes a template for that choice alone.
Edit the copy by hand or ask a connected writer to fill the slots.

The existing **Plan the film** action still uses the Story selector or the
connected writer. Comparing alternatives uses local rules and the built-in
arcs, even when a writer is available.

## Try the same decision from the CLI

From the repository root, save an editable workflow in two steps. The first
command needs the Python package only. It writes JSON for the next command and
a printable HTML page that opens offline.

~~~bash
videogenome concepts --brief-file examples/planning/garden.txt \
  --aspect 16:9 -o out/stories.json --html out/stories.html
~~~

Open `out/stories.html` to compare these options.

| Arc | What changes | Duration in the example |
| --- | --- | ---: |
| `before-after-bridge` | Contrast the old and new yard, then explain the change | 25.6 s |
| `hook-payoff` | Open with a promise and get to the reveal quickly | 17.6 s |
| `how-it-works` | Start with a question and follow the steps | 28.8 s |

The last option would need more detail about how the garden was built.
A suggestion can fit the timing and still need facts from the author.
Each card explains what to check.

~~~bash
videogenome film --brief-file examples/planning/garden.txt \
  --concepts out/stories.json --arc before-after-bridge --look paper-print \
  --storyboard-only -o out/garden.mp4
~~~

Inspect `out/garden.job/template/storyboard.json` and `blueprint.json`.
The MP4 name determines the working folder. With `--storyboard-only` the
command stops before writing copy or rendering. To produce a film, repeat the
command without that flag and provide a pipeline with a configured writer and
the browser dependencies. See [briefs and writers](briefs-and-writers.md).

## Compare the same example in ten looks

Click a poster to see six seconds of motion. All ten use the same garden
sample, camera sequence and time window. They demonstrate typography, palette
and movement. A render of your own copy comes later. The input after the dot is
the value for `--look`.

| Look | Look |
| --- | --- |
| [![Poster Colour Block](../previews/styles/poster-colour-block.jpg)](../previews/styles/poster-colour-block.mp4)<br>Poster Colour Block · `color-block` | [![Editorial Light](../previews/styles/editorial-light.jpg)](../previews/styles/editorial-light.mp4)<br>Editorial Light · `editorial-light` |
| [![Paper and Print](../previews/styles/paper-and-print.jpg)](../previews/styles/paper-and-print.mp4)<br>Paper and Print · `paper-print` | [![Cinematic Dark](../previews/styles/cinematic-dark.jpg)](../previews/styles/cinematic-dark.mp4)<br>Cinematic Dark · `cinematic-dark` |
| [![Brutalist Mono](../previews/styles/brutalist-mono.jpg)](../previews/styles/brutalist-mono.mp4)<br>Brutalist Mono · `brutalist-mono` | [![Pastel Playful](../previews/styles/pastel-playful.jpg)](../previews/styles/pastel-playful.mp4)<br>Pastel Playful · `pastel-playful` |
| [![Luxury Dark](../previews/styles/luxury-dark.jpg)](../previews/styles/luxury-dark.mp4)<br>Luxury Dark · `luxury-dark` | [![Flat Pop](../previews/styles/flat-pop.jpg)](../previews/styles/flat-pop.mp4)<br>Flat Pop · `flat-pop` |
| [![Retro Analog](../previews/styles/retro-analog.jpg)](../previews/styles/retro-analog.mp4)<br>Retro Analog · `retro-analog` | [![Grainy Gradient](../previews/styles/grainy-gradient.jpg)](../previews/styles/grainy-gradient.mp4)<br>Grainy Gradient · `grainy-gradient` |

The bundled examples were drawn by the directed-film JavaScript in Node
Canvas and encoded by FFmpeg. The regular Chromium renderer can produce
different font metrics. To regenerate one preview from source using Chromium,
run `python -m tools.studio_media --only styles --match paper-and-print --force`.

## What carries over

- **Story.** The planner tests built-in arcs against the brief and optional
  `--seconds` budget. English phrases such as “compare” and “how” affect the
  recommendation. A general fallback covers briefs without matching cues.
  Each result uses a different order of shot types or different item counts.
  The planner offers fewer than three when the constraints require it.
- **Timing.** The compiler sets actual lengths. In JSON, frame ranges include
  `start_frame` and exclude `end_frame`. The timing strip shows shot lengths.
  Review frames identify useful moments inside those shots.
- **Style.** Changing `--look` or `--energy` at selection keeps the same story
  structure. The comparison carries forward its original aspect and requested
  duration. For a different brief, shape or duration, compare again.
- **Record.** `record.selection` identifies the requested and recommended arcs,
  comparison, look, energy and frame count. A story fingerprint describes
  staging. The comparison ID also covers the brief, delivery and schedule.
  The CLI rebuilds a chosen board from the catalog. For custom beats, edit
  the resulting storyboard and use `film --storyboard`.
- **Review.** Selection leaves human gates open. Verify the claims, rights,
  wording and layout in every delivery format. Comparisons can contain
  text from the brief. Share them only with the intended reviewers.

## Agent workflow

Call `compare_films` over MCP with `brief` and optional `aspect`, `seconds`,
`look` and `energy`. Show the choices before selecting one. Once a choice
has been made, call `choose_film` with these values.

| Field | Source |
| --- | --- |
| `brief`, `aspect` | Original brief and the comparison's delivery shape |
| `seconds` | Requested duration if supplied. Omit for automatic timing. |
| `brief_sha256`, `comparison_id` | Top level of the comparison |
| `arc`, `fingerprint` | The same selected entry in `concepts` |
| `look`, `energy` | Selected look ID and optional energy. Pass the storyboard energy to preserve a custom choice. |

Use the returned template ID with `template`, `check_inputs` and `render`.
The [MCP guide](cockpits.md) covers workspace access and output review.
