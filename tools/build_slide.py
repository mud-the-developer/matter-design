"""Native PowerPoint shapes and registered glass fills for project slides."""

from io import BytesIO
from math import sqrt

from lxml import etree
from PIL import Image, ImageChops
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt

from .render_materials import CAST_COLOR, from_image, surface_layers, to_image


SCALE = 2  # clean-scene pixels per slide point
FONT = 'Pretendard'
BODY = 17
INK = '182934'
DECORATIVE_NS = 'http://schemas.microsoft.com/office/drawing/2017/decorative'
DECORATIVE_EXT = '{C183D7F6-B498-43B3-948B-1728B52AA6E4}'


def color(hex_value):
    return RGBColor.from_string(hex_value.lstrip('#'))


def points(box):
    return tuple(Pt(value) for value in box)


def png(image):
    buffer = BytesIO()
    image.save(buffer, format='PNG')
    buffer.seek(0)
    return buffer


def shape(slide, name, box, geometry=MSO_SHAPE.RECTANGLE):
    item = slide.shapes.add_shape(geometry, *points(box))
    item.name = name
    item.line.fill.background()
    item.shadow.inherit = False
    style = item._element.find(qn('p:style'))
    # Impress can apply the theme's shadow despite the shape's empty effectLst.
    style.find(qn('a:effectRef')).set('idx', '0')
    # Shape styles default font color to lt1 (white); use dk1 so even cleared
    # panes keep dark ink on pale glass.
    font_ref = style.find(qn('a:fontRef'))
    if font_ref is not None:
        scheme = font_ref.find(qn('a:schemeClr'))
        if scheme is not None:
            scheme.set('val', 'dk1')
    return item


def _nonvisual(item):
    return item._element.find(f'.//{qn("p:cNvPr")}')


def _mark_decorative(item):
    props = _nonvisual(item)
    props.attrib.pop('descr', None)  # add_picture() defaults to a filename.
    extensions = OxmlElement('a:extLst')
    props.append(extensions)
    extension = OxmlElement('a:ext')
    extensions.append(extension)
    extension.set('uri', DECORATIVE_EXT)
    etree.SubElement(extension, f'{{{DECORATIVE_NS}}}decorative',
                     nsmap={'adec': DECORATIVE_NS}, val='1')


def picture(slide, name, image, box):
    item = slide.shapes.add_picture(image, *points(box))
    item.name = name
    _mark_decorative(item)
    return item


def picture_fill(slide, item, image):
    # Use a slide-owned image relationship, just like add_picture. The native
    # roundRect clips the opaque patch; pre-masking the bitmap clips it twice.
    _, rid = slide.part.get_or_add_image_part(png(image))
    fill = OxmlElement('a:blipFill')
    blip = OxmlElement('a:blip')
    blip.set(qn('r:embed'), rid)
    fill.append(blip)
    stretch = OxmlElement('a:stretch')
    stretch.append(OxmlElement('a:fillRect'))
    fill.append(stretch)
    item._element.spPr._insert_blipFill(fill)


def pane(slide, scene, presets, name, box, mode):
    p = presets[mode]
    pixel_box = tuple(value * SCALE for value in box)
    layers = surface_layers(scene, pixel_box, mode, p)
    alpha = to_image(layers.shadow_alpha)
    shadow = Image.new('RGBA', alpha.size, CAST_COLOR)
    shadow.putalpha(alpha)
    picture(slide, f'{name} shadow', png(shadow),
            tuple(value / SCALE for value in (*layers.shadow_origin, *alpha.size)))
    item = shape(slide, name, box, MSO_SHAPE.ROUNDED_RECTANGLE)
    item.adjustments[0] = p['corner_radius']
    picture_fill(slide, item, to_image(layers.body))
    radius = min(box[2:]) * p['corner_radius']
    return item.text_frame, radius


def text_frame(frame, *, padding=(0, 0), radius=0, wrap=False):
    # roundRect already reduces the native text rectangle at each corner.
    inset = radius * (1 - 1 / sqrt(2))
    horizontal, vertical = (Pt(max(0, value - inset)) for value in padding)
    frame.margin_left = frame.margin_right = horizontal
    frame.margin_top = frame.margin_bottom = vertical
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.word_wrap = wrap
    frame.auto_size = MSO_AUTO_SIZE.NONE


def apply_font(font, *, size, ink, bold):
    font.name = FONT
    font.size = Pt(size)
    font.bold = bold
    font.color.rgb = color(ink)
    ea = OxmlElement('a:ea')
    ea.set('typeface', FONT)
    font._element.append(ea)


def paragraph(p, text, *, size=BODY, ink=INK, bold=False, align=PP_ALIGN.LEFT):
    p.alignment = align
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    p.line_spacing = 1.15
    # Set both paragraph defaults (for replacement text) and explicit run
    # properties (PowerPoint ignores defRPr on existing runs).
    apply_font(p.font, size=size, ink=ink, bold=bold)
    run = p.add_run()
    run.text = text
    apply_font(run.font, size=size, ink=ink, bold=bold)


def label(slide, name, box, text, **style):
    item = slide.shapes.add_textbox(*points(box))
    item.name = name
    text_frame(item.text_frame)
    paragraph(item.text_frame.paragraphs[0], text, **style)


def _pixel_box(item):
    return tuple(round(v.pt * SCALE) for v in (item.left, item.top, item.width, item.height))


def _matches(blob, expected):
    with Image.open(BytesIO(blob)) as source:
        if source.size != expected.size:
            return False
        actual = source if source.mode == expected.mode else source.convert(expected.mode)
        return ImageChops.difference(actual, expected).getbbox(alpha_only=False) is None


def _replace_image(slide, blip, image):
    attr = qn('r:embed')
    old = blip.get(attr)
    _, new = slide.part.get_or_add_image_part(png(image))
    blip.set(attr, new)
    if old != new and old not in slide._element.xpath('//@r:embed'):
        slide.part.drop_rel(old)


def registrations(slide, modes, presets, *, repair=False):
    """Check named panes against the embedded clean scene. Only repair stale fills and shadows."""
    shapes = {s.name: s for s in slide.shapes}
    back = shapes['Clean scene']
    with Image.open(BytesIO(back.image.blob)) as im:
        if (_pixel_box(back) != (0, 0, *im.size) or back.rotation
                or any((back.crop_left, back.crop_top, back.crop_right, back.crop_bottom))):
            raise ValueError('Use an uncropped background at the original scale and origin.')
        scene = from_image(im.convert('RGB'))
    stale = []
    for name, mode in modes.items():
        node, shadow = shapes[name], shapes[f'{name} shadow']
        if node.rotation:
            raise ValueError(f'{name}: rotated panes are not supported.')
        box = _pixel_box(node)
        layers = surface_layers(scene, box, mode, presets[mode], radius=node.adjustments[0] * min(box[2:]))
        (body_blip,) = node._element.xpath('./p:spPr/a:blipFill/a:blip')
        body = to_image(layers.body)
        ok_body = _matches(slide.part.related_part(body_blip.get(qn('r:embed'))).blob, body)
        alpha = to_image(layers.shadow_alpha)
        cast = Image.new('RGBA', alpha.size, CAST_COLOR)
        cast.putalpha(alpha)
        expected_box = (*layers.shadow_origin, *alpha.size)
        ok_shadow = _matches(shadow.image.blob, cast)
        if ok_body and ok_shadow and _pixel_box(shadow) == expected_box:
            continue
        stale.append(name)
        if repair:
            if not ok_body:
                _replace_image(slide, body_blip, body)
            if not ok_shadow:
                (cast_blip,) = shadow._element.xpath('./p:blipFill/a:blip')
                _replace_image(slide, cast_blip, cast)
            shadow.left, shadow.top, shadow.width, shadow.height = points(v / SCALE for v in expected_box)
    return stale
