# Setup and commands

Run in the user's workspace. Set `RUN` to the absolute path of `scripts/run.py` next to the installed SKILL.md, including when installed globally. The examples below use a project-local installation and a POSIX shell. On Windows pass the full script path to `uv run --no-project --script` from PowerShell.

```sh
RUN="$PWD/.agents/skills/animator/scripts/run.py"
animator() { uv run --no-project --script "$RUN" "$@"; }
animator doctor
```

[uv](https://docs.astral.sh/uv/getting-started/installation/) resolves the Python environment, including the MIT whiteboard engine with CRAFT, on the first run. Allow space for the model (about 83 MB), scientific libraries and video segments. For a warmed cache use `uv run --offline --no-project --script ...`. No project virtualenv or `.env` is needed. Use FFmpeg with `ffprobe`, `libx264` and AAC. On Debian/Ubuntu use `ffmpeg fonts-dejavu-core`. On macOS use Homebrew's `ffmpeg`. Check `doctor`: captions need the subtitles filter (libass) and a font covering the target script. Offline test voices are optional. Report unavailable capabilities; do not install system packages without permission.

`doctor` only checks local dependencies and credential presence. For new lessons separately confirm that the host can read the source, generate and view actual images, run independent editing and listen to WAVs. Establish the authorized speech provider and any spending or data-transfer limits before contacting it. Neither web access nor a language model alone supplies image generation.

## Commands

```sh
animator demo outputs/first
animator render outputs/first --subtitles
```

`demo` creates a new directory, copies two complete reviewed boards and renders `master.mp4`. No provider requests. `init DIR` copies the example as an editable template without WAVs, approval or timings. Both require a new directory. Neither command starts a new topic. For your own lesson create an empty folder, write its reviewed storyboard, then:

```sh
animator prompts outputs/lesson
# Call the host generator, inspect the returned images and save scene_XX.png.
animator regions outputs/lesson
# For freeform/hub/schema boards inspect scene_XX.clusters.png, map beats to scene_XX.regions.json.
# Only with authorization and a configured voice:
animator audio outputs/lesson --provider fish
animator validate outputs/lesson
```

- `prompts` writes one UTF-8 request per scene under `prompts/` and refreshes `narration_final.txt`. It does not send anything. Send only the requests corresponding to the current storyboard, not stale files from removed scenes.
- `regions` auto-detects `grid`, `split`/`pipeline` columns, and `stack`/`rows`, and falls back to `clusters` (`scene_XX.clusters.png` + `scene_XX.clusters.json`) for freeform creative layouts. Run `animator clusters DIR` anytime to inspect numbered disjoint ink boxes on any board.
- `audio DIR --provider fish` sends spoken lines to Fish Audio and can incur charges. Set `FISH_AUDIO_API_KEY` and an authorized `FISH_AUDIO_VOICE` via the process environment. An explicit `--voice ID` overrides that selection. The Russian example used the Energetic Narrator voice (`48ec28a45588422b977a86460c11977f`) and `s3-pro-free`. Confirm access and usage rights. Override the model with `FISH_AUDIO_MODEL` if necessary. Never print keys or save them in project files. A missing credential is a blocker for synthesis, not permission to change providers.
- With supplied recordings skip `audio` entirely. Use actual measured windows, not estimated text lengths. For a silent animation run `render DIR --silent 8` on PNGs alone.
- Only if explicitly requested for scratch listening, `audio DIR --provider flite` uses an English FFmpeg voice; `audio DIR --provider espeak --voice ru` uses local eSpeak NG. Use a separate preview directory. Never substitute these for a requested natural voice.

Re-run the same audio command to reuse unchanged lines. Append `--redo 0 2` to force a new take of scene 00, beat 2. A new voice or provider invalidates previous takes. Only run one writer per project. Generated files need a local filesystem supporting hard links. `.speech/` stores cached takes, ownership records and timing data; keep it private with the WAVs.

After actual listening approval:

```sh
animator approve outputs/lesson --reviewer 'listener name'
animator render outputs/lesson
animator render outputs/lesson --subtitles
animator render outputs/lesson --reels
```

`master.mp4` is clean 1280×720. `subtitles.mp4` is 1280×720 with synchronized captions. `reels.mp4` renders 1080×1920 using a smooth dynamic pan-and-zoom camera that follows each active beat across the board and pulls back to reveal the complete board at the end of each scene. Multi-scene exports automatically add a smooth 0.45s whiteboard horizontal pan transition between boards (with exact silence and shifted SRT timestamps). Both captioned exports have a UTF-8 SRT. Reels and landscape have independent caches. Editing the SRT does not change burned-in text.

## Recovery

Use `resume DIR` with the same format flags after interruption. Completed segments are reused only when both the inputs and the cached segment still match their recorded hashes. Resume intentionally replaces the selected output. A clean project copy is the safe way to keep multiple revisions. Use `--draft` for 12 instead of 24 fps. On Linux the runner restricts its process to one logical CPU. These settings are not a memory cap; use a host limit for constrained machines. Lower the input resolution before retrying memory errors. Do not launch parallel retries.
