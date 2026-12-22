<div align="center">

# animator

**Turn any article, website, or PDF into a narrated, hand-drawn whiteboard lesson — with synchronized captions and dynamic 9:16 Reels.**

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-Codex_%7C_Claude_Code_%7C_Antigravity-111827?style=flat-square)](skills/animator/SKILL.md)
[![Render](https://img.shields.io/badge/Renderer-Local_CPU_%2B_FFmpeg-2563EB?style=flat-square)](skills/animator/references/runtime.md)
[![Outputs](https://img.shields.io/badge/Exports-16%3A9_%7C_Captions_%7C_9%3A16_Reels-16A34A?style=flat-square)](#gallery-in-action)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B?style=flat-square)](LICENSE)

[Quickstart](#install-one-skill) · [Architecture](#architecture) · [Make a Lesson](#make-a-new-lesson) · [Commands](skills/animator/references/runtime.md) · [**По-русски 🇷🇺**](README.ru.md)

<br/>

<img src="examples/demo-landscape.gif" alt="Schema-Guided Reasoning whiteboard explainer — progressive stroke drawing, burned-in captions, and smooth 0.45s whiteboard pan transition between split and stacked boards" width="840" />

<sub><i>Real output generated from an article on Schema-Guided Reasoning: progressive stroke-by-stroke drawing, burned-in captions, varied board layouts (<code>split</code> → <code>stack</code>), and a smooth 0.45s horizontal whiteboard pan transition.</i></sub>

</div>

---

## Gallery in Action

Every lesson adapts its visual composition to the story instead of repeating a rigid 2×2 grid — and exports both landscape 16:9 and a dynamic virtual-camera vertical cut for Reels/Shorts.

<table>
  <tr>
    <th width="64%">Freeform Creative Boards &amp; Ink-Cluster Detection (16:9)</th>
    <th width="36%">Dynamic Pan-and-Zoom Camera (9:16 Reels)</th>
  </tr>
  <tr>
    <td align="center">
      <img src="examples/demo-freeform.gif" alt="Freeform creative board rendered via connected ink-cluster detection" width="100%" />
      <br/>
      <sub>Custom non-grid compositions mapped automatically via numbered ink clusters (<code>scene_XX.clusters.png</code>) — zero missed strokes.</sub>
    </td>
    <td align="center">
      <img src="examples/demo-reels.gif" alt="Vertical 1080x1920 Reels export with dynamic pan-and-zoom camera tracking active beats" width="260" />
      <br/>
      <sub>Virtual camera glides smoothly across each active beat and pulls back to reveal the complete board.</sub>
    </td>
  </tr>
</table>

---

## Why `animator`

- **Varied whiteboard compositions** — `split`, `pipeline`, `schema`, `hub`, `staircase`, `grid`, and custom freeform boards (2–5 beats per scene) so every board matches the idea.
- **Automatic region & cluster mapping** — `regions` detects structured layouts automatically and generates numbered ink-cluster guides (`scene_XX.clusters.png`) for freeform art.
- **Real stroke-by-stroke CPU rendering** — local whiteboard engine with CRAFT text/stroke detection; no GPU needed.
- **Smooth board transitions & dynamic Reels** — multi-scene exports insert a 0.45s horizontal whiteboard pan with aligned silence and shifted SRT timestamps; `--reels` runs a smooth pan-and-zoom camera across beats.
- **Human-grade audio review loop** — Fish Audio (or your own WAVs) with per-beat `--redo` retakes and cryptographic approval (`approval.sha256`) tied to exact transcripts and timings.
- **Deterministic caching (`resume`)** — unchanged segments reuse cached renders by content hash.

---

## Architecture

Your coding agent handles editorial structure, image generation calls, and quality control. The local skill runtime handles deterministic prompting, ink-region detection, audio caching/validation, and CPU video rendering.

```mermaid
flowchart LR
    SRC["📄 Source<br/>Article · Site · PDF"] --> PLAN["✍️ Editorial & Storyboard<br/>pedagogy_plan.md<br/>storyboard.json"]

    PLAN --> PROMPTS["🎨 prompts<br/>Per-board briefs<br/>(split · stack · freeform)"]
    PROMPTS --> IMGGEN["🖼️ Host Image Gen<br/>Nano Banana / Built-in<br/>→ scene_XX.png"]
    IMGGEN --> REGIONS["🔍 regions / clusters<br/>Auto layout or<br/>numbered ink-cluster map"]

    PLAN --> AUDIO["🎙️ audio<br/>Fish Audio / WAVs<br/>(.speech cache + --redo)"]
    AUDIO --> QC["👂 validate & approve<br/>Independent listener QC<br/>→ approval.sha256"]

    REGIONS --> RENDER["🎬 Local CPU Renderer<br/>CRAFT stroke reveal<br/>0.45s pan transitions<br/>FFmpeg + libass"]
    QC --> RENDER

    RENDER --> OUT1["📺 master.mp4<br/>1280×720 clean"]
    RENDER --> OUT2["💬 subtitles.mp4 + .srt<br/>1280×720 captioned"]
    RENDER --> OUT3["📱 reels.mp4 + .srt<br/>1080×1920 pan & zoom"]
```

| Stage | Command / Artifact | Responsibility |
|---|---|---|
| **1. Storyboard** | `storyboard.json` | Break the source into 2–5 beat boards with varied layouts and one through-line example. |
| **2. Visuals** | `prompts` → `scene_XX.png` → `regions` | Compile style briefs, generate boards via host image tool, map ink regions/clusters to beats. |
| **3. Narration** | `audio` → `validate` → `approve` | Synthesize or import WAVs, verify pronunciation/stress with a listener, lock `approval.sha256`. |
| **4. Render** | `render` / `resume` | Trace ink strokes in sync with speech, pan smoothly between boards, export 16:9 & dynamic 9:16 Reels. |

---

## Install One Skill

```sh
npx skills add t0uchY233/animator --skill animator
```

Pick your agent in the prompt or pass `-a codex` / `-a claude-code` (restart the agent if it caches skills). Prefer no Node.js? Grab `animator.skill` from [GitHub Releases](https://github.com/t0uchY233/animator/releases/latest) and unzip it into your skills folder so `animator/SKILL.md` sits alongside `scripts/`, `references/`, and `assets/`.

**Local requirements:** a shell, [uv](https://docs.astral.sh/uv/getting-started/installation/), and [FFmpeg](https://ffmpeg.org/download.html) (`ffprobe`, `libx264`, `AAC`, plus `libass` and a font like DejaVu Sans for captions). The first run creates an isolated Python environment and fetches the ~83 MB CRAFT model. No GPU required.

---

## Try the Bundled Lesson Without API Keys

The skill ships with a complete [two-board Russian lesson on bottlenecks](skills/animator/assets/bottleneck/) — original AI illustrations, eight spoken beats, reviewed Fish Audio recordings, timing, and reveal boxes — so you can test the full local renderer offline with zero credentials:

> Use animator to render its bundled bottleneck lesson with the original sound into `outputs/first`. Show me the MP4.

Or run directly from the CLI:

```sh
RUN="$PWD/.agents/skills/animator/scripts/run.py"
uv run --no-project --script "$RUN" doctor
uv run --no-project --script "$RUN" demo outputs/first
```

Open `outputs/first/master.mp4` (or add `--subtitles` / `--reels`). Adjust `RUN` if your agent installed the skill globally.

---

## Make a New Lesson

> Use animator to explain this article to a beginner in one minute. Follow one example throughout. Generate boards in the style of the bundled lesson. Use Fish Audio for narration and let me listen. Deliver a clean master, captioned MP4, and vertical Reel with SRT files.

- **Pictures.** Give your agent access to the source and an image generator (built-in image tool or Nano Banana). `prompts` compiles one brief per board with varied compositions (`split`, `pipeline`, `schema`, `hub`, `staircase`, `grid`, or freeform). The agent generates a pilot board first, inspects every full-size image, and runs `regions` (auto-detecting structured grids/columns/bands or emitting `scene_XX.clusters.png` for freeform boards). Supplied PNGs work too.
- **Speech.** Export `FISH_AUDIO_API_KEY` and `FISH_AUDIO_VOICE` in the agent's environment (see [demo voice settings](skills/animator/references/runtime.md#commands)), or supply WAVs with exact transcripts and timings. Without access, the agent saves the script and prompts rather than substituting placeholder icons or robotic scratch voices.
- **Review.** An independent listener or the user verifies each WAV against `narration_final.txt`. Fix a single mispronounced word with `--redo <scene> <beat>` instead of re-synthesizing the whole lesson.
- **Exports.** Clean and captioned 1280×720 (`master.mp4`, `subtitles.mp4` + `.srt`), plus dynamic pan-and-zoom 1080×1920 (`reels.mp4` + `.srt`). Use `resume` to reuse unchanged segments.

---

<div align="center">

[Commands & Runtime](skills/animator/references/runtime.md) · [Art Direction](skills/animator/references/art.md) · [Editorial Guide](skills/animator/references/editorial.md) · [Input Format](skills/animator/references/scenes.md) · [Releases](https://github.com/t0uchY233/animator/releases/latest) · [MIT License](LICENSE) · [Third-Party Notices](THIRD_PARTY_NOTICES.md)

</div>
