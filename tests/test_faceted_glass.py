"""Geometry checks for the experimental bevel, not a visual approval of the finish."""
import shutil
import unittest
from xml.etree import ElementTree as ET

from experiments.faceted_glass import faceted_glass
from tests.test_figma import TraceCase, decoded, layer_svg, render_png
from tools import build_figma as f
from tools import matter_svg as m


class FacetedGlassTests(TraceCase):
    def test_requires_a_clean_scene_and_separated_straight_edges(self):
        doc = m.Doc(320, 200, 'Cut', 'A cut glass face.')
        scene = m.backdrop(doc)
        box = m.Shape(10, 10, 300, 180)
        outside = 'M10 10H310V190H10Z'
        for path, backdrop in ((outside, None), (None, scene), ('M10 10H310V190Q50 190 10 10Z', scene),
                               ('M10 10L310 190H10L310 10Z', scene), (outside + 'M27 60H90V130H27Z', scene)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                faceted_glass(doc, box, outline=path, backdrop=backdrop, feature_width=100 if path else None)
        faceted_glass(doc, box, outline=outside, backdrop=scene, feature_width=44)
        self.assertFalse(ET.fromstring(doc.svg()).findall('.//*[@data-layer="Bent Backdrop Sample"]'))

    @unittest.skipUnless(shutil.which('rsvg-convert') and shutil.which('node'), 'needs librsvg and Node.js')
    def test_bends_at_the_outer_and_inner_edges_without_filling_a_hole(self):
        self.require_pillow()
        path = 'm20 20 140 0h140v180H20Z m100 50h80v80h-80z'
        box = m.Shape(20, 20, 280, 180)

        def render(faceted, trace):
            doc = m.Doc(320, 220, 'Aperture', 'A diagonal and a level ruling.', background='studio')
            scene = m.backdrop(doc, traces=trace)
            if faceted:
                faceted_glass(doc, box, backdrop=scene, outline=path, feature_width=80, shadow=False)
            else:
                m.surface(doc, 'liquid-glass', box, backdrop=scene, outline=path, feature_width=80, shadow=False)
            svg = doc.svg()
            self.assertEqual(ET.fromstring(svg).find('.//*[@data-silhouette]').get('d'), path)
            original = render_png(svg.encode(), 320)
            packed = decoded(f._scene_js(f.compile_scene(svg)))
            self.assertEqual(render_png(layer_svg(packed), 320).tobytes(), original.tobytes())
            return original.convert('L')

        marked = 'M0 30L320 190M0 164H320'
        before = render(False, marked)
        after = render(True, marked)
        plain = render(True, '')
        for x, sign in ((23, 1), (116, -1), (203, 1), (296, -1)):
            y = 30 + (x+.5)/2
            self.assertGreater(sign * (self.trace_centre((after, plain), x, round(y)) - y), .5)
        for x in (23, 296):
            self.assertAlmostEqual(self.trace_centre((after, plain), x, 164), 164, delta=.5)
        for region in ((130, 80, 190, 140), (40, 50, 95, 160)):
            self.assertEqual(before.crop(region).tobytes(), after.crop(region).tobytes())
