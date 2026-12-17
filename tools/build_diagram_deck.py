"""Add project-authored Matter diagrams to an editable PowerPoint presentation."""
from io import BytesIO
import math
import subprocess
from xml.etree import ElementTree as ET

from PIL import Image
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt

from . import matter_svg as m
from .build_slide import color, picture, picture_fill, points, shape, text_frame
from .diagram import label_width, routes


SVG = '{http://www.w3.org/2000/svg}'


def _render(defs, parts, box, scale=2):
    """Rasterize one unlabelled material group, never the diagram or its wiring."""
    x, y, w, h = box
    root = ET.Element(SVG + 'svg', viewBox=f'{x} {y} {w} {h}', width=str(w*scale), height=str(h*scale))
    root.append(defs)
    root.extend(parts)
    return BytesIO(subprocess.check_output(['rsvg-convert'], input=ET.tostring(root), timeout=15))


def _add(parent, tag, **attrs):
    child = OxmlElement('a:' + tag)
    for key, value in attrs.items():
        child.set(key, str(value))
    parent.append(child)
    return child


def _sites(item, box, ports):
    """Anchor on the equipment, not the transparent margin around its shadow."""
    left, top, w, h = box
    geom = OxmlElement('a:custGeom')
    _add(geom, 'avLst')
    guides = _add(geom, 'gdLst')
    _add(geom, 'ahLst')
    sites = _add(geom, 'cxnLst')
    for index, (side, (x, y)) in enumerate(ports):
        angle = {'right': 0, 'bottom': 90, 'left': 180, 'top': 270}[side]
        site = _add(sites, 'cxn', ang=angle*60000)
        # DrawingML site coordinates are guides in the shape's local units.
        _add(guides, 'gd', name=f'px{index}', fmla=f'*/ w {round((x-left)/w*100000)} 100000')
        _add(guides, 'gd', name=f'py{index}', fmla=f'*/ h {round((y-top)/h*100000)} 100000')
        _add(site, 'pos', x=f'px{index}', y=f'py{index}')
    _add(geom, 'rect', l='l', t='t', r='r', b='b')
    path = _add(_add(geom, 'pathLst'), 'path', w=1, h=1)
    for command, x, y in [('moveTo', 0, 0), ('lnTo', 1, 0), ('lnTo', 1, 1), ('lnTo', 0, 1)]:
        _add(_add(path, command), 'pt', x=x, y=y)
    _add(path, 'close')
    props = item._element.spPr
    props.replace(props.find(qn('a:prstGeom')), geom)


def _label(slide, element, scale, width):
    a = element.attrib
    x, y, size = (float(a[key]) for key in ('x', 'y', 'font-size'))
    anchor = a['text-anchor']
    align, fraction, available = {'start': (PP_ALIGN.LEFT, 0, width-x), 'middle': (PP_ALIGN.CENTER, .5, 2*min(x, width-x)),
                                  'end': (PP_ALIGN.RIGHT, 1, x)}[anchor]
    span = min(available, label_width(element.text, size) + size)
    box = (x-fraction*span, y-1.1*size, span, 1.45*size)
    item = slide.shapes.add_textbox(*points(n*scale for n in box))
    item.name = element.text
    text_frame(item.text_frame)
    p = item.text_frame.paragraphs[0]
    p.alignment = align
    p.space_after = p.space_before = Pt(0)
    p.line_spacing = 1.0
    p.text = element.text
    # Keep defaults for replacement text and style the existing run explicitly
    # for PowerPoint. Diagram labels use Noto Sans, not the slide study's font.
    for font in (p.font, p.runs[0].font):
        font.name = 'Noto Sans'
        font.size = Pt(size*scale)
        font.bold = int(a['font-weight']) >= 600
        font.color.rgb = color(a['fill'])


def _connect(slide, link, path, ports, parts, scale, stroke):
    a, b = path[0], path[-1]
    kind = MSO_CONNECTOR.STRAIGHT if len(path) == 2 else MSO_CONNECTOR.ELBOW
    start_xy, end_xy = a, b
    vertical = kind == MSO_CONNECTOR.ELBOW and link.side in ('top', 'bottom')
    if vertical:
        # DrawingML's bentConnector3 starts horizontally. Undo a quarter turn
        # about its center before setting the native rotation and flip flags.
        mx, my = (a[0]+b[0])/2, (a[1]+b[1])/2
        dx, dy = (b[0]-a[0])/2, (b[1]-a[1])/2
        start_xy, end_xy = (mx-dy, my+dx), (mx+dy, my-dx)
    conn = slide.shapes.add_connector(kind, *points(v*scale for v in (*start_xy, *end_xy)))
    if vertical:
        conn.rotation = 90
    conn.name = link.key
    # Like the equipment, the wire must not inherit a theme drop shadow.
    conn.shadow.inherit = False
    conn._element.find(qn('p:style')).find(qn('a:effectRef')).set('idx', '0')
    if kind == MSO_CONNECTOR.ELBOW:
        axis = 1 if vertical else 0
        adj = round(100000 * (path[1][axis]-a[axis]) / (b[axis]-a[axis]))
        _add(conn._element.spPr.prstGeom.find(qn('a:avLst')), 'gd', name='adj1', fmla=f'val {adj}')
    props = conn._element.nvCxnSpPr.cNvCxnSpPr
    start, end = props.get_or_add_stCxn(), props.get_or_add_endCxn()
    start.id, start.idx = parts[link.source].shape_id, ports[link.source].index((link.side, a))
    end.id, end.idx = parts[link.target].shape_id, ports[link.target].index((link.opposite, b))
    conn.line.color.rgb = color(stroke.get('stroke'))
    conn.line.width = Pt(float(stroke.get('stroke-width'))*scale)
    if link.dashed:
        conn.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    _add(conn.get_or_add_ln(), 'tailEnd', type='triangle', w='med', len='lg')
    conn._element.nvCxnSpPr.cNvPr.set('descr', f'{link.source} to {link.target}: {link.label or "input"}')


def _checked_view(root, nodes, links, width, height):
    """The source supplies the ink; the model supplies native sites. They must agree."""
    paths = routes(nodes, links, width, height)
    groups = [g for g in root.findall(SVG + 'g') if g.get('id', '').startswith('node-')]
    parts = {g.get('id')[5:]: g for g in groups}
    if len(parts) != len(groups) or parts.keys() != nodes.keys():
        raise ValueError('diagram equipment differs from the supplied nodes')
    for key, node in nodes.items():
        group = parts[key]
        item = node.equipment
        labels = [item.label] + ([item.caption] if item.caption else [])
        if (group.get('data-box') != ' '.join(map(m.f, node.box))
                or group.get('data-kind') != item.kind
                or group.get('data-finish') != item.material
                or group.get('data-relief') != item.relief
                or [el.text or '' for el in group.findall(SVG + 'text')] != labels
                or len(group.findall(SVG + 'circle')) != int(item.artifact)):
            raise ValueError(f'diagram equipment {key!r} differs from the supplied model; redraw this view')
    wires = root.findall('./*[@marker-end]')
    if len(wires) != int(bool(links)) or (wires and len(wires[0]) != len(links)):
        raise ValueError('diagram connections differ from the supplied links')
    stroke = wires[0] if wires else None
    if stroke is not None:
        for edge, link in zip(stroke, links):
            if (edge.get('id') != f'edge-{link.key}' or edge.get('d') != m.wire_path(paths[link.key])
                    or ('stroke-dasharray' in edge.attrib) != link.dashed):
                raise ValueError(f'diagram connection {link.key!r} differs from its supplied route')
    handoffs = root.findall('./*[@data-layer="Handoffs"]')
    expected = [link.label for link in links if link.label]
    if len(handoffs) != int(bool(expected)):
        raise ValueError('diagram handoffs differ from the supplied links')
    if handoffs:
        group = handoffs[0]
        if (group.get('data-link-indices') != m.handoff_slots(links)
                or [el.text for el in group.findall(SVG + 'text')] != expected):
            raise ValueError('diagram handoff labels differ from the supplied links; redraw this view')
    return parts, paths, stroke


def add_diagram(deck, svg, nodes, links):
    """Append a draw_diagram view, using the very same placements and links.

    A new deck takes its aspect ratio from the first diagram. Never resize
    existing slides to fit a different view.
    """
    root = ET.fromstring(svg)
    width, height = int(root.get('width')), int(root.get('height'))
    links = tuple(links)
    groups, paths, stroke = _checked_view(root, nodes, links, width, height)
    defs, scene = root.find(SVG + 'defs'), root.find('./*[@id="scene"]')
    if defs is None or scene is None:
        raise ValueError('expected a Matter diagram with a clean scene')
    if not len(deck.slides):
        deck.slide_width, deck.slide_height = points((960, height*960/width))
    scale = deck.slide_width.pt / width
    if not math.isclose(deck.slide_height.pt, height*scale, abs_tol=.001):
        raise ValueError('diagram aspect ratio differs from the existing slides')
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.notes_slide.notes_text_frame.text = root.findtext(SVG + 'desc')
    image = _render(defs, [scene], (0, 0, width, height), scale=1)
    picture(slide, 'Clean backdrop', image, (0, 0, width*scale, height*scale))
    defs.append(scene)  # addressable by sampled glass, invisible on the other fills
    ports = {key: [] for key in nodes}
    for link in links:
        path = paths[link.key]
        ports[link.source].append((link.side, path[0]))
        ports[link.target].append((link.opposite, path[-1]))
    parts = {}
    for key, node in nodes.items():
        x, y, w, h = node.box
        margin = math.ceil(min(w, h) * (.19 if node.equipment.relief == 'shallow' else .07))
        box = x-margin, y-margin, w+2*margin, h+2*margin
        group = groups[key]
        # Labels and marker dots are native objects, not part of the fill.
        body = group.findall(SVG + 'g')
        item = shape(slide, 'Equipment / ' + key, tuple(v*scale for v in box))
        with Image.open(_render(defs, body, box)) as image:
            picture_fill(slide, item, image)
        _sites(item, box, ports[key])
        item._element.nvSpPr.cNvPr.set('descr', node.equipment.label)
        parts[key] = item
    for link in links:
        _connect(slide, link, paths[link.key], ports, parts, scale, stroke)
    for element in root.iter(SVG + 'text'):
        _label(slide, element, scale, width)
    for circle in root.findall(f'./{SVG}g/{SVG}circle'):
        if circle.get('fill') == m.ACCENT:
            x, y, r = (float(circle.get(key)) for key in ('cx', 'cy', 'r'))
            dot = shape(slide, 'Model artifact', tuple(v*scale for v in (x-r, y-r, 2*r, 2*r)), MSO_SHAPE.OVAL)
            dot.fill.solid()
            dot.fill.fore_color.rgb = color(m.ACCENT)
            dot.line.color.rgb = color(m.ACCENT_INK)
            dot.line.width = Pt(1.5*scale)
    return slide
