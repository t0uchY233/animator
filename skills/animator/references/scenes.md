# Input contract

For a new lesson create an empty project directory and write its UTF-8 `storyboard.json`. Scenes start at **00**, beats at **1**. Use the [two-board example](../assets/bottleneck/storyboard.json) for the standard four-beat composition. For custom art or an existing recording other counts work with manual boxes. Here is a minimal custom layout:

```json
{"title":"A rain garden","scenes":[{"title":"Runoff","layout":"Left to right","beats":[
  {"label":"ROOF","visual":"Water leaving the gutter","narration":"Water runs off the roof."},
  {"label":"SOIL","visual":"Drops soaking into soil","narration":"Some soaks into the soil."}
]}]}
```

After image generation inspect `scene_00.png`, `scene_01.png`, etc. Use pure white and keep each below 12 megapixels. The drawing engine scales long edges down to 1280 pixels.

For titled 2×2 boards run `animator regions DIR`. It finds white gutters and ink bounds for the heading, subjects, labels and optional horizontal arrows. The heading belongs to beat 1 and arrows to their destination beats. It skips existing region files. Verify semantic assignments visually: pixel coverage alone cannot tell an arrow from a word. If a board has uneven spacing, a nonstandard arrangement or failed detection, mark boxes manually. Use the [sample region plan](../assets/bottleneck/scene_00.regions.json) as a guide, never as coordinates for a different drawing.

Create `scene_00.regions.json` alongside the PNG. The example uses two equal columns:

```json
{"idea":"Runoff","regions":[
  {"label":"roof","beat":1,"box":{"xmin":0,"ymin":0,"xmax":500,"ymax":1000}},
  {"label":"soil","beat":2,"box":{"xmin":500,"ymin":0,"xmax":1000,"ymax":1000}}
]}
```

Coordinates run from 0 to 1000 from top left. Right and bottom endpoints are exclusive. Every box must contain ink. Cover every nonwhite mark, including labels, once. Never cut one connected line between beats. Multiple boxes can share a beat; list them in drawing order. The storyboard is the caption source; if present, `annotation` must match that beat's narration. If the renderer reports `spanning` or `unmatched`, inspect the image and fix the boxes or drawing instead of ignoring the mismatch.

For generated speech omit `beat_windows`: `audio` measures them in `audio_timings.json`. It joins 24 kHz mono PCM takes with 0.22 seconds between lines. For supplied speech use a genuine `scene_00.wav` and add `"beat_windows":[[0,2],[2.22,5.22]]` to the top level of the regions JSON **only if** these are the measured times. Each window is a start/end pair in seconds relative to that scene. A gap shifts the following cue but never belongs to either line. Keep all original pauses. Do not run synthesis over user recordings.
