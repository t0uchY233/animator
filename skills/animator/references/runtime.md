# Setup and commands

Run in the user's workspace. Set `RUN` to the absolute path of `scripts/run.py` next to the installed SKILL.md, including when installed globally. The examples below use a project-local installation and a POSIX shell. On Windows pass the full script path to `uv run --no-project --script` from PowerShell.

```sh
RUN="$PWD/.agents/skills/animator/scripts/run.py"
animator() { uv run --no-project --script "$RUN" "$@"; }
animator doctor
```

[uv](https://docs.astral.sh/uv/getting-started/installation/) resolves the Python environment, including the MIT whiteboard engine with CRAFT, on the first run. Allow space for the model (about 83 MB), scientific libraries and video segments. For a warmed cache use `uv run --offline --no-project --script ...`. No project virtualenv or `.env` is needed. Use a standard FFmpeg build with `ffprobe`, `libx264` and AAC. On Debian/Ubuntu the system packages are `ffmpeg fonts-dejavu-core espeak-ng`. On macOS use Homebrew's `ffmpeg` and `espeak-ng`. Check `doctor`: captions need the subtitles filter (libass) and a font covering the target script. Some builds omit Flite. Report unavailable capabilities; do not install system packages without permission.

## Commands

```sh
animator demo outputs/first-drawing
animator init outputs/garden
animator audio outputs/garden --provider flite
animator validate outputs/garden
```

`demo` and `init` refuse existing directories. `init` copies an editable example. Replace its article, transcript, PNG and regions before starting your own story. For silent output use `render DIR --silent 8` with only numbered PNGs. For narration choose exactly one source:

- `audio DIR --provider flite` uses the English `slt` voice built into some FFmpeg packages. Suitable for a quick offline example.
- `audio DIR --provider espeak --voice ru` uses local eSpeak NG. Specify a language supported by `espeak-ng --voices`.
- `audio DIR --provider fish --voice VOICE_ID` transmits the lines to Fish Audio and may cost money. Use a voice the user can use. The process reads `FISH_AUDIO_API_KEY` from its environment, optionally `FISH_AUDIO_MODEL` (default `s3-pro-free`). Never print secrets or put them in the project. If the provider rejects the selected model, use a supported model on the user's account.
- For supplied recordings skip `audio` entirely. Use actual measured windows, not estimated text lengths.

Re-run the same audio command to reuse unchanged lines. Append `--redo 0 2` to force a new take of scene 00, beat 2. A new voice or provider invalidates previous takes. Only run one writer per project. Generated files need a local filesystem supporting hard links. `.speech/` stores cached takes, ownership records and timing data; keep it private with the WAVs.

After actual listening approval:

```sh
animator approve outputs/garden --reviewer 'listener name'
animator render outputs/garden
animator render outputs/garden --subtitles
animator render outputs/garden --reels
```

`master.mp4` is clean. `subtitles.mp4` is 1280×720. `reels.mp4` fits the full board into 1080×1920; it does not select excerpts. Both captioned exports have a UTF-8 SRT. Reels and landscape have independent caches. Editing the SRT does not change burned-in text.

## Recovery

Use `resume DIR` with the same format flags after interruption. Completed segments are reused only when both the inputs and the cached segment still match their recorded hashes. Resume intentionally replaces the selected output. A clean project copy is the safe way to keep multiple revisions. Use `--draft` for 12 instead of 24 fps. On Linux the runner restricts its process to one logical CPU. These settings are not a memory cap; use a host limit for constrained machines. Lower the input resolution before retrying memory errors. Do not launch parallel retries.
