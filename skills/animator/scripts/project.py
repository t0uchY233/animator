"""Validate the agent's scene inputs before committing to an encode."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, PositiveInt
from whiteboard_animator import Box
from whiteboard_animator.render import probe_duration

from speech import check_audio, digest_file


class Beat(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1)
    label: str
    visual: str
    narration: str


class Scene(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1)
    title: str
    layout: str
    beats: list[Beat] = Field(min_length=1)
    composition: str | None = None


class Storyboard(BaseModel):
    title: str
    scenes: list[Scene] = Field(min_length=1)

    @property
    def lines(self):
        return [[b.narration for b in scene.beats] for scene in self.scenes]


class Region(BaseModel):
    label: str
    beat: PositiveInt
    box: Box
    annotation: str | None = None


class Plan(BaseModel):
    regions: list[Region] = Field(min_length=1)
    beat_windows: list[tuple[FiniteFloat, FiniteFloat]] | None = None


@dataclass
class Shot:
    png: Path
    wav: Path | None
    lines: list[str]
    elements: list[dict]
    duration: float


def picture(path: Path) -> Image.Image:
    with Image.open(path) as src:
        if src.width * src.height > 12_000_000:
            raise ValueError(f'{path}: downsize this image to 12 megapixels or less')
        if src.mode == 'RGB':
            return src.copy()
        rgba = src.convert('RGBA')
        image = Image.new('RGB', src.size, 'white')
        image.paste(rgba, mask=rgba.getchannel('A'))
        return image


def check_boxes(path: Path, regions: list[Region]) -> None:
    gray = picture(path).convert('L')
    ink = gray.point(lambda v: 255 if v < 240 else 0)
    coverage = Image.new('L', gray.size, 0)
    draw = ImageDraw.Draw(coverage)
    for r in regions:
        b = r.box
        x, y = b.xmin * gray.width // 1000, b.ymin * gray.height // 1000
        right, bottom = b.xmax * gray.width // 1000, b.ymax * gray.height // 1000
        bounds = (x, y, right, bottom)
        if x >= right or y >= bottom:
            raise ValueError(f'{path}: invalid box for {r.label}')
        if coverage.crop(bounds).getbbox():
            raise ValueError(f'{path}: overlapping box for {r.label}')
        if not ink.crop(bounds).getbbox():
            raise ValueError(f'{path}: no ink in {r.label}')
        draw.rectangle((x, y, right - 1, bottom - 1), fill=255)
    missing = ImageChops.subtract(ink, coverage)
    if missing.getbbox():
        raise ValueError(f'{path}: uncovered_ink={missing.histogram()[255]}, bounds={missing.getbbox()}')


def prepare(root: Path, board: Storyboard) -> list[Shot]:
    lines = board.lines
    check_audio(root, lines)
    times = root / 'audio_timings.json'
    generated = json.loads(times.read_text('utf-8')) if times.exists() else {}
    if not isinstance(generated, dict):
        raise ValueError('audio_timings.json must map scene names to windows')
    shots = []
    for n, texts in enumerate(lines):
        stem = f'scene_{n:02d}'
        png, wav = root / f'{stem}.png', root / f'{stem}.wav'
        data = (root / f'{stem}.regions.json').read_bytes()
        plan = Plan.model_validate_json(data)
        if stem in generated:
            if plan.beat_windows is not None and generated[stem] != [list(w) for w in plan.beat_windows]:
                raise ValueError(f'{stem}: remove stale beat_windows from generated speech regions')
            plan = Plan.model_validate({'regions': plan.regions, 'beat_windows': generated[stem]})
        if not plan.beat_windows or len(plan.beat_windows) != len(texts):
            raise ValueError(f'{stem}: supply one measured beat window per line')
        duration = probe_duration(wav.resolve(strict=True))
        elements = []
        previous = 0
        for i, (start, end) in enumerate(plan.beat_windows, 1):
            if start < previous or end <= start or end > duration + 0.001:
                raise ValueError(f'{stem}: invalid or overlapping window at beat {i}')
            elements.append({'boxes': [], 'start': start, 'end': end})
            previous = end
        for r in plan.regions:
            if r.beat > len(texts):
                raise ValueError(f'{stem}: unknown beat {r.beat}')
            if r.annotation is not None and r.annotation.strip() != texts[r.beat - 1]:
                raise ValueError(f'{stem}: {r.label} contradicts the transcript')
            elements[r.beat - 1]['boxes'].append(r.box.model_dump())
        if not all(e['boxes'] for e in elements):
            raise ValueError(f'{stem}: every beat needs a region')
        check_boxes(png, plan.regions)
        print(f'{stem}: uncovered_ink=0 overlaps=[] {duration:.3f}s')
        shots.append(Shot(png, wav, texts, elements, duration))
    return shots


def review_hash(shots: list[Shot]) -> str:
    # Art changes don't invalidate a listening pass. Text, recording and timing do.
    data = [(digest_file(s.wav), s.lines, [(e['start'], e['end']) for e in s.elements]) for s in shots]
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()
