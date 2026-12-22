# Input contract

`init` copies a working example from `assets/rain/`. Files use UTF-8. Create one `storyboard.json` in the project. Scenes start at **00**, beats start at **1**. One scene can have one or more beats.

```json
{"title":"A rain garden","scenes":[{"title":"Runoff","layout":"Left to right","beats":[
  {"label":"ROOF","visual":"Water leaving the gutter","narration":"Water runs off the roof."},
  {"label":"SOIL","visual":"Drops soaking into soil","narration":"Some soaks into the soil."}
]}]}
```

Draw `scene_00.png`, `scene_01.png`, etc. A useful prompt for the host image generator:

> Draw one 16:9 board in black felt-tip lines on pure white. Use two flat accent colors, clear silhouettes, generous margins and short uppercase labels in the viewer's language. Draw one icon per spoken beat in reading order. Leave white gutters between beats. No frame, gradients, shadows, watermarks or extra words.

For four beats use a 2×2 grid. Adapt the layout to the number of beats, as in the two-column example. Use the same palette and labels throughout. Programmatic drawings work too. Avoid photos and complex textured backgrounds. Keep input below 12 megapixels; the drawing engine scales long edges down to 1280 pixels.

Create `scene_00.regions.json` alongside the PNG. The example uses two equal columns:

```json
{"idea":"Runoff","regions":[
  {"label":"roof","beat":1,"box":{"xmin":0,"ymin":0,"xmax":500,"ymax":1000}},
  {"label":"soil","beat":2,"box":{"xmin":500,"ymin":0,"xmax":1000,"ymax":1000}}
]}
```

Coordinates run from 0 to 1000 from top left. Right and bottom endpoints are exclusive. Every box must contain ink. Cover every nonwhite mark, including labels, once. Never cut one connected line between beats. Multiple boxes can share a beat; list them in drawing order. The storyboard is the caption source; if present, `annotation` must match that beat's narration. If the renderer reports `spanning` or `unmatched`, inspect the image and fix the boxes or drawing instead of ignoring the mismatch.

For generated speech omit `beat_windows`: `audio` measures them in `audio_timings.json`. It joins 24 kHz mono PCM takes with 0.22 seconds between lines. For supplied speech use a genuine `scene_00.wav` and add `"beat_windows":[[0,2],[2.22,5.22]]` to the top level of the regions JSON **only if** these are the measured times. Each window is a start/end pair in seconds relative to that scene. A gap shifts the following cue but never belongs to either line. Keep all original pauses. Do not run synthesis over user recordings.
