import json
import os
import shutil
import subprocess
import tempfile
import unittest
import wave
from functools import cache
from pathlib import Path
from unittest.mock import patch

import numpy as np

import speech


@cache
def has_flite():
    if not shutil.which("ffmpeg"):
        return False
    filters = subprocess.run(["ffmpeg", "-filters"], capture_output=True, check=True)
    return b" flite " in filters.stdout


class SpeechTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=Path.cwd(), prefix="speech's [test] ")
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name)
        self.wav = self.project / "scene_00.wav"
        self.timings = self.project / "audio_timings.json"
        self.scenes = [["It's four: two plus two.", "Five."]]

    def generate(self, *, scenes=None, provider="flite", voice=None, redo=None):
        speech.synthesize(self.project, scenes or self.scenes, provider, voice, redo)

    def test_trim_keeps_quiet_samples_and_internal_pauses(self):
        line = np.array([-32768, 1, 0, 0, 0, 0, -1, 32767], dtype="<i2").tobytes()
        self.assertEqual(speech._trim(bytes(400) + line + bytes(200)), line)
        with self.assertRaises(ValueError):
            speech._trim(bytes(200))

    def test_manual_recording_blocks_entire_batch_before_request(self):
        scenes = [["One."], ["Two."]]
        manual = self.project / "scene_01.wav"
        manual.write_bytes(b"original recording")
        speech.check_audio(self.project, scenes)
        with patch.dict(os.environ, FISH_AUDIO_API_KEY=""):
            with self.assertRaisesRegex(ValueError, "scene_01.wav"):
                self.generate(scenes=scenes, provider="fish", voice="selected")
        self.assertEqual(manual.read_bytes(), b"original recording")
        self.assertFalse(self.wav.exists())

    def test_invalid_options_cannot_start_a_synthesis(self):
        for redo in ((-1, 1), (0, 0), (0, 3), (1, 1)):
            with self.subTest(redo=redo), self.assertRaisesRegex(ValueError, "redo"):
                self.generate(redo=redo)
        with self.assertRaisesRegex(ValueError, "voice"):
            self.generate(voice="slt,volume=2")
        with patch.dict(os.environ, FISH_AUDIO_VOICE=""), self.assertRaisesRegex(ValueError, "voice"):
            self.generate(provider="fish")
        with patch.dict(os.environ, FISH_AUDIO_API_KEY=""):
            with self.assertRaisesRegex(ValueError, "FISH_AUDIO_API_KEY"):
                self.generate(provider="fish", voice="selected")

    @unittest.skipUnless(has_flite(), "requires FFmpeg with flite")
    def test_sample_windows_cache_redo_and_edit_protection(self):
        self.generate()
        with wave.open(str(self.wav)) as audio:
            self.assertEqual(audio.getparams()[:3], (1, 2, 24000))
            frames = audio.getnframes()
            pcm = audio.readframes(frames)
        windows = json.loads(self.timings.read_text())["scene_00"]
        first_end = round(windows[0][1] * 24000)
        second_start = first_end + 5280
        self.assertEqual(windows, [[0, first_end / 24000], [second_start / 24000, frames / 24000]])
        self.assertGreater(first_end, 0)
        self.assertGreater(frames, second_start)
        self.assertEqual(pcm[first_end * 2 : second_start * 2], bytes(10560))

        changed = [[self.scenes[0][0], "There are seven days in a week."]]
        with self.assertRaisesRegex(ValueError, "scene_00"):
            speech.check_audio(self.project, changed)
        self.timings.write_text('{"scene_00": [[0, 1], [1, 2]]}')
        with self.assertRaisesRegex(ValueError, "scene_00"):
            speech.check_audio(self.project, self.scenes)
        # A cache hit must repair timings even with no synthesizer installed.
        with patch.dict(os.environ, PATH=str(self.project / "empty")):
            self.generate(voice="slt")
            self.assertEqual(json.loads(self.timings.read_text())["scene_00"], windows)
            for options in ({"redo": (0, 2)}, {"scenes": changed}, {"voice": "awb"},
                            {"provider": "espeak", "voice": "slt"}):
                with self.subTest(options=options), self.assertRaises(FileNotFoundError):
                    self.generate(**options)
        speech.check_audio(self.project, self.scenes)
        self.generate(scenes=changed)
        with wave.open(str(self.wav)) as audio:
            self.assertEqual(audio.readframes(first_end), pcm[:first_end * 2])
            self.assertNotEqual(audio.readframes(audio.getnframes()), pcm[first_end * 2:])
        self.wav.write_bytes(b"replacement recording")
        with self.assertRaisesRegex(ValueError, "scene_00"):
            speech.check_audio(self.project, changed)
        with self.assertRaisesRegex(ValueError, "scene_00"):
            self.generate(scenes=changed, redo=(0, 1))
        self.assertEqual(self.wav.read_bytes(), b"replacement recording")

    @unittest.skipUnless(has_flite(), "requires FFmpeg with flite")
    def test_retry_after_interrupted_publication_uses_saved_takes(self):
        replace = Path.replace

        def interrupt(source, target):
            if target == self.timings:
                raise OSError("interrupted")
            return replace(source, target)

        with patch.object(Path, "replace", interrupt), self.assertRaisesRegex(OSError, "interrupted"):
            self.generate()
        take = self.wav.read_bytes()
        with self.assertRaisesRegex(ValueError, "scene_00"):
            speech.check_audio(self.project, self.scenes)
        with patch.dict(os.environ, PATH=str(self.project / "empty")):
            self.generate()
        speech.check_audio(self.project, self.scenes)
        self.assertEqual(self.wav.read_bytes(), take)
        with wave.open(str(self.wav)) as audio:
            end = json.loads(self.timings.read_text())["scene_00"][-1][1]
            self.assertEqual(end, audio.getnframes() / audio.getframerate())
