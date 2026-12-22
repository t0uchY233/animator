# animator

Turn an article, website or PDF into a narrated whiteboard lesson. Your agent directs an image generator and Fish Audio. A local CPU renderer draws each part of the board as the narrator reaches it.

[Watch with sound](https://github.com/t0uchY233/animator/releases/latest/download/master.mp4) · [Captioned MP4](https://github.com/t0uchY233/animator/releases/latest/download/subtitles.mp4) · [Vertical cut](https://github.com/t0uchY233/animator/releases/latest/download/reels.mp4) · [Download animator.skill](https://github.com/t0uchY233/animator/releases/latest/download/animator.skill) · [По-русски](README.ru.md)

[![Three machines run at different speeds. Which one limits the line?](skills/animator/assets/bottleneck/scene_00.png)](https://github.com/t0uchY233/animator/releases/latest/download/master.mp4)

The [one-minute lesson](skills/animator/assets/bottleneck/) contains two consecutive boards from a Russian explainer on bottlenecks: original AI illustrations, eight spoken beats, reviewed Fish Audio recordings, timing and reveal boxes. Replay it locally without calling a generation API.

## Install one skill

```sh
npx skills add t0uchY233/animator --skill animator
```

Choose your agent or add `-a codex` or `-a claude-code`. Restart the agent if it caches skills. Alternatively, unzip `animator.skill` into your skills directory so `animator/SKILL.md` sits alongside `scripts/`, `references/` and `assets/`. Manual installation skips Node.js.

Local rendering needs a shell, [uv](https://docs.astral.sh/uv/getting-started/installation/) and [FFmpeg](https://ffmpeg.org/download.html) with ffprobe, libx264 and AAC. Captions need libass and a suitable font such as DejaVu Sans. The first run downloads an isolated Python environment and the whiteboard engine with its ~83 MB CRAFT model. No GPU required.

## Try the original recordings without credentials

> Use animator to render its bundled bottleneck lesson with the original sound into outputs/first. Show me the MP4.

Or run from a project-local install:

```sh
RUN="$PWD/.agents/skills/animator/scripts/run.py"
uv run --no-project --script "$RUN" doctor
uv run --no-project --script "$RUN" demo outputs/first
```

Open `outputs/first/master.mp4`. Adjust `RUN` if your agent installed the skill elsewhere.

## Make a new lesson

> Use animator to explain this article to a beginner in one minute. Follow one example throughout. Generate boards in the style of the bundled lesson. Use Fish Audio for narration and let me listen. Deliver a clean master, captioned MP4 and vertical Reel with SRT files.

- **Pictures.** Give your agent access to the source and an actual image generator, such as a built-in image tool or Nano Banana. `prompts` compiles one brief per board. The agent calls the generator, checks a pilot and inspects every image. `regions` locates the heading, drawings, labels and arrows on standard 2×2 boards. You can also supply your own PNGs.
- **Speech.** Set `FISH_AUDIO_API_KEY` and `FISH_AUDIO_VOICE` in the agent's environment. See the [demo voice settings](skills/animator/references/runtime.md#commands). Alternatively supply WAVs with exact transcripts and timing. Generation may transfer data and incur charges. Without access, the agent saves the script and requests missing inputs instead of quietly drawing placeholder icons or using a scratch voice.
- **Review.** An independent listener or the user checks each complete recording. A mispronounced word costs one new take, not a full resynthesis. Approval is tied to the exact audio, transcript and timing.
- **Exports.** Clean or captioned 1280×720, or a full-board 1080×1920 Reel. Reels does not select highlights. Both captioned exports include SRT. Timing is measured per beat and interpolated across phrases within it. Use `resume` to reuse unchanged segments.

[Commands](skills/animator/references/runtime.md) · [Art direction](skills/animator/references/art.md) · [Input format](skills/animator/references/scenes.md) · [MIT](LICENSE) · [Attribution and media rights](THIRD_PARTY_NOTICES.md)
