"""Cache validated scene exports, animate dynamic Reels camera, pan between boards, and align subtitles."""
from __future__ import annotations

import hashlib
import json
import logging
import math
import subprocess
import tempfile
import textwrap
from pathlib import Path

import cv2
import numpy as np
from whiteboard_animator import WhiteboardAnimator
from whiteboard_animator.render import probe_duration

from project import Shot, picture
from speech import digest_file

REELS_W, REELS_H = 1080, 1920
REELS_VP_W, REELS_VP_H = 1080, 1260
REELS_VP_Y = 140
PAN_SECONDS = 0.45
CACHE_VERSION = '0.2.0'


def timestamp(ms: int) -> str:
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02},{ms:03}'


def phrases(line: str, width: int) -> list[str]:
    chunks = textwrap.wrap(' '.join(line.split()), width=width, break_on_hyphens=False)
    if len(chunks) > 1:
        # A final word on its own flashes too briefly. Balance the last pair.
        a, b = chunks[-2:]
        while ' ' in a:
            prefix, word = a.rsplit(' ', 1)
            tail = word + ' ' + b
            if len(tail) > width or abs(len(prefix) - len(tail)) >= abs(len(a) - len(b)):
                break
            a, b = prefix, tail
        chunks[-2:] = [a, b]
    return chunks


def captions(shot: Shot, offset: int = 0, first: int = 1, portrait: bool = False) -> list[str]:
    cues = []
    for line, element in zip(shot.lines, shot.elements):
        start = round(element['start'] * 1000)
        duration = round(element['end'] * 1000) - start
        # Only the beat's endpoints are measured. Keep interpolated phrases inside it.
        chunks = phrases(line, 34)
        total = sum(map(len, chunks))
        elapsed = 0
        left = start
        for chunk in chunks:
            elapsed += len(chunk)
            right = start + round(duration * elapsed / total)
            if right <= left:
                raise ValueError('caption too long for the measured window')
            if portrait:
                chunk = '\n'.join(phrases(chunk, 19))
            cues.append(f'{first + len(cues)}\n{timestamp(offset+left)} --> {timestamp(offset+right)}\n{chunk}\n\n')
            left = right
    return cues


class DrawingCheck(logging.Handler):
    def emit(self, record):
        message = record.getMessage()
        if 'CRAFT unavailable' in message:
            raise RuntimeError(message)
        if 'spanning=' in message and 'spanning=0, unmatched=0' not in message:
            raise ValueError('adjust region boxes: ' + message)


def ffmpeg(folder: Path, *args: str):
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-filter_threads', '1', *args],
                   cwd=folder, check=True, capture_output=True)


def inspect_video(path: Path, audio: bool, duration: float, portrait: bool) -> float:
    info = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
                                    'stream=codec_type,codec_name,width,height,duration:format=duration',
                                    '-of', 'json', str(path)], stderr=subprocess.PIPE)
    data = json.loads(info)
    streams = {s['codec_type']: s for s in data['streams']}
    v = streams.get('video', {})
    size = (REELS_W, REELS_H) if portrait else (1280, 720)
    if v.get('codec_name') != 'h264' or (v.get('width'), v.get('height')) != size:
        raise ValueError(f'{path}: expected H.264 {size}')
    if audio and streams.get('audio', {}).get('codec_name') != 'aac':
        raise ValueError(f'{path}: AAC audio missing')
    actual = float(data['format']['duration'])
    if abs(actual - duration) > 0.2 or abs(float(v['duration']) - duration) > 0.2:
        raise ValueError(f'{path}: expected {duration:.3f}s but got {actual:.3f}s')
    return actual


def _ease(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _boxes_camera(boxes: list[dict], w: int, h: int, vp_w: int = REELS_VP_W, vp_h: int = REELS_VP_H) -> tuple[float, float, float, float]:
    """Compute camera (cx, cy, cw, ch) in source pixels framing normalized boxes cleanly."""
    vp_aspect = vp_w / vp_h
    full_cw = w * 1.04
    full_ch = full_cw / vp_aspect
    if not boxes:
        return (w * 0.5, h * 0.5, full_cw, full_ch)
    x0 = min(b['xmin'] for b in boxes) * w / 1000.0
    y0 = min(b['ymin'] for b in boxes) * h / 1000.0
    x1 = max(b['xmax'] for b in boxes) * w / 1000.0
    y1 = max(b['ymax'] for b in boxes) * h / 1000.0
    bw, bh = max(1.0, x1 - x0), max(1.0, y1 - y0)
    pad = max(bw, bh) * 0.14 + 18.0
    cw = max(bw + 2.0 * pad, (bh + 2.0 * pad) * vp_aspect)
    ch = cw / vp_aspect
    min_ch = h * 0.50
    if ch < min_ch:
        ch = min_ch
        cw = ch * vp_aspect
    if cw > full_cw:
        cw = full_cw
        ch = full_ch
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    if cw <= w:
        cx = min(max(cx, cw * 0.5), w - cw * 0.5)
    else:
        cx = w * 0.5
    if ch <= h:
        cy = min(max(cy, ch * 0.5), h - ch * 0.5)
    else:
        # Center vertically on the active beat (bounded gently within the board)
        # so top and bottom blocks both sit comfortably in the Reels sweet spot.
        cy = min(max(cy, h * 0.25), h * 0.75)
    return (cx, cy, cw, ch)


def reels_camera_plan(elements: list[dict], duration: float, w: int, h: int) -> list[tuple[float, float, tuple[float, float, float, float]]]:
    """Build piecewise-smooth camera segments: [(t_start, t_end, (cx, cy, cw, ch)), ...].

    Each entry means: glide smoothly from the previous camera to this target over
    [t_start, t_end], then hold until the next segment begins.
    """
    full_cam = _boxes_camera([], w, h)
    if not elements:
        return [(0.0, 0.0, full_cam)]

    segments: list[tuple[float, float, tuple[float, float, float, float]]] = []
    for idx, el in enumerate(elements):
        boxes = el.get('boxes') or []
        start = float(el['start'])
        end = float(el['end'])
        span = max(0.2, end - start)
        if idx == 0 and len(boxes) >= 2:
            # If beat 1 starts with a wide top title plus lower content, briefly show the
            # title+content union, then glide smoothly onto beat 1's main content.
            headers = [b for b in boxes if b['ymax'] <= 240 and (b['xmax'] - b['xmin']) >= 350]
            body = [b for b in boxes if b not in headers]
            if headers and body and span >= 2.2:
                intro_cam = _boxes_camera(boxes, w, h)
                body_cam = _boxes_camera(body, w, h)
                segments.append((0.0, 0.0, intro_cam))
                glide_start = min(start + 1.1, start + span * 0.25)
                segments.append((glide_start, glide_start + 0.50, body_cam))
                continue
        cam = _boxes_camera(boxes, w, h)
        if not segments:
            segments.append((0.0, 0.0, cam))
        else:
            glide = min(0.55, max(0.28, span * 0.22))
            t0 = max(segments[-1][1] + 0.02, start - 0.12)
            segments.append((t0, t0 + glide, cam))

    # Pull back smoothly at the end of multi-beat scenes to reveal the completed board.
    if len(elements) >= 2 and duration >= 2.5:
        last_start = float(elements[-1]['start'])
        pull = min(0.70, max(0.35, (duration - last_start) * 0.18))
        t1 = max(segments[-1][1] + 0.1, duration - 0.12)
        t0 = max(segments[-1][1] + 0.05, t1 - pull)
        if t1 > t0:
            segments.append((t0, t1, full_cam))
    return segments


def sample_camera(plan: list[tuple[float, float, tuple[float, float, float, float]]], t: float) -> tuple[float, float, float, float]:
    current = plan[0][2]
    for t0, t1, target in plan[1:]:
        if t < t0:
            return current
        if t < t1 and t1 > t0:
            a = _ease((t - t0) / (t1 - t0))
            return tuple(c + (tgt - c) * a for c, tgt in zip(current, target))
        current = target
    return current


def draw(shot: Shot, folder: Path, engine: WhiteboardAnimator, fps: int) -> Path:
    raw = folder / 'drawing.mp4'
    image = np.asarray(picture(shot.png))
    logger = logging.getLogger('whiteboard_animator.animator')
    check = DrawingCheck()
    logger.addHandler(check)
    try:
        engine.render_to_file(image, shot.duration * 0.75, shot.duration, str(raw),
                              fps=fps, bitrate='3000k', element_plan=shot.elements)
    finally:
        logger.removeHandler(check)
    return raw


def _encode_reels_camera(folder: Path, raw: Path, shot: Shot, fps: int) -> Path:
    """Render portrait 1080x1920 video with smooth dynamic pan/zoom camera tracking active beats."""
    cap = cv2.VideoCapture(str(raw))
    if not cap.isOpened():
        raise RuntimeError(f'cannot read rendered drawing: {raw}')
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    plan = reels_camera_plan(shot.elements, shot.duration, w, h)

    (folder / 'text.srt').write_text(''.join(captions(shot, portrait=True)), encoding='utf-8')
    style = ('FontSize=12,MarginV=48,FontName=DejaVu Sans,Bold=1,'
             'PrimaryColour=&H00FFFFFF,BorderStyle=3,OutlineColour=&H00291F17,Outline=2,Shadow=0')
    audio = ['-i', str(shot.wav), '-ac', '1', '-ar', '24000', '-c:a', 'aac'] if shot.wav else []
    cmd = [
        'ffmpeg', '-v', 'error', '-nostdin', '-y', '-filter_threads', '1',
        '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{REELS_W}x{REELS_H}', '-r', str(fps), '-i', 'pipe:0',
        *audio,
        '-vf', f"subtitles=text.srt:force_style='{style}'",
        '-r', str(fps), '-t', str(shot.duration),
        '-c:v', 'libx264', '-threads', '1', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
        'part.mp4',
    ]
    proc = subprocess.Popen(cmd, cwd=folder, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    total_frames = max(1, math.ceil(shot.duration * fps) + 2)
    last_src = np.full((h, w, 3), 255, dtype=np.uint8)
    try:
        assert proc.stdin is not None
        for idx in range(total_frames):
            ok, src = cap.read()
            if ok and src is not None:
                last_src = src
            cx, cy, cw, _ch = sample_camera(plan, idx / fps)
            scale = REELS_VP_W / cw
            matrix = np.array([
                [scale, 0.0, REELS_VP_W * 0.5 - cx * scale],
                [0.0, scale, REELS_VP_Y + REELS_VP_H * 0.5 - cy * scale],
            ], dtype=np.float32)
            canvas = cv2.warpAffine(
                last_src, matrix, (REELS_W, REELS_H),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(255, 255, 255),
            )
            # Keep the subtitle band cleanly white even if a very tall zoom reaches below VP_Y + VP_H.
            canvas[REELS_VP_Y + REELS_VP_H :, :] = 255
            proc.stdin.write(canvas.tobytes())
    finally:
        cap.release()
        if proc.stdin:
            proc.stdin.close()
    stderr = ''
    if proc.stderr:
        stderr = proc.stderr.read().decode(errors='replace')
        proc.stderr.close()
    if proc.wait() != 0:
        raise subprocess.CalledProcessError(proc.returncode, cmd, stderr=stderr)
    return folder / 'part.mp4'


def encode(folder: Path, raw: Path, shot: Shot, mode: str, fps: int) -> Path:
    if mode == 'reels':
        return _encode_reels_camera(folder, raw, shot, fps)
    width, height = 1280, 720
    area = 720 if mode == 'master' else 600
    filters = (f'scale={width}:{area}:force_original_aspect_ratio=decrease:force_divisible_by=2,'
               f'pad={width}:{height}:(ow-iw)/2:({area}-ih)/2:white,setsar=1,tpad=stop_mode=clone:stop_duration=1')
    if mode != 'master':
        (folder / 'text.srt').write_text(''.join(captions(shot, portrait=False)), encoding='utf-8')
        filters += (",subtitles=text.srt:force_style='FontSize=16,MarginV=15,FontName=DejaVu Sans,Bold=1,"
                    "PrimaryColour=&H00FFFFFF,BorderStyle=3,OutlineColour=&H00291F17,Outline=2,Shadow=0'")
    audio = ['-i', str(shot.wav), '-ac', '1', '-ar', '24000', '-c:a', 'aac'] if shot.wav else []
    ffmpeg(folder, '-i', str(raw), *audio, '-vf', filters, '-r', str(fps), '-t', str(shot.duration),
           '-c:v', 'libx264', '-threads', '1', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', 'part.mp4')
    return folder / 'part.mp4'


def _last_frame(video_path: Path) -> np.ndarray:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f'cannot read segment for pan transition: {video_path}')
    count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if count > 2:
        cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, count - 2))
    frame = None
    while True:
        ok, cur = cap.read()
        if not ok:
            break
        frame = cur
    cap.release()
    if frame is None:
        raise RuntimeError(f'no frames in {video_path}')
    return frame


def _pan_bridge(prev_part: Path, dest: Path, mode: str, fps: int, has_audio: bool) -> float:
    """Create a smooth whiteboard horizontal slide transition into a fresh white board."""
    frame = _last_frame(prev_part).copy()
    h, w = frame.shape[:2]
    # Clear any burned-in subtitle strip so only the whiteboard drawing slides off.
    if mode == 'subtitles' and h > 600:
        frame[600:, :] = 255
    elif mode == 'reels' and h > REELS_VP_Y + REELS_VP_H:
        frame[REELS_VP_Y + REELS_VP_H :, :] = 255

    n_frames = max(4, round(PAN_SECONDS * fps))
    duration = n_frames / fps
    audio = (['-f', 'lavfi', '-i', 'anullsrc=channel_layout=mono:sample_rate=24000',
              '-ac', '1', '-ar', '24000', '-c:a', 'aac'] if has_audio else [])
    cmd = [
        'ffmpeg', '-v', 'error', '-nostdin', '-y', '-filter_threads', '1',
        '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(fps), '-i', 'pipe:0',
        *audio,
        '-r', str(fps), '-t', f'{duration:.6f}',
        '-c:v', 'libx264', '-threads', '1', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
        str(dest),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert proc.stdin is not None
        for idx in range(n_frames):
            dx = round(_ease((idx + 1) / (n_frames + 1)) * w)
            canvas = np.full((h, w, 3), 255, dtype=np.uint8)
            if dx < w:
                canvas[:, : w - dx] = frame[:, dx:]
            proc.stdin.write(canvas.tobytes())
    finally:
        if proc.stdin:
            proc.stdin.close()
    stderr = ''
    if proc.stderr:
        stderr = proc.stderr.read().decode(errors='replace')
        proc.stderr.close()
    if proc.wait() != 0:
        raise subprocess.CalledProcessError(proc.returncode, cmd, stderr=stderr)
    return probe_duration(dest)


def export(root: Path, shots: list[Shot], mode: str, fps: int, resume: bool) -> Path:
    cache = root / '.render' / f'{mode}-{fps}'
    cache.mkdir(parents=True, exist_ok=True)
    dest = root / f'{mode}.mp4'
    if not resume and (dest.exists() or (mode != 'master' and dest.with_suffix('.srt').exists())):
        raise ValueError(f'{dest} already exists. Use resume to replace this export intentionally')
    engine = None
    tracks, parts = [], []
    elapsed = 0.0
    has_audio = bool(shots[0].wav)
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        folder = Path(tmp)
        for i, shot in enumerate(shots):
            part = cache / f'{i:04d}.mp4'
            proof = part.with_suffix('.json')
            inputs = [digest_file(shot.png), digest_file(shot.wav) if shot.wav else None, shot.duration,
                      shot.lines, shot.elements, mode, fps, CACHE_VERSION]
            key = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
            if resume and part.is_file() and proof.is_file() and proof.read_text() == f'{key} {digest_file(part)}':
                print(f'Reusing {shot.png.name}')
            else:
                if engine is None:
                    engine = WhiteboardAnimator(fade_duration=0.06)
                raw = draw(shot, folder, engine, fps)
                output = encode(folder, raw, shot, mode, fps)
                inspect_video(output, bool(shot.wav), shot.duration, mode == 'reels')
                output.replace(part)
                proof.write_text(f'{key} {digest_file(part)}')
            if mode != 'master':
                tracks.extend(captions(shot, round(elapsed * 1000), len(tracks) + 1, mode == 'reels'))
            elapsed += probe_duration(part)
            parts.append(f"file '{part.name}'\n")
            if i + 1 < len(shots):
                bridge = cache / f'pan_{i:04d}.mp4'
                elapsed += _pan_bridge(part, bridge, mode, fps, has_audio)
                parts.append(f"file '{bridge.name}'\n")
        # Only numeric filenames enter the concat manifest. Never interpolate workspace paths.
        manifest = cache / f'{folder.name}.txt'
        try:
            manifest.write_text(''.join(parts), encoding='utf-8')
            out = folder / 'joined.mp4'
            ffmpeg(cache, '-f', 'concat', '-safe', '1', '-i', manifest.name, '-c', 'copy',
                   '-movflags', '+faststart', str(out))
        finally:
            manifest.unlink(missing_ok=True)
        actual = inspect_video(out, has_audio, elapsed, mode == 'reels')
        out.replace(dest)
        if tracks:
            (folder / 'joined.srt').write_text(''.join(tracks), encoding='utf-8')
            (folder / 'joined.srt').replace(dest.with_suffix('.srt'))
    print(f'{dest} ({actual:.3f}s, {len(shots)} scenes)')
    return dest
