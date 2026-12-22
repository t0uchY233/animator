"""Prepare image-tool requests and recover reveal boxes from the actual board."""
from __future__ import annotations

from itertools import groupby
from pathlib import Path

import numpy as np

from project import Plan, Region, Scene, Storyboard, check_boxes, picture


STYLE = """Draw one finished 16:9 whiteboard frame, landscape, at least 1280x720.
Use the attached reference only for stroke, proportions, lettering and palette.
Ignore all text and subjects in the reference. Work edge to edge on pure white.
Draw by hand with a black felt-tip: confident slightly irregular outlines, clear
silhouettes, small expressive details, flat marker fills. Sky blue for ordinary
work, warm red for friction, green for the resolution, yellow for value. Leave
white inside the drawing too. No computer fonts, panels, tile backgrounds,
shadows, shading, gradients, texture, decoration, border, signature or watermark.
Hand-letter one large black title centered along the top. Below it draw the
listed objects in reading order. Place each large black uppercase label ONCE,
immediately below its own drawing. Use the exact quoted strings, including
punctuation and accents, without quotes or translation. No other visible text.
Keep white space between every separate drawing, label, title and arrow. Arrows
are thin black freehand strokes with room at both ends; only draw those listed.
"""


def prompt(scene: Scene) -> str:
    lines = [STYLE, f'Title: "{scene.title}"', f'Composition: {scene.layout}']
    if len(scene.beats) == 4:
        lines.append('Use two rows of two. Title in top 18%; first row ends at 55%; second starts at 62%. '
                     'Center subjects at 25% and 75% of width. Reserve the middle 16% for arrows. '
                     'Make each drawing about one sixth of the board width. Leave a white gutter above each label.')
    for i, beat in enumerate(scene.beats, 1):
        lines.append(f'{i}. Draw: {beat.visual}. Exact label: "{beat.label}"')
    return '\n'.join(lines) + '\n'


def prompts(root: Path, board: Storyboard) -> None:
    folder = root / 'prompts'
    folder.mkdir(exist_ok=True)
    for i, scene in enumerate(board.scenes):
        target = folder / f'scene_{i:02}.txt'
        target.write_text(prompt(scene), encoding='utf-8')
        print(f'{target} -> {root / target.with_suffix(".png").name}')
    transcript = '\n'.join(b.narration for scene in board.scenes for b in scene.beats)
    (root / 'narration_final.txt').write_text(transcript + '\n', encoding='utf-8')
    print('Send these prompts to the agent’s image generator with the style reference. No image API was called.')


def _gap(rows, start: int, stop: int, name: str) -> int:
    # Use the widest continuous white band, not the midpoint of the canvas.
    cursor = start
    gaps = []
    for marked, group in groupby(rows[start:stop]):
        size = sum(1 for _ in group)
        if not marked and size >= 4:
            gaps.append((size, cursor + size // 2))
        cursor += size
    if not gaps:
        raise ValueError(f'No clear white gutter at {name}; inspect the image and mark regions manually')
    return max(gaps)[1]


def grid(path: Path) -> Plan:
    ink = np.asarray(picture(path).convert('L')) < 240
    h, w = ink.shape
    rows = ink.any(axis=1)
    head = _gap(rows, h * 16 // 100, h * 30 // 100, 'title')
    middle = _gap(rows, h // 2, h * 65 // 100, 'rows')
    regions = []

    def add(label, beat, x0, y0, x1, y1):
        crop = ink[y0:y1, x0:x1]
        xs = np.flatnonzero(crop.any(axis=0))
        ys = np.flatnonzero(crop.any(axis=1))
        if not xs.size:
            raise ValueError(f'{path}: cannot locate {label}; inspect the layout')
        # Round outwards; reserve two normalized units for resize antialiasing.
        box = dict(xmin=max(0, (x0 + xs[0]) * 1000 // w - 2),
                   ymin=max(0, (y0 + ys[0]) * 1000 // h - 2),
                   xmax=min(1000, (x0 + xs[-1] + 1) * 1000 // w + 3),
                   ymax=min(1000, (y0 + ys[-1] + 1) * 1000 // h + 3))
        regions.append(Region(label=label, beat=beat, box=box))

    add('title', 1, 0, 0, w, head)
    for first, top, bottom in [(1, head, middle), (3, middle, h)]:
        cols = ink[top:bottom].any(axis=0)
        left = _gap(cols, w * 32 // 100, w // 2, 'left drawing')
        right = _gap(cols, w // 2, w * 68 // 100, 'right drawing')
        for beat, x0, x1 in [(first, 0, left), (first + 1, right, w)]:
            if beat != first and cols[left:right].any():
                add(f'arrow{beat}', beat, left, top, right, bottom)
            band = ink[top:bottom, x0:x1].any(axis=1)
            marked = np.flatnonzero(band)
            if not marked.size:
                raise ValueError(f'{path}: cannot locate drawing {beat}')
            lower = int(marked[0] + (marked[-1] - marked[0]) * .55)
            split = top + _gap(band, lower, marked[-1], f'label {beat}')
            add(f'beat{beat}_icon', beat, x0, top, x1, split)
            add(f'beat{beat}_label', beat, x0, split, x1, bottom)
    check_boxes(path, regions)
    return Plan(regions=regions)


def regions(root: Path, board: Storyboard) -> None:
    for i, scene in enumerate(board.scenes):
        image = root / f'scene_{i:02}.png'
        dest = image.with_suffix('.regions.json')
        if dest.exists():
            print(f'Keeping {dest}')
            continue
        if len(scene.beats) != 4:
            raise ValueError(f'{image}: automatic regions require a titled 2x2 board; supply manual boxes')
        plan = grid(image)
        with dest.open('x', encoding='utf-8') as out:
            out.write(plan.model_dump_json(indent=2, exclude_none=True) + '\n')
        print(f'{dest}: {len(plan.regions)} boxes. Check the reading order against the image.')
