import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from boards import columns, detect_clusters, grid, prompt, prompts, regions, rows_layout, write_cluster_guide
from project import Scene, Storyboard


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

    def test_creative_compositions_do_not_force_2x2_grid(self):
        scene = Scene(
            title='СХЕМА В ДЕЛЕ',
            composition='schema',
            layout='Large annotated Pydantic schema card on the left with numbered steps unfolding on the right',
            beats=[
                dict(label='ШАГ 1', visual='magnifier scanning missing clauses', narration='First step.'),
                dict(label='ШАГ 2', visual='verdict box after analysis', narration='Second step.'),
                dict(label='ШАГ 3', visual='six-item ontology dropdown', narration='Third step.'),
                dict(label='ШАГ 4', visual='clause links and minimal patch', narration='Fourth step.'),
            ],
        )
        req = prompt(scene)
        self.assertNotIn('Use two rows of two', req)
        self.assertIn('hero diagram or layered schema', req)
        self.assertIn('Exact label: "ШАГ 4"', req)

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

    def test_columns_and_rows_and_clusters_on_arbitrary_layouts(self):
        # 3-column pipeline with arrows between columns
        pipe = self.root / 'pipe.png'
        im = Image.new('RGB', (900, 500), 'white')
        d = ImageDraw.Draw(im)
        d.rectangle((260, 20, 640, 65), fill='black')  # title
        d.rectangle((40, 130, 230, 420), fill='navy')  # col 1
        d.rectangle((270, 250, 315, 275), fill='black')  # arrow 2
        d.rectangle((355, 130, 545, 420), fill='red')  # col 2
        d.rectangle((585, 250, 630, 275), fill='black')  # arrow 3
        d.rectangle((670, 130, 860, 420), fill='green')  # col 3
        im.save(pipe)
        plan = columns(pipe, 3)
        self.assertEqual([r.beat for r in plan.regions], [1, 1, 2, 2, 3, 3])

        # 3-row stacked schema board
        stack = self.root / 'stack.png'
        im2 = Image.new('RGB', (800, 500), 'white')
        d2 = ImageDraw.Draw(im2)
        d2.rectangle((220, 18, 580, 55), fill='black')  # title
        d2.rectangle((80, 105, 720, 195), fill='navy')
        d2.rectangle((80, 235, 720, 325), fill='red')
        d2.rectangle((80, 365, 720, 455), fill='green')
        im2.save(stack)
        plan2 = rows_layout(stack, 3)
        self.assertEqual([r.beat for r in plan2.regions], [1, 1, 2, 3])

        # Freeform hub/radial board -> clusters overlay & disjoint ink-complete boxes
        hub = self.root / 'hub.png'
        im3 = Image.new('RGB', (800, 500), 'white')
        d3 = ImageDraw.Draw(im3)
        d3.ellipse((320, 180, 480, 320), fill='green')  # center hub
        d3.rectangle((60, 60, 200, 170), fill='navy')
        d3.rectangle((600, 60, 740, 170), fill='red')
        d3.rectangle((60, 340, 200, 450), fill='orange')
        d3.rectangle((600, 340, 740, 450), fill='purple')
        im3.save(hub)
        found = detect_clusters(hub)
        self.assertEqual(len(found), 5)
        png_guide, json_guide = write_cluster_guide(hub)
        self.assertTrue(png_guide.is_file() and json_guide.is_file())
        data = json.loads(json_guide.read_text('utf-8'))
        self.assertEqual(len(data['regions']), 5)

    def test_manual_plan_survives_failed_next_board(self):
        saved = self.root / 'scene_00.regions.json'
        original = (SAMPLE / saved.name).read_bytes()
        saved.write_bytes(original)
        Image.new('RGB', (480, 270), 'black').save(self.root / 'scene_01.png')
        with self.assertRaisesRegex(ValueError, 'gutter'):
            regions(self.root, self.board)
        self.assertEqual(saved.read_bytes(), original)
        self.assertFalse((self.root / 'scene_01.regions.json').exists())
