#!/usr/bin/env python3
"""Build editable Figma handoffs from trusted Matter Design SVG scenes."""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from xml.sax.saxutils import quoteattr

if __package__:
    from . import matter_svg as matter
else:
    import matter_svg as matter


PRESETS = tuple(material for family in matter.FAMILIES.values() for material in family)
REFERENCES = {'materials': matter.materials, 'finish-study': matter.finish_study, 'studio': matter.studio,
              'glass-registration': matter.glass_registration, 'scale-study': matter.scale_study}
RUNTIME = Path(__file__).resolve().parent.parent / 'assets' / 'figma-runtime.js'
CONNECTOR_BUDGET = 96 * 1024  # Leave at least 4 KiB for connector metadata beyond the code envelope.
CONNECTOR_CODE_BUDGET = 49_000  # The live connector caps `code` at 50,000 UTF-16 units.
SVG = '{http://www.w3.org/2000/svg}'
XLINK_HREF = '{http://www.w3.org/1999/xlink}href'
LOCAL_URL = re.compile(r'url\(#([\w-]+)\)')
SOLID = re.compile(r'#[0-9a-fA-F]{6}')
PATH_ATTR = re.compile(r'\bd="([^"]+)"')
CONTOURS = re.compile(r'(?<=Z)(?=M)')


def _display(name):
    return name.replace('-', ' ').title()


def make_source(name, size=None):
    """Return a material study or a padded swatch with the requested face size."""
    if name in REFERENCES:
        if size is not None:
            raise ValueError('--size is only valid for a single material preset')
        return REFERENCES[name]()
    if name not in PRESETS:
        raise ValueError(f'unknown Matter Design scene: {name}')

    w, h = (200, 200) if size is None else size
    if not all(math.isfinite(side) and side > 0 for side in (w, h)):
        raise ValueError('swatch width and height must be positive finite pixels')
    w, h = (int(side) if side == int(side) else side for side in (w, h))
    s = min(w, h)
    pad = max(16, math.ceil(s * .45))  # Clay's downward offset plus about five source blur sigmas.
    width, height = w + 2 * pad, h + 2 * pad
    # Run micro-swatches in a larger viewBox so fixed rim and chamfer insets
    # do not invert. The shorter model side stays below the fine-texture thresholds.
    scale = max(1, math.ceil(12 / s))
    p, face_w, face_h = pad * scale, w * scale, h * scale
    doc = matter.Doc(width * scale, height * scale, f'Matter Design: {_display(name)}',
                     f'{_display(name)} on a {w} × {h} px face in the neutral haze studio.')
    traces = ''
    if name in ('frosted-glass', 'liquid-glass'):
        lead = min(p / 2, face_w * .15)
        traces = (f'M{matter.f(p - lead)} {matter.f(p + face_h * .75)}'
                  f'L{matter.f(p + face_w + lead)} {matter.f(p + face_h * .3775)}')
    clean = matter.backdrop(doc, traces, ident='clean-backdrop')
    matter.surface(doc, name, matter.Shape(p, p, face_w, face_h), backdrop=clean, specimen=True)
    return doc.svg().replace(f'width="{doc.w}" height="{doc.h}"', f'width="{width}" height="{height}"', 1)


GEOMETRY = {
    'path': {'d'},
    'rect': {'x', 'y', 'width', 'height', 'rx', 'ry'},
    'circle': {'cx', 'cy', 'r'},
    'ellipse': {'cx', 'cy', 'rx', 'ry'},
}
PAINT = {'fill', 'fill-rule', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-opacity',
         'stroke-linecap', 'stroke-linejoin', 'opacity', 'transform'}
GRADIENT = {
    'linearGradient': {'x1', 'x2', 'y1', 'y2'},
    'radialGradient': {'cx', 'cy', 'r'},
}
GRADIENT_COMMON = {'id', 'gradientUnits', 'gradientTransform'}
STOP = {'offset', 'stop-color', 'stop-opacity'}
METADATA = {'id', 'data-layer'}
SHAPE_METADATA = METADATA | {'data-silhouette'}
CLEAN_GROUP = METADATA | {'data-background', 'data-pip'}
GROUP = CLEAN_GROUP | {'data-material', 'data-relief', 'data-box', 'data-kind', 'data-finish',
                       'data-link-indices', 'clip-path', 'font-family', 'filter'}
USE = METADATA | {'href', XLINK_HREF, 'transform', 'filter'}
TEXT = METADATA | {'x', 'y', 'font-size', 'font-weight', 'text-anchor', 'fill', 'filter'}


def _tag(element):
    if not element.tag.startswith(SVG):
        raise ValueError(f'not a Matter SVG element: {element.tag}')
    return element.tag[len(SVG):]


def _xml(tag, attrs, inner=''):
    opening = '<' + tag + ''.join(f' {k}={quoteattr(v)}' for k, v in attrs.items())
    return f'{opening}>{inner}</{tag}>' if inner else opening + '/>'


def _attributes(element, supported):
    extra = element.attrib.keys() - supported
    if extra:
        raise ValueError(f'unsupported Matter SVG attributes on {_tag(element)}: {", ".join(sorted(extra))}')


def _leaf(element):
    if len(element):
        raise ValueError(f'unsupported child element in Matter SVG {_tag(element)}')


def _primitive(element, tag, *, layer=False):
    _leaf(element)
    supported = GEOMETRY[tag] | PAINT | SHAPE_METADATA
    _attributes(element, supported | {'filter'} if layer else supported)
    attrs = {k: v for k, v in element.attrib.items() if k not in SHAPE_METADATA and k != 'filter'}
    for paint in ('fill', 'stroke'):
        color = attrs.get(paint, 'none')
        if color != 'none' and not (SOLID.fullmatch(color) or LOCAL_URL.fullmatch(color)):
            raise ValueError(f'unsupported Matter SVG {paint}: {color}')
    return _xml(tag, attrs)


def _arrow_definition(elem):
    """Only the triangular marker emitted by matter.arrow_marker."""
    size = elem.get('markerWidth', '')
    if (elem.attrib != {'id': 'arrow', 'viewBox': '0 0 10 10', 'markerWidth': size, 'markerHeight': size,
                        'refX': '9.5', 'refY': '5', 'orient': 'auto', 'markerUnits': 'userSpaceOnUse'}
            or not 0 < float(size) < math.inf or len(elem) != 1 or _tag(elem[0]) != 'path'
            or elem[0].get('d') != 'M0 0 10 5 0 10Z' or not SOLID.fullmatch(elem[0].get('fill', ''))):
        raise ValueError('expected the Matter arrow marker')
    _attributes(elem[0], {'d', 'fill'})
    _leaf(elem[0])
    return float(size), elem[0].get('fill')


def _tip(path, size):
    """Resolve the last directed segment of an absolute orthogonal shaft."""
    number = r'-?\d+(?:\.\d+)?'
    if not re.fullmatch(rf'M{number} {number}(?:[HV]{number})+', path):
        raise ValueError('expected an orthogonal Matter arrow')
    start, *turns = re.findall(r'([MHV])([^MHV]+)', path)
    x, y = map(float, start[1].split())
    for axis, value in turns:
        u, v = x, y
        if axis == 'H':
            x = float(value)
        else:
            y = float(value)
    if (x, y) == (u, v):
        raise ValueError('zero length final arrow segment')
    dx, dy = ((x > u) - (x < u)) * size, ((y > v) - (y < v)) * size
    def point(a, b):
        return f'{matter.f(x + a*dx - b*dy)} {matter.f(y + a*dy + b*dx)}'
    return f'M{point(-.95, -.5)}L{point(.05, 0)}L{point(-.95, .5)}Z'


class _Compiler:
    def __init__(self, root):
        self.root = root
        self.defs = {}
        self.clips = {}
        self.blurs = {}
        self.arrow = None
        _attributes(root, {'width', 'height', 'viewBox', 'data-contrast', 'data-background',
                           'data-tint', 'data-theme', 'role', 'aria-labelledby'})
        self.width = float(root.attrib['width'])
        self.height = float(root.attrib['height'])
        x, y, w, h = map(float, root.attrib['viewBox'].split())
        self.scale = self.width / w
        if x or y or not math.isclose(self.scale, self.height / h):
            raise ValueError('expected a uniformly scaled Matter viewport at origin')
        self.clean = {node.get('id'): node for node in root if node.get('id') in ('scene', 'clean-backdrop')}
        self._samples = {}
        definitions = root.find(SVG + 'defs')
        if definitions is None:
            return
        _attributes(definitions, set())
        for elem in definitions:
            tag = _tag(elem)
            id_ = elem.attrib['id']
            if tag in GRADIENT:
                _attributes(elem, GRADIENT[tag] | GRADIENT_COMMON)
                stops = []
                for stop in elem:
                    if _tag(stop) != 'stop' or not SOLID.fullmatch(stop.get('stop-color', '')):
                        raise ValueError('expected a solid Matter gradient stop')
                    _attributes(stop, STOP)
                    _leaf(stop)
                    stops.append(_xml('stop', stop.attrib))
                self.defs[id_] = _xml(tag, elem.attrib, ''.join(stops))
            elif tag == 'marker':
                self.arrow = _arrow_definition(elem)
            elif tag == 'clipPath' and len(elem) == 1 and _tag(elem[0]) == 'path':
                _attributes(elem, {'id'})
                path = elem[0]
                _attributes(path, {'d', 'clip-rule'})
                _leaf(path)
                if path.get('clip-rule') != 'evenodd':
                    raise ValueError('expected an evenodd Matter clip path')
                self.clips[id_] = path.attrib['d']
            elif tag == 'filter' and len(elem) == 1 and _tag(elem[0]) == 'feGaussianBlur':
                # The runtime applies Doc.blur as a native effect, not an arbitrary SVG filter region.
                if elem.attrib != {'id': id_, 'x': '-60%', 'y': '-60%', 'width': '220%', 'height': '220%'}:
                    raise ValueError('expected the Matter Gaussian blur region')
                _attributes(elem[0], {'stdDeviation'})
                _leaf(elem[0])
                self.blurs[id_] = float(elem[0].attrib['stdDeviation']) * self.scale
            else:
                raise ValueError(f'unsupported definition in Matter SVG: {tag}')

    def scene(self):
        nodes = [self.node(elem) for elem in self.root if _tag(elem) not in ('title', 'desc', 'defs')]
        scene = {'name': self.root.findtext(SVG + 'title'), 'width': self.width, 'height': self.height,
                 'nodes': nodes, 'defs': self.defs}
        if 'clean-backdrop' in self.clean:
            scene['swatch'] = True
        return scene

    def vector(self, name, markup):
        if self.scale != 1:
            markup = _xml('g', {'transform': f'scale({self.scale})'}, markup)
        node = {'kind': 'vector', 'name': name, 'markup': markup}
        refs = list(dict.fromkeys(LOCAL_URL.findall(markup)))
        if refs:
            if any(ref not in self.defs for ref in refs):
                raise ValueError('unknown local Matter gradient')
            node['refs'] = refs
        return node

    def sample(self, element, name):
        _attributes(element, USE)
        _leaf(element)
        href = element.get('href', element.get(XLINK_HREF, ''))
        key = href.removeprefix('#')
        if not href.startswith('#') or key not in self.clean:
            raise ValueError(f'not a known clean Matter backdrop: {href}')
        if key not in self._samples:
            def clean_markup(elem):
                tag = _tag(elem)
                if tag == 'g':
                    _attributes(elem, CLEAN_GROUP)
                    return _xml('g', {}, ''.join(map(clean_markup, elem)))
                if tag in GEOMETRY:
                    return _primitive(elem, tag)
                raise ValueError(f'not clean backdrop geometry: {elem.tag}')

            self._samples[key] = clean_markup(self.clean[key])
        markup = self._samples[key]
        if 'transform' in element.attrib:
            markup = _xml('g', {'transform': element.attrib['transform']}, markup)
        return self.vector(name, markup)

    def arrows(self, element):
        _attributes(element, {'marker-end', 'fill', 'stroke', 'stroke-width'})
        if (not self.arrow or element.get('marker-end') != 'url(#arrow)' or element.get('fill') != 'none'
                or not SOLID.fullmatch(element.get('stroke', '')) or not len(element)
                or not 0 < float(element.get('stroke-width', 0)) < math.inf):
            raise ValueError('expected a marked Matter path group')
        size, color = self.arrow
        edges = []
        for child in element:
            if _tag(child) != 'path' or not child.get('id') or not child.get('d'):
                raise ValueError('expected a named Matter arrow path')
            _attributes(child, {'id', 'd', 'stroke-dasharray'})
            _leaf(child)
            path = child.attrib['d']
            shaft = self.vector('Shaft', _xml('path', {'d': path, 'fill': 'none', 'stroke': element.get('stroke'),
                                                       'stroke-width': element.attrib['stroke-width']}))
            if 'stroke-dasharray' in child.attrib:
                dash = list(map(float, child.get('stroke-dasharray').split()))
                if len(dash) != 2 or not all(0 < n < math.inf for n in dash):
                    raise ValueError('expected a positive dash and gap')
                shaft['dash'] = [n * self.scale for n in dash]
            tip = self.vector('Arrowhead', _xml('path', {'d': _tip(path, size), 'fill': color}))
            edges.append({'kind': 'group', 'name': child.attrib['id'], 'children': [shaft, tip]})
        return {'kind': 'group', 'name': 'Connections', 'children': edges}

    def group(self, element, label):
        if 'marker-end' in element.attrib:
            return self.arrows(element)
        if 'stroke' in element.attrib:
            # Resolve line-icon inheritance, including dots with stroke="none".
            attrs = {'fill', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin'}
            _attributes(element, attrs | METADATA)
            if not SOLID.fullmatch(element.get('stroke')) or element.get('fill') != 'none':
                raise ValueError('expected a Matter line icon')
            ink = {k: element.attrib.pop(k) for k in list(element.attrib) if k in attrs}
            for child in element:
                if _tag(child) not in GEOMETRY:
                    raise ValueError('expected a primitive in a Matter line icon')
                child.attrib = ink | child.attrib
        _attributes(element, GROUP)
        font = element.get('font-family')
        if font is not None and font != matter.FONT:
            raise ValueError(f'unsupported Matter SVG font-family: {font}')
        ident = element.get('id', '')
        if 'data-material' in element.attrib:
            name = _display(element.attrib['data-material'])
        elif ident in self.clean:
            name = 'Clean Backdrop'
        elif 'data-background' in element.attrib:
            name = 'Atmosphere'
        elif ident.startswith('surface-') and ident.removeprefix('surface-') in PRESETS:
            name = f'{_display(ident.removeprefix("surface-"))} Specimens'
        else:
            name = label or ('Labels' if font else ident or 'Group')
        name = element.get('data-layer', name)
        if 'data-background' in element.attrib:
            children = [self.node(child, 'Atmosphere Field' if i else 'Background') for i, child in enumerate(element)]
        else:
            children = [self.node(child) for child in element]
        node = {'kind': 'group', 'name': name, 'children': children}
        if 'clip-path' in element.attrib:
            ref = LOCAL_URL.fullmatch(element.attrib['clip-path'])
            if not ref or ref[1] not in self.clips:
                raise ValueError('not a known local Matter clip')
            mask = _xml('path', {'d': self.clips[ref[1]], 'fill': '#FFFFFF', 'fill-rule': 'evenodd'})
            node['mask'] = self.vector('Clip Mask', mask)
        return node


    def text(self, element, label):
        _attributes(element, TEXT)
        _leaf(element)
        a, text = element.attrib, element.text or ''
        if (a['font-weight'] not in ('400', '500', '600', '700') or a['text-anchor'] not in ('start', 'middle', 'end')
                or not SOLID.fullmatch(a['fill'])):
            raise ValueError('expected a supported Matter text weight, anchor and solid fill')
        return {'kind': 'text', 'name': label or text, 'text': text, 'x': float(a['x']) * self.scale,
                'y': float(a['y']) * self.scale, 'size': float(a['font-size']) * self.scale,
                'weight': int(a['font-weight']), 'anchor': a['text-anchor'], 'fill': a['fill']}

    def shape(self, element, tag, name):
        a = element.attrib
        fill, stroke = a.get('fill', ''), a.get('stroke', '')
        native_attrs = GEOMETRY[tag] | SHAPE_METADATA | {'fill', 'stroke', 'stroke-width', 'filter'}
        if (tag == 'path' or a.keys() - native_attrs or not SOLID.fullmatch(fill)
                or (stroke and not SOLID.fullmatch(stroke))):
            return self.vector(name, _primitive(element, tag, layer=True))
        _leaf(element)
        if tag == 'rect':
            x, y, w, h = (float(a.get(k, 0)) for k in ('x', 'y', 'width', 'height'))
            # SVG clamps each axis independently. Figma's native cornerRadius
            # cannot express an ellipse, even when the specified radii match.
            rx = float(a.get('rx', a.get('ry', 0)))
            ry = float(a.get('ry', rx))
            rx, ry = min(rx, w/2), min(ry, h/2)
            if rx != ry or rx < 0:
                return self.vector(name, _primitive(element, tag, layer=True))
            node = {'kind': 'rect', 'name': name}
            if rx:
                node['radius'] = rx * self.scale
        else:
            cx, cy = float(a['cx']), float(a['cy'])
            rx, ry = (float(a['r']),) * 2 if tag == 'circle' else (float(a['rx']), float(a['ry']))
            x, y, w, h = cx - rx, cy - ry, 2 * rx, 2 * ry
            node = {'kind': 'ellipse', 'name': name}
        node.update(zip(('x', 'y', 'w', 'h'), (d * self.scale for d in (x, y, w, h))))
        node['fill'] = fill
        if stroke:
            node.update(stroke=stroke, sw=float(a.get('stroke-width', 1)) * self.scale)
        return node

    def node(self, element, label=None):
        tag = _tag(element)
        label = element.get('data-layer', label)
        if tag == 'g':
            node = self.group(element, label)
        elif tag == 'text':
            node = self.text(element, label)
        elif tag == 'use':
            node = self.sample(element, label or 'Backdrop Sample')
        elif tag in GEOMETRY:
            name = label or ('Base' if element.get('data-silhouette') == '1'
                             else 'Section Rule' if tag == 'path' else _display(tag))
            node = self.shape(element, tag, name)
        else:
            raise ValueError(f'unsupported Matter SVG element: {tag}')
        if 'filter' in element.attrib:
            ref = LOCAL_URL.fullmatch(element.attrib['filter'])
            if not ref or ref[1] not in self.blurs:
                raise ValueError('not a known Matter layer blur')
            node['blur'] = self.blurs[ref[1]]
        return node


def compile_scene(svg):
    """Compile the bounded SVG vocabulary used by Matter Doc handoffs."""
    if len(svg) > 512 * 1024 or '<!' in svg:
        raise ValueError('expected bounded, declaration-free Matter SVG')
    root = ET.fromstring(svg)
    if _tag(root) != 'svg':
        raise ValueError('expected a Matter SVG root')
    return _Compiler(root).scene()


def _markup_parts(markup):
    # Factor closed contours independently: a ring/lune can reuse its base or inner outline.
    pos = 0
    for match in PATH_ATTR.finditer(markup):
        yield markup[pos:match.start(1)]
        yield from CONTOURS.split(match[1])
        pos = match.end(1)
    yield markup[pos:]


def _strings(value):
    if isinstance(value, dict):
        for k, v in value.items():
            if k == 'markup':
                yield from _markup_parts(v)
            else:
                yield from _strings(v)
    elif isinstance(value, list):
        for elem in value:
            yield from _strings(elem)
    elif isinstance(value, str):
        yield value


def _pooled_scene_js(scene):
    counts = Counter(_strings(scene))
    parts = [s for s, count in counts.items() if len(s) >= 20 and count > 1]
    shared = {s: f'parts[{i}]' for i, s in enumerate(parts)}

    def literal(value):
        return json.dumps(value, separators=(',', ':'), allow_nan=False)

    def emit(value):
        if isinstance(value, dict):
            fields = []
            for k, v in value.items():
                key = k if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', k) else literal(k)
                if k != 'markup':
                    expr = emit(v)
                else:
                    operands, pending = [], []
                    for part in _markup_parts(v):
                        if part in shared:
                            if pending:
                                operands.append(literal(''.join(pending)))
                                pending.clear()
                            operands.append(shared[part])
                        else:
                            pending.append(part)
                    if pending:
                        operands.append(literal(''.join(pending)))
                    expr = '+'.join(operands)
                fields.append(f'{key}:{expr}')
            return '{' + ','.join(fields) + '}'
        if isinstance(value, list):
            return '[' + ','.join(map(emit, value)) + ']'
        if isinstance(value, str) and value in shared:
            return shared[value]
        return literal(value)

    table = 'const parts = [\n' + ',\n'.join(map(literal, parts)) + '\n];\n' if parts else ''
    return table + 'const scene = ' + emit(scene) + ';\n'


def _pack_json(text, search_depth=1):
    """Text-only LZ77: ~~ is literal ~; ~DDDLL copies length (LL + 7) from distance DDD, base 64."""
    alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
    last, spans = {}, []
    # A bounded chain is only needed when the nearest-match pack exceeds the budget.
    # Include positions inside copies so repeated backdrop geometry remains available.
    history = [-1] * len(text) if search_depth > 1 else None
    i = start = 0
    while i + 7 <= len(text):
        key = text[i:i + 7]
        prev = last.get(key, -1)
        last[key] = i
        if history is not None:
            history[i] = prev
        if prev < 0 or i - prev > 65_535:
            i += 1
            continue
        distance, length = i - prev, 7
        limit = min(len(text) - i, 7 + 4095)
        for _ in range(search_depth):
            if prev < 0 or i - prev > 65_535:
                break
            candidate = 7
            while candidate < limit and text[prev + candidate] == text[i + candidate]:
                candidate += 1
            if candidate > length:
                distance, length = i - prev, candidate
                if length == limit:
                    break
            if history is None:
                break
            prev = history[prev]
        if i > start:
            spans.append(text[start:i].replace('~', '~~'))
        d, n = distance, length - 7
        spans.append('~' + alphabet[d >> 12] + alphabet[(d >> 6) & 63] + alphabet[d & 63]
                     + alphabet[n >> 6] + alphabet[n & 63])
        if history is not None:
            for j in range(i + 1, min(i + length, len(text) - 6)):
                interior = text[j:j + 7]
                history[j] = last.get(interior, -1)
                last[interior] = j
        i = start = i + length
    spans.append(text[start:].replace('~', '~~'))
    return ''.join(spans)


def _scene_js(scene, budget=CONNECTOR_CODE_BUDGET):
    pooled = _pooled_scene_js(scene)
    if len(pooled) <= budget:  # The pooled serializer emits ASCII only.
        return pooled
    text = json.dumps(scene, ensure_ascii=True, allow_nan=False, separators=(',', ':'))
    unpacker = RUNTIME.with_name('figma-unpack.js').read_text(encoding='utf-8')

    def packed_js(depth):
        return unpacker + f'\nconst scene = unpackMatterData({json.dumps(_pack_json(text, depth))},{len(text)});\n'

    nearest = packed_js(1)
    if len(nearest) <= budget:
        return nearest
    return min(nearest, packed_js(12), key=len)


def _payloads(scene, runtime):
    tail = '\n' + runtime.rstrip() + '\n\n'
    call = 'return await buildMatter(scene);\n'
    overhead = len((tail + call).encode('utf-16-le')) // 2
    common = _scene_js(scene, CONNECTOR_CODE_BUDGET - overhead) + tail
    connector = common + call
    if len(connector.encode('utf-16-le')) // 2 > CONNECTOR_CODE_BUDGET:
        raise ValueError(f'Figma connector code exceeds the {CONNECTOR_CODE_BUDGET}-character budget')
    request_bytes = len(json.dumps({'code': connector}).encode('utf-8'))
    if request_bytes > CONNECTOR_BUDGET:
        raise ValueError(f'Figma connector payload is {request_bytes} bytes; budget is {CONNECTOR_BUDGET}')
    plugin = common + (
        'void buildMatter(scene).then(\n'
        '  ({ fontFamily, fontFallback, omissions }) => {\n'
        '    const font = fontFamily && `Font: ${fontFamily}${fontFallback ? " (fallback)" : ""}`;\n'
        '    figma.closePlugin([font, ...omissions].filter(Boolean).join(" · ") || undefined);\n'
        '  },\n'
        '  error => figma.closePlugin(error instanceof Error ? error.message : String(error)),\n'
        ');\n'
    )
    return connector, plugin


def write_figma(svg, output_dir):
    """Package a trusted Matter Doc after compilation and connector envelope checks."""
    connector, plugin = _payloads(compile_scene(svg), RUNTIME.read_text(encoding='utf-8'))
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, contents in (('source.svg', svg), ('use-figma.js', connector), ('code.js', plugin)):
        (output_dir / name).write_text(contents, encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scene', choices=(*REFERENCES, *PRESETS))
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--size', nargs=2, metavar=('WIDTH', 'HEIGHT'), type=float,
                        help='single-swatch face size in pixels (default: 200 200)')
    args = parser.parse_args(argv)
    try:
        write_figma(make_source(args.scene, args.size), args.output_dir)
    except (ValueError, OverflowError, OSError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
