import json
import shutil
import tempfile
import unittest
import wave
from pathlib import Path

from PIL import Image, ImageDraw

from project import Storyboard, prepare, review_hash
from video import captions


@unittest.skipUnless(shutil.which('ffprobe'), 'requires ffprobe')
class ProjectTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        png = Image.new('RGB', (160, 90), 'white')
        pen = ImageDraw.Draw(png)
        pen.ellipse((10, 10, 50, 50), fill='navy')
        pen.rectangle((95, 10, 135, 50), fill='red')
        png.save(self.root / 'scene_00.png')
        with wave.open(str(self.root / 'scene_00.wav'), 'wb') as out:
            out.setparams((1, 2, 24000, 0, 'NONE', ''))
            out.writeframes(bytes(48000))
        self.board = Storyboard(title='Test', scenes=[dict(title='Shapes', layout='row', beats=[
            dict(label=name, visual=name, narration=name) for name in ['Синий круг.', 'Красный квадрат.']])])
        self.regions = dict(beat_windows=[[0, 0.4], [0.62, 1]], regions=[
            dict(label=str(i), beat=i+1, box=dict(xmin=i*500, xmax=(i+1)*500, ymin=0, ymax=1000))
            for i in range(2)])

    def load(self):
        (self.root / 'scene_00.regions.json').write_text(json.dumps(self.regions))
        return prepare(self.root, self.board)

    def test_caption_gap_and_join(self):
        shots = self.load()
        self.assertEqual(captions(shots[0], offset=1030, first=3), [
            '3\n00:00:01,030 --> 00:00:01,430\nСиний круг.\n\n',
            '4\n00:00:01,650 --> 00:00:02,030\nКрасный квадрат.\n\n'])
        old = review_hash(shots)
        self.board.scenes[0].beats[0].narration = 'Different voice line.'
        changed = review_hash(self.load())
        self.assertNotEqual(changed, old)
        self.regions['beat_windows'][0][1] = 0.2
        self.assertNotEqual(review_hash(self.load()), changed)

    def test_long_beat_does_not_flash_last_word(self):
        shot = self.load()[0]
        shot.lines[0] = 'Your browser connects to that address.'
        cues = captions(shot)
        self.assertEqual(len(cues), 3)
        self.assertIn('00:00:00,400', cues[1])
        self.assertNotEqual(cues[1].splitlines()[2], 'address.')
        self.assertEqual(' '.join(cue.splitlines()[2] for cue in cues[:2]), shot.lines[0])

    def test_bad_windows_and_missing_beats(self):
        for windows in [[[0, .8], [.5, 1]], [[0, .4], [.5, 2]], [[0, .4]], [[0, 0], [.5, 1]]]:
            self.regions['beat_windows'] = windows
            with self.subTest(windows=windows), self.assertRaisesRegex(ValueError, 'window'):
                self.load()

    def test_pixel_coverage_and_text_mismatch(self):
        left = self.regions['regions'][0]
        for edge, reason in [(600, 'overlapping'), (150, 'uncovered_ink'), (0, 'invalid box')]:
            left['box']['xmax'] = edge
            with self.subTest(edge=edge), self.assertRaisesRegex(ValueError, reason):
                self.load()
        left['box']['xmax'] = 500
        left['annotation'] = 'Outdated caption'
        with self.assertRaisesRegex(ValueError, 'transcript'):
            self.load()
