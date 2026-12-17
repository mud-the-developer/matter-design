import io
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from tests import geometry
from tools import build_figma as f
from tools import matter_svg as m


def decoded(js):
    """Read the generated scene in JavaScript, without emulating Figma."""
    js += '\nprocess.stdout.write(JSON.stringify(scene));'
    return json.loads(subprocess.run(['node', '-'], input=js, text=True, capture_output=True, check=True).stdout)


FIGMA_SCENES = {'merge': geometry.merge, 'ports': geometry.ports, 'enlarged': lambda: geometry.ports(True)}


def source_for_check(name, size=None):
    return FIGMA_SCENES[name]() if name in FIGMA_SCENES else f.make_source(name, size)


def walk(nodes):
    for node in nodes:
        yield node
        yield from walk(node.get('children', ()))


def layer_svg(scene):
    """Render only the packed layers, not source.svg. Clips and blur use SVG semantics here."""
    root = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(scene['width']), height=str(scene['height']))
    defs = ET.SubElement(root, 'defs')
    defs.extend(ET.fromstring(markup) for markup in scene['defs'].values())

    def emit(parent, spec):
        kind = spec['kind']
        if kind == 'group':
            el = ET.SubElement(parent, 'g')
            if 'mask' in spec:
                ident = f'clip-{len(defs)}'
                clip = ET.SubElement(defs, 'clipPath', id=ident)
                shape = ET.fromstring(spec['mask']['markup'])
                if shape.tag == 'g':  # A uniformly scaled swatch still has one compound path.
                    scaled_path = shape[0]
                    scaled_path.set('transform', shape.attrib['transform'])
                    shape = scaled_path
                shape.set('clip-rule', shape.get('fill-rule', 'nonzero'))
                clip.append(shape)
                el.set('clip-path', f'url(#{ident})')
            for child in spec['children']:
                emit(el, child)
        elif kind == 'vector':
            el = ET.fromstring(spec['markup'])
            if 'dash' in spec:
                el.set('stroke-dasharray', ' '.join(map(str, spec['dash'])))
            parent.append(el)
        elif kind == 'text':
            el = ET.SubElement(parent, 'text', x=str(spec['x']), y=str(spec['y']), fill=spec['fill'])
            for key, value in [('font-family', m.FONT), ('font-size', spec['size']),
                               ('font-weight', spec['weight']), ('text-anchor', spec['anchor'])]:
                el.set(key, str(value))
            el.text = spec['text']
        else:
            x, y, w, h = (spec[k] for k in ('x', 'y', 'w', 'h'))
            if kind == 'rect':
                attrs = {'x': x, 'y': y, 'width': w, 'height': h, 'rx': spec.get('radius', 0)}
            elif kind == 'ellipse':
                attrs = {'cx': x + w / 2, 'cy': y + h / 2, 'rx': w / 2, 'ry': h / 2}
            else:
                raise AssertionError(f'non-editable or unknown node {kind}')
            if 'stroke' in spec:
                attrs.update({'stroke': spec['stroke'], 'stroke-width': spec['sw']})
            el = ET.SubElement(parent, kind, {k: str(v) for k, v in attrs.items()}, fill=spec['fill'])
        if spec.get('blur'):
            ident = f'blur-{len(defs)}'
            blur = ET.SubElement(defs, 'filter', id=ident, x='-60%', y='-60%', width='220%', height='220%')
            ET.SubElement(blur, 'feGaussianBlur', stdDeviation=str(spec['blur']))
            el.set('filter', f'url(#{ident})')

    for node in scene['nodes']:
        emit(root, node)
    return ET.tostring(root, encoding='utf-8')


def render_png(svg, width):
    from PIL import Image
    data = subprocess.run(['rsvg-convert', '--width', str(width)], input=svg, capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(data)).convert('RGB')


def without_layers(svg, *names):
    root = ET.fromstring(svg)
    for parent in root.iter():
        for child in list(parent):
            if child.get('data-layer') in names:
                parent.remove(child)
    return ET.tostring(root)


def glass_probe(shape, trace='', tone='#BFC8CC', **optics):
    """Known geometry and a uniform substrate, with no shadows or scene decorations."""
    doc = m.Doc(400, 400, 'Glass probe', 'Registration on a solid substrate.')
    scene = m.backdrop(doc, under=f'<rect width="400" height="400" fill="{tone}"/>' + (
        f'<path data-layer="Probe Trace" d="{trace}" fill="none" stroke="#17252D" stroke-width="4"/>' if trace else ''))
    m.surface(doc, 'liquid-glass', shape, backdrop=scene, shadow=False, **optics)
    return doc.svg().encode()


def trace_images(svg, width, *layers):
    return tuple(render_png(source, width).convert('L') for source in (svg, without_layers(svg, *layers)))


class TraceCase(unittest.TestCase):
    def require_pillow(self):
        try:
            import PIL
        except ImportError:
            self.skipTest('needs Pillow')

    def trace_centre(self, images, along, expected, *, vertical=False, min_signal=30):
        inked, blank = images
        total = moment = 0
        for across in range(round(expected) - 11, round(expected) + 11):
            point = (across, along) if vertical else (along, across)
            signal = max(0, blank.getpixel(point) - inked.getpixel(point) - 3)
            total += signal
            moment += across * signal
        self.assertGreater(total, min_signal, ('missing or interrupted trace', along, expected, vertical))
        return moment / total + .5


class FigmaTests(TraceCase):
    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_study_has_a_clear_registered_centre_and_local_rim_polish(self):
        try:
            from PIL import ImageChops
        except ImportError:
            self.skipTest('needs Pillow')
        svg = m.finish_study().encode()
        finished = render_png(svg, 1600)
        plain = render_png(without_layers(svg, 'Lip Striae'), 1600)
        diff = ImageChops.difference(finished, plain).convert('L')
        box = diff.getbbox()
        self.assertIsNotNone(box)
        self.assertTrue(962 <= box[0] < box[2] <= 1318 and 350 <= box[1] < box[3] <= 670, box)
        self.assertGreater(sum(diff.histogram()[2:]), 20)
        self.assertIsNone(diff.crop((1020, 410, 1260, 612)).getbbox(), 'rim polish reached the clear centre')
        # This paired crop spans both substrates and the horizontal and oblique marks.
        bare = finished.crop((340, 410, 580, 612))
        covered = finished.crop((1020, 410, 1260, 612))
        self.assertEqual(covered.getpixel((28, 90)), (223, 230, 232))
        self.assertEqual(covered.getpixel((200, 90)), (48, 70, 82))
        self.assertLessEqual(max(hi for _, hi in ImageChops.difference(bare, covered).getextrema()), 1)
        # The y=598 rule just brushes both lower corner zones. In the original
        # study both ends lifted conspicuously; its nearly normal incidence should
        # leave it essentially aligned now.
        no_lines = render_png(without_layers(svg, 'Registration Halo', 'Registration Lines'), 1600)
        traces = finished.convert('L'), no_lines.convert('L')
        for cols in (range(958, 996), range(1284, 1322)):
            offsets = [self.trace_centre(traces, x, 598, min_signal=18) - self.trace_centre(traces, x - 680, 598)
                       for x in cols]
            self.assertLess(max(map(abs, offsets)), 1.1)
            self.assert_trace_continuous(offsets)

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_wider_sampling_softens_only_the_shoulder_of_the_same_trace(self):
        self.require_pillow()
        shape = m.Shape(40, 40, 320, 320, r=64)
        fine, broad = (render_png(glass_probe(shape, 'M0 200H400', trace_width=w), 400).convert('L')
                       for w in (3, 8))
        # A normal crossing isolates blur from displacement. Both faces must
        # preserve the clear centre; only the shoulder should soften the line.
        centre = (90, 190, 310, 210)
        self.assertEqual(fine.crop(centre), broad.crop(centre))

        def edge_contrast(image):
            return image.getpixel((54, 197)) - image.getpixel((54, 198))

        self.assertGreater(edge_contrast(fine), edge_contrast(broad))
        self.assertLess(broad.getpixel((54, 200)), broad.getpixel((54, 194)))

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_liquid_shoulder_does_not_form_a_thick_bright_bumper(self):
        try:
            from PIL import ImageChops
        except ImportError:
            self.skipTest('needs Pillow')
        shape = m.Shape(22, 40, 356, 320, r=76)
        source = glass_probe(shape, tone='#304652')
        image = render_png(source, 400).convert('L')
        base = image.getpixel((200, 200))
        # Straight midsections of all four shoulders, leaving curved glints free to
        # be brighter. An isolated hairline is fine; a four-pixel bright band isn't.
        for side, point in (
            ('top', lambda along, depth: (along, 40 + depth)),
            ('bottom', lambda along, depth: (along, 359 - depth)),
            ('left', lambda along, depth: (22 + depth, along)),
            ('right', lambda along, depth: (377 - depth, along)),
        ):
            with self.subTest(side=side):
                profile = [sum(image.getpixel(point(along, d)) - base for along in range(145, 255)) / 110
                           for d in range(29)]
                self.assertLess(max(min(profile[i:i + 4]) for i in range(len(profile) - 3)), 64, profile)
                self.assert_trace_continuous(profile[6:], step=11)
        # Replacing a clipped broad caustic with open glints must still keep
        # both highlights on their respective corner shoulders.
        peaks = []
        for layer, cx, cy, sign in (('Specular Glint', 98, 116, -1), ('Inner Caustic', 302, 284, 1)):
            plain = render_png(without_layers(source, layer), 400).convert('L')
            diff = ImageChops.difference(image, plain)
            box = diff.getbbox()
            self.assertIsNotNone(box, layer)
            x0, y0, x1, y1 = box
            peaks.append(diff.getextrema()[1])
            for y in range(y0, y1):
                for x in range(x0, x1):
                    if diff.getpixel((x, y)):
                        dx, dy = x + .5 - cx, y + .5 - cy
                        self.assertGreater(min(sign * dx, sign * dy), -2, layer)
                        self.assertTrue(45 < math.hypot(dx, dy) < 78, (layer, x, y))
        self.assertGreater(peaks[0], peaks[1], 'the far return must be quieter than the lit glint')

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_satin_brushing_is_visible_but_subordinate_and_fades_with_scale(self):
        try:
            from PIL import ImageChops, ImageStat
        except ImportError:
            self.skipTest('needs Pillow')

        def signals(face, divisor):
            svg = f.make_source('satin-metal', face).encode()
            plain = without_layers(svg, 'Directional Brushing')
            unlit = without_layers(plain, 'Directional Sweep')
            w, h = face
            pad = max(16, math.ceil(min(face) * .45))
            width = w + 2 * pad
            out_width = width // divisor
            # Normalize over the same interior region in each render, away from the rim.
            box = tuple(round(v * out_width / width) for v in
                        (pad + .15 * w, pad + .15 * h, pad + .85 * w, pad + .85 * h))
            fine, clean, flat = (render_png(source, out_width).convert('L').crop(box)
                                 for source in (svg, plain, unlit))
            return tuple(ImageStat.Stat(ImageChops.difference(a, b)).rms[0]
                         for a, b in ((fine, clean), (clean, flat)))

        brushing, reflection = signals((364, 320), 1)
        self.assertGreater(brushing, .18, 'the native brush strokes should still catch light at full size')
        self.assertLess(brushing, reflection * .5)
        reduced, broad = signals((364, 320), 3)
        self.assertLess(reduced, brushing * .8)
        self.assertGreater(broad, reflection * .8)
        tiny, broad = signals((44, 44), 1)
        self.assertEqual(tiny, 0)
        self.assertGreater(broad, 1.5, 'small Satin retains its broad material reflection')

    def assert_trace_continuous(self, offsets, step=1):
        self.assertLessEqual(max(abs(a - b) for a, b in zip(offsets, offsets[1:])), step, offsets)

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_liquid_crossings_bend_without_a_step_or_a_swollen_return(self):
        self.require_pillow()
        # Cross the left shoulder, then skim the top. Track both the centre of
        # the ink and its width at half contrast, not just the biggest offset.
        for shape, intercept, slope, columns in (
                (m.Shape(40, 40, 320, 320, r=110), 260, .65, range(35, 75)),
                (m.Shape(40, 90, 320, 220, r=60), 132, .2, range(85, 230))):
            with self.subTest(slope=slope):
                path = f'M0 {intercept}L400 {intercept - 400 * slope}'
                images = trace_images(glass_probe(shape, path, trace_width=4), 400, 'Probe Trace')
                offsets = []
                for x in columns:
                    y = intercept - slope * (x + .5)
                    offsets.append(self.trace_centre(images, x, y) - y)
                    ink, blank = images
                    signal = [blank.getpixel((x, j)) - ink.getpixel((x, j))
                              for j in range(round(y) - 11, round(y) + 11)]
                    half = max(signal) / 2
                    span = [j for j, value in enumerate(signal) if value >= half]
                    self.assertLessEqual(span[-1] - span[0] + 1, 8 * math.hypot(1, slope), x)
                self.assert_trace_continuous(offsets, step=.55)
                self.assertGreater(max(map(abs, offsets)), 1)
                self.assertLess(max(map(abs, offsets)), 3.5)
                for offset in (offsets[0], offsets[-1]):
                    self.assertAlmostEqual(offset, 0, delta=.35)

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_ribbon_lines_leave_the_upper_corner_without_a_hook(self):
        self.require_pillow()
        svg = m.glass_registration().encode()
        finished = render_png(svg, 840).convert('L')
        for layer, y0 in (('Inlay', 100), ('Hairline', 107)):
            with self.subTest(layer=layer):
                # Light ink on blue: removing just this stroke isolates its
                # visible centre, including attenuation by the final contour.
                images = render_png(without_layers(svg, layer), 840).convert('L'), finished
                centres = [self.trace_centre(images, x, y0 - .24 * (x - 575)) for x in range(575, 621)]
                slopes = [b - a for a, b in zip(centres, centres[1:])]
                self.assert_trace_continuous(slopes, step=.38)
                self.assertTrue(all(b < a for a, b in zip(centres, centres[4:])), 'line reversed at the exit')

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_normal_horizontal_and_vertical_crossings_stay_aligned(self):
        self.require_pillow()
        for w, h, r in ((320, 160, 36), (96, 320, 48), (44, 44, 12)):
            with self.subTest(face=(w, h)):
                x, y = 200 - w // 2, 200 - h // 2
                svg = glass_probe(m.Shape(x, y, w, h, r), 'M0 200H400M200 0V400')
                images = trace_images(svg, 400, 'Probe Trace')
                depth = math.ceil(min(w, h) * .2)
                for start, end, vertical in ((x, x + w, False), (y, y + h, True)):
                    for along in (*range(start - 3, start + depth), *range(end - depth, end + 3)):
                        measured = self.trace_centre(images, along, 200, vertical=vertical)
                        self.assertAlmostEqual(measured, 200, delta=.55, msg=(along, vertical))

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_sloping_face_keeps_a_perpendicular_ray_straight_away_from_its_centre(self):
        self.require_pillow()
        # The northwest face has slope -3/5. A centre-based scale pulls this
        # off-axis ray sideways even though it meets the surface normally.
        shape = m.Shape(20, 92, 360, 216, r=38, axo=True)
        images = trace_images(glass_probe(shape, 'M30 30L210 330'), 400, 'Probe Trace')
        for y in range(138, 174):
            expected = 30 + .6 * (y + .5 - 30)
            self.assertAlmostEqual(self.trace_centre(images, y, expected, vertical=True), expected, delta=.55)

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_variant_contours_keep_an_oblique_trace_inside_a_bounded_shoulder(self):
        self.require_pillow()
        for shape, tone in ((m.Shape(40, 120, 320, 160, r=36), '#304652'),
                            (m.Shape(60, 127, 280, 146, axo=True), '#BFC8CC'),
                            (m.Shape(60, 127, 280, 146, blob=.2), '#BFC8CC'),
                            (m.Shape(178, 178, 44, 44, r=12), '#BFC8CC')):
            with self.subTest(shape=vars(shape)):
                svg = glass_probe(shape, 'M0 278L400 124', tone)
                images = trace_images(svg, 400, 'Probe Trace')
                cols = range(shape.x - 2, shape.x + shape.w + 2)
                expected = [278 - .385 * (x + .5) for x in cols]
                shifts = [self.trace_centre(images, x, y) - y for x, y in zip(cols, expected)]
                self.assert_trace_continuous(shifts)
                for offset in (*shifts[:2], shifts[200 - cols.start], *shifts[-2:]):
                    self.assertAlmostEqual(offset, 0, delta=.4)
                peak = max(map(abs, shifts))
                if shape.s < 48:
                    self.assertLess(peak, .75)
                else:
                    self.assertGreater(peak, .3)
                    self.assertLess(peak, shape.s * .045 + .5)

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_material_board_diagonal_departs_in_opposite_directions_at_the_two_edges(self):
        self.require_pillow()
        images = trace_images(m.materials().encode(), 1536, 'Backdrop Trace')
        cols = range(1064, 1272)
        expected = [842 - (74.5 / 242) * (x + .5 - 1038) for x in cols]
        offsets = [self.trace_centre(images, x, y) - y for x, y in zip(cols, expected)]
        left, right = (max(side, key=abs) for side in (offsets[:23], offsets[-23:]))
        self.assertLess(left * right, 0, (left, right))
        self.assertGreater(min(abs(left), abs(right)), .35)
        self.assertLess(max(map(abs, offsets)), 4.5)
        self.assertLess(max(map(abs, offsets[25:-25])), .35, 'the central length must be undisturbed')
        self.assert_trace_continuous(offsets)

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_study_corner_crossing_shows_a_local_departure_from_its_bare_control(self):
        self.require_pillow()
        svg = m.finish_study().encode()
        root = ET.fromstring(svg)
        glass = root.find('.//*[@data-layer="Glass Registration"]')
        corner = glass.find('.//*[@data-layer="Corner Crossing"]')
        x0, y0, x1, y1 = map(float, re.findall(r'-?\d+(?:\.\d+)?', corner.attrib['d']))
        images = trace_images(svg, 1600, 'Corner Crossing')
        offsets = []
        shoulder, outside, core = [], [], []
        for y in range(math.ceil(y0) + 4, math.floor(y1) - 4):
            x = x0 + (y + .5 - y0) * (x1 - x0) / (y1 - y0)
            # Along the round corner the nearest point is its centre; past the
            # corner's bottom pivot the same trace continues into the clear face.
            radial = math.hypot(max(1038 - x, 0), max(426 - y - .5, 0))
            rendered = self.trace_centre(images, y, x, vertical=True)
            bare = self.trace_centre(images, y, x - 680, vertical=True)
            offset = rendered - (bare + 680)
            offsets.append(offset)
            if 4 <= 76 - radial <= 27:
                shoulder.append(offset)
            if radial > 80:
                outside.append(offset)
            if radial < 42:
                core.append(offset)
        self.assertLess(min(shoulder), -.65, 'oblique incidence on the round corner must be visibly refracted')
        self.assertLess(max(map(abs, outside)), .4)
        self.assertLess(max(map(abs, core)), .4)
        self.assertLess(max(map(abs, offsets)), 7)
        self.assert_trace_continuous(offsets)

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_three_strokes_remain_in_order_and_continuous_through_a_turn(self):
        self.require_pillow()
        images = trace_images(geometry.stripes().encode(), 720, 'Backdrop Trace')
        for ray in (180, 270, 360):
            with self.subTest(ray=ray):
                offsets = []
                for x in range(309, 415):
                    # Each mark changes slope in the middle of the pane.
                    y = ray + max(0, x + .5 - 362) * (270 - ray) / (1100 - 362)
                    offsets.append(self.trace_centre(images, x, y) - y)
                self.assertLess(max(map(abs, offsets)), 1.35)
                self.assertLess(max(map(abs, offsets[20:-20])), .35)
                self.assert_trace_continuous(offsets, step=.9)

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_liquid_without_a_backdrop_has_an_opaque_fallback(self):
        try:
            import PIL
        except ImportError:
            self.skipTest('needs Pillow')
        centres = []
        for background in ('#112233', '#EEDDBB'):
            doc = m.Doc(120, 80, 'Empty lens', 'No scene to sample.')
            doc.add(f'<rect width="120" height="80" fill="{background}"/>')
            m.surface(doc, 'liquid-glass', m.Shape(10, 10, 100, 60))
            centres.append(render_png(doc.svg().encode(), 120).getpixel((60, 40)))
        self.assertEqual(*centres)
        self.assertGreater(min(centres[0]), 220)

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_liquid_chrome_has_a_local_dark_return_not_a_mirror_band(self):
        self.require_pillow()
        from PIL import Image, ImageDraw
        # Sample only the face: neither the outline nor the shadow is a reflection.
        mask = Image.new('L', (240, 240))
        ImageDraw.Draw(mask).ellipse((24, 24, 215, 215), fill=255)
        lows = {}
        for preset in ('soft-polished-metal', 'liquid-chrome', 'mirror-chrome'):
            doc = m.Doc(240, 240, 'Metal', 'Same disc and light.', background='studio', tint_strength=0)
            m.backdrop(doc)
            m.surface(doc, preset, m.Shape(20, 20, 200, 200, r=100))
            hist = render_png(doc.svg().encode(), 240).convert('L').histogram(mask)
            lows[preset] = next(i for i, count in enumerate(hist) if count)
            if preset == 'liquid-chrome':
                self.assertLess(4 * sum(hist[:128]), sum(hist))
        self.assertLess(lows['liquid-chrome'], lows['soft-polished-metal'])
        self.assertGreaterEqual(lows['liquid-chrome'] - lows['mirror-chrome'], 20)

    @unittest.skipUnless(shutil.which('rsvg-convert') and shutil.which('node'), 'needs librsvg and Node.js')
    def test_elliptical_ends_are_not_rounded_to_a_single_native_radius(self):
        self.require_pillow()
        doc = m.Doc(320, 200, 'Ends', 'Low and tall openings.', background='studio')
        m.backdrop(doc)
        for index, attr in enumerate(('rx="60"', 'rx="60" ry="60"', 'rx="12"', 'rx="17" ry="0"')):
            doc.add(f'<rect x="12" y="{10+46*index}" width="190" height="36" {attr} fill="#123456"/>')
        doc.add('<rect x="235" y="10" width="36" height="174" ry="68" fill="#123456"/>')
        for scale in (1, 2):
            svg = doc.svg().replace('width="320" height="200"', f'width="{320*scale}" height="{200*scale}"', 1)
            scene = decoded(f._scene_js(f.compile_scene(svg)))
            self.assertEqual(scene['nodes'][3]['radius'], 12 * scale)
            original = render_png(svg.encode(), 320 * scale)
            restored = render_png(layer_svg(scene), 320 * scale)
            self.assertEqual(original.tobytes(), restored.tobytes())

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_custom_glass_keeps_the_diagonal_aligned_at_outer_and_inner_edges(self):
        self.require_pillow()
        svg = glass_probe(m.Shape(36, 44, 328, 312), trace='M0 100L400 300',
                          outline='M36 44H364V356H36ZM150 120H250V280H150Z', feature_width=76)
        images = trace_images(svg, 400, 'Probe Trace')
        for x in (39, 146, 253, 360):
            y = 100 + (x + .5) / 2
            self.assertAlmostEqual(self.trace_centre(images, x, y), y, delta=.5)

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_project_cutouts_survive_material_layers_and_packed_masks(self):
        self.require_pillow()
        # Same winding: a nonzero fill in any paint pass would close the window.
        path = 'M30 12H172V44H136a16 16 0 0 0 0 32H172V108H12V30ZM40 30H96V90H40Z'
        for material in ('flat', *f.PRESETS):
            with self.subTest(material=material):
                doc = m.Doc(184, 120, 'Cut face', 'Open right slot, closed left window.')
                scene = m.backdrop(doc, under='<rect width="184" height="120" fill="#113351"/>')
                m.surface(doc, material, m.Shape(12, 12, 160, 96), outline=path, feature_width=28,
                          backdrop=scene, tint='#ABCDEF', shadow=False)
                svg = doc.svg()
                base = ET.fromstring(svg).find('.//*[@data-silhouette]')
                self.assertEqual(base.get('d'), path)
                packed = decoded(f._scene_js(f.compile_scene(svg)))
                for data in (svg.encode(), layer_svg(packed)):
                    image = render_png(data, 184)
                    for point in ((68, 60), (146, 60), (16, 16)):
                        self.assertEqual(image.getpixel(point), (17, 51, 81))
                    if material != 'liquid-glass':
                        self.assertNotEqual(image.getpixel((28, 60)), (17, 51, 81))
                    else:
                        self.assertEqual(image.getpixel((28, 60)), (17, 51, 81))
                        self.assertNotEqual(image.getpixel((40, 60)), (17, 51, 81))

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_shadow_under_an_aperture_does_not_fill_the_opening(self):
        self.require_pillow()
        doc = m.Doc(220, 160, 'Frame', 'A face with a clear aperture.')
        m.backdrop(doc, under='<rect width="220" height="160" fill="#FFFFFF"/>')
        m.surface(doc, 'matte-ceramic', m.Shape(20, 20, 180, 120),
                  outline='M20 20H200V140H20ZM50 44H170V116H50Z', feature_width=30)
        for data in (doc.svg().encode(), layer_svg(f.compile_scene(doc.svg()))):
            image = render_png(data, 220)
            self.assertEqual(image.getpixel((110, 80)), (255, 255, 255))
            self.assertLess(image.getpixel((110, 45))[0], 255)

    def test_project_layer_names_are_not_interpreted_as_stock_anatomy(self):
        doc = m.Doc(100, 100, 'Aperture response', 'An independent mark in each group.')
        m.backdrop(doc)
        for ident in ('surface-hero', 'hero-ink', 'chart'):
            doc.add(f'<g id="{ident}"><circle data-layer="Datum" cx="50" cy="50" r="8" fill="#091522"/></g>')
        groups = f.compile_scene(doc.svg())['nodes'][1:]
        self.assertEqual([(g['name'], g['children'][0]['name']) for g in groups],
                         [('surface-hero', 'Datum'), ('hero-ink', 'Datum'), ('chart', 'Datum')])
        for name in FIGMA_SCENES:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'unknown Matter Design scene'):
                f.make_source(name)

    def test_scale_study_has_editable_dimensions_and_reflections(self):
        source = m.scale_study()
        scene = f.compile_scene(source)
        nodes = list(walk(scene['nodes']))
        labels = {n['text']: n for n in nodes if n['kind'] == 'text'}
        self.assertEqual(set(labels), {e.text for e in ET.fromstring(source).iter(f.SVG + 'text')})
        rules = [n for n in nodes if n['name'] == 'Measure']
        self.assertEqual([(n['kind'], n['w']) for n in rules], [('rect', 200), ('rect', 44), ('rect', 28)])
        for rule in rules:
            label = labels[f"{rule['w']:g} px"]
            self.assertEqual((label['size'], label['weight']), (22, 600))
        named = {n['name']: n for n in reversed(nodes)}
        ticks = ET.fromstring(named['Ticks']['markup'])
        self.assertEqual((ticks.get('d').count('M'), ticks.get('stroke-linecap')), (2, 'round'))
        horizon = ET.fromstring(named['Specular Horizon']['markup'])
        self.assertIn('C', horizon.get('d'))
        self.assertIn(horizon.get('stroke')[5:-1], scene['defs'])
        self.assertIn('mask', named['Studio Reflection'])
        self.assertGreater(named['Reflection']['blur'], 0)

    def test_native_chart_marks_keep_stroke_and_centres(self):
        doc = m.Doc(240, 100, 'Range', 'End points and interval.')
        m.backdrop(doc)
        doc.add(f'<rect x="25" y="45" width="190" height="10" fill="{m.ACCENT}" '
                f'stroke="{m.ACCENT_INK}" stroke-width="1.5"/>',
                *(f'<circle cx="{x}" cy="50" r="8" fill="{m.INK}"/>' for x in (25, 215)))
        marks = f.compile_scene(doc.svg())['nodes'][1:]
        bar, *dots = marks
        self.assertEqual((bar['kind'], bar['sw'], bar['stroke']), ('rect', 1.5, m.ACCENT_INK))
        self.assertEqual([(n['kind'], n['x'] + n['w']/2, n['y'] + n['h']/2) for n in dots],
                         [('ellipse', 25, 50), ('ellipse', 215, 50)])

    def test_glass_refraction_is_confined_to_a_hollow_lip(self):
        for size in ((320, 160), (96, 320), (28, 44), (1, 72)):
            with self.subTest(size=size):
                svg = f.make_source('liquid-glass', size)
                scene = f.compile_scene(svg)
                groups = {n['name']: n for n in walk(scene['nodes']) if n['kind'] == 'group' and 'mask' in n}
                root = ET.fromstring(svg)
                clips = {el.attrib['id']: el[0].attrib['d'] for el in root.iter(f.SVG + 'clipPath')}
                rings = [el for el in root.iter(f.SVG + 'g')
                         if el.get('data-layer', '').startswith('Refracted Lip')]
                if min(size) >= 48:
                    self.assertTrue(rings)
                for ring in rings:
                    group = groups[ring.attrib['data-layer']]
                    clip = ET.fromstring(group['mask']['markup'])
                    path = next(clip.iter('path'))
                    self.assertEqual(path.get('fill-rule'), 'evenodd')
                    self.assertGreaterEqual(path.get('d').count('M'), 2)
                    self.assertEqual(path.get('d'), clips[ring.attrib['clip-path'][5:-1]])
                self.assertIn('Clear Face', groups)
                self.assertIn('Aligned Backdrop Sample', {n['name'] for n in walk(groups['Clear Face']['children'])})
                self.assertGreater(scene['width'], size[0])
                self.assertEqual(scene['width'] - size[0], scene['height'] - size[1])
        for bad in ((0, 1), (1, -2)):
            with self.assertRaises(ValueError):
                f.make_source('liquid-glass', bad)
        for reference in f.REFERENCES:
            with self.subTest(reference=reference), self.assertRaisesRegex(ValueError, 'single material preset'):
                f.make_source(reference, (320, 160))

    def test_diagram_arrows_remain_directed_editable_and_distinct(self):
        source = geometry.merge()
        scene = f.compile_scene(source)
        paths = {node['name']: node['children'] for node in walk(scene['nodes']) if node['name'].startswith('edge-')}
        self.assertEqual(set(paths), {'edge-a-c', 'edge-b-c', 'edge-d-c'})
        for key, (stem, head) in paths.items():
            self.assertEqual('dash' in stem, key == 'edge-d-c')
            self.assertEqual(ET.fromstring(head['markup']).get('fill'), m.INK)
            self.assertNotIn('dash', head)
        stem, head = paths['edge-d-c']
        self.assertEqual(stem['dash'], [7, 5])
        # The return points left into C, not right into D.
        self.assertIn('L519.5 220L', ET.fromstring(head['markup']).get('d'))
        for old, new in [('M0 0 10 5 0 10Z', 'M0 0H10Z'), ('stroke-dasharray="7 5"', 'stroke-dasharray="7 -5"'),
                         ('id="edge-d-c"', ''), ('id="edge-d-c" d=', 'id="edge-d-c" data-d='),
                         ('H520', 'Q540 230 520 220')]:
            with self.subTest(change=new), self.assertRaises(ValueError):
                f.compile_scene(source.replace(old, new))
        root = ET.fromstring(source)
        del root.find('./*[@marker-end]').attrib['stroke-width']
        with self.assertRaisesRegex(ValueError, 'marked Matter path group'):
            f.compile_scene(ET.tostring(root, encoding='unicode'))

    def test_irregular_contours_fit_the_connector_without_losing_samples(self):
        for options in ({'blob': .2}, {'axo': True}):
            with self.subTest(options=options):
                svg = glass_probe(m.Shape(60, 127, 280, 146, **options), 'M0 278L400 124')
                scene = f.compile_scene(svg.decode())
                body, _ = f._payloads(scene, f.RUNTIME.read_text())
                self.assertLessEqual(len(body.encode('utf-16-le')) // 2, f.CONNECTOR_CODE_BUDGET)
                self.assertFalse(scene.get('omissions'))
                self.assertIn('Local Normal', {n['name'] for n in walk(scene['nodes'])})

    def test_references_and_presets_fit_connector_with_native_layers(self):
        runtime = f.RUNTIME.read_text()
        for name in (*f.REFERENCES, *f.PRESETS, *FIGMA_SCENES):
            with self.subTest(name=name):
                scene = f.compile_scene(source_for_check(name))
                body, _ = f._payloads(scene, runtime)
                self.assertLessEqual(len(body.encode('utf-16-le')) // 2, 49_000)
                self.assertLessEqual(len(json.dumps({'code': body}).encode()), 96 * 1024)
                self.assertFalse(scene.get('omissions'))
                kinds = {n['kind'] for n in walk(scene['nodes'])}
                self.assertLessEqual(kinds, {'group', 'vector', 'rect', 'ellipse', 'text'})
                if name == 'materials':
                    names = [n['name'] for n in walk(scene['nodes'])]
                    for preset in f.PRESETS:
                        self.assertEqual(names.count(preset.replace('-', ' ').title()), 3)
                if name == 'finish-study':
                    nodes = list(walk(scene['nodes']))
                    self.assertEqual(scene['width'] * 9, scene['height'] * 16)
                    self.assertNotIn('swatch', scene)
                    source = ET.fromstring(f.make_source(name))
                    self.assertEqual([n['text'] for n in nodes if n['kind'] == 'text'],
                                     [e.text for e in source.iter(f.SVG + 'text')])
                    self.assertEqual(scene['name'], 'Liquid Glass: at the edge')
                    names = {n['name'] for n in nodes}
                    self.assertTrue({'Bare Registration', 'Glass Registration', 'Lip Striae', 'Corner Crossing'} <= names)
                    self.assertTrue({'Satin Metal', 'Directional Brushing'}.isdisjoint(names))

    def test_satin_brushing_is_compound_native_geometry_and_absent_on_small_faces(self):
        for width, height in ((44, 96), (96, 47), (48, 96), (320, 160)):
            with self.subTest(size=(width, height)):
                scene = f.compile_scene(f.make_source('satin-metal', (width, height)))
                groups = [n for n in walk(scene['nodes']) if n['name'] == 'Directional Brushing']
                if min(width, height) < 48:
                    self.assertFalse(groups)
                    continue
                grain, = groups
                self.assertIn('mask', grain)
                self.assertEqual([n['name'] for n in grain['children']], ['Grain Light', 'Grain Shade'])
                for stroke in grain['children']:
                    self.assertEqual(stroke['kind'], 'vector')
                    path = ET.fromstring(stroke['markup'])
                    self.assertGreater(path.attrib['d'].count('M'), 1)
                    self.assertEqual(path.attrib['fill'], 'none')
                    gradient = path.attrib['stroke'].removeprefix('url(#').removesuffix(')')
                    self.assertIn(gradient, scene['defs'])

    def test_independent_marks_keep_their_gradient_and_solid_fill(self):
        doc = m.Doc(200, 150, 'Marks', 'One gradient and one solid mark.')
        m.backdrop(doc)
        m.pip(doc, 'matte', 55, 60, 14)
        doc.add('<circle cx="120" cy="75" r="12" fill="#1B1F24"/>')
        svg = doc.svg()
        indicator = ET.fromstring(svg).find('.//*[@data-pip]/{*}rect')
        scene = f.compile_scene(svg)
        nodes = list(walk(scene['nodes']))
        painted = [ET.fromstring(n['markup']) for n in nodes if n['kind'] == 'vector']
        self.assertTrue(any(e.tag == 'rect' and e.attrib == indicator.attrib for e in painted))
        self.assertIn(indicator.attrib['fill'][5:-1], scene['defs'])
        self.assertTrue(any(n['kind'] == 'ellipse' and n['fill'] == '#1B1F24' for n in nodes))

    @unittest.skipUnless(shutil.which('node'), 'needs Node.js')
    def test_write_packages_trusted_document_with_named_clean_geometry(self):
        doc = m.Doc(120, 80, 'Registration coupon', 'A complete custom Matter document.')
        g = doc.field(22, 38, 18, 14, 11, '#112233', .5)
        m.backdrop(doc, traces='M0 40H120', under=(
            f'<rect data-layer="Color field" x="0" y="0" width="60" height="80" fill="url(#{g})"/>'
            '<g data-layer="Registration"><path data-layer="Axis" d="M60 0V80" stroke="#445566"/>'
            '<circle data-layer="Marker" cx="60" cy="40" r="2" fill="#112233"/></g>'))
        doc.add('<use data-layer="Shifted sample" href="#scene" transform="translate(2 3)"/>', m.text(4, 18, 'Label', 16))
        svg = doc.svg()
        with TemporaryDirectory() as directory:
            f.write_figma(svg, directory)
            output = Path(directory)
            self.assertEqual((output / 'source.svg').read_text(encoding='utf-8'), svg)
            connector = (output / 'use-figma.js').read_text(encoding='utf-8')
            scene = decoded(connector.removesuffix('return await buildMatter(scene);\n'))
            self.assertTrue((output / 'code.js').is_file())
        clean, sample, label = scene['nodes']
        self.assertEqual([n['name'] for n in clean['children']],
                         ['Atmosphere', 'Color field', 'Registration', 'Backdrop Trace'])
        self.assertEqual([(n['name'], n['kind']) for n in clean['children'][2]['children']],
                         [('Axis', 'vector'), ('Marker', 'ellipse')])
        self.assertEqual((label['kind'], label['text']), ('text', 'Label'))
        self.assertEqual((sample['name'], sample['kind']), ('Shifted sample', 'vector'))
        self.assertEqual(ET.fromstring(sample['markup']).get('transform'), 'translate(2 3)')
        self.assertIn(g, sample['refs'])
        self.assertIn('rotate(11)', ET.fromstring(scene['defs'][g]).attrib['gradientTransform'])

    def test_rejects_visual_attributes_the_compiler_cannot_represent(self):
        for target, attr, element in [
            ('g', 'transform', '<g transform="translate(5 6)"><rect width="10" height="10" fill="#112233"/></g>'),
            ('g', 'fill', '<g fill="#112233"><rect width="10" height="10"/></g>'),
            ('g', 'opacity', '<g opacity=".5"><rect width="10" height="10"/></g>'),
            ('use', 'x', '<use href="#scene" x="10"/>'),
            ('use', 'opacity', '<use href="#scene" opacity=".5"/>'),
            ('rect', 'style', '<rect width="10" height="10" style="fill:#112233"/>'),
            ('path', 'stroke-dasharray', '<path d="M0 0H10" stroke="#112233" stroke-dasharray="2 1"/>'),
            ('linearGradient', 'spreadMethod', '<linearGradient id="d100" spreadMethod="reflect"/>'),
            ('linearGradient', 'r', '<linearGradient id="d100" r=".5"/>'),
            ('stop', 'transform', '<linearGradient id="d100"><stop offset="0" stop-color="#112233" '
                                  'transform="translate(1 0)"/></linearGradient>'),
            ('path', 'transform', '<clipPath id="d100"><path d="M0 0H10V10H0Z" clip-rule="evenodd" '
                                  'transform="translate(1 0)"/></clipPath>'),
        ]:
            with self.subTest(target=target, attribute=attr):
                doc = m.Doc(80, 60, 'Attributes', 'Reject omitted visual attributes.')
                m.backdrop(doc)
                if element.startswith(('<linearGradient', '<clipPath')):
                    doc.defs.append(element)
                else:
                    doc.add(element)
                with self.assertRaisesRegex(ValueError, rf'attributes on {target}: {attr}\b'):
                    f.compile_scene(doc.svg())

    @unittest.skipUnless(shutil.which('node'), 'needs Node.js')
    def test_compressed_references_preserve_every_layer_and_reject_truncated_input(self):
        for name in ('materials', 'finish-study'):
            with self.subTest(name=name):
                scene = f.compile_scene(f.make_source(name))
                self.assertEqual(decoded(f._scene_js(scene, 0)), scene)
        # The escape marker can also appear in actual copy; the repeating string overlaps its source run.
        copy = {'text': '~~~ 28 px · µs 𝛼 ' + 'z' * 8500}
        self.assertEqual(decoded(f._scene_js(copy, 0)), copy)
        decoder = f.RUNTIME.with_name('figma-unpack.js').read_text()
        for broken in ('~AAAAA', '~AA', '~AB!AA', '{}'):
            with self.subTest(broken=broken), self.assertRaises(subprocess.CalledProcessError):
                decoded(decoder + f'\nconst scene = unpackMatterData({json.dumps(broken)}, 5);')

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'needs librsvg')
    def test_evenodd_native_mask_preserves_a_hole_and_absolute_placement(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('needs Pillow')
        doc = m.Doc(80, 60, 'Mask registration', 'A clipped mark with a hollow center.')
        clip = doc.clip('M10 10H70V50H10ZM25 20H55V40H25Z')
        doc.add('<rect width="80" height="60" fill="#FFFFFF"/>',
                f'<g clip-path="url(#{clip})"><rect width="80" height="60" fill="#113355"/></g>')
        svg = doc.svg()
        source, packed = (render_png(image, 80) for image in (svg.encode(), layer_svg(f.compile_scene(svg))))
        for point, expected in (((5, 30), (255, 255, 255)), ((40, 30), (255, 255, 255)),
                                ((15, 30), (17, 51, 85)), ((40, 45), (17, 51, 85))):
            self.assertEqual((source.getpixel(point), packed.getpixel(point)), (expected, expected))

    @unittest.skipUnless(shutil.which('node') and shutil.which('rsvg-convert'), 'needs Node.js and librsvg')
    def test_packed_layers_retain_visible_material_and_editorial_detail(self):
        try:
            from PIL import ImageChops, ImageStat
        except ImportError:
            self.skipTest('needs Pillow')
        # A flattened hero, shifted clipping mask or missing transmitted trace must not pass a whole-page average.
        for name, size, width, detail in [('scale-study', None, 960, (104, 174, 312, 382)),
                                          ('glass-registration', None, 840, (202, 58, 638, 362)),
                                          ('merge', None, 900, (508, 212, 753, 231)),
                                          ('ports', None, 1200, (584, 84, 700, 178)),
                                          ('enlarged', None, 1200, (544, 44, 708, 178)),
                                          ('liquid-chrome', (440, 440), 836, (198, 198, 638, 638)),
                                          ('liquid-glass', (320, 160), 464, None),
                                          ('frosted-glass', (160, 96), 248, None),
                                          ('satin-metal', (320, 160), 464, None),
                                          ('studio', None, 1600, (890, 100, 1250, 670)),
                                          ('finish-study', None, 1600, (962, 350, 1318, 670))]:
            with self.subTest(name=name):
                source = source_for_check(name, size)
                src = render_png(source.encode(), width)
                layers = render_png(layer_svg(decoded(f._scene_js(f.compile_scene(source)))), width)
                self.assertEqual(src.size, layers.size)
                diff = ImageChops.difference(src, layers)
                self.assertLess(max(ImageStat.Stat(diff.crop(detail) if detail else diff).rms), 2.5)


if __name__ == '__main__':
    unittest.main()
