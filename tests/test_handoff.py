"""Moving a pane must not invalidate a different registered fill."""
import importlib.util
from io import BytesIO
import json
import unittest

if importlib.util.find_spec('pptx') is None:
    raise unittest.SkipTest('the optional python-pptx slide builder is not installed')

from pptx import Presentation
from pptx.oxml.ns import qn

from PIL import Image
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.util import Pt

from tools.build_slide import SCALE, pane, picture, png, registrations
from tools.render_materials import ROOT, from_image


PRESETS = json.loads((ROOT / 'references/presets.json').read_text())['modes']
MODES = {'A': 'liquid', 'B': 'frosted'}


def build():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Pt(400), Pt(200)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    image = Image.linear_gradient('L').resize((400 * SCALE, 200 * SCALE)).convert('RGB')
    picture(slide, 'Clean scene', png(image), (0, 0, 400, 200))
    scene = from_image(image)
    for name, x in [('A', 40), ('B', 260)]:
        frame, _ = pane(slide, scene, PRESETS, name, (x, 64, 92, 72), MODES[name])
        frame.text = name
    shapes = {s.name: s for s in slide.shapes}
    edge = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, 0, 0, 0)
    edge.name = 'A-B'
    edge.begin_connect(shapes['A'], 3)
    edge.end_connect(shapes['B'], 1)
    return deck


def reopen(deck):
    stream = BytesIO(); deck.save(stream); stream.seek(0)
    return Presentation(stream)


def fills(slide):
    return {s.name: slide.part.related_part(b.get(qn('r:embed'))).blob
            for s in slide.shapes for b in s._element.xpath('./p:spPr/a:blipFill/a:blip')}


class MovingPane(unittest.TestCase):
    def test_move_and_refresh(self):
        deck = reopen(build()); slide = deck.slides[0]
        self.assertEqual(registrations(slide, MODES, PRESETS), [])
        nodes = {s.name: s for s in slide.shapes}
        before = fills(slide)
        nodes['A'].left += Pt(36)
        nodes['A'].top -= Pt(25)
        self.assertEqual(registrations(slide, MODES, PRESETS), ['A'])
        self.assertEqual(registrations(slide, MODES, PRESETS, repair=True), ['A'])
        deck = reopen(deck); slide = deck.slides[0]; after = fills(slide)
        self.assertEqual({k for k in before if before[k] != after[k]}, {'A'})
        self.assertEqual(registrations(slide, MODES, PRESETS), [])
        nodes = {s.name: s for s in slide.shapes}
        props = nodes['A-B']._element.nvCxnSpPr.cNvCxnSpPr
        self.assertEqual((props.stCxn.id, props.endCxn.id), (nodes['A'].shape_id, nodes['B'].shape_id))
        self.assertEqual(nodes['A'].text, 'A')

    def test_text_edit_does_not_invalidate_material(self):
        deck = build()
        node = next(s for s in deck.slides[0].shapes if s.name == 'A')
        node.text = 'Revised'
        self.assertEqual(registrations(reopen(deck).slides[0], MODES, PRESETS), [])

if __name__ == '__main__':
    unittest.main()
