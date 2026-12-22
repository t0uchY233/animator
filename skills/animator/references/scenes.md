# Input contract

For a new lesson create an empty project directory and write its UTF-8 `storyboard.json`. Scenes start at **00**, beats at **1**. Each scene can use **any number of beats** (typically 2–5) and an optional `composition` archetype (`split`, `pipeline`, `schema`, `hub`, `staircase`, `grid`, or omitted for freeform). Vary compositions across scenes so consecutive boards never feel repetitive. Here is a minimal custom scene:

```json
{"title":"A rain garden","scenes":[{"title":"Runoff","composition":"split","layout":"Two contrasting columns connected by an arrow","beats":[
  {"label":"ROOF","visual":"Framed house roof card with rain rushing down a gutter","narration":"Water runs off the roof."},
  {"label":"SOIL","visual":"Cross-section soil layers absorbing drops with roots and green sprouts","narration":"Some soaks into the soil."}
]}]}
```

After image generation inspect `scene_00.png`, `scene_01.png`, etc. Use pure white and keep each below 12 megapixels. The drawing engine scales long edges down to 1280 pixels.

Run `animator regions DIR` to map ink to beats without replacing existing region files:

- For titled `grid` (2×2), `split`/`pipeline` (columns), and `stack`/`rows` boards, `regions` locates white gutters, titles, arrows and blocks automatically. Always inspect the result visually: pixel coverage alone cannot guarantee semantic reading order.
- For rich custom layouts (`schema`, `hub`, `staircase`, or any board without straight full-span gutters), `regions` (or `animator clusters DIR`) automatically detects tight, non-overlapping ink clusters (`uncovered_ink=0`, `overlaps=[]`) and writes `scene_XX.clusters.png` (numbered `#0`, `#1`, `#2`, ...) plus `scene_XX.clusters.json`. Open `scene_XX.clusters.png`, assign each cluster's `beat` (`1..N`) in drawing order, and save as `scene_XX.regions.json`.

A `scene_00.regions.json` looks like:

```json
{"regions":[
  {"label":"roof","beat":1,"box":{"xmin":0,"ymin":0,"xmax":500,"ymax":1000}},
  {"label":"soil","beat":2,"box":{"xmin":500,"ymin":0,"xmax":1000,"ymax":1000}}
]}
```

Coordinates run from 0 to 1000 from top left. Right and bottom endpoints are exclusive. Every box must contain ink. Cover every nonwhite mark, including labels, once. Never cut one connected line between beats. Multiple boxes can share a beat; list them in drawing order. In `--reels` mode, each beat's boxes also guide the dynamic pan-and-zoom camera, so grouping a beat's visual block and its label cleanly produces crisp portrait framing. The storyboard is the caption source; if present, `annotation` must match that beat's narration. If the renderer reports `spanning` or `unmatched`, inspect the image and fix the boxes or drawing instead of ignoring the mismatch.

For generated speech omit `beat_windows`: `audio` measures them in `audio_timings.json`. It joins 24 kHz mono PCM takes with 0.22 seconds between lines. For supplied speech use a genuine `scene_00.wav` and add `"beat_windows":[[0,2],[2.22,5.22]]` to the top level of the regions JSON **only if** these are the measured times. Each window is a start/end pair in seconds relative to that scene. A gap shifts the following cue but never belongs to either line. Keep all original pauses. Do not run synthesis over user recordings.
