"""Prepare image-tool requests and recover reveal boxes from the actual board."""
from __future__ import annotations

import json
from itertools import groupby
from pathlib import Path

import cv2
import numpy as np
from PIL import ImageDraw

from project import Plan, Region, Scene, Storyboard, check_boxes, picture


STYLE = """Draw one finished 16:9 whiteboard explainer board, landscape, at least 1280x720.
Use the attached reference only for felt-tip stroke weight, hand-lettering feel and marker palette.
Ignore all text, layout and subjects in the reference. Work edge to edge on pure white (#FFFFFF).
Draw by hand with a black felt-tip: confident slightly irregular outlines, expressive sketchnote
illustrations, framed sketch cards, mini-charts, annotated diagrams and flat marker fills.
Color coding: sky blue for normal process/structure, warm red for friction/bugs/risk,
emerald green for resolution/gain, amber yellow for value/highlights. Leave white inside shapes too.
No computer fonts, gray slide tiles, shadows, shading, gradients, paper texture, outer page border,
signature or watermark.
Hand-letter one large bold black title centered along the top. Below it compose an informative,
visually engaging board following the requested Composition and reading order. Place each quoted
label clearly with its own visual block. Use ONLY the exact quoted strings (including punctuation),
without quotes or translation. Never invent extra gibberish words or subtitles.
Keep clean white gutters between separate beat blocks, arrows and the title so each beat can be
animated independently without cutting lines. Arrows are thin black freehand strokes with clear
white space at both ends; draw only the connections described.
"""

COMPOSITION_GUIDES = {
    'grid': (
        'Use two rows of two. Title in top 18%; first row ends at 55%; second starts at 62%. '
        'Center subjects at 25% and 75% of width. Reserve the middle 16% for arrows. '
        'Make each drawing about one sixth of the board width. Leave a white gutter above each label.'
    ),
    'split': (
        'Build a bold side-by-side comparison below the title (top 16%). Divide the board into '
        'distinct vertical columns separated by generous clean white gutters (and optional thin arrows '
        'in the gutter). Fill each column with rich hand-drawn diagrams, contrast cards and callouts '
        'instead of tiny isolated icons.'
    ),
    'pipeline': (
        'Build a left-to-right multi-stage horizontal flow below the title (top 16%). Give each stage '
        'its own expressive visual block arranged evenly across the width, separated by clear white '
        'gutters containing bold hand-drawn right arrows pointing to the next stage.'
    ),
    'schema': (
        'Build an informative hero diagram or layered schema below the title (top 16%). Show the '
        'concrete structure (numbered steps, framed schema blocks, mini-checks or flow) with clear '
        'white gutters between each numbered beat so every step reveals cleanly in order.'
    ),
    'hub': (
        'Place one bold central concept or hub below the title, surrounded by clearly separated '
        'visual branches or spoke blocks with freehand arrows radiating outward. Keep clean white '
        'gutters between the hub, arrows and every outer block.'
    ),
    'staircase': (
        'Arrange the beats as an expressive stepped progression (staircase or winding path) below '
        'the title, escalating visually from left to right with connecting arrows and generous white '
        'gutters between each step.'
    ),
}


def _infer_composition(scene: Scene) -> str | None:
    if scene.composition:
        return scene.composition.strip().lower()
    low = scene.layout.lower()
    if len(scene.beats) == 4 and ('2x2' in low or 'two rows of two' in low):
        return 'grid'
    for name in ('split', 'versus', 'pipeline', 'schema', 'hub', 'radial', 'staircase'):
        if name in low:
            return 'split' if name == 'versus' else ('hub' if name == 'radial' else name)
    return None


def prompt(scene: Scene) -> str:
    lines = [STYLE, f'Title: "{scene.title}"', f'Composition: {scene.layout}']
    comp = _infer_composition(scene)
    if comp in COMPOSITION_GUIDES:
        lines.append(COMPOSITION_GUIDES[comp])
    else:
        lines.append(
            'Make the board visually varied and information-rich (cards, mini-diagrams, arrows, '
            'contrasts) rather than tiny empty icons, while keeping clear white gutters between '
            'each beat block so every beat animates cleanly in reading order.'
        )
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


def _norm_box(x0: int, y0: int, x1: int, y1: int, w: int, h: int, pad: int = 2) -> dict:
    return dict(
        xmin=max(0, x0 * 1000 // w - pad),
        ymin=max(0, y0 * 1000 // h - pad),
        xmax=min(1000, x1 * 1000 // w + pad + 1),
        ymax=min(1000, y1 * 1000 // h + pad + 1),
    )


def _tight_box(ink: np.ndarray, x0: int, y0: int, x1: int, y1: int, pad: int = 2) -> dict | None:
    h, w = ink.shape
    crop = ink[y0:y1, x0:x1]
    xs = np.flatnonzero(crop.any(axis=0))
    ys = np.flatnonzero(crop.any(axis=1))
    if not xs.size:
        return None
    return _norm_box(int(x0 + xs[0]), int(y0 + ys[0]), int(x0 + xs[-1] + 1), int(y0 + ys[-1] + 1), w, h, pad=pad)


def grid(path: Path) -> Plan:
    ink = np.asarray(picture(path).convert('L')) < 240
    h, w = ink.shape
    rows = ink.any(axis=1)
    head = _gap(rows, h * 16 // 100, h * 30 // 100, 'title')
    middle = _gap(rows, h // 2, h * 65 // 100, 'rows')
    regions = []

    def add(label, beat, x0, y0, x1, y1):
        box = _tight_box(ink, x0, y0, x1, y1)
        if box is None:
            raise ValueError(f'{path}: cannot locate {label}; inspect the layout')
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


def columns(path: Path, count: int) -> Plan:
    """Recover regions on a titled multi-column board (split / pipeline, 2..5 beats)."""
    if count < 2:
        raise ValueError('columns requires at least 2 beats')
    ink = np.asarray(picture(path).convert('L')) < 240
    h, w = ink.shape
    rows = ink.any(axis=1)
    head = _gap(rows, h * 10 // 100, h * 28 // 100, 'title')
    body = ink[head:h]
    cols = body.any(axis=0)

    # Locate white gutters between adjacent columns. If an arrow sits between two
    # columns, detect both gaps around the arrow and assign the arrow to the next beat.
    cuts = [0]
    arrow_spans: list[tuple[int, int, int]] = []
    for i in range(1, count):
        center = w * i // count
        lo = max(cuts[-1] + 8, center - w // (count * 2))
        hi = min(w - 8, center + w // (count * 2))
        # Find all white bands of width >= 4 in [lo, hi].
        bands = []
        cursor = lo
        for marked, group in groupby(cols[lo:hi]):
            size = sum(1 for _ in group)
            if not marked and size >= 4:
                bands.append((cursor, cursor + size, size))
            cursor += size
        if not bands:
            raise ValueError(f'{path}: no clear vertical white gutter between column {i} and {i + 1}')
        # Check if two distinct white bands bracket a small arrow/connector.
        if len(bands) >= 2:
            left_b = min(bands, key=lambda b: abs(b[1] - (center - w * 4 // 100)))
            right_b = min(bands, key=lambda b: abs(b[0] - (center + w * 4 // 100)))
            if left_b[1] < right_b[0] and (right_b[0] - left_b[1]) < w * 14 // 100:
                ax0, ax1 = left_b[1], right_b[0]
                arrow_h = np.flatnonzero(body[:, ax0:ax1].any(axis=1))
                if arrow_h.size and (arrow_h[-1] - arrow_h[0]) < (h - head) * 30 // 100:
                    cuts.append((left_b[0] + left_b[1]) // 2)
                    arrow_spans.append((i + 1, (left_b[0] + left_b[1]) // 2, (right_b[0] + right_b[1]) // 2))
                    cuts.append((right_b[0] + right_b[1]) // 2)
                    continue
        best = max(bands, key=lambda b: b[2])
        cut = (best[0] + best[1]) // 2
        cuts.append(cut)
        cuts.append(cut)
    cuts.append(w)

    regions: list[Region] = []
    title_box = _tight_box(ink, 0, 0, w, head, pad=1)
    if title_box is not None:
        regions.append(Region(label='title', beat=1, box=title_box))
    arrow_by_beat = {b: (ax0, ax1) for b, ax0, ax1 in arrow_spans}
    for beat in range(1, count + 1):
        if beat in arrow_by_beat:
            ax0, ax1 = arrow_by_beat[beat]
            abox = _tight_box(ink, ax0, head, ax1, h, pad=1)
            if abox is not None:
                regions.append(Region(label=f'arrow{beat}', beat=beat, box=abox))
        x0, x1 = cuts[2 * (beat - 1)], cuts[2 * (beat - 1) + 1]
        cbox = _tight_box(ink, x0, head, x1, h, pad=1)
        if cbox is None:
            raise ValueError(f'{path}: cannot locate column {beat}')
        regions.append(Region(label=f'beat{beat}', beat=beat, box=cbox))
    check_boxes(path, regions)
    return Plan(regions=regions)


def rows_layout(path: Path, count: int) -> Plan:
    """Recover regions on a titled vertical stacked board (2..5 horizontal bands)."""
    if count < 2:
        raise ValueError('rows_layout requires at least 2 beats')
    ink = np.asarray(picture(path).convert('L')) < 240
    h, w = ink.shape
    rows = ink.any(axis=1)
    head = _gap(rows, h * 10 // 100, h * 26 // 100, 'title')
    cuts = [head]
    span = h - head
    for i in range(1, count):
        center = head + span * i // count
        lo = max(cuts[-1] + 6, center - span // (count * 2))
        hi = min(h - 6, center + span // (count * 2))
        cuts.append(_gap(rows, lo, hi, f'row {i}'))
    cuts.append(h)

    regions: list[Region] = []
    title_box = _tight_box(ink, 0, 0, w, head, pad=1)
    if title_box is not None:
        regions.append(Region(label='title', beat=1, box=title_box))
    for beat in range(1, count + 1):
        y0, y1 = cuts[beat - 1], cuts[beat]
        rbox = _tight_box(ink, 0, y0, w, y1, pad=1)
        if rbox is None:
            raise ValueError(f'{path}: cannot locate row {beat}')
        regions.append(Region(label=f'beat{beat}', beat=beat, box=rbox))
    check_boxes(path, regions)
    return Plan(regions=regions)


def _merge_overlapping(boxes: list[list[int]]) -> list[list[int]]:
    """Iteratively merge any boxes whose rectangles overlap or touch within 1 px."""
    changed = True
    while changed:
        changed = False
        out: list[list[int]] = []
        used = [False] * len(boxes)
        for i in range(len(boxes)):
            if used[i]:
                continue
            x0, y0, x1, y1 = boxes[i]
            used[i] = True
            merged = True
            while merged:
                merged = False
                for j in range(i + 1, len(boxes)):
                    if used[j]:
                        continue
                    bx0, by0, bx1, by1 = boxes[j]
                    if not (x1 <= bx0 or bx1 <= x0 or y1 <= by0 or by1 <= y0):
                        x0, y0 = min(x0, bx0), min(y0, by0)
                        x1, y1 = max(x1, bx1), max(y1, by1)
                        used[j] = True
                        merged = True
                        changed = True
            out.append([x0, y0, x1, y1])
        boxes = out
    return boxes


def detect_clusters(path: Path, merge_px: int | None = None) -> list[dict]:
    """Detect disjoint, ink-complete normalized boxes for any arbitrary creative board."""
    img = picture(path)
    gray = np.asarray(img.convert('L'))
    ink = (gray < 240).astype(np.uint8)
    h, w = ink.shape
    if not ink.any():
        raise ValueError(f'{path}: image contains no ink')
    radius = merge_px if merge_px is not None else max(6, min(18, round(min(w, h) * 0.014)))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
    dilated = cv2.dilate(ink, kernel)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(dilated, connectivity=8)

    raw_boxes: list[list[int]] = []
    for cid in range(1, num):
        mask = (labels == cid) & (ink > 0)
        if not mask.any():
            continue
        ys, xs = np.nonzero(mask)
        # Convert to integer normalized 0..1000 coordinates that strictly contain every ink pixel
        # under project.check_boxes's floor(val * dim / 1000) pixel mapping.
        x0 = max(0, int(xs.min()) * 1000 // w)
        y0 = max(0, int(ys.min()) * 1000 // h)
        x1 = min(1000, ((int(xs.max()) + 1) * 1000 + w - 1) // w)
        y1 = min(1000, ((int(ys.max()) + 1) * 1000 + h - 1) // h)
        if x1 * w // 1000 <= int(xs.max()) and x1 < 1000:
            x1 += 1
        if y1 * h // 1000 <= int(ys.max()) and y1 < 1000:
            y1 += 1
        raw_boxes.append([x0, y0, x1, y1])

    merged = _merge_overlapping(raw_boxes)
    # Sort naturally top-to-bottom (bands of ~12% height), then left-to-right.
    merged.sort(key=lambda b: (b[1] // 120, b[0]))
    result = []
    for idx, (x0, y0, x1, y1) in enumerate(merged):
        result.append({
            'id': idx,
            'label': f'cluster_{idx:02d}',
            'beat': 1,
            'box': {'xmin': x0, 'ymin': y0, 'xmax': x1, 'ymax': y1},
        })
    # Verify exact ink coverage & zero overlaps via project.check_boxes.
    check_boxes(path, [Region(label=c['label'], beat=1, box=c['box']) for c in result])
    return result


def write_cluster_guide(path: Path, merge_px: int | None = None) -> tuple[Path, Path]:
    """Write scene_XX.clusters.png (numbered preview) and scene_XX.clusters.json."""
    items = detect_clusters(path, merge_px=merge_px)
    preview = picture(path)
    draw = ImageDraw.Draw(preview)
    w, h = preview.size
    palette = ['#1f76b6', '#cd2e29', '#128e5c', '#d97706', '#7c3aed', '#0891b2']
    for item in items:
        b = item['box']
        color = palette[item['id'] % len(palette)]
        x0, y0 = b['xmin'] * w // 1000, b['ymin'] * h // 1000
        x1, y1 = b['xmax'] * w // 1000, b['ymax'] * h // 1000
        draw.rectangle([x0, y0, x1, y1], outline=color, width=3)
        tag = f"#{item['id']}"
        draw.rectangle([x0, max(0, y0 - 18), x0 + 36, y0], fill=color)
        draw.text((x0 + 4, max(0, y0 - 16)), tag, fill='white')
    png_out = path.with_suffix('.clusters.png')
    json_out = path.with_suffix('.clusters.json')
    preview.save(png_out)
    json_out.write_text(json.dumps({'regions': [
        {'label': c['label'], 'beat': c['beat'], 'box': c['box']} for c in items
    ]}, indent=2) + '\n', encoding='utf-8')
    return png_out, json_out


def regions(root: Path, board: Storyboard) -> None:
    for i, scene in enumerate(board.scenes):
        image = root / f'scene_{i:02}.png'
        dest = image.with_suffix('.regions.json')
        if dest.exists():
            print(f'Keeping {dest}')
            continue
        comp = _infer_composition(scene)
        plan: Plan | None = None
        if comp == 'grid' or (comp is None and len(scene.beats) == 4):
            plan = grid(image)
        elif comp in ('split', 'pipeline'):
            try:
                plan = columns(image, len(scene.beats))
            except ValueError:
                plan = None
        elif comp in ('stack', 'rows'):
            try:
                plan = rows_layout(image, len(scene.beats))
            except ValueError:
                plan = None
        elif comp is None and len(scene.beats) in (2, 3):
            for fn in (columns, rows_layout):
                try:
                    plan = fn(image, len(scene.beats))
                    break
                except ValueError:
                    continue
        if plan is not None:
            with dest.open('x', encoding='utf-8') as out:
                out.write(plan.model_dump_json(indent=2, exclude_none=True) + '\n')
            print(f'{dest}: {len(plan.regions)} boxes. Check the reading order against the image.')
        else:
            png_out, json_out = write_cluster_guide(image)
            print(
                f'{image.name}: non-grid creative layout — wrote {png_out.name} and {json_out.name}. '
                f'Inspect {png_out.name}, assign beat numbers 1..{len(scene.beats)} and save as {dest.name}.'
            )
