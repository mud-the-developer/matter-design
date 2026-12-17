"""Round-trip the two separate inputs, including their actual shape connection sites."""
from dataclasses import replace
from io import BytesIO
import importlib.util
import shutil
import unittest

if not importlib.util.find_spec('pptx') or not shutil.which('rsvg-convert'):
    raise unittest.SkipTest('requires python-pptx and librsvg')

from pptx import Presentation
from pptx.oxml.ns import qn

from tests import geometry
from tools import matter_svg as m
from tools.build_diagram_deck import add_diagram
from tools.diagram import Equipment, Link


def build(nodes=geometry.OVERVIEW):
    deck = Presentation()
    add_diagram(deck, geometry.ports(nodes=nodes), nodes, geometry.FLOW)
    add_diagram(deck, geometry.ports(True), geometry.DETAIL, geometry.INPUTS)
    return deck


class DiagramDeckTests(unittest.TestCase):
    def test_project_forms_and_attachments_survive_a_native_edit(self):
        def taper(doc, scene, part):
            x, y, w, h = part.box
            doc.add(f'<path d="M{x} {y}l{w} {h/3}v{h/3}l{-w} {h/3}Z" fill="#547189"/>')

        deck = Presentation()
        doc = m.Doc(600, 240, 'Beam', 'A taper sends a signal to its mate.')
        part = Equipment('outline', 'Taper', 120, 90)
        nodes = {'a': part.at(40, 60), 'b': replace(part, label='Mate').at(440, 60)}
        links = (Link('a', 'b', 'beam'),)
        m.draw_diagram(doc, m.backdrop(doc), nodes, links, renderers={'outline': taper})
        slide = add_diagram(deck, doc.svg(), nodes, links)
        next(s for s in slide.shapes if s.name == 'Mate').text = 'Receiver'
        data = BytesIO()
        deck.save(data)
        data.seek(0)
        shapes = {s.name: s for s in Presentation(data).slides[0].shapes}
        self.assertEqual(shapes['Mate'].text, 'Receiver')
        edge = shapes['a-b']._element.nvCxnSpPr.cNvCxnSpPr
        self.assertEqual(edge.stCxn.id, shapes['Equipment / a'].shape_id)
        self.assertEqual(edge.endCxn.id, shapes['Equipment / b'].shape_id)
        self.assertAlmostEqual(shapes['a-b'].begin_x.pt, 160*960/600, delta=.005)
        self.assertAlmostEqual(shapes['a-b'].end_x.pt, 440*960/600, delta=.005)

    def test_mixed_revisions_are_rejected_before_resizing_or_adding_a_slide(self):
        part = Equipment('part', 'Source', 100, 70)
        nodes = {'a': part.at(40, 44), 'b': replace(part, label='Reader').at(450, 110)}
        wire = Link('a', 'b', 'signal')
        doc = m.Doc(620, 280, 'Revision', 'One directed signal.')
        m.draw_diagram(doc, m.backdrop(doc), nodes, [wire],
                       renderers={'part': lambda d, s, p: m.surface(d, 'flat', m.Shape(*p.box))})
        svg = doc.svg()
        for changed, links in (
            ({'a': nodes['a']}, []),
            ({**nodes, 'b': replace(nodes['b'], y=150)}, [wire]),
            ({**nodes, 'a': replace(part, artifact=True).at(40, 44)}, [wire]),
            ({**nodes, 'a': replace(part, caption='stale').at(40, 44)}, [wire]),
            ({**nodes, 'a': replace(part, kind='slot').at(40, 44)}, [wire]),
            ({**nodes, 'a': replace(part, relief='shallow').at(40, 44)}, [wire]),
            ({**nodes, 'a': replace(part, material='soft-clay').at(40, 44)}, [wire]),
            (nodes, []), (nodes, [replace(wire, label='return')]),
            (nodes, [replace(wire, dashed=True)]), (nodes, [replace(wire, bend=221)]),
            (nodes, [Link('b', 'a', 'signal', side='left')]),
        ):
            with self.subTest(nodes=changed, links=links):
                deck = Presentation()
                before = deck.slide_width, deck.slide_height
                with self.assertRaisesRegex(ValueError, 'diagram'):
                    add_diagram(deck, svg, changed, links)
                self.assertEqual((deck.slide_width, deck.slide_height), before)
                self.assertEqual(len(deck.slides), 0)

    def test_upward_elbow_and_wide_caption_round_trip(self):
        part = Equipment('film', 'Receiver', 96, 60)
        nodes = {'a': replace(part, label='광학신호입력단').at(382, 286), 'b': part.at(112, 64)}
        link = Link('a', 'b', 'pulse', side='top', bend=190)
        doc = m.Doc(620, 410, 'Optics', 'The pulse travels upward.')
        m.draw_diagram(doc, m.backdrop(doc), nodes, [link],
                       renderers={'film': lambda d, s, p: m.surface(d, 'flat', m.Shape(*p.box))})
        deck = Presentation()
        add_diagram(deck, doc.svg(), nodes, [link])
        saved = BytesIO()
        deck.save(saved)
        shapes = {s.name: s for s in Presentation(saved).slides[0].shapes}
        scale = deck.slide_width.pt / doc.w
        caption = shapes['광학신호입력단']
        self.assertGreaterEqual(caption.width.pt, len(caption.text)*22*scale)
        edge = shapes['a-b']
        self.assertEqual(edge.rotation, 90)
        x1, y1, x2, y2 = edge.begin_x.pt, edge.begin_y.pt, edge.end_x.pt, edge.end_y.pt
        mx, my = (x1+x2)/2, (y1+y2)/2
        adj = edge._element.xpath('./p:spPr/a:prstGeom/a:avLst/a:gd[@name="adj1"]')[0]
        turn = x1 + (x2-x1) * int(adj.get('fmla').split()[1])/100000
        for (x, y), (u, v) in zip(((x1,y1), (turn,y1), (turn,y2), (x2,y2)), link.route(nodes)):
            self.assertAlmostEqual(mx - (y-my), u*scale, delta=.005)
            self.assertAlmostEqual(my + (x-mx), v*scale, delta=.005)

    def test_moving_the_only_caption_to_another_wire_is_not_a_matching_view(self):
        part = Equipment('part', 'Relay', 72, 60)
        nodes = {key: part.at(x, 50) for key, x in zip('abc', (40, 260, 480))}
        first, second = Link('a', 'b', 'signal'), Link('b', 'c')
        doc = m.Doc(620, 240, 'Relay', 'The first leg carries a signal.')
        m.draw_diagram(doc, m.backdrop(doc), nodes, [first, second],
                       renderers={'part': lambda d, s, p: m.surface(d, 'flat', m.Shape(*p.box))})
        deck = Presentation()
        add_diagram(deck, doc.svg(), nodes, [first, second])
        with self.assertRaisesRegex(ValueError, 'handoff'):
            add_diagram(deck, doc.svg(), nodes, [replace(first, label=''), replace(second, label='signal')])
        self.assertEqual(len(deck.slides), 1)

    def test_off_axis_input_still_enters_the_top_pin_vertically(self):
        nodes = {**geometry.OVERVIEW, 'top': replace(geometry.OVERVIEW['top'], x=400)}
        deck = build(nodes)
        shapes = {shape.name: shape for shape in deck.slides[0].shapes}
        edge = shapes['top-join']
        ids = edge._element.nvCxnSpPr.cNvCxnSpPr
        self.assertEqual(ids.stCxn.id, shapes['Equipment / top'].shape_id)
        self.assertEqual(ids.endCxn.id, shapes['Equipment / join'].shape_id)
        # Rotate the saved local elbow into slide coordinates, including its bend.
        self.assertEqual(edge.rotation, 90)
        x1, y1, x2, y2 = edge.begin_x.pt, edge.begin_y.pt, edge.end_x.pt, edge.end_y.pt
        mx, my = (x1+x2)/2, (y1+y2)/2
        adj = edge._element.xpath('./p:spPr/a:prstGeom/a:avLst/a:gd[@name="adj1"]')[0]
        turn = x1 + (x2-x1) * int(adj.get('fmla').split()[1])/100000
        local = ((x1, y1), (turn, y1), (turn, y2), (x2, y2))
        scale = deck.slide_width.pt / 1200
        for (x, y), (u, v) in zip(local, geometry.INPUTS[0].route(nodes)):
            self.assertAlmostEqual(mx - (y-my), u*scale, delta=.005)
            self.assertAlmostEqual(my + (x-mx), v*scale, delta=.005)

    def test_separate_ports_and_native_labels_after_a_text_edit(self):
        deck = build()
        for slide in deck.slides:
            label = next(s for s in slide.shapes if s.name == 'limit')
            label.text_frame.paragraphs[0].runs[0].text = 'new limit'
        stream = BytesIO()
        deck.save(stream)
        stream.seek(0)
        slides = Presentation(stream).slides
        self.assertEqual(len(slides), 2)
        for slide in slides:
            shapes = {s.name: s for s in slide.shapes}
            self.assertEqual(shapes['limit'].text, 'new limit')
            for item in shapes.values():
                if not item.has_text_frame or not item.text:
                    continue
                p = item.text_frame.paragraphs[0]
                with self.subTest(label=item.text):
                    for run in p.runs:
                        self.assertEqual(run.font.name, p.font.name)
                        self.assertEqual(run.font.size, p.font.size)
                        self.assertEqual(run.font.bold, p.font.bold)
                        self.assertEqual(run.font.color.rgb, p.font.color.rgb)
            joint = shapes['Equipment / join']
            self.assertTrue(joint._element.xpath('./p:spPr/a:blipFill/a:blip'))
            sites = joint._element.xpath('./p:spPr/a:custGeom/a:cxnLst/a:cxn/a:pos')
            guides = {g.get('name'): int(g.get('fmla').split()[2])/100000
                      for g in joint._element.xpath('./p:spPr/a:custGeom/a:gdLst/a:gd')}
            for source in ('left', 'top'):
                edge = shapes[source + '-join']
                ids = edge._element.nvCxnSpPr.cNvCxnSpPr
                self.assertEqual(ids.stCxn.id, shapes['Equipment / ' + source].shape_id)
                self.assertEqual(ids.endCxn.id, joint.shape_id)
                site = sites[ids.endCxn.idx]
                self.assertAlmostEqual(joint.top.pt + guides[site.get('y')] * joint.height.pt, edge.end_y.pt, delta=.005)
                self.assertAlmostEqual(joint.left.pt + guides[site.get('x')] * joint.width.pt, edge.end_x.pt, delta=.005)
                self.assertEqual(edge.ln.find(qn('a:tailEnd')).get('type'), 'triangle')
                self.assertEqual(bool(edge._element.xpath('./p:spPr/a:ln/a:prstDash[@val="dash"]')), source == 'top')
            self.assertLess(shapes['top-join'].end_y, shapes['left-join'].end_y)
