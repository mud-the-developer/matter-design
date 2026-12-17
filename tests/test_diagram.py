import unittest
from dataclasses import replace
from xml.etree import ElementTree as ET

from tests import geometry
from tools import matter_svg as m
from tools.diagram import Equipment, Link, routes


class DiagramTests(unittest.TestCase):
    def test_unbound_kind_fails_before_drawing_a_partial_diagram(self):
        doc = m.Doc(420, 180, 'Signal', 'One path')
        scene = m.backdrop(doc)
        original = doc.svg()
        nodes = {'a': Equipment('source', 'Source', 80, 60).at(30, 50),
                 'b': Equipment('unbound', 'Target', 80, 60).at(310, 50)}
        with self.assertRaisesRegex(ValueError, 'no project renderer.*unbound'):
            m.draw_diagram(doc, scene, nodes, [Link('a', 'b')], renderers={'source': self.fail})
        self.assertEqual(doc.svg(), original)

    def test_labels_clear_upward_entries_forks_and_short_first_legs(self):
        def tile(doc, scene, placed):
            m.surface(doc, 'flat', m.Shape(*placed.box))

        part = Equipment('foil', 'Receiver', 100, 62)
        for nodes, links in (
            ({'a': part.at(220, 270), 'b': part.at(220, 76)}, [Link('a', 'b', side='top')]),
            ({'a': part.at(180, 30), 'b': replace(part, caption='dual feed').at(180, 163),
              'c': part.at(180, 292), 'd': part.at(470, 163)},
             [Link('a', 'b', side='bottom'), Link('b', 'c', side='bottom'), Link('b', 'd')]),
            ({'a': part.at(48, 70), 'b': part.at(420, 254)}, [Link('a', 'b', 'filtered stream', bend=184)]),
        ):
            with self.subTest(links=links):
                doc = m.Doc(620, 400, 'Transfer', 'A directed stream.')
                m.draw_diagram(doc, m.backdrop(doc), nodes, links, renderers={'foil': tile})
                root = ET.fromstring(doc.svg())
                label, *caption = root.find('./*[@id="node-b"]').findall('{*}text')
                x, y = float(label.get('x')), float(label.get('y'))
                if len(nodes) == 4:
                    self.assertEqual([el.text for el in caption], ['dual feed'])
                    self.assertLess(max(x, float(caption[0].get('x'))), 180)
                    self.assertEqual(label.get('text-anchor'), 'end')
                elif links[0].side == 'top':
                    self.assertFalse(abs(x-270) < 50 and 138 < y < 270)
                else:
                    handoff = root.find('./*[@data-layer="Handoffs"]/{*}text')
                    self.assertEqual(handoff.text, 'filtered stream')
                    self.assertGreater(float(handoff.get('y')), 132)

    def test_caption_avoids_external_ink_including_a_near_touch(self):
        doc = m.Doc(340, 280, 'Registration', 'Two registration marks flank the guide.')
        scene = m.backdrop(doc, traces='M170 16V70M170 254V272')
        nodes = {'a': Equipment('foil', 'Guide', 300, 110, caption='pilot line').at(20, 80)}
        # The lower box starts less than two units below the centred caption.
        m.draw_diagram(doc, scene, nodes, (), label_obstacles=[(168, 14, 4, 58), (168, 252, 4, 22)],
                       renderers={'foil': lambda d, s, p: m.surface(d, 'flat', m.Shape(*p.box))})
        labels = ET.fromstring(doc.svg()).findall('./*[@id="node-a"]/{*}text')
        self.assertEqual([el.text for el in labels], ['Guide', 'pilot line'])
        for el in labels:
            self.assertEqual(el.get('text-anchor'), 'start')
            self.assertLess(float(el.get('x')) + 120, 166)

    def test_invalid_or_blocked_label_regions_fail_before_drawing(self):
        doc = m.Doc(480, 240, 'Keep clear', 'The entire view is reserved.')
        scene = m.backdrop(doc)
        before = doc.svg()
        nodes = {'a': Equipment('foil', 'Plate', 200, 80).at(80, 70)}
        for box in ((0, 0, 480, 240), (0, 0, 0, 8), (0, 0, 3, -1), (0, 0, 4),
                    (None, 0, 12, 6), (True, 0, 12, 6), (float('nan'), 0, 2, 3), (0, 0, float('inf'), 3)):
            with self.subTest(box=box), self.assertRaisesRegex(ValueError, 'label obstacle 1'):
                m.draw_diagram(doc, scene, nodes, (), label_obstacles=[box], renderers={'foil': self.fail})
            self.assertEqual(doc.svg(), before)

    def test_impossible_label_leaves_the_original_document_untouched(self):
        doc = m.Doc(100, 60, 'No clearance', 'Full canvas.')
        scene = m.backdrop(doc)
        before = doc.svg()
        nodes = {'a': Equipment('foil', 'Receiver', 100, 60).at(0, 0)}
        with self.assertRaisesRegex(ValueError, 'no clear position.*Receiver'):
            m.draw_diagram(doc, scene, nodes, (), renderers={'foil': self.fail})
        self.assertEqual(doc.svg(), before)

    def test_moving_a_source_moves_its_endpoint_and_preserves_the_other_input(self):
        nodes = {**geometry.MERGE, 'a': replace(geometry.MERGE['a'], y=40)}
        svg = ET.fromstring(geometry.merge(nodes=nodes))
        self.assertEqual(svg.find('.//*[@id="edge-a-c"]').get('d'), 'M120 70H240V190H400')
        self.assertEqual(svg.find('.//*[@id="edge-b-c"]').get('d'), 'M120 340H240V250H400')
        self.assertEqual(svg.find('.//*[@id="edge-d-c"]').get('stroke-dasharray'), '7 5')

    def test_invalid_placements_do_not_produce_false_connections(self):
        item = Equipment('tile', 'Endpoint', 20, 20)
        nodes = {'a': item.at(0, 40), 'b': item.at(80, 40), 'c': item.at(40, 0), 'd': item.at(40, 80)}
        horizontal = Link('a', 'b')
        with self.assertRaisesRegex(ValueError, 'intersects'):
            routes(nodes, (horizontal, Link('c', 'd', side='bottom')), 100, 100)
        for x, y, reason in ((40, 40, 'intersects c'), (5, 45, 'overlap'), (90, 0, 'outside')):
            with self.subTest(x=x, y=y), self.assertRaisesRegex(ValueError, reason):
                routes({**nodes, 'c': item.at(x, y)}, (horizontal,), 100, 100)
        with self.assertRaises(KeyError):
            routes({'a': nodes['a']}, (horizontal,), 100, 100)
        with self.assertRaisesRegex(ValueError, 'face away'):
            routes(nodes, (Link('b', 'a'),), 100, 100)

    def test_enlargement_keeps_source_roles_and_distinct_input_pins(self):
        for detail in (False, True):
            root = ET.fromstring(geometry.ports(detail))
            equipment = {g.get('id')[5:]: g for g in root.iter() if g.get('id', '').startswith('node-')}
            paths = {g.get('id')[5:]: g for g in root.iter() if g.get('id', '').startswith('edge-')}
            if detail:
                self.assertEqual(set(paths), {'top-join', 'left-join'})
                self.assertEqual(set(equipment), {'top', 'left', 'join'})
            else:
                self.assertEqual(set(paths), {'top-join', 'left-join', 'join-out'})
            for name, material in [('top', 'liquid-glass'), ('left', 'satin-metal'), ('join', 'liquid-chrome')]:
                self.assertEqual({n.get('data-material') for n in equipment[name].iter() if n.get('data-material')}, {material})
            x, y, w, h = map(float, equipment['join'].get('data-box').split())
            top, left = paths['top-join'], paths['left-join']
            self.assertTrue(top.get('d').endswith('V' + m.f(y)))
            self.assertTrue(left.get('d').endswith('H' + m.f(x)))
            self.assertIn('stroke-dasharray', top.attrib)
            self.assertNotIn('stroke-dasharray', left.attrib)
            self.assertEqual(float(top.get('d').split()[0][1:]), x+w/2)
            self.assertEqual(float(left.get('d').split()[1].split('H')[0]), y+h/2)
