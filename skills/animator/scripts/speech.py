"""Generate and cache narration. Only replace scene WAVs we can account for."""

import hashlib
import json
import os
import re
import struct
import subprocess
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import numpy as np

_RATE = 24_000
_PAUSE = bytes(2 * (_RATE * 22 // 100))


def _fish(text: str, voice: str, model: str) -> bytes:
    key = os.getenv("FISH_AUDIO_API_KEY", "").strip()
    if not key:
        raise ValueError("Set FISH_AUDIO_API_KEY to synthesize with Fish Audio")
    try:
        response = httpx.post(
            "https://api.fish.audio/v1/tts",
            headers={"Authorization": f"Bearer {key}", "model": model},
            json={"text": text, "reference_id": voice, "format": "wav"},
            timeout=120,
        )
    except (httpx.HTTPError, ValueError):
        # Request exceptions and server responses may contain credentials or narration.
        raise RuntimeError("Fish Audio request failed; check connectivity and settings") from None
    if not response.is_success:
        raise RuntimeError(f"Fish Audio returned HTTP {response.status_code}")
    return response.content


def _trim(raw: bytes) -> memoryview:
    samples = np.frombuffer(raw, dtype="<i2")
    # About -66 dBFS. Never gate quiet syllables or pauses inside the utterance.
    active = (samples > 16) | (samples < -16)
    if not active.any():
        raise ValueError("The synthesizer returned silence")
    start = int(active.argmax())
    stop = len(samples) - int(active[::-1].argmax())
    return memoryview(raw)[2 * start : 2 * stop]


def _speak(work: Path, text: str, provider: str, voice: str, model: str) -> memoryview:
    command = ["ffmpeg", "-nostdin", "-loglevel", "error"]
    audio = None
    if provider == "flite":
        # Only the allowlisted voice enters the filter. Even the directory name
        # may contain filter syntax, so resolve a fixed filename via cwd.
        (work / "line.txt").write_text(text, encoding="utf-8")
        command += ["-f", "lavfi", "-i", f"flite=textfile=line.txt:voice={voice}"]
    else:
        if provider == "espeak":
            audio = subprocess.run(
                ["espeak-ng", "-v", voice, "-b", "1", "--stdin", "--stdout"],
                input=text.encode(), capture_output=True, check=True,
            ).stdout
        else:
            audio = _fish(text, voice, model)
        command += ["-f", "wav", "-i", "pipe:0"]
    command += ["-ac", "1", "-ar", str(_RATE), "-f", "s16le", "pipe:1"]
    raw = subprocess.run(command, cwd=work, input=audio, capture_output=True, check=True).stdout
    return _trim(raw)


def _read(path: Path) -> dict:
    if not path.exists():
        return {}
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path.name}")
    return value


def _save(work: Path, path: Path, data: dict) -> None:
    staged = work / "writing.json"
    staged.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    staged.replace(path)


def _key(*parts) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def digest_file(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(256 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def _beat(cache: Path, work: Path, index: dict, position: tuple[int, int],
          text: str, settings: tuple[str, str, str], redo: bool) -> Path:
    # Position keeps duplicate lines independently redoable. A new take changes
    # the index only once a complete, playable WAV exists.
    key = _key(position, text, settings)
    if not redo and key in index:
        digest = index[key]
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("Invalid beat cache index")
        path = cache / f"{digest}.wav"
        if path.exists() and digest_file(path) == digest:
            return path

    pcm = _speak(work, text, *settings)
    staged = work / "beat.wav"
    with wave.open(str(staged), "wb") as out:
        out.setparams((1, 2, _RATE, 0, "NONE", "not compressed"))
        out.writeframes(pcm)
    digest = digest_file(staged)
    path = cache / f"{digest}.wav"
    try:
        # Install without replacing an existing take, even on a concurrent run.
        path.hardlink_to(staged)
    except FileExistsError:
        if digest_file(path) != digest:
            raise ValueError(f"Modified cached audio: move {path.name} aside and retry")
    staged.unlink()
    index[key] = digest
    _save(work, cache / "beats.json", index)
    return path


def _assemble(path: Path, beats: list[Path]) -> list[list[float]]:
    windows = []
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, _RATE, 0, "NONE", "not compressed"))
        for beat in beats:
            if windows:
                out.writeframesraw(_PAUSE)
            start = out.tell()
            with wave.open(str(beat), "rb") as source:
                out.writeframesraw(source.readframes(source.getnframes()))
            windows.append([start / _RATE, out.tell() / _RATE])
    return windows


def _owned(path: Path, record: dict) -> str | None:
    if not path.is_symlink():
        if not path.exists():
            return None
        digest = digest_file(path)
        if digest in (record.get("wav"), record.get("previous")):
            return digest
    raise ValueError(f"Refusing to overwrite an untracked or modified recording: {path.name}")


def check_audio(project: Path, scenes: list[list[str]]) -> None:
    """Check only tracked scenes. Manual recordings use their own measured windows."""
    records = _read(project / ".speech" / "scenes.json")
    if not records:
        return
    timings = _read(project / "audio_timings.json")
    for i, lines in enumerate(scenes):
        name = f"scene_{i:02}"
        if name not in records:
            continue
        record = records[name]
        wav = project / f"{name}.wav"
        if not (isinstance(record, dict) and record.get("text") == _key(lines)
                and name in timings and record.get("windows") == timings[name]
                and wav.is_file() and record.get("wav") == digest_file(wav)):
            raise ValueError(f"Stale or modified audio for {name}; check the recording and rerun speech synthesis")


def synthesize(project: Path, scenes: list[list[str]], provider: str,
               voice: str | None, redo: tuple[int, int] | None) -> None:
    """Synthesize changed beats, or force one take by (zero-based scene, one-based beat)."""
    if not scenes or any(not lines or any(not t.strip() or "\0" in t for t in lines) for lines in scenes):
        raise ValueError("Each scene needs nonempty narration for every beat")
    if redo is not None and not (0 <= redo[0] < len(scenes) and 1 <= redo[1] <= len(scenes[redo[0]])):
        raise ValueError("Invalid redo: scenes start at 0 and beats start at 1")
    model = ""
    if provider == "flite":
        voice = voice or "slt"
        if voice not in {"awb", "kal", "kal16", "rms", "slt"}:
            raise ValueError("Choose a flite voice: awb, kal, kal16, rms or slt")
    elif provider == "espeak":
        voice = voice or "en"
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_+-]*", voice):
            raise ValueError("Choose an espeak-ng voice such as en or ru")
    elif provider == "fish":
        voice = (voice or os.getenv("FISH_AUDIO_VOICE", "")).strip()
        if not voice:
            raise ValueError("Fish Audio requires an authorized --voice ID or FISH_AUDIO_VOICE")
        model = os.getenv("FISH_AUDIO_MODEL", "").strip() or "s3-pro-free"
    else:
        raise ValueError("Choose flite, espeak or fish")

    cache = project / ".speech"
    if cache.is_symlink():
        raise ValueError("The speech cache must be a local directory")
    manifest = cache / "scenes.json"
    records = _read(manifest)
    timing_path = project / "audio_timings.json"
    timings = _read(timing_path)
    timings_changed = False
    index = _read(cache / "beats.json")
    names = [f"scene_{i:02}" for i in range(len(scenes))]
    # Preflight every target before making any paid requests.
    existing = {}
    for name in names:
        record = records.get(name, {})
        if not isinstance(record, dict):
            raise ValueError(f"Invalid speech cache record for {name}")
        existing[name] = _owned(project / f"{name}.wav", record)

    cache.mkdir(exist_ok=True)
    settings = provider, voice, model
    with TemporaryDirectory(dir=project, prefix=".speech-") as temp:
        work = Path(temp)
        changed = {}
        for i, name in enumerate(names):
            beats = [
                _beat(cache, work, index, (i, j), text, settings, redo == (i, j))
                for j, text in enumerate(scenes[i], start=1)
            ]
            record = records.get(name, {})
            text_key = _key(scenes[i])
            beat_key = _key([p.stem for p in beats])
            if (existing[name] and existing[name] == record.get("wav")
                    and record.get("text") == text_key and record.get("beats") == beat_key
                    and "windows" in record and "previous" not in record):
                if timings.get(name) != record["windows"]:
                    timings[name] = record["windows"]
                    timings_changed = True
                continue
            staged = work / f"{name}.wav"
            try:
                timings[name] = _assemble(staged, beats)
            except (wave.Error, EOFError, struct.error):
                raise ValueError(f"Invalid cached WAV while assembling {name}") from None
            timings_changed = True
            changed[name] = {
                "wav": digest_file(staged), "previous": existing[name], "text": text_key,
                "beats": beat_key, "windows": timings[name],
            }

        # Record both possible file hashes before publishing. A crash between
        # renames can then be resumed without guessing which WAVs belong to us.
        if changed:
            _save(work, manifest, records | changed)
            for name, record in changed.items():
                target = project / f"{name}.wav"
                if _owned(target, record) != existing[name]:
                    raise ValueError(f"Recording changed during synthesis: {target.name}")
                if existing[name] is None:
                    target.hardlink_to(work / target.name)
                else:
                    (work / target.name).replace(target)
                del record["previous"]
        if timings_changed:
            _save(work, timing_path, timings)
        if changed:
            _save(work, manifest, records | changed)
