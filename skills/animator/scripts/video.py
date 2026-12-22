"""Cache validated scene exports and align subtitles to muxed durations."""
from __future__ import annotations

import hashlib
import json
import logging
import subprocess
import tempfile
import textwrap
from pathlib import Path

import numpy as np
from whiteboard_animator import WhiteboardAnimator
from whiteboard_animator.render import probe_duration

from project import Shot, picture
from speech import digest_file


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
    size = (1080, 1920) if portrait else (1280, 720)
    if v.get('codec_name') != 'h264' or (v.get('width'), v.get('height')) != size:
        raise ValueError(f'{path}: expected H.264 {size}')
    if audio and streams.get('audio', {}).get('codec_name') != 'aac':
        raise ValueError(f'{path}: AAC audio missing')
    actual = float(data['format']['duration'])
    if abs(actual - duration) > 0.15 or abs(float(v['duration']) - duration) > 0.15:
        raise ValueError(f'{path}: expected {duration:.3f}s but got {actual:.3f}s')
    return actual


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


def encode(folder: Path, raw: Path, shot: Shot, mode: str, fps: int) -> Path:
    portrait = mode == 'reels'
    width, height = (1080, 1920) if portrait else (1280, 720)
    area = {'master': 720, 'subtitles': 600, 'reels': 940}[mode]
    top = 215 if portrait else 0
    filters = (f'scale={width}:{area}:force_original_aspect_ratio=decrease:force_divisible_by=2,'
               f'pad={width}:{height}:(ow-iw)/2:{top}+({area}-ih)/2:white,setsar=1,tpad=stop_mode=clone:stop_duration=1')
    if mode != 'master':
        (folder / 'text.srt').write_text(''.join(captions(shot, portrait=portrait)), encoding='utf-8')
        style = 'FontSize=11,MarginV=72' if portrait else 'FontSize=16,MarginV=15'
        filters += (f",subtitles=text.srt:force_style='{style},FontName=DejaVu Sans,Bold=1,"
                    "PrimaryColour=&H00FFFFFF,BorderStyle=3,OutlineColour=&H00291F17,Outline=2,Shadow=0'")
    audio = ['-i', str(shot.wav), '-ac', '1', '-ar', '24000', '-c:a', 'aac'] if shot.wav else []
    ffmpeg(folder, '-i', str(raw), *audio, '-vf', filters, '-r', str(fps), '-t', str(shot.duration),
           '-c:v', 'libx264', '-threads', '1', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', 'part.mp4')
    return folder / 'part.mp4'


def export(root: Path, shots: list[Shot], mode: str, fps: int, resume: bool) -> Path:
    cache = root / '.render' / f'{mode}-{fps}'
    cache.mkdir(parents=True, exist_ok=True)
    dest = root / f'{mode}.mp4'
    if not resume and (dest.exists() or (mode != 'master' and dest.with_suffix('.srt').exists())):
        raise ValueError(f'{dest} already exists. Use resume to replace this export intentionally')
    engine = None
    tracks, parts = [], []
    elapsed = 0.0
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        folder = Path(tmp)
        for i, shot in enumerate(shots):
            part = cache / f'{i:04d}.mp4'
            proof = part.with_suffix('.json')
            inputs = [digest_file(shot.png), digest_file(shot.wav) if shot.wav else None, shot.duration,
                      shot.lines, shot.elements, mode, fps, '0.1.0']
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
        # Only numeric filenames enter the concat manifest. Never interpolate workspace paths.
        manifest = cache / f'{folder.name}.txt'
        try:
            manifest.write_text(''.join(parts), encoding='utf-8')
            out = folder / 'joined.mp4'
            ffmpeg(cache, '-f', 'concat', '-safe', '1', '-i', manifest.name, '-c', 'copy',
                   '-movflags', '+faststart', str(out))
        finally:
            manifest.unlink(missing_ok=True)
        actual = inspect_video(out, bool(shots[0].wav), elapsed, mode == 'reels')
        out.replace(dest)
        if tracks:
            (folder / 'joined.srt').write_text(''.join(tracks), encoding='utf-8')
            (folder / 'joined.srt').replace(dest.with_suffix('.srt'))
    print(f'{dest} ({actual:.3f}s, {len(shots)} scenes)')
    return dest
