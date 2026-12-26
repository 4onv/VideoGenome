# A four-panel motion comic

[![A human asks where the sun is. A robot presses a button and the sun appears.](../previews/templates/social.motion-comic.jpg)](../previews/templates/social.motion-comic.mp4)

[Watch the example with sound effects](../previews/templates/social.motion-comic.mp4) ·
[Edit the job](../examples/motion-comic/job.json) ·
[Inspect the template](../templates/social/motion-comic/blueprint.json)

The button is the setup. The very next frame puts the sun in its place.
The code draws the actors, the three speech balloons, the lettered effect and
the page. Text stays editable in the job. The same script produces a 12-second
film in landscape, portrait and square, each with its own layout.

## Render the example

From a checkout with the [browser and FFmpeg dependencies](../README.md)
installed, run the following. The procedural pipeline needs no account,
writer or image generation service for a filled job.

~~~bash
python -m videogenome validate examples/motion-comic/job.json
python -m videogenome make examples/motion-comic/job.json --pipeline procedural \
  --format all -o out/comic.mp4 --receipt out/receipt.json
~~~

Open `out/comic.16x9.review.html` to see the wide cut, the poster and the
contact sheet. Compare the `9x16` and `1x1` versions on a small screen.
The template also exports silent cuts. All the dialogue is on screen.

## Write another ending

With a writer configured, give the two actors a reason to use the switch
and quote the exact last line. The example below uses the repository's
[procedural-writer profile](../pipelines/procedural-writer.json), which
expects a local model server.

~~~bash
videogenome create social.motion-comic --pipeline procedural-writer \
  --brief 'A robot needs a night-light. The human suggests the button. The moon appears. The robot says “Sweet dreams!”' \
  --set speaker=robot --set reveal=moon --set look=ink -o out/night.mp4
~~~

The writer can draft the opener, reply and effect. It must take the reaction
from the brief. Provide the exact words if it reports a missing reaction.
[Four sample briefs](../examples/briefs/motion-comic.json) include one without
an approved line. The camera, action, sound cues and review gates stay fixed.

| Input | What it changes |
|---|---|
| `question`, `reply` | First and second balloons, up to 28 characters each |
| `effect` | Up to eight characters in the burst. The click sound stays the same. |
| `reaction` | Last balloon, up to 24 characters |
| `speaker` | `human` or `robot` asks and reacts. The other answers. The robot always presses the button. |
| `reveal` | `sun`, `moon` or a ringed `planet` |
| `look` | `colour`, `ink` or `risograph` (simulated print textures) |

A short line can still be too wide. If a balloon fails the layout check,
replace a long word or shorten the line. In Studio, pick **Motion comic in
four panels**. For style lookup, use `motion-comics` or `four-panel comic`.
The singular alias `motion comic` still opens the earlier Comic Panels style.

## Review the turn of the page

At 24 fps the question starts at frame 0, the reply panel slides in at 66
and the switch fills the frame at 126. Step between **161 and 162**. The
centre and radius of the pressed button should carry over to the object
in the sky. The camera pulls back at 240 and holds on the complete page.
Check that the balloon tails identify the speaker and the punchline lands
with the picture. The click, chime and swipes are sound effects only.

The setting, cast and sequence are fixed. This recipe does not import comic
pages or synthesize voices. The automated gates measure loudness, peak level
and blank picture. A person still reviews the story, words and rights to any
supplied media. Supplying a replacement `scene` video bypasses the drawing
step and makes its lettering and cue alignment the editor's responsibility.

The bundled preview uses the same scene JavaScript rendered with Node Canvas
and finished with FFmpeg. Normal renders use Chromium. Font metrics and
antialiasing can differ. Regenerate both Studio clips with
`python -m tools.studio_media --match motion-comic --force`.
