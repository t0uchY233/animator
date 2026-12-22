import tempfile
import unittest
from pathlib import Path

from PIL import Image

from boards import grid, prompts, regions
from project import Storyboard


SAMPLE = Path(__file__).resolve().parents[1] / 'skills/animator/assets/bottleneck'


class BoardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.board = Storyboard.model_validate_json((SAMPLE / 'storyboard.json').read_bytes())

    def test_prompts_keep_narration_out_of_image_requests(self):
        self.board.scenes[0].beats[0].narration = 'Private company commentary.'
        prompts(self.root, self.board)
        for n, scene in enumerate(self.board.scenes):
            request = (self.root / f'prompts/scene_{n:02}.txt').read_text('utf-8')
            self.assertIn(scene.title, request)
            self.assertNotIn('Private company commentary', request)
            for beat in scene.beats:
                self.assertEqual(request.count(f'"{beat.label}"'), 1)
                self.assertIn(beat.visual, request)
        text = (self.root / 'narration_final.txt').read_text('utf-8').splitlines()
        self.assertEqual(text, [line for scene in self.board.lines for line in scene])

    def test_recover_regions_on_real_generated_boards(self):
        for n in (0, 1):
            plan = grid(SAMPLE / f'scene_{n:02}.png')
            self.assertEqual([r.beat for r in plan.regions], [1, 1, 1, 2, 2, 2, 3, 3, 4, 4, 4])
            boxes = [r.box for r in plan.regions]
            self.assertLess(boxes[0].ymax, boxes[1].ymin)
            for icon, label in ((1, 2), (4, 5), (6, 7), (9, 10)):
                self.assertLess(boxes[icon].ymax, boxes[label].ymin)
                self.assertLess(boxes[label].ymax - boxes[label].ymin, 100)
            for left, arrow, right in ((1, 3, 4), (6, 8, 9)):
                self.assertLess(boxes[left].xmax, boxes[arrow].xmin)
                self.assertLess(boxes[arrow].xmax, boxes[right].xmin)

    def test_manual_plan_survives_failed_next_board(self):
        saved = self.root / 'scene_00.regions.json'
        original = (SAMPLE / saved.name).read_bytes()
        saved.write_bytes(original)
        Image.new('RGB', (480, 270), 'black').save(self.root / 'scene_01.png')
        with self.assertRaisesRegex(ValueError, 'gutter'):
            regions(self.root, self.board)
        self.assertEqual(saved.read_bytes(), original)
        self.assertFalse((self.root / 'scene_01.regions.json').exists())
