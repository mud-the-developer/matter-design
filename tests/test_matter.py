import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from tools import matter_svg as m
from tools import select_reference
from tests import geometry

ROOT = Path(__file__).resolve().parents[1]
SVG = '{http://www.w3.org/2000/svg}'
PRESETS = [p for family in m.FAMILIES.values() for p in family]


def parse(svg):
    return ET.fromstring(svg)


def content(root):
    """The scene with every material surface, definition and background removed: what must not change between families."""
    root = ET.fromstring(ET.tostring(root))
    for key in ('data-background', 'data-theme', 'data-tint'):
        root.attrib.pop(key, None)
    for parent in list(root.iter()):
        for child in list(parent):
            if (child.tag == SVG + 'defs' or 'data-material' in child.attrib or 'data-background' in child.attrib
                    or child.get('id', '').startswith('surface-')):
                parent.remove(child)
    return ET.tostring(root, encoding='unicode')


def font():
    try:
        from PIL import ImageFont
        path = subprocess.run(['fc-match', '-f', '%{file}', 'Noto Sans'], capture_output=True, text=True, check=True).stdout
        return lambda size, weight: ImageFont.truetype(path, size)
    except Exception:  # no Pillow or fontconfig: the fit checks are skipped, not faked
        return None


def text_boxes(root, load):
    boxes = []
    for el in root.iter(SVG + 'text'):
        size = float(el.get('font-size'))
        # Regular-weight metrics underestimate bold; widen bold by the Noto Sans bold/regular ratio.
        width = load(size, 400).getlength(el.text) * (1.09 if int(el.get('font-weight')) >= 600 else 1)
        x, y = float(el.get('x')), float(el.get('y'))
        x -= {'start': 0, 'middle': width / 2, 'end': width}[el.get('text-anchor')]
        boxes.append((el.text, x, y - size * .76, x + width, y + size * .24))
    return boxes


def overlap(a, b):
    return a[1] < b[3] and b[1] < a[3] and a[2] < b[4] and b[2] < a[4]


class SvgTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.renders = {stem: parse(svg) for stem, svg in m.render_all().items()}
        cls.study_names = set(cls.renders)
        cls.renders.update({name: parse(draw()) for name, draw in (
            ('merge', geometry.merge), ('stripes', geometry.stripes), ('glass-registration', m.glass_registration))})

    @staticmethod
    def used(root):
        return {el.get('data-material') for el in root.iter() if el.get('data-material')}

    def test_default_exports_are_material_studies(self):
        self.assertEqual(self.study_names, {'materials', 'materials-dark', 'studio', 'scale-study', 'finish-study'})

    def test_every_render_is_well_formed_with_unique_resolved_ids(self):
        self.assertEqual(self.used(self.renders['materials']), set(PRESETS) | {'flat'})
        for stem, root in self.renders.items():
            with self.subTest(stem):
                ids = [el.get('id') for el in root.iter() if el.get('id')]
                self.assertEqual(len(ids), len(set(ids)))
                refs = set(re.findall(r'url\(#([^)]+)\)|href="#([^"]+)"', ET.tostring(root, encoding='unicode')))
                self.assertFalse({a or b for a, b in refs} - set(ids))
        self.assertEqual(parse(m.Doc(10, 10, 'R&D', 'a < b').svg()).find(SVG + 'title').text, 'R&D')

    def test_every_preset_renders_in_both_reliefs_with_and_without_a_backdrop(self):
        for preset in PRESETS + ['flat', 'mirror-chrome']:
            for relief in m.RELIEFS:
                with self.subTest(preset, relief=relief):
                    doc = m.Doc(300, 300, 't', 'd')
                    scene = m.backdrop(doc, 'M0 150H300')
                    m.surface(doc, preset, m.Shape(50, 50, 200, 120), backdrop=scene, relief=relief)
                    m.surface(doc, preset, m.Shape(50, 50, 40, 200), relief=relief)
                    parse(doc.svg())
        with self.assertRaises(ValueError):
            m.surface(m.Doc(10, 10, 't', 'd'), 'optical-glass', m.Shape(0, 0, 5, 5))
        with self.assertRaises(ValueError):
            m.surface(m.Doc(10, 10, 't', 'd'), 'matte-ceramic', m.Shape(0, 0, 5, 5), relief='isometric')

    def test_planar_drops_the_cast_shadow_and_keeps_the_silhouette(self):
        def draw(preset, relief):
            doc = m.Doc(300, 300, 't', 'd')
            m.surface(doc, preset, m.Shape(50, 50, 200, 200), relief=relief)
            group = parse(doc.svg()).find(f'.//*[@data-material="{preset}"]')
            before = list(group).index(group.find(f'*[@data-silhouette]'))  # what is drawn under the body: shadows
            return before, group.find('*[@data-silhouette]').get('d'), len(list(group.iter()))
        for preset in PRESETS:
            with self.subTest(preset):
                (flat_under, flat_d, flat_n), (deep_under, deep_d, deep_n) = draw(preset, 'planar'), draw(preset, 'shallow')
                self.assertEqual(flat_d, deep_d)
                self.assertLessEqual(flat_under, 1)  # a contact shadow at most
                self.assertLessEqual(flat_n, deep_n)
                if preset != 'silver-glass':  # a pane casts no shadow in either treatment
                    self.assertLess(flat_under, deep_under)

    def test_transmitting_glass_samples_the_clean_scene_and_others_do_not(self):
        for preset in PRESETS:
            with self.subTest(preset):
                doc = m.Doc(300, 300, 't', 'd')
                m.surface(doc, preset, m.Shape(50, 50, 200, 200), backdrop=m.backdrop(doc, 'M0 150H300'))
                uses = [el.get('href') for el in parse(doc.svg()).iter(SVG + 'use')]
                self.assertEqual(bool(uses), preset in ('frosted-glass', 'liquid-glass'))
                self.assertTrue(all(u == '#scene' for u in uses))

    def test_material_paint_passes_carry_their_layer_names(self):
        for preset in PRESETS + ['flat', 'mirror-chrome']:
            with self.subTest(preset):
                doc = m.Doc(320, 180, 't', 'd')
                scene = m.backdrop(doc)
                m.surface(doc, preset, m.Shape(20, 20, 280, 140), backdrop=scene, tint='#FFFFFF')
                group = parse(doc.svg()).find(f'.//*[@data-material="{preset}"]')
                self.assertTrue(all(el.get('data-layer') for el in group.iter() if el is not group))
                self.assertEqual(group.find('*[@data-silhouette]').get('data-layer'), 'Base')
        disc = self.renders['scale-study'].find('.//*[@data-material="soft-polished-metal"]')
        studio = disc.find('*[@data-layer="Studio Reflection"]')
        passes = {el.get('data-layer'): el for el in studio}
        # The editable falloff and specular line must bend together on the disc.
        horizon = passes['Specular Horizon']
        self.assertEqual(passes['Horizon Falloff'].get('d'), horizon.get('d'))
        # Reflections cover the base, not the glint, inner shade or final outline.
        names = [el.get('data-layer') for el in disc.iter()]
        order = [names.index(layer) for layer in ('Base', 'Reflection', 'Horizon Falloff', 'Specular Horizon',
                                                  'Corner Glint', 'Shaded Inner Rim', 'Rim', 'Contour')]
        self.assertEqual(order, sorted(order))

    @staticmethod
    def clip_path(root, node):
        ident = node.attrib['clip-path'].removeprefix('url(#').removesuffix(')')
        return root.find(f'.//*[@id="{ident}"]/{SVG}path')

    def test_liquid_geometry_leaves_a_registered_hole_and_bounds_polishing(self):
        for shape, striae in ((m.Shape(40, 80, 320, 160), True), (m.Shape(30, 40, 96, 320), True),
                              (m.Shape(10, 10, 280, 146, blob=.2), True), (m.Shape(10, 10, 280, 146, axo=True), True),
                              (m.Shape(10, 10, 270, 6, axo=True), False), (m.Shape(10, 10, 360, 5), False),
                              (m.Shape(10, 10, 140, 55.99), False), (m.Shape(10, 10, 56, 140), True),
                              (m.Shape(10, 10, 140, 47.99), False), (m.Shape(10, 10, 48, 140), False),
                              (m.Shape(10, 10, 44, 44), False), (m.Shape(10, 10, 28, 28), False)):
            with self.subTest(shape=vars(shape)):
                doc = m.Doc(400, 400, 't', 'd')
                m.surface(doc, 'liquid-glass', shape, backdrop=m.backdrop(doc, 'M0 128H400'))
                root = parse(doc.svg())
                glass = root.find('.//*[@data-material="liquid-glass"]')
                silhouette = glass.find('*[@data-silhouette]')
                self.assertIsNotNone(glass.find('.//*[@data-layer="Aligned Backdrop Sample"]'))
                self.assertEqual(silhouette.get('fill'), 'none')
                outline = silhouette.attrib['d']
                shoulder = glass.find('*[@data-layer="Liquid Lip"]')
                self.assertEqual(self.clip_path(root, shoulder).get('d'), outline)
                bands = [band for band in glass.iter() if band.get('data-layer', '').startswith('Refracted Lip')]
                self.assertEqual(bool(bands), shape.s >= 48)
                holes = set()
                for band in bands:
                    mask = self.clip_path(root, band)
                    self.assertEqual(mask.get('clip-rule'), 'evenodd')
                    outer, hole = re.split(r'(?<=Z)(?=M)', mask.attrib['d'])
                    self.assertNotEqual(outer, hole, 'a vanishing band has no usable coverage')
                    holes.add(hole)
                if bands:
                    hole, = holes  # Every optical band leaves the same clear centre.
                texture = glass.find('*[@data-layer="Lip Striae"]')
                self.assertEqual(texture is not None, striae)
                if texture is not None:
                    self.assertEqual(self.clip_path(root, texture).get('d'), outline + hole)
                    for path in texture:
                        self.assertNotIn('Z', path.attrib['d'])
                        self.assertGreaterEqual(path.attrib['d'].count('M'), 2)

    def test_finish_swaps_keep_project_geometry_and_plate_edges_registered(self):
        for options in ({}, {'axo': True}, {'blob': .19}, {'r': 0}, {'r': 17}):
            face = m.Shape(20, 32, 280, 146, **options)
            for material in ['flat', *PRESETS]:
                with self.subTest(options=options, material=material):
                    doc = m.Doc(320, 220, 'Turn', 'One face on a turned edge.')
                    m.plate(doc, material, face, 12)
                    root = parse(doc.svg())
                    outline = root.find('.//*[@data-silhouette]').get('d')
                    self.assertEqual(outline, face.d(face.radius()))
                    self.assertTrue(root.find('.//*[@data-layer="Turned Edge"]').get('d').startswith(outline))

    def test_profile_rejects_open_subpaths_markup_and_ambiguous_geometry(self):
        box = m.Shape(2, 2, 32, 28)
        path = 'M2 2H34V30H2Z'
        for shape, outline, extra in ((box, '', {}), (box, 'M2 2H30' + path, {}),
                                      (box, path + '"><image/>', {}), (box, path, {'specimen': True}),
                                      (box, path, {'feature_width': 42}), (box, None, {'feature_width': 2}),
                                      (m.Shape(2, 2, 32, 28, r=4), path, {})):
            with self.subTest(outline=outline, extra=extra), self.assertRaises(ValueError):
                m.surface(m.Doc(40, 36, 'Cut', ''), 'satin-metal', shape, outline=outline, **extra)

    def test_satin_grain_threshold_and_coverage_use_the_actual_face(self):
        for w, h, enabled in ((320, 47.99, False), (47.99, 320, False), (44, 44, False), (28, 28, False),
                              (320, 48, True), (48, 320, True), (364, 320, True), (900, 700, True)):
            with self.subTest(w=w, h=h):
                doc = m.Doc(1000, 800, 't', 'd')
                m.surface(doc, 'satin-metal', m.Shape(12, 20, w, h, axo=True), relief='planar')
                root = parse(doc.svg())
                satin = root.find('.//*[@data-material="satin-metal"]')
                grain = satin.find('*[@data-layer="Directional Brushing"]')
                self.assertEqual(grain is not None, enabled)
                if not enabled:
                    continue
                self.assertEqual(self.clip_path(root, grain).get('d'), satin.find('*[@data-silhouette]').get('d'))
                self.assertEqual([p.get('data-layer') for p in grain], ['Grain Light', 'Grain Shade'])
                marks = []
                for path in grain:
                    self.assertEqual(path.tag, SVG + 'path')
                    self.assertNotIn('filter', path.attrib)
                    strokes = re.findall(r'M([\d.]+) ([\d.]+)h([\d.]+)', path.attrib['d'])
                    self.assertEqual(len(strokes), path.attrib['d'].count('M'))
                    self.assertGreaterEqual(len(strokes), 4)
                    marks.extend(tuple(map(float, stroke)) for stroke in strokes)
                self.assertLessEqual(len(marks), 128)
                self.assertGreaterEqual(len(marks), 15)
                self.assertGreater(max(p[1] for p in marks) - min(p[1] for p in marks), .85 * h)
                self.assertGreater(len({p[2] for p in marks}), 12)
                for x, y, length in marks:
                    self.assertTrue(12 <= x < x + length <= 12 + w + .01 and 20 <= y <= 20 + h)

    def test_finish_study_preserves_the_paired_scene_and_glass_only_geometry(self):
        root = self.renders['finish-study']
        self.assertEqual(root.attrib['viewBox'].split(), ['0', '0', '1600', '900'])
        self.assertEqual(root.findtext(SVG + 'title'), 'Liquid Glass: at the edge')
        scene = root.find('.//*[@id="scene"]')
        self.assertIsNone(scene.find('.//{*}text'))
        # Decode the registration controls themselves, not the sampling transforms.
        # Each command here is an absolute one-point move, line, or axis segment.
        def local_commands(path, origin):
            points = []
            for op, args in re.findall(r'([A-Z])([^A-Z]*)', path.attrib['d']):
                coords = tuple(map(float, re.findall(r'-?\d+(?:\.\d+)?', args)))
                if op == 'Z':
                    points.append((op, ()))
                    continue
                if op == 'H':
                    x, = coords
                elif op == 'V':
                    y, = coords
                else:
                    x, y = coords
                points.append(('M' if op == 'M' else 'L', (x - origin, y)))
            return points

        grounds = []
        for name, origin in (('Bare Registration', 250), ('Glass Registration', 930)):
            with self.subTest(field=name):
                field = scene.find(f'*[@data-layer="{name}"]')
                pale = field.find('*[@data-layer="Pale Field"]')
                x, y, w, h = (float(pale.get(k)) for k in ('x', 'y', 'width', 'height'))
                self.assertEqual((y, h), (325, 370))
                self.assertLessEqual(x, origin)
                self.assertGreaterEqual(x + w, origin + 420)
                ink, halo, lines, control = (field.find(f'*[@data-layer="{layer}"]') for layer in
                                             ('Ink Field', 'Registration Halo', 'Registration Lines', 'Corner Crossing'))
                self.assertEqual(local_commands(lines, origin), local_commands(halo, origin))
                self.assertEqual(local_commands(lines, origin),
                                 [('M', (0, 552)), ('L', (420, 457)), ('M', (0, 598)), ('L', (420, 598)),
                                  ('M', (137, 397)), ('L', (137, 423)), ('M', (124, 410)), ('L', (150, 410)),
                                  ('M', (323, 637)), ('L', (323, 663)), ('M', (310, 650)), ('L', (336, 650))])
                self.assertEqual(local_commands(ink, origin)[0], ('M', (242, 325)))
                self.assertEqual(local_commands(ink, origin)[-2], ('L', (173, 695)))
                grounds.append(((x - origin, w, pale.get('fill')), [local_commands(p, origin) for p in (ink, control)],
                                [{k: v for k, v in p.attrib.items() if k != 'd'} for p in (ink, halo, lines, control)]))
        self.assertEqual(len(grounds), 2)
        self.assertEqual(grounds[0], grounds[1])
        glass, = root.findall('.//*[@data-material="liquid-glass"]')
        self.assertEqual(glass.find('*[@data-silhouette]').get('d'), m.Shape(962, 350, 356, 320, r=76).d(76))
        self.assertEqual(self.used(root), {'liquid-glass'})

    def test_changing_a_finish_preserves_the_project_outline(self):
        for shape in (m.Shape(40, 60, 200, 160, r=9), m.Shape(40, 60, 200, 160, axo=True),
                      m.Shape(40, 60, 200, 160, blob=.12)):
            for material in PRESETS:
                with self.subTest(shape=shape, material=material):
                    doc = m.Doc(300, 300, 'Outline', 'One fixed contour.')
                    m.surface(doc, material, shape, backdrop=m.backdrop(doc), relief='planar')
                    contour = parse(doc.svg()).find('.//*[@data-silhouette]')
                    self.assertEqual(contour.get('d'), shape.d(shape.radius()))

    def test_information_stays_outside_every_material_effect(self):
        for stem, root in self.renders.items():
            with self.subTest(stem):
                parents = {child: parent for parent in root.iter() for child in parent}
                for el in root.iter():
                    if el.tag == SVG + 'text' or el.get('id', '').startswith('edge-') or el.get('marker-end'):
                        node = el
                        while node is not None:
                            self.assertNotIn('data-material', node.attrib)
                            self.assertIsNone(node.get('filter'))
                            self.assertIsNone(node.get('clip-path'))
                            node = parents.get(node)

    def test_scenes_use_different_material_compositions(self):
        family = lambda stem: [m.FAMILY[x] for x in self.used(self.renders[stem]) if x != 'flat']
        self.assertEqual(set(family('merge')), set(m.FAMILIES))
        self.assertEqual(self.used(self.renders['scale-study']), {'soft-polished-metal'})
        glass = [el.get('data-material') for el in self.renders['stripes'].iter() if el.get('data-material')]
        families = [m.FAMILY[x] for x in glass]
        self.assertTrue(all(families.count('glassy') > families.count(other) for other in ('matte', 'polished')))  # glassy-dominant
        self.assertEqual({'silver-glass', 'frosted-glass', 'liquid-glass'} - set(glass), set())
        reliefs = [el.get('data-relief') for el in self.renders['merge'].iter() if el.get('data-material')]
        self.assertGreater(reliefs.count('planar'), reliefs.count('shallow'))

    def test_diagram_keeps_labels_boxes_and_arrow_directions(self):
        root = self.renders['merge']
        labels = [el.text for el in root.iter(SVG + 'text')]
        self.assertCountEqual(labels, ['A', 'B', 'C', 'D', 'paired', 'return'])
        self.assertEqual({el.get('font-size') for el in root.iter(SVG + 'text')}, {'22', '18'})
        boxes = {el.get('id')[5:]: tuple(map(float, el.get('data-box').split())) for el in root.iter() if el.get('id', '').startswith('node-')}
        self.assertEqual(boxes, {key: placement.box for key, placement in geometry.MERGE.items()})
        expected = {'a-c', 'b-c', 'd-c'}
        edges = {el.get('id')[5:]: el for el in root.iter() if el.get('id', '').startswith('edge-')}
        self.assertEqual(set(edges), expected)
        for ident, el in edges.items():
            with self.subTest(ident):
                source, target = ident.split('-')
                nums = [float(v) for v in re.findall(r'-?\d+\.?\d*', el.get('d'))]
                self.assertTrue(self.on_edge(boxes[source], nums[0], nums[1]))
                x, y = nums[:2]
                for axis, n in re.findall(r'([HV])(-?\d+\.?\d*)', el.get('d')):
                    if axis == 'H':
                        x = float(n)
                    else:
                        y = float(n)
                self.assertTrue(self.on_edge(boxes[target], x, y))
                self.assertTrue(any(el in list(g) and g.get('marker-end') == 'url(#arrow)' for g in root.iter()))
                self.assertEqual(el.get('stroke-dasharray') is not None, ident == 'd-c')

    def test_contrast_modes_change_information_weight_and_never_the_materials(self):
        for stem, draw, probe in (('merge', geometry.merge, './/*[@marker-end]'),
                                  ('scale-study', m.scale_study, './/*[@data-layer="Ticks"]'),
                                  ('ports', lambda mode: geometry.ports(contrast=mode), './/*[@marker-end]')):
            with self.subTest(stem):
                renders = {mode: parse(draw(mode)) for mode in m.MODES}
                self.assertEqual(len({tuple(el.get('data-material') for el in r.iter() if el.get('data-material')) for r in renders.values()}), 1)
                self.assertEqual(len({r.find(probe).get('stroke-width') for r in renders.values()}), 3)
                for r in renders.values():  # materials never receive a thick dark wireframe outline
                    for g in r.iter():
                        if g.get('data-material') and g.get('data-material') != 'flat':
                            for p in g.findall(SVG + 'path'):
                                if p.get('stroke-width') and p.get('stroke') in (m.EDGE, m.MUTED, m.INK):
                                    self.assertLess(float(p.get('stroke-width')), 2.0, g.get('data-material'))

    @staticmethod
    def on_edge(box, px, py):
        x, y, w, h = box
        return (px in (x, x + w) and y <= py <= y + h) or (py in (y, y + h) and x <= px <= x + w)

    def test_scale_labels_measure_flat_rules_at_the_actual_diameter(self):
        root = self.renders['scale-study']
        rules = root.findall('.//*[@data-layer="Measure"]')
        self.assertEqual([float(rule.get('width')) for rule in rules], [200, 44, 28])
        for rule in rules:
            self.assertFalse(rule.get('filter') or rule.get('fill').startswith('url('))
            centre = float(rule.get('x')) + float(rule.get('width')) / 2
            label = root.find(f'.//{SVG}text[@x="{m.f(centre)}"]')
            self.assertEqual(label.text, f'{rule.get("width")} px')
        self.assertLessEqual(len({el.get('font-size') for el in root.iter(SVG + 'text')}), 3)

    def test_trace_is_scenery_and_only_transmitting_panes_sample_it(self):
        root = self.renders['stripes']
        scene = root.find('.//*[@id="scene"]')
        self.assertEqual(scene.find(SVG + 'path').get('d').count('M'), 3)
        self.assertIsNone(root.find('.//*[@marker-end]'))
        for part in root.findall('.//*[@data-material]'):
            uses = list(part.iter(SVG + 'use'))
            self.assertEqual(bool(uses), part.get('data-material') != 'silver-glass')

    def test_text_fits_the_canvas_and_does_not_collide(self):
        load = font()
        if load is None:
            self.skipTest('needs Pillow and fontconfig with Noto Sans')
        diagrams = {'ports': parse(geometry.ports()), 'enlarged': parse(geometry.ports(True))}
        for stem, root in (self.renders | diagrams).items():
            with self.subTest(stem):
                _, _, width, height = map(float, root.get('viewBox').split())
                boxes = text_boxes(root, load)
                for box in boxes:
                    self.assertTrue(0 <= box[1] and box[3] <= width and 0 <= box[2] and box[4] <= height, box)
                for i, a in enumerate(boxes):
                    for b in boxes[i + 1:]:
                        self.assertFalse(overlap(a, b), (a, b))
        for root in (self.renders['merge'], *diagrams.values()):
            obstacles = []
            for el in root.findall('.//*[@data-box]'):
                x, y, w, h = map(float, el.get('data-box').split())
                obstacles.append((el.get('id'), x, y, x+w, y+h))
            for edge in root.findall('.//*[@marker-end]/*'):
                start, *turns = re.findall(r'([MHV])([^MHV]+)', edge.get('d'))
                x, y = map(float, start[1].split())
                for axis, value in turns:
                    u, v = (float(value), y) if axis == 'H' else (x, float(value))
                    obstacles.append((edge.get('id'), min(x,u)-2, min(y,v)-2, max(x,u)+2, max(y,v)+2))
                    x, y = u, v
            for box in text_boxes(root, load):
                for obstacle in obstacles:
                    self.assertFalse(overlap(box, obstacle), (box, obstacle))

    def test_background_mode_theme_and_intensity_change_nothing_but_the_atmosphere(self):
        base = content(self.renders['materials'])
        for mode in ('silk', 'studio'):
            self.assertEqual(content(parse(m.materials(background=mode))), base)
        self.assertEqual(content(parse(m.materials(intensity=0.3))), base)
        self.assertNotEqual(m.materials(intensity=0.3), m.materials())
        self.assertEqual(m.materials(intensity=9), m.materials())  # clamped to 1
        with self.assertRaises(ValueError):
            m.materials(background='grain')
        for stem, root in self.renders.items():
            grounds = [el for el in root.iter() if el.tag == SVG + 'g' and 'data-background' in el.attrib]
            with self.subTest(stem):
                self.assertEqual(len(grounds), 1)
                # Atmosphere is gradients only: no noise, no filter, and only fills that resolve.
                self.assertFalse([el for el in grounds[0].iter() if el.tag != SVG + 'g' and (el.tag != SVG + 'rect' or el.get('filter'))])
                self.assertLessEqual(len({el.get('font-size') for el in root.iter(SVG + 'text')}), 3)
        # The canvas is neutral, so the warm and the cool family stay visible against it.
        for tone in (m.ATMO_HI, m.ATMO_BASE, m.ATMO_HAZE, m.ATMO_DEPTH, *(m.DARK[k] for k in ('hi', 'base', 'haze', 'depth'))):
            rgb = [int(tone[i:i + 2], 16) for i in (1, 3, 5)]
            self.assertLessEqual(max(rgb) - min(rgb), 4, tone)
        # The canvas theme moves canvas ink; material faces stay light, so ink on a surface does not move.
        dark, light = self.renders['materials-dark'], self.renders['materials']
        self.assertEqual(dark.get('data-theme'), 'dark')
        self.assertEqual({el.get('fill') for el in dark.iter(SVG + 'text')}, {m.DARK['ink'], m.DARK['muted']})
        self.assertEqual({el.get('fill') for el in light.iter(SVG + 'text')}, {m.LIGHT['ink'], m.LIGHT['muted']})

    def test_each_family_has_its_colour_and_strength_zero_is_monochrome(self):
        def colours(material, strength, **kw):
            doc = m.Doc(200, 200, 't', 'd', background='studio', tint_strength=strength)
            m.plate(doc, material, m.Shape(20, 20, 160, 140), 12)
            m.surface(doc, material, m.Shape(20, 20, 160, 140), **kw)
            m.surface(doc, material, m.Shape(20, 20, 28, 28), relief='planar', **kw)
            m.pip(doc, m.FAMILY[material], 100, 100, 6)
            markup = ''.join(doc.defs + doc.body)
            return {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in re.findall('#[0-9A-F]{6}', markup)}

        rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
        spread = lambda c: max(c) - min(c)
        for material, family in m.FAMILY.items():
            with self.subTest(material):
                self.assertFalse([c for c in colours(material, 0) if spread(c)])  # the monochrome fallback is pure grey
                full = colours(material, 1)
                tinted = [c for c in full if spread(c) > 4]
                warm = [c for c in full if c[0] - c[2] > 4]
                if family == 'matte':  # white: nearly neutral everywhere, and light
                    self.assertLessEqual(max(map(spread, full)), 12)
                    self.assertIn(rgb(m.PALETTE['matte']['body']), colours('matte-ceramic', 1))
                elif family == 'polished':  # warm only where lit: every warm tone is light, every other tone is neutral
                    self.assertTrue(warm)
                    self.assertTrue(all(r >= g >= b for r, g, b in warm), warm)
                    self.assertTrue(all(g >= 0xB0 for _, g, _ in warm), warm)
                    self.assertLessEqual(max(spread(c) for c in full if c not in warm), 10)
                else:  # cool at the edges
                    self.assertTrue(tinted)
                    self.assertTrue(all(b >= g >= r for r, g, b in tinted), tinted)
        self.assertIn(rgb(m.PALETTE['polished']['warm']), colours('soft-polished-metal', 1))
        self.assertIn(rgb(m.PALETTE['glassy']['deep']), colours('silver-glass', 1))
        # Strength keeps luminance; it is clamped; a caller's body colour is never shifted.
        for palette in m.PALETTE.values():
            for colour in palette.values():
                grey = rgb(m.toned(colour, 0))
                self.assertEqual(len(set(grey)), 1)
                r, g, b = rgb(colour)
                self.assertAlmostEqual(grey[0], .2126 * r + .7152 * g + .0722 * b, delta=.51)
                self.assertEqual(m.toned(colour, 1), colour)
        self.assertEqual([c for c in colours('glossy-enamel', 0, tint='#3366CC') if spread(c)], [(0x33, 0x66, 0xCC)])
        self.assertEqual(m.materials(tint_strength=9), m.materials(tint_strength=1))
        self.assertEqual(content(parse(m.materials(tint_strength=0))), content(self.renders['materials']))
        self.assertNotEqual(*(re.sub(r' data-tint="[^"]*"', '', m.materials(tint_strength=s)) for s in (0, 1)))


def slug(heading):
    return re.sub(r'\s', '-', re.sub(r'[^\w\s-]', '', heading.strip().lower()))


class DocTests(unittest.TestCase):
    def test_structural_advice_never_selects_a_stock_illustration(self):
        for purpose in select_reference.LAYOUT:
            for detail in select_reference.DETAIL:
                layout, closeup = select_reference.select(purpose, detail)
                with self.subTest(purpose=purpose, detail=detail):
                    if purpose != 'crossing':
                        self.assertIsNone(layout[1])
                    if detail in ('equipment', 'inputs'):
                        self.assertIsNone(closeup[1])
                    for _, path, _ in (layout, closeup):
                        if path is not None:
                            self.assertIn(path.stem, {'scale-study', 'materials', 'links-study', 'studio',
                                                     'finish-study', 'glass-registration'})

    def test_only_reviewed_material_studies_survive_mixed_installations(self):
        with self.assertRaises(ValueError):
            select_reference.select('unknown')
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            shutil.copy(ROOT / 'examples/matter/studio.png', directory / 'materials.png')
            with self.assertRaisesRegex(ValueError, 'stale'):
                select_reference.select(detail='control', directory=directory)
            # Correct registration and convincing material are different judgments.
            shutil.copy(ROOT / 'examples/matter/finish-study.png', directory / 'glass-registration.png')
            with self.assertRaisesRegex(ValueError, 'stale'):
                select_reference.select(detail='glass-quality', directory=directory)
            with self.assertRaises(FileNotFoundError):
                select_reference.select('crossing', directory=directory)

    def check_links(self, path):
        text = path.read_text(encoding='utf-8')
        for target in re.findall(r'\]\(([^)\s]+)\)', text):
            if re.match(r'https?:', target):
                continue
            file, _, fragment = target.partition('#')
            linked = (path.parent / file).resolve() if file else path
            with self.subTest(source=path.name, target=target):
                self.assertTrue(linked.exists(), linked)
                if fragment:
                    headings = re.findall(r'^#+\s+(.*)$', linked.read_text(encoding='utf-8'), re.M)
                    self.assertIn(fragment, [slug(h) for h in headings])

    def test_links_and_fragments_resolve(self):
        for path in [ROOT / 'SKILL.md', ROOT / 'README.md', *sorted((ROOT / 'references').glob('*.md'))]:
            self.check_links(path)

    def test_entry_names_every_preset_and_reference(self):
        skill = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
        self.assertRegex(skill, r'(?m)^name: matter-design$')
        for preset in PRESETS:
            self.assertIn(preset.replace('-', ' ').title(), skill)
        for name in ('matte', 'polished', 'glassy', 'backgrounds', 'composition', 'palettes', 'validation'):
            self.assertIn(f'(references/{name}.md)', skill)
            self.assertTrue((ROOT / 'references' / f'{name}.md').exists())

    def test_legacy_entry_resolves_when_installed_as_a_sibling(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'matter-design').mkdir()
            shutil.copy(ROOT / 'SKILL.md', root / 'matter-design')
            shutil.copytree(ROOT / 'compat' / 'glass-design', root / 'glass-design')
            shim = root / 'glass-design' / 'SKILL.md'
            self.check_links(shim)
            text = shim.read_text(encoding='utf-8')
            self.assertRegex(text, r'(?m)^name: glass-design$')
            self.assertIn('dominant material is **Silver Glass**', text)
            self.assertIn('Optical Glass is Liquid Glass', text)
            self.assertLess(len(text), 1500)  # an entry, not a second skill
        # The new skill does not inherit the legacy default: no material is the default there.
        self.assertNotRegex((ROOT / 'SKILL.md').read_text(encoding='utf-8'),
                            r'(?i)(default|dominant) material is|silver glass[^.\n]*default|default[^.\n]*silver glass')

    def test_legacy_upgrade_replaces_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skills = root / 'skills'
            (skills / 'matter-design').mkdir(parents=True)
            shutil.copy(ROOT / 'SKILL.md', skills / 'matter-design')
            old = skills / 'glass-design'
            old.mkdir(parents=True)
            (old / 'SKILL.md').write_text('---\nname: glass-design\n---\nold\n', encoding='utf-8')
            backup = root / 'backup'
            backup.mkdir()
            shutil.move(str(old), str(backup / 'glass-design'))
            shutil.copytree(ROOT / 'compat' / 'glass-design', old)
            self.check_links(old / 'SKILL.md')
            self.assertIn('compatibility entry', (old / 'SKILL.md').read_text(encoding='utf-8'))
            self.assertFalse((old / 'glass-design').exists())

    def test_frontmatter_and_agent_yaml_parse(self):
        try:
            import yaml
        except ImportError:
            self.skipTest('needs PyYAML')
        for path, key in ((ROOT / 'SKILL.md', 'name'), (ROOT / 'compat' / 'glass-design' / 'SKILL.md', 'name'),
                          (ROOT / 'agents' / 'openai.yaml', 'interface')):
            text = path.read_text(encoding='utf-8')
            data = yaml.safe_load(text.split('---')[1] if path.suffix == '.md' else text)
            self.assertIn(key, data, path)

    def test_palette_tokens_match_across_code_css_and_docs(self):
        tokens = (m.ATMO_HI, m.ATMO_BASE, m.ATMO_HAZE, m.ATMO_DEPTH, m.SURFACE, m.SURFACE_2, m.HAIR, m.EDGE, m.MUTED, m.INK,
                  *m.DARK.values(), *(c for palette in m.PALETTE.values() for c in palette.values()))
        code = (ROOT / 'tools' / 'matter_svg.py').read_text(encoding='utf-8').upper()
        css = (ROOT / 'assets' / 'matter.css').read_text(encoding='utf-8').upper()
        docs = (ROOT / 'references' / 'palettes.md').read_text(encoding='utf-8').upper()
        for hex_val in tokens:
            self.assertIn(hex_val, code)
            self.assertIn(hex_val, docs)
            css_val = '#FFF' if hex_val == '#FFFFFF' else hex_val
            self.assertTrue(hex_val in css or css_val in css, hex_val)
        for palette in m.PALETTE.values():  # the stylesheet mixes each material colour with the grey the renderer uses
            for colour in palette.values():
                self.assertIn(m.toned(colour, 0), css, colour)

    def test_stylesheet_covers_every_preset_and_relief(self):
        css = (ROOT / 'assets' / 'matter.css').read_text(encoding='utf-8')
        for preset in PRESETS + ['flat']:
            self.assertIn(f'.m-{preset}', css)
        test = (ROOT / 'examples' / 'matter' / 'materials.html').read_text(encoding='utf-8')
        for preset in PRESETS:
            self.assertIn(f"'{preset}'", test)
        for token in ('[data-relief="planar"]', '[data-relief="shallow"]', '--m-tint-strength: 1;', '[data-contrast="soft"]', '[data-contrast="balanced"]', '[data-contrast="sharp"]',
                      '@media (prefers-contrast: more)', '@media print',
                      '[data-matter-effects="opaque"] .m-liquid-glass::before'):
            self.assertIn(token, css)


if __name__ == '__main__':
    unittest.main()
