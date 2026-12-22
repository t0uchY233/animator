# Direct the image model

Open [the process board](../assets/bottleneck/scene_00.png) and [the handoff board](../assets/bottleneck/scene_01.png) before drawing. Use them strictly as a **marker, stroke and lettering reference**, not as a layout template to copy blindly. Every scene should look like a bespoke, information-rich whiteboard sketch tailored to its idea.

## Choose a varied, informative composition per scene

Never repeat the same layout on two consecutive scenes, and avoid shrinking ideas into four tiny identical icons when the topic wants a richer diagram. Pick the `composition` that best matches the beat structure (2–5 beats per scene):

- **`split`** (2–3 beats): dramatic side-by-side comparison (e.g., broken workflow vs. fixed workflow, red contrast vs. green resolution, concrete numbers inside each column).
- **`pipeline`** (3–4 beats): horizontal left-to-right flow of distinct stages connected by bold hand-drawn arrows, each stage an expressive mini-diagram or annotated card.
- **`schema`** (3–5 beats): one central hero diagram, code/JSON/Pydantic structure, layered stack, or checklist unfolding step by step with clean callouts and white gutters between steps.
- **`hub`** (3–5 beats): one bold central concept or engine radiating outward via freehand arrows to distinct real-world branches, tools, or outcomes.
- **`staircase`** (3–5 beats): ascending or cascading stepped progression showing cause, escalation, trade-off, and payoff.
- **`grid`** (4 beats): classic 2×2 board — use sparingly as one option among others, never on every scene.

Make every block visually rich and informative: framed sketch cards, mini-charts with real numbers, annotated schema blocks, expressive stick figures reacting, bold arrows, and flat marker color coding (sky blue = structure/work, warm red = friction/error, green = resolution/gain, yellow = value). Always keep clean white gutters between separate beat blocks, arrows, and the title so CRAFT animates each beat cleanly without cutting connected strokes.

## One image request per board

1. Decide what changes visibly on each spoken beat. Give each block concrete visual substance (an actor, data comparison, schema block, or cause→effect action), not decorative clip-art. Reuse an object, character or color when its meaning carries across scenes. Never ask the image model to invent data or text: quote every visible label and short in-card phrase explicitly in the viewer's script.
2. Run `animator prompts DIR`. Read `DIR/prompts/scene_00.txt` and the transcript separately. Only the image instructions go to the image tool. Confirm they contain the right facts and no private source text. The generated prompt files are disposable; make edits in `storyboard.json` and regenerate.
3. Select an actual generative image capability advertised by this host (e.g. image generation in Codex, an installed `image-generator`, Nano Banana or an authorized image MCP). Read its contract; use its real invocation and output path. Never assume a model is available by name. Send the full prompt as one request for a landscape **image**, not a video. Attach the reference board for stroke/palette feel only; emphasize that the layout and subject are completely new. Respect permission, privacy and spending limits before sending data.
4. Save the returned PNG as `DIR/scene_00.png`. If the service returned another format, decode and convert it to an RGB PNG on white without stretching or clipping. Inspect the whole board at actual size. Accept this pilot before continuing; use it as the stroke/palette reference for subsequent scenes (keeping each scene's own distinct composition!). Work sequentially on constrained hosts, otherwise in batches of at most three. On quota exhaustion keep all accepted images and list missing filenames. Do not write substitute PNGs.

## Look at the actual pixels

- Read the title, labels and every in-diagram word back character by character, especially Cyrillic and numbers. Reject extra words, fake letters, duplicate labels, subtitles painted into the drawing or switched units.
- Check that the visual blocks tell the story in spoken order with genuine variety and visual punch. Arrows point to the right destination, never touch a drawing and only exist when specified. Keep clean white gutters around the heading, every beat block and arrows.
- Look at thumbnail size too. The viewer should immediately feel the contrast and hierarchy before reading small details. Reject tiny anonymous icons floating in empty whitespace, gray slide tiles, thin fonts and repetitive silhouettes.
- For a defect, send the faulty image to the model's edit operation with a specific correction (e.g. “keep every drawing and replace only the lower-left caption with ПРОЦЕСС, НЕ ДОЛЖНОСТЬ”). If editing is unavailable, regenerate the affected scene. Repeat both checks. Do not change the approved facts to fit the picture.
- Mark boxes on the **returned** image, never on a planned grid alone. For custom/freeform boards run `animator regions DIR` (or `animator clusters DIR`) to get exact ink-cluster previews (`scene_XX.clusters.png`) with zero uncovered ink, assign beats visually, validate and inspect the reveal before signing off.
