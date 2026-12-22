# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10.1"]
# ///
"""Regenerate the three illustrated storyboards with uv run draw.py."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

INK, BLUE, SKY = '#172c40', '#087fbd', '#b9ebfa'
GREEN, MINT, GOLD, RED = '#218065', '#a8e3bc', '#ffcc56', '#fa795b'
WHITE = 'white'


def twice(coords):
    return tuple(2 * n for n in coords)


class Pen:
    def __init__(self):
        self.image = Image.new('RGB', (960, 540), WHITE)
        self.d = ImageDraw.Draw(self.image)

    def line(self, *xy, color=INK, width=5):
        self.d.line(twice(xy), color, width * 2, joint='curve')
        for x, y in (xy[:2], xy[-2:]):
            self.d.ellipse((2*x-width, 2*y-width, 2*x+width, 2*y+width), color)

    def shape(self, fill, *xy):
        self.d.polygon(twice(xy), fill)
        self.line(*xy, *xy[:2])

    def box(self, x, y, w, h, fill=WHITE, radius=10):
        self.d.rounded_rectangle(twice((x, y, x+w, y+h)), 2*radius, fill, INK, 9)

    def dot(self, x, y, r, fill=INK, edge=0):
        self.d.ellipse(twice((x-r, y-r, x+r, y+r)), fill, INK, 2*edge)

    def text(self, x, y, text, size=28):
        try:
            font = ImageFont.truetype('DejaVuSans-Bold.ttf', 2*size)
        except OSError:
            font = ImageFont.load_default(size=2*size)
        self.d.text(twice((x, y)), text, INK, font, anchor='mm', stroke_width=1)

    def arrow(self, x, y, dx, dy, color=BLUE):
        length = (dx*dx + dy*dy)**0.5
        u, v = 13*dx/length, 13*dy/length
        a, b = x+dx, y+dy
        self.line(x, y, a, b, color=color, width=6)
        self.line(a-u-v, b-v+u, a, b, a-u+v, b-v-u, color=color, width=6)


def runoff(p):
    p.shape(WHITE, 115, 181, 115, 114, 198, 71, 281, 114, 281, 181)
    p.box(165, 126, 48, 47, SKY, 4)
    p.line(189, 128, 189, 170)
    p.line(167, 149, 211, 149)
    p.shape(RED, 91, 114, 197, 54, 307, 112, 295, 126, 198, 77, 101, 129)
    p.line(307, 115, 308, 161, 331, 171, width=20)
    p.line(307, 115, 308, 161, 331, 171, color=SKY, width=10)
    for x, y in [(113, 48), (149, 34), (242, 34), (277, 51), (316, 61), (356, 80)]:
        p.line(x, y, x-10, y+21, color=BLUE)
    p.arrow(236, 56, 61, 32)
    p.line(343, 174, 357, 179, 368, 191, color=BLUE)
    p.line(365, 170, 379, 180, color=BLUE, width=4)


def garden(p):
    p.shape(SKY, 134, 116, 346, 116, 306, 156, 262, 170, 203, 169, 169, 149)
    p.line(66, 104, 119, 102, 171, 153, 205, 171, 270, 172, 311, 157, 361, 104, 414, 103)
    for x in (110, 371):
        p.line(x, 101, x-3, 60, color=GREEN)
        p.line(x-18, 83, x, 98, x+17, 72, color=GREEN)
        p.dot(x-3, 53, 14, GOLD, 4)
    for x, y in [(185, 133), (250, 146), (273, 126)]:
        p.line(x, y, x+25, y-1, color=BLUE, width=4)
    p.arrow(155, 61, 43, 35)
    p.arrow(322, 60, -42, 36)


def seep(p):
    p.shape(MINT, 239, 79, 212, 74, 194, 48, 217, 51, 233, 62)
    p.shape(MINT, 241, 70, 252, 45, 277, 34, 272, 57, 259, 68)
    p.line(242, 65, 239, 102, 250, 132, 235, 169)
    p.line(240, 98, 212, 120, 209, 146, 195, 160, width=4)
    p.line(245, 118, 276, 130, 288, 157, width=4)
    p.line(85, 94, 146, 90, 237, 94, 331, 92, 394, 95)
    for x in (151, 329):
        p.arrow(x, 58, 0, 76)
        p.arrow(x, 154, 0, 32)
    for x, y in [(102, 122), (118, 162), (178, 149), (202, 183), (271, 175), (299, 112), (361, 143), (380, 113)]:
        p.dot(x, y, 4, '#a97443')


def drain(p):
    p.line(72, 81, 175, 83, 242, 80, 398, 82)
    p.line(69, 97, 181, 98, 267, 96, 405, 99)
    p.shape(SKY, 209, 116, 361, 115, 397, 179, 183, 180)
    for x in range(224, 351, 25):
        p.line(x, 131, x+(x-286)//4, 163, width=8)
    p.arrow(82, 147, 75, 0)
    p.line(105, 127, 124, 129, color=BLUE, width=4)
    p.line(87, 165, 108, 166, color=BLUE, width=4)
    p.line(309, 48, 322, 61, 351, 31, color=GREEN, width=8)


def browser(p):
    p.box(85, 39, 310, 146, SKY, 15)
    p.line(88, 75, 392, 75)
    for x, c in zip((109, 129, 149), (RED, GOLD, GREEN)):
        p.dot(x, 58, 6, c)
    p.box(106, 94, 268, 61)
    p.text(236, 125, 'fern.example', 27)
    p.shape(GOLD, 335, 134, 373, 161, 355, 163, 364, 181, 352, 187, 343, 168, 332, 180)


def rack(p, x, y, fill):
    for i in range(3):
        top = y + i*40
        p.box(x, top, 138, 41, fill, 8)
        p.dot(x+21, top+20, 6)
        p.line(x+80, top+20, x+116, top+20, width=4)


def miss(p):
    rack(p, 117, 55, SKY)
    p.line(327, 137, 369, 176, width=15)
    p.dot(292, 100, 54, WHITE, 6)
    p.line(273, 81, 311, 119, color=RED, width=10)
    p.line(311, 81, 273, 119, color=RED, width=10)


def answer(p):
    rack(p, 278, 51, MINT)
    p.box(63, 53, 196, 60, GOLD)
    p.text(161, 84, '192.0.2.7', 27)
    p.arrow(248, 146, -124, 0, GREEN)


def connect(p):
    p.box(58, 65, 137, 96, SKY)
    p.shape(WHITE, 58, 159, 195, 159, 209, 173, 46, 173)
    p.line(101, 111, 121, 130, 154, 93, color=GREEN, width=8)
    p.arrow(219, 94, 58, 0)
    p.arrow(277, 139, -58, 0, GREEN)
    p.box(302, 43, 99, 137, MINT)
    for y in (69, 92, 115):
        p.line(325, y, 376, y, width=5)
    p.dot(352, 153, 8, WHITE, 4)


def bag(p):
    p.box(292, 73, 70, 99, WHITE, 29)
    p.box(247, 26, 56, 48, GOLD, 18)
    p.box(198, 43, 135, 148, MINT, 33)
    p.box(177, 108, 49, 74, GREEN, 13)
    p.line(190, 129, 212, 128, color=WHITE, width=4)
    p.line(221, 78, 256, 81, 310, 78, width=4)
    p.line(231, 82, 229, 94, width=4)


def roll(p):
    bag(p)
    p.box(223, 132, 97, 49, GOLD, 21)
    p.dot(297, 156, 23, GOLD, 4)
    p.line(304, 167, 292, 168, 286, 158, 290, 148, 300, 146, 305, 154, 298, 158, width=4)
    p.line(251, 136, 251, 177)
    p.arrow(134, 71, 0, 94)


def weight(p):
    bag(p)
    p.box(283, 73, 28, 21, GOLD, 5)
    p.box(273, 89, 49, 86, SKY, 13)
    for y in (116, 132, 148):
        p.line(279, y, 291, y, color=BLUE, width=4)
    p.arrow(212, 104, 44, 0)
    p.line(390, 52, 382, 95, 385, 147, 396, 186, color=GREEN, width=7)


def shell(p):
    bag(p)
    p.shape(RED, 224, 69, 242, 58, 248, 38, 272, 34, 285, 54, 304, 60, 315, 93, 297, 102, 288, 84, 290, 119, 235, 119, 236, 87, 225, 106, 208, 98)
    p.line(244, 60, 261, 70, 284, 56, width=4)
    p.line(261, 70, 262, 116, width=4)
    p.arrow(131, 146, 0, -89)
    for x in (367, 391, 415):
        p.line(x, 39, x-9, 58, color=BLUE, width=4)


def cinch(p):
    bag(p)
    for y in (96, 149):
        p.box(200, y, 132, 16, GOLD, 4)
        p.box(247, y-5, 37, 26, WHITE, 6)
        p.line(264, y+2, 264, y+14, width=4)
    p.arrow(97, 126, 60, 0, GREEN)
    p.arrow(438, 126, -58, 0, GREEN)


def demo(slug, title, panels):
    examples = Path(__file__).resolve().parent
    folder = (examples.parent / 'skills/animator/assets' if slug == 'rain' else examples) / slug
    folder.mkdir(exist_ok=True)
    canvas = Image.new('RGB', (1920, 1080), WHITE)
    beats, regions = [], []
    for i, (paint, label, visual, narration) in enumerate(panels):
        row, col = divmod(i, 2)
        p = Pen()
        paint(p)
        p.text(240, 224, label.upper())
        canvas.paste(p.image, (960*col, 540*row))
        beats.append(dict(label=label, visual=visual, narration=narration))
        x, y = 500*col, 500*row
        box = dict(xmin=x, xmax=x+500, ymin=y, ymax=y+500)
        regions.append(dict(label=label, beat=i+1, box=box))
    canvas.resize((960, 540), Image.Resampling.LANCZOS).save(folder / 'scene_00.png')
    scene = dict(title=title, layout='2x2, left to right, top to bottom', beats=beats)
    for name, data in [('storyboard', dict(title=title, scenes=[scene])),
                       ('scene_00.regions', dict(idea=title, regions=regions))]:
        (folder / f'{name}.json').write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    demo('rain', 'How a rain garden works', [
        (runoff, 'Roof runoff', 'Rain flows down a roof and downspout.', 'Rain runs off the roof.'),
        (garden, 'Rain garden', 'Flowers flank a shallow pool.', 'A shallow dip catches the runoff.'),
        (seep, 'Into the soil', 'Water moves down beside branching roots.', 'Water soaks into the soil.'),
        (drain, 'Less runoff', 'A small trickle reaches a street grate.', 'Less reaches the storm drain.'),
    ])
    demo('dns', 'A DNS lookup on a cache miss', [
        (browser, 'Domain name', 'A browser shows fern.example.', 'You enter a domain name.'),
        (miss, 'Cache miss', 'A resolver searches its cache without success.', 'The resolver has no saved answer.'),
        (answer, 'DNS reply', 'An authoritative server returns 192.0.2.7.', 'The domain’s name server replies with an address.'),
        (connect, 'Connection', 'A laptop exchanges data with a web server.', 'Your browser connects to that address.'),
    ])
    demo('pack', 'Pack a backpack for the trail', [
        (roll, 'Soft gear low', 'A rolled sleeping bag fills the base.', 'Pack your sleeping bag first.'),
        (weight, 'Weight close', 'A full bottle sits against the back panel.', 'Keep weight close to your back.'),
        (shell, 'Jacket on top', 'A bright rain jacket sits on top.', 'Keep your rain jacket on top.'),
        (cinch, 'Cinch the sides', 'Two side straps compress the load.', 'Tighten the side straps.'),
    ])
