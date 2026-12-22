# Direct the image model

Open [the process board](../assets/bottleneck/scene_00.png) and [the handoff board](../assets/bottleneck/scene_01.png) before drawing. They are visual references, not source material for other lessons. Notice how the little red gear changes the meaning of the two larger blue ones, and how the stack beside the worried engineer makes the queue visible. A decorative gear next to the word “process” would lose that explanation.

## One image request per board

1. Decide what changes visibly on each spoken beat. Give each drawing an actor or object, a concrete action, and a visible consequence. Reuse an object, character or color when its meaning carries across scenes. Never ask the image model to invent data. Tell it the exact count or comparison. Keep the title and four short labels in the viewer's script.
2. Run `animator prompts DIR`. Read `DIR/prompts/scene_00.txt` and the transcript separately. Only the image instructions go to the image tool. Confirm they contain the right facts and no private source text. The generated prompt files are disposable; make edits in `storyboard.json` and regenerate.
3. Select an actual generative image capability advertised by this host (e.g. image generation in Codex, an installed `image-generator`, Nano Banana or an authorized image MCP). Read its contract; use its real invocation and output path. Never assume a model is available by name. Send the full prompt as one request for a landscape **image**, not a video. If supported, attach the process board as a style reference, never as the new subject. With text-only image input use the full style block in the prompt. Respect permission, privacy and spending limits before sending data.
4. Save the returned PNG as `DIR/scene_00.png`. If the service returned another format, decode and convert it to an RGB PNG on white without stretching or clipping. Inspect the whole board at actual size. Accept this pilot before continuing; use it as the style reference for subsequent scenes. Work sequentially on constrained hosts, otherwise in batches of at most three. On quota exhaustion keep all accepted images and list missing filenames. Do not write substitute PNGs.

## Look at the actual pixels

- Read the title and labels back character by character, especially Cyrillic and numbers. Reject extra words, fake letters, duplicate labels, subtitles painted into the drawing or switched units.
- Check that the four mini-scenes tell the story in spoken order. Arrows point to the right destination, never touch a drawing and only exist when specified. The heading and each caption have their own white gutters. Check bottom and side margins.
- Look at thumbnail size too. The viewer should see the contrast between the important objects before reading the label. Reject tiny anonymous symbols floating in empty quadrants, clip-art tiles, thin type and near-identical repeated silhouettes.
- For a defect, send the faulty image to the model's edit operation with a specific correction (e.g. “keep every drawing and replace only the lower-left caption with ПРОЦЕСС, НЕ ДОЛЖНОСТЬ”). If editing is unavailable, regenerate the affected scene. Repeat both checks. Do not change the approved facts to fit the picture.
- Mark boxes on the **returned** image, never on a planned grid alone. If replacing a board, move its old regions aside before remapping; preserve measured windows for supplied audio. Validate the result and inspect the reveal before signing off.
