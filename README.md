# animator

**Give your agent an article, website, PDF or sketch. Get a hand-drawn explainer with narration, timed captions and a vertical cut.**

[По-русски](README.ru.md) · [Download animator.skill](https://github.com/t0uchY233/animator/releases/latest/download/animator.skill) · [Watch the narrated example](https://github.com/t0uchY233/animator/releases/latest/download/rain.mp4)

![A roof, rain garden, soil and storm drain appear in sync with the explanation](examples/rain.gif)

## Install one skill

```sh
npx skills add t0uchY233/animator --skill animator
```

Choose your agent in the installer, or add `-a codex` or `-a claude-code`. Restart the agent if it caches skills. Alternatively, unpack `animator.skill` (a ZIP) into your agent's skills directory. The folder should be `animator/SKILL.md` with `scripts/`, `references/` and `assets/` alongside it.

Your agent needs a shell, [uv](https://docs.astral.sh/uv/getting-started/installation/) and [FFmpeg](https://ffmpeg.org/download.html) with ffprobe and libx264. The installer uses [Node.js and the skills CLI](https://github.com/vercel-labs/skills); manual installation skips Node. The first run downloads an isolated Python environment and the whiteboard engine with its ~83 MB CRAFT model. No separate Animator package, GPU or API key required for local rendering.

## Try it

Ask the agent:

> Use animator to render its bundled silent rain garden demo into outputs/first. Show me the MP4. No external services.

Then try your own material:

> Turn the attached article into a one-minute lesson for beginners. Use an example throughout. Prepare a clean 16:9 master, a captioned MP4 and a vertical Reel with an editable SRT. Let me listen before final rendering.

Or run the bundled helper yourself from a project-local install:

```sh
RUN="$PWD/.agents/skills/animator/scripts/run.py"
uv run --no-project --script "$RUN" doctor
uv run --no-project --script "$RUN" demo outputs/first
```

Open `outputs/first/master.mp4`. If your agent installs elsewhere, set `RUN` to its actual `scripts/run.py`. For the complete workflow see the [commands](skills/animator/references/runtime.md) and [input format](skills/animator/references/scenes.md).

## Three small projects

| Prompt | Editable inputs | Output |
|---|---|---|
| Explain how a rain garden works using this [article](skills/animator/assets/rain/source.md). | [Rain garden](skills/animator/assets/rain/) | [Landscape MP4](https://github.com/t0uchY233/animator/releases/latest/download/rain.mp4) · [SRT](https://github.com/t0uchY233/animator/releases/latest/download/rain.srt) |
| Show a DNS lookup when the resolver has no saved answer. | [DNS](examples/dns/) | [Landscape MP4](https://github.com/t0uchY233/animator/releases/latest/download/dns.mp4) · [SRT](https://github.com/t0uchY233/animator/releases/latest/download/dns.srt) |
| Show how to pack a backpack as a vertical clip. | [Backpack](examples/pack/) | [Reel](https://github.com/t0uchY233/animator/releases/latest/download/pack.mp4) · [SRT](https://github.com/t0uchY233/animator/releases/latest/download/pack.srt) |

These examples use original [Python illustrations](examples/draw.py) and the offline English Flite voice. Copy an input directory to a writable project before generating narration. `init` copies the rain example directly. [Reviewed recordings](examples/voice/) and their timing and approval fingerprints are kept separately for reproducible CI exports. These are sample-specific; a change to any line, window or WAV requires a new listening pass.

On a [GitHub-hosted Ubuntu runner](https://github.com/t0uchY233/animator/actions/runs/51017303778), encoding these 8–11 second examples took about 4–5 seconds each with one logical CPU. That excludes setup, writing, art, voice generation and listening. It is not a guarantee for other hardware or more detailed drawings.

## What runs where

- **The agent** reads sources, checks coverage, writes and reviews a storyboard, and obtains drawings. It needs document or web access for those inputs. Use its image tool, original programmatic art or your PNGs. No proprietary image model is bundled.
- **The skill** validates ink coverage, times drawing actions to speech and renders locally on CPU. Choose existing WAVs, English Flite, multilingual eSpeak NG or an explicitly authorized Fish Audio voice. Only Fish sends narration to its API. Your agent or image provider may also process inputs remotely.
- **A listener** reviews every spoken scene. If the agent cannot hear WAVs, it asks you to listen. `approve` records an attestation tied to the current text, WAVs and timing, not an automatic pronunciation test.
- **Output:** clean or captioned 1280×720 and captioned 1080×1920, with SRT sidecars for captioned exports. Captions need FFmpeg with libass and suitable fonts. Timing is measured per beat, interpolated within long lines. Reels fits the whole drawing; it does not select highlights.

If interrupted, rerun `audio` with the same provider or `resume` with the original format flags. Retain the private project cache until done. No hosted service or account required for offline production after setup.

## License

[MIT](LICENSE). Built on [Masih Sultani's whiteboard-animator](https://github.com/masihsultani/whiteboard-animator). See [third-party notices](THIRD_PARTY_NOTICES.md) for attribution and media rights.
