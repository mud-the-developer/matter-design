#!/usr/bin/env python3
"""Matter Design surfaces and project-authored diagrams as plain SVG (standard library only).

Each material is a short stack of ordinary paths, gradients and blurs, so the output
stays editable and renders the same in browsers, librsvg and vector editors.
The atmosphere is a few broad radial gradients: no noise, no image.
Text, icons, marks and connectors are drawn by the caller, outside every surface.
"""
import math
import re
from random import Random
from xml.sax.saxutils import escape, quoteattr

if __package__:
    from .diagram import label_positions, routes
else:
    from diagram import label_positions, routes

# Neutral tokens (light). Atmosphere: highlight, base, haze, depth. See references/palettes.md.
ATMO_HI, ATMO_BASE, ATMO_HAZE, ATMO_DEPTH = '#FAFBFB', '#F1F2F3', '#E6E8E9', '#DADCDE'
SURFACE, SURFACE_2, HAIR, EDGE, MUTED, INK = '#FFFFFF', '#F3F4F6', '#C3C8CF', '#707780', '#454A52', '#17191C'
# Canvas themes. Material faces stay light in both, so ink on a surface is always INK;
# only text, connectors and plates that sit directly on the canvas follow the theme.
LIGHT = {'hi': ATMO_HI, 'base': ATMO_BASE, 'haze': ATMO_HAZE, 'depth': ATMO_DEPTH, 'studio': ATMO_HI, 'ink': INK, 'muted': MUTED,
         'plate': SURFACE_2, 'hair': HAIR}
DARK = {'hi': '#333537', 'base': '#1F2021', 'haze': '#1A1B1C', 'depth': '#121314', 'studio': '#1F2021', 'ink': '#F3F4F6', 'muted': '#B9BFC7',
        'plate': '#2A2E34', 'hair': '#4A515A'}
# Information contrast, independent of material, background and lighting.
MODES = {
    'soft':     {'parent_w': 1.0, 'flat_stroke': EDGE,  'flat_w': 1.5,  'conn_w': 1.75, 'edge_k': .85},
    'balanced': {'parent_w': 1.2, 'flat_stroke': EDGE,  'flat_w': 1.75, 'conn_w': 2.0,  'edge_k': 1.0},
    'sharp':    {'parent_w': 1.4, 'flat_stroke': MUTED, 'flat_w': 2.0,  'conn_w': 2.25, 'edge_k': 1.15},
}
BACKGROUNDS = ('haze', 'silk', 'studio')
FAMILIES = {
    'matte': ('soft-clay', 'matte-ceramic', 'satin-metal'),
    'polished': ('soft-polished-metal', 'liquid-chrome', 'glossy-enamel'),
    'glassy': ('silver-glass', 'frosted-glass', 'liquid-glass'),
}
FAMILY = {m: fam for fam, mats in FAMILIES.items() for m in mats} | {'mirror-chrome': 'polished'}
RELIEFS = ('planar', 'shallow')  # Spatial is plate() and layers(), used only when depth is the information
# Material-board specimens only. Project faces keep one radius across finishes.
RADIUS = {'flat': .14, 'soft-clay': .34, 'matte-ceramic': .20, 'satin-metal': .14, 'soft-polished-metal': .22, 'mirror-chrome': .24,
          'liquid-chrome': .30, 'glossy-enamel': .24, 'silver-glass': .18, 'frosted-glass': .22, 'liquid-glass': .26}

# Identity palettes: white porcelain, champagne silver, ice-blue glass. Recipes are written in these
# colours and their neighbours; where the colour sits differs per material. See references/palettes.md.
PALETTE = {
    'matte': {'highlight': '#FFFFFF', 'body': '#F7F7F5', 'shading': '#E0E2E3', 'occlusion': '#A9AEB3'},
    'polished': {'highlight': '#FFFCF4', 'warm': '#EDE3CF', 'neutral': '#C4C6C8', 'shadow': '#A8AAAE'},
    'glassy': {'highlight': '#F9FCFF', 'transmitted': '#E5EFF7', 'edge': '#B6CEDF', 'deep': '#8EA9BD', 'rim': '#5F7C91'},
}
TINT_STRENGTH = 1.0  # 1 is the identity as authored; 0 is the monochrome fallback (publication, print, brand palettes)


def toned(color, strength):
    """`#RRGGBB` moved toward the grey of the same luminance: strength 1 keeps it, 0 is monochrome."""
    rgb = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    grey = .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]
    return '#' + ''.join(f'{round(grey + strength * (c - grey)):02X}' for c in rgb)

# Broad light (hi) and shade (depth) fields as fractions of the canvas: cx, cy, rx, ry, rotation, tone, opacity.
# Stronger near the edges and corners, quiet in the middle where information usually sits.
FIELDS = {
    'haze': ((.06, .00, .70, .54, -8, 'hi', 1), (.98, 1.0, .74, .60, 14, 'depth', 1),
             (.94, .12, .46, .44, 24, 'haze', 1), (.00, .98, .50, .32, -10, 'haze', 1)),
    'silk': ((.30, .08, 1.05, .30, -14, 'hi', 1), (.70, .96, 1.05, .30, -14, 'depth', .55),
             (.62, .46, .90, .14, -14, 'hi', .35)),
    'studio': (),
}


def f(v):
    return f'{v:.2f}'.rstrip('0').rstrip('.')


class Shape:
    """A rounded box; an organic blob inscribed in the same box when `blob` > 0; or, with `axo`, a rounded
    square plate seen from above and in front (a subtle axonometric), inscribed in the same box."""

    def __init__(self, x, y, w, h, r=None, blob=0, seed=1, axo=False):
        self.x, self.y, self.w, self.h, self.blob, self.seed, self.axo = x, y, w, h, blob, seed, axo
        self.s = min(w, h)
        self.r = r

    def moved(self, dx, dy):
        return Shape(self.x + dx, self.y + dy, self.w, self.h, self.r, self.blob, self.seed, self.axo)

    def _axo(self, r, inset):
        W, H = self.w / 2, self.h / 2
        cx, cy, diag = self.x + W, self.y + H, math.hypot(W, H)
        rho = max(.05, min(.9, (r - inset) * 2.83 / self.w))  # corner radius in plan units
        W, H = W - inset * diag / H, H - inset * diag / W  # offset the slanted edges by `inset`
        def p(u, v):
            return f'{f(cx + (u - v) / 2 * W)} {f(cy + (u + v) / 2 * H)}'
        c, d = rho * .4477, ''
        for i in range(4):  # one side and its corner, then turn the plan a quarter
            rot = (lambda u, v, i=i: [(u, v), (-v, u), (-u, -v), (v, -u)][i])
            a, b, e, g = rot(1 - rho, -1), rot(1 - c, -1), rot(1, -1 + c), rot(1, -1 + rho)
            d += ('M' if not i else 'L') + p(*rot(-1 + rho, -1)) + 'L' + p(*a) + 'C' + ' '.join(p(*q) for q in (b, e, g))
        return d + 'Z'

    def radius(self, material='flat'):
        """Use the drawing's radius, or request a particular specimen's proportions."""
        return self.r if self.r is not None else RADIUS[material] * self.s

    def d(self, r, inset=0):
        x, y, w, h = self.x + inset, self.y + inset, self.w - 2 * inset, self.h - 2 * inset
        if self.axo:
            return self._axo(r, inset)
        if self.blob:
            return self._blob(x, y, w, h)
        r = max(0, min(r - inset, w / 2, h / 2))
        k = r * .4477  # cubic control offset for a quarter circle
        return (f'M{f(x + r)} {f(y)}H{f(x + w - r)}C{f(x + w - k)} {f(y)} {f(x + w)} {f(y + k)} {f(x + w)} {f(y + r)}'
                f'V{f(y + h - r)}C{f(x + w)} {f(y + h - k)} {f(x + w - k)} {f(y + h)} {f(x + w - r)} {f(y + h)}'
                f'H{f(x + r)}C{f(x + k)} {f(y + h)} {f(x)} {f(y + h - k)} {f(x)} {f(y + h - r)}'
                f'V{f(y + r)}C{f(x)} {f(y + k)} {f(x + k)} {f(y)} {f(x + r)} {f(y)}Z')

    def _blob(self, x, y, w, h):
        cx, cy, n, pts = x + w / 2, y + h / 2, 10, []
        for i in range(n):
            a = 2 * math.pi * i / n
            c, s_ = abs(math.cos(a)), abs(math.sin(a))
            rad = (c ** 3.2 + s_ ** 3.2) ** (-1 / 3.2)
            rad *= 1 - self.blob * (.5 + .5 * math.sin(3 * a + self.seed) * math.cos(2 * a + 1.7 * self.seed))
            pts.append((cx + rad * w / 2 * math.cos(a), cy + rad * h / 2 * math.sin(a)))
        d = f'M{f(pts[0][0])} {f(pts[0][1])}'
        for i in range(n):  # closed Catmull-Rom spline as cubic segments
            p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            d += (f'C{f(p1[0] + (p2[0] - p0[0]) / 6)} {f(p1[1] + (p2[1] - p0[1]) / 6)} '
                  f'{f(p2[0] - (p3[0] - p1[0]) / 6)} {f(p2[1] - (p3[1] - p1[1]) / 6)} {f(p2[0])} {f(p2[1])}')
        return d + 'Z'


class Doc:
    def __init__(self, width, height, title, desc, contrast='balanced', background='haze', intensity=1.0, dark=False,
                 tint_strength=TINT_STRENGTH):
        if background not in BACKGROUNDS:
            raise ValueError(f'unknown background: {background}')
        self.contrast, self.mode = contrast, MODES[contrast]
        self.background, self.intensity, self.dark = background, intensity, dark
        self.tone = DARK if dark else LIGHT
        self.intensity = max(0.0, min(1.0, intensity))
        self.tint_strength = max(0.0, min(1.0, tint_strength))
        self.ink, self.muted = self.tone['ink'], self.tone['muted']
        self.w, self.h, self.title, self.desc = width, height, title, desc
        self.defs, self.body, self.cache, self.n = [], [], {}, 0

    def add(self, *parts):
        self.body.extend(parts)

    def _def(self, key, make):
        if key not in self.cache:
            self.n += 1
            self.cache[key] = f'd{self.n}'
            self.defs.append(make(self.cache[key]))
        return self.cache[key]

    def blur(self, sd):
        sd = max(.3, round(sd, 1))
        return self._def(('blur', sd), lambda i: f'<filter id="{i}" x="-60%" y="-60%" width="220%" height="220%">'
                                                 f'<feGaussianBlur stdDeviation="{sd}"/></filter>')

    @staticmethod
    def _stops(stops):
        out = ''
        for stop in stops:
            o, c, *a = stop.split()
            out += f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a[0]}"' if a else '') + '/>'
        return out

    def grad(self, stops, x2=0, y2=1, x1=0, y1=0):
        """Stops: 'offset color [opacity]' strings; gradient spans the shape's bounding box."""
        stops = [' '.join([o, self.paint(c), *a]) for o, c, *a in map(str.split, stops)]
        return self._def(('grad', tuple(stops), x1, y1, x2, y2), lambda i: (
            f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{self._stops(stops)}</linearGradient>'))

    def glow(self, stops, cx=.5, cy=.5, r=.7):
        """A broad pool of light or shade inside a shape: a radial gradient over its bounding box."""
        stops = [' '.join([o, self.paint(c), *a]) for o, c, *a in map(str.split, stops)]
        return self._def(('glow', tuple(stops), cx, cy, r), lambda i: (
            f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}">{self._stops(stops)}</radialGradient>'))

    def paint(self, markup):
        """Apply the tint strength to every colour of a material; at 1 the recipe is kept as authored."""
        if self.tint_strength == 1:
            return markup
        return re.sub('#[0-9A-F]{6}', lambda m: toned(m[0], self.tint_strength), markup)

    def field(self, cx, cy, rx, ry, rot, color, opacity):
        """A broad elliptical pool of light or shade whose edge cannot be seen: eased falloff, no filter."""
        ease = ((0, 1), (.22, .86), (.45, .56), (.68, .24), (.86, .06), (1, 0))
        def make(i):
            stops = ''.join(f'<stop offset="{o}" stop-color="{color}" stop-opacity="{f(opacity * a)}"/>' for o, a in ease)
            return (f'<radialGradient id="{i}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" '
                    f'gradientTransform="translate({f(cx)} {f(cy)}) rotate({rot}) scale({f(rx)} {f(ry)})">{stops}</radialGradient>')
        return self._def(('field', cx, cy, rx, ry, rot, color, round(opacity, 3)), make)

    def clip(self, d):
        return self._def(('clip', d), lambda i: f'<clipPath id="{i}"><path d="{d}" clip-rule="evenodd"/></clipPath>')

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {self.w} {self.h}" '
                f'width="{self.w}" height="{self.h}" data-contrast="{self.contrast}" data-background="{self.background}" data-tint="{f(self.tint_strength)}"'
                f'{" data-theme=" + chr(34) + "dark" + chr(34) if self.dark else ""} role="img" aria-labelledby="title desc">\n'
                f'<title id="title">{escape(self.title)}</title>\n<desc id="desc">{escape(self.desc)}</desc>\n'
                f'<defs>\n' + '\n'.join(self.defs) + '\n</defs>\n' + '\n'.join(self.body) + '\n</svg>\n')


def atmosphere(doc):
    """The background: a base tone plus two to four broad, overlapping light and shade fields."""
    t, w, h = doc.tone, doc.w, doc.h
    if doc.background == 'studio':
        return f'<rect width="{w}" height="{h}" fill="{t["studio"]}"/>'
    out = f'<rect width="{w}" height="{h}" fill="{t["base"]}"/>'
    for cx, cy, rx, ry, rot, tone, op in FIELDS[doc.background]:
        gid = doc.field(cx * w, cy * h, rx * w, ry * h, rot, t[tone], min(1, op * doc.intensity))
        out += f'<rect width="{w}" height="{h}" fill="url(#{gid})"/>'
    return out


def _shadow(doc, d, dy, sd, opacity, dx=0, color='#1F1F1F', *, layer, rule=''):
    return (f'<path data-layer="{layer}" d="{d}"{rule} transform="translate({f(dx)} {f(dy)})" fill="{color}" opacity="{f(opacity)}" '
            f'filter="url(#{doc.blur(sd)})"/>')


def _inner(doc, d, clip, color, width, sd, opacity, dx=0, dy=0, *, layer, detail):
    """A blurred stroke clipped to the shape: light or shade that hugs the inside edge."""
    return (f'<g data-layer="{layer}" clip-path="url(#{clip})"><path data-layer="{detail}" d="{d}" '
            f'transform="translate({f(dx)} {f(dy)})" fill="none" stroke="{color}" '
            f'stroke-width="{f(width)}" opacity="{f(opacity)}" filter="url(#{doc.blur(sd)})"/></g>')


def _satin_grain(doc, shape, silhouette):
    """A bounded, repeatable lay of interrupted horizontal cuts, in two editable tones."""
    if shape.s < 48:
        return ''
    x, y, w, h = shape.x, shape.y, shape.w, shape.h
    rng = Random(7)
    count = min(128, round(12 + h * .34))
    dy = h / count
    tracks = ([], [])
    for i in range(count):
        yy = round(y + (i + rng.uniform(.05, .95)) * dy, 1)
        length = w * (.06 + .33 * rng.random() ** 1.55)
        start = rng.uniform(0, w - length)
        tracks[rng.randrange(2)].append(f'M{f(x + round(start, 1))} {f(yy)}h{f(length)}')
    glint = doc.grad(['0 #FFFFFF .05', '.25 #FFFFFF .52', '.61 #FFFFFF .33', '1 #FFFFFF .04'], x2=1, y2=0)
    shade = doc.grad(['0 #62676C .03', '.35 #62676C .19', '.75 #62676C .15', '1 #62676C .03'], x2=1, y2=0)
    return (f'<g data-layer="Directional Brushing" clip-path="url(#{doc.clip(silhouette)})">'
            f'<path data-layer="Grain Light" d="{"".join(tracks[0])}" fill="none" stroke="url(#{glint})" stroke-linecap="round" stroke-width=".48"/>'
            f'<path data-layer="Grain Shade" d="{"".join(tracks[1])}" fill="none" stroke="url(#{shade})" stroke-linecap="round" stroke-width=".43"/></g>')


def _liquid_regions(doc, shape, radius):
    """Partitions by closest point on the rectangle of corner centres."""
    x, y, w, h = shape.x, shape.y, shape.w, shape.h
    r = radius
    left, right, top, bottom = x + r, x + w - r, y + r, y + h - r
    cx, cy = x + w / 2, y + h / 2
    # Small overlap hides antialias cracks. The adjacent corner and straight
    # maps agree on their common normal at the sampled depth.
    pad = 1
    x0, x1, y0, y1 = x - pad, x + w + pad, y - pad, y + h + pad
    l0, l1, r0, r1 = left - pad, left + pad, right - pad, right + pad
    t0, t1, b0, b1 = top - pad, top + pad, bottom - pad, bottom + pad

    def box(a, b, c, d):
        return f'M{f(a)} {f(b)}H{f(c)}V{f(d)}H{f(a)}Z'

    # One normal-only affine map can serve the two opposing straight sides.
    if left < right:
        yield 'Top and Bottom', doc.clip(box(l0, y0, r1, t1) + box(l0, b0, r1, y1)), cx, cy, 0, h / 2
    if top < bottom:
        yield 'Left and Right', doc.clip(box(x0, t0, l1, b1) + box(r0, t0, x1, b1)), cx, cy, w / 2, 0
    for name, mask, px, py in (
        ('Upper Left', box(x0, y0, l1, t1), left, top),
        ('Upper Right', box(r0, y0, x1, t1), right, top),
        ('Lower Right', box(r0, b0, x1, y1), right, bottom),
        ('Lower Left', box(x0, b0, l1, y1), left, bottom),
    ):
        yield name, doc.clip(mask), px, py, r, r


def _contour_knots(outline):
    """Position and outward unit normal along a Shape's clockwise cubic turns."""
    # The cubic pieces of both Shape contours meet tangentially. The two
    # adjoining cubic endpoints already span each straight plate edge.
    for cmd, coords in re.findall(r'([MLC])([^A-Z]+)', outline):
        values = list(map(float, coords.split()))
        if cmd == 'C':
            a, b, c = values[:2], values[2:4], values[4:]
            for t in (0, .5, 1):
                u = 1 - t
                x, y = (u**3*i + 3*u*u*t*j + 3*u*t*t*k + t**3*l for i, j, k, l in zip(p, a, b, c))
                dx, dy = (u*u*(j-i) + 2*u*t*(k-j) + t*t*(l-k) for i, j, k, l in zip(p, a, b, c))
                length = math.hypot(dx, dy)
                yield x, y, dy / length, -dx / length
        p = values[-2:]


def _contour_regions(doc, shape, outline):
    """Fit an affine field between adjacent normals on a sloped or organic face."""
    cx, cy = shape.x + shape.w / 2, shape.y + shape.h / 2
    knots = [(x - cx, y - cy, nx, ny) for x, y, nx, ny in _contour_knots(outline)]
    for i, (x, y, nx, ny) in enumerate(knots):
        u, v, mx, my = knots[i - 1]
        det = u*y - v*x
        if not det:  # The shared endpoint of consecutive cubic segments.
            continue
        # Map each boundary ray to its unit normal, the centre to zero.
        # Neighbours agree along the entire shared ray. Expand clips by a
        # pixel there to cover antialiasing, not the optical displacement.
        a, b = (mx*y - nx*v) / det, (my*y - ny*v) / det
        c, d = (nx*u - mx*x) / det, (ny*u - my*x) / det
        mask = (f'M{f(cx)} {f(cy)}L{f(cx + 2*u + 2*my)} {f(cy + 2*v - 2*mx)}'
                f'L{f(cx + 2*x - 2*ny)} {f(cy + 2*y + 2*nx)}Z')
        yield doc.clip(mask), (a, b, c, d, -cx*a - cy*c, -cx*b - cy*d)


def _liquid_samples(doc, shape, radius, silhouette, lip, reach, backdrop, trace_width):
    """Editable, local contour sampling. The centre and both lip endpoints stay in register."""
    sample = f'href="#{backdrop}" xlink:href="#{backdrop}"'
    hole = shape.d(radius, reach)
    # Anchor the aligned sample to the painted lip. Moving this clip with
    # the optical run can change how the renderer rounds tiny centre strokes.
    clear = doc.clip(shape.d(radius, lip * .5))
    yield (f'<g data-layer="Clear Face" clip-path="url(#{clear})">'
           f'<use data-layer="Aligned Backdrop Sample" {sample}/></g>')
    perimeter = doc.clip(silhouette + hole)
    # Match the footprint to the scene, not the lens diameter. Keep three
    # sigmas on either side within one ruling and never smear a whole lip.
    softness = doc.blur(min(trace_width / 6, lip * .12, 1.35) if shape.s >= 48 else .3)
    yield (f'<g data-layer="Perimeter Registration" clip-path="url(#{perimeter})">'
           f'<g data-layer="Optical Shoulder" filter="url(#{softness})">'
           f'<use data-layer="Perimeter Backdrop Sample" {sample}/>')
    if shape.s < 48:
        yield '</g></g>'
        return

    x, y, w, h = shape.x, shape.y, shape.w, shape.h
    optical_radius = min(max(radius, 1.6 * lip), shape.s / 2)
    irregular = shape.blob or shape.axo
    facets = tuple(_contour_regions(doc, shape, silhouette)) if irregular else ()
    if irregular:
        regions = ()
    elif optical_radius == w / 2 == h / 2:
        regions = (('', '', x + w / 2, y + h / 2, w / 2, h / 2),)
    else:
        # Hold the optical pivots apart when the actual corner disappears
        # inside the shoulder. This does not change the silhouette.
        regions = tuple(_liquid_regions(doc, shape, optical_radius))
    # sin² has zero slope at both joins. Preserve the area under the pulse
    # when the run shortens. On tight turns the radial map additionally
    # loses travel as the sample approaches the pivot; compensate only up
    # to a fifth of the lip so the returning image never folds over.
    amplitude = .115 * lip * (4 * lip / (3 * reach))
    if not irregular:
        amplitude *= max(1, 4 * lip / optical_radius)
    amplitude = min(amplitude, .2 * lip, 3.5)
    levels = math.ceil(amplitude / .35)  # subpixel steps, at most ten per half
    # Invert the profile at half steps. The perimeter supplies level zero.
    rising = [reach * math.asin(math.sqrt((i + .5) / levels)) / math.pi for i in range(levels)]
    depths = rising + [reach - depth for depth in reversed(rising)] + [reach]
    strengths = [*range(1, levels + 1), *range(levels - 1, -1, -1)]
    sample_blur = doc.blur(.4)
    for i, (outer, level) in enumerate(zip(depths, strengths), 1):
        amount = amplitude * level / levels
        depth = (outer + depths[i]) / 2
        clip = doc.clip(shape.d(radius, outer) + hole)
        # Resolve each complete sample before clipping. Otherwise partial mask
        # coverage blends every paint separately, drawing seams on dark fields.
        yield (f'<g data-layer="Refracted Lip {i}" clip-path="url(#{clip})">'
               f'<g data-layer="Contour Sample" filter="url(#{sample_blur})">')
        if level:
            for mask, field in facets:
                matrix = ' '.join(f'{base + amount * v:.5f}' for base, v in zip((1, 0, 0, 1, 0, 0), field))
                yield (f'<g data-layer="Local Normal" clip-path="url(#{mask})">'
                       f'<use data-layer="Bent Backdrop Sample" {sample} transform="matrix({matrix})"/></g>')
            for name, region, px, py, rx, ry in regions:
                if rx and ry:
                    sx = sy = amount / optical_radius
                else:
                    # Match the corner map at the shared normal in this band.
                    offset = amount * (1 - depth / optical_radius)
                    sx = offset / (rx - depth) if rx else 0
                    sy = offset / (ry - depth) if ry else 0
                transform = f'matrix({1 + sx:.5f} 0 0 {1 + sy:.5f} {f(-px * sx)} {f(-py * sy)})'
                if region:
                    yield f'<g data-layer="{name}" clip-path="url(#{region})">'
                yield f'<use data-layer="Bent Backdrop Sample" {sample} transform="{transform}"/>'
                if region:
                    yield '</g>'
        else:
            yield f'<use data-layer="Inner Registration Sample" {sample}/>'
        yield '</g></g>'
    yield '</g></g>'


def _rim_fragment(shape, radius, inset, target, a, b):
    """An open segment of an actual inset contour, closest to a normalized lighting target."""
    best = None
    for cmd, coords in re.findall(r'([MHVLC])([^A-Z]+)', shape.d(radius, inset)):
        values = list(map(float, coords.split()))
        if cmd == 'M':
            p = values
            continue
        if cmd == 'H':
            values.append(p[1])
        elif cmd == 'V':
            values.insert(0, p[0])
        q = values[-2:]
        if math.dist(p, q) > 1.5:
            u, v = ((p[0] + q[0]) / 2 - shape.x) / shape.w, ((p[1] + q[1]) / 2 - shape.y) / shape.h
            rank = (cmd != 'C', math.hypot(u - target[0], v - target[1]))
            if best is None or rank < best[0]:
                best = rank, p, values
        p = q
    if best is None:
        return ''
    _, p, values = best
    q = values[-2:]
    point = lambda pt: ' '.join(map(f, pt))
    if len(values) == 2:
        lerp = lambda t: [x + (y - x) * t for x, y in zip(p, q)]
        return f'M{point(lerp(a))}L{point(lerp(b))}'
    # Reparameterize a cubic using its positions and tangents at the new endpoints.
    def end(t, sign):
        u = 1 - t
        pos = [u**3 * x + 3 * u*u*t * c + 3 * u*t*t * d + t**3 * y
               for x, c, d, y in zip(p, values[:2], values[2:4], q)]
        tangent = [u*u * (c - x) + 2*u*t * (d - c) + t*t * (y - d)
                   for x, c, d, y in zip(p, values[:2], values[2:4], q)]
        return point(pos), point([x + sign * (b - a) * dx for x, dx in zip(pos, tangent)])
    start, c1 = end(a, 1)
    stop, c2 = end(b, -1)
    return f'M{start}C{c1} {c2} {stop}'


def _lip_striae(shape, radius, lip, ring):
    """Short polishing marks on the grazing shoulder, never across the transmitting face."""
    if shape.s < 56:
        return ''
    near, far = (.12, .14), (.87, .84)
    fragment = lambda inset, target, a, b: _rim_fragment(shape, radius, lip * inset, target, a, b)
    light = fragment(.30, near, .22, .42) + fragment(.53, near, .50, .69) + fragment(.60, far, .46, .60)
    dark = fragment(.43, near, .29, .45) + fragment(.70, far, .36, .56)
    return (f'<g data-layer="Lip Striae" clip-path="url(#{ring})">'
            f'<path data-layer="Stria Highlights" d="{light}" fill="none" stroke="#FFFFFF" '
            f'stroke-width=".62" stroke-opacity=".37" stroke-linecap="round"/>'
            f'<path data-layer="Stria Shadows" d="{dark}" fill="none" stroke="#526F84" '
            f'stroke-width=".53" stroke-opacity=".24" stroke-linecap="round"/></g>')


def surface(doc, material, shape, *, backdrop=None, tint=None, shadow=True, relief='shallow', trace_width=3,
            outline=None, feature_width=None, specimen=False):
    """Append one material surface.

    `shape` fixes the geometry across finishes. Only `specimen=True` selects a material's study form.
    For a custom face, give its bounding box as a plain Shape and its closed SVG path as `outline`.
    Holes use even-odd parity. Set `feature_width` to the width of a narrow arm to scale edge effects.
    Custom Liquid Glass keeps the backdrop aligned, including at openings.
    `relief`: 'planar' is front-facing and flat (surface behaviour, edge and a tight contact shadow only);
    'shallow' adds curvature shading, edge thickness and a soft cast shadow.
    `backdrop` is the id of a clean scene group for Frosted and Liquid Glass. For Liquid Glass,
    `trace_width` is the width in drawing units of a fine background stroke to preserve at the lip.
    `tint` is a caller's body colour (Ceramic, Clay, Enamel); it is never shifted."""
    _surface(doc, material, shape, backdrop=backdrop, shadow=shadow, relief=relief, outline=outline,
             feature_width=feature_width, tint=tint, trace_width=trace_width, specimen=specimen)


def _surface(doc, material, shape, *, backdrop, shadow, relief, outline, feature_width,
             tint=None, trace_width=None, specimen=False, outline_samples=None):
    if material not in RADIUS:
        raise ValueError(f'unknown material: {material}')
    if relief not in RELIEFS:
        raise ValueError(f'unknown relief: {relief}')
    s = shape.s
    r = shape.radius(material) if specimen else shape.radius()
    if outline is not None:
        if specimen or shape.blob or shape.axo or shape.r is not None:
            raise ValueError('outline needs a plain bounding Shape, not a second silhouette')
        # Accept path data, not markup. Each subpath must return to its start.
        if not re.fullmatch(r'\s*(?:[Mm][LlHhVvCcSsQqTtAa0-9eE.,+\s-]+[Zz]\s*)+', outline):
            raise ValueError('outline needs closed SVG subpaths (M…Z)')
        if feature_width is not None:
            if not 0 < feature_width <= s:
                raise ValueError('feature_width must be positive and fit the shorter side')
            s = feature_width
    elif feature_width is not None:
        raise ValueError('feature_width requires an outline')
    d = outline if outline is not None else shape.d(r)
    rule = ' fill-rule="evenodd"' if outline else ''
    k, q = doc.mode['edge_k'], relief == 'shallow'
    x, y, w, h = shape.x, shape.y, shape.w, shape.h
    out = [f'<g data-material="{material}" data-relief="{relief}">']
    add = out.append
    hair = f(max(.75, min(1.5, s * .006)))  # contour width

    def cast(dy, sd, opacity, dx=0):  # soft shadow away from the light: shallow relief only
        if shadow and q:
            add(_shadow(doc, d, dy, sd, opacity * k, dx=dx, layer='Cast Shadow', rule=rule))

    def contact(opacity):  # the tight shadow that grounds the object: both treatments
        if shadow:
            add(_shadow(doc, d, max(.6, s * .012), max(.6, s * .012), opacity * k, layer='Contact Shadow', rule=rule))

    def body(fill, extra=''):
        add(f'<path data-silhouette="1" data-layer="Base" d="{d}"{rule} fill="{fill}"{extra}/>')

    def contour(color, opacity):
        add(f'<path data-layer="Contour" d="{d}" fill="none" stroke="{color}" stroke-opacity="{f(opacity)}" stroke-width="{hair}"/>')

    def rim(layer, inset, paint, width):
        # There is no general inset for a concave path: clip the inner half
        # of a double-width stroke. This also lights the inside of each hole.
        if outline:
            add(f'<g data-layer="{layer}" clip-path="url(#{doc.clip(d)})">'
                f'<path data-layer="Edge Light" d="{d}" fill="none" stroke="url(#{paint})" '
                f'stroke-width="{f(2 * float(width))}" stroke-linejoin="round"/></g>')
        else:
            add(f'<path data-layer="{layer}" d="{shape.d(r, inset)}" fill="none" stroke="url(#{paint})" stroke-width="{width}"/>')

    def lune(sh, dx, dy, inset=0):
        """Path attributes for the sliver left uncovered by a shifted copy, inside the face clip."""
        if outline:
            # Translate the complement, not the path's individual commands.
            # Pad past the shift and blur so the enclosing box never shows.
            pad = s + 4
            box = f'M{f(x-pad)} {f(y-pad)}H{f(x+w+pad)}V{f(y+h+pad)}H{f(x-pad)}Z'
            return f'd="{d}{box}" transform="translate({f(dx)} {f(dy)})"'
        return f'd="{sh.d(r, inset)}{sh.moved(dx, dy).d(r, inset)}"'

    def glancing(sh, layer, target, inset, a, b, color, opacity, width):
        """A tapered light on a turn. Never stretch a spot across the flat of a long capsule."""
        if outline:
            # No assumption about the number, winding or parametrization of turns.
            spot = doc.glow([f'0 {color} {opacity}', f'1 {color} 0'], *target, .26)
            rim(layer, 0, spot, width)
            return
        fragment = _rim_fragment(sh, r, inset, target, a, b)
        if 'C' in fragment:
            paint = doc.grad([f'0 {color} 0', f'.36 {color} {opacity}', f'.66 {color} {opacity}', f'1 {color} 0'],
                             x2=1, y2=0)
            add(f'<path data-layer="{layer}" d="{fragment}" fill="none" stroke="url(#{paint})" '
                f'stroke-width="{f(width)}" stroke-linecap="round"/>')

    fine = lambda v: f(max(.8, min(1.6, s * v)))  # an edge line that keeps its weight relative to the object

    if material == 'flat':
        body(tint and '@tint@' or SURFACE, f' stroke="{doc.mode["flat_stroke"]}" stroke-width="{f(doc.mode["flat_w"])}"')

    # ---- Matte: porcelain white. Light scatters; form reads from diffuse shade and a grounded shadow. ----
    elif material == 'matte-ceramic':
        # Dense fired porcelain: a white face under one broad pool of light, a narrow band of shade where
        # the far edge turns away, and a fine lit chamfer on the near edge turn only. No sheen, no grain.
        clip = doc.clip(d)
        cast(s * .052, s * .057, .17, dx=s * .022)
        contact(.25)
        body('@tint@' if tint else f"url(#{doc.grad(['0 #FCFCFA', '.46 #F7F7F5', '.83 #E0E2E3', '1 #EEEFF0'], x2=.56)})")
        pool = doc.glow([f'0 #FFFFFF {.25 if tint else 1}', '.42 #FFFFFF .18', '1 #FFFFFF 0'], .31, .23, .59)
        add(f'<path data-layer="Light Pool" d="{d}"{rule} fill="url(#{pool})"/>')
        if q:
            shade = doc.grad(['0 #A9AEB3 0', '.35 #A9AEB3 .24', '.78 #858A91 .92', '1 #A9AEB3 .82'], x2=.65)
            add(_inner(doc, d, clip, f'url(#{shade})', s * .09, s * .035, .78, dx=-s * .011, dy=-s * .02,
                       layer='Shaded Inner Rim', detail='Inner Shadow'))
        chamfer = doc.grad(['0 #FFFFFF 1', '.32 #FFFFFF .92', '.46 #FFFFFF 0', '.64 #FFFFFF 0', '1 #F7F7F5 .55'], x2=.65)
        rim('Chamfer', .9, chamfer, fine(.007))
        contour('#8C9298', .7 * k)

    elif material == 'soft-clay':
        # Unglazed white clay: the same neutral white with a slower rolloff. Light and shade ease over a
        # wide band and no edge is crisp. It sits on its own soft shadow; it does not glow.
        clip = doc.clip(d)
        cast(s * .061, s * .079, .17, dx=s * .026)
        contact(.15)
        body('@tint@' if tint else f"url(#{doc.grad(['0 #F6F6F3', '.3 #FAFAF8', '.76 #DFE0E1', '1 #D0D2D5'], x2=.62)})")
        if q:  # Two broad, opposing fields follow the silhouette, not its bounding box.
            light = doc.grad(['0 #FFFFFF', '.42 #FFFFFF .48', '.64 #FFFFFF 0'], x2=.6)
            shade = doc.grad(['.16 #A9AEB3 .08', '.48 #979CA1 .4', '.87 #858A91 .96', '1 #A9AEB3 .5'], x2=.6)
            add(_inner(doc, d, clip, f'url(#{light})', s * .23, s * .081, .92, dx=s * .03, dy=s * .042,
                       layer='Lit Inner Rim', detail='Diffuse Highlight'))
            add(_inner(doc, d, clip, f'url(#{shade})', s * .24, s * .086, .76, dx=-s * .018, dy=-s * .03,
                       layer='Shaded Inner Rim', detail='Inner Shadow'))
        contour('#989CA0', .5 * k)

    elif material == 'satin-metal':
        # Satin anodised metal: one broad directional highlight, with a fine foil-like lay
        # that catches the light under enlargement. Small faces keep only the broad sweep.
        cast(s * .045, s * .045, .18, dx=s * .01)
        contact(.24)
        body(f"url(#{doc.grad(['0 #C4C8CB', '.18 #E5E7E8', '.45 #EAEBEB', '.74 #B9BEC3', '.94 #DADCDE', '1 #C2C6CA'])})")
        along = doc.grad(['0 #FFFFFF 0', '.21 #FFFFFF .5', '.34 #FFFFFF .93', '.54 #FFFFFF .09',
                          '.72 #858A90 .16', '.93 #FFFFFF .28', '1 #FFFFFF 0'], x1=.04, x2=.21)
        add(f'<path data-layer="Directional Sweep" d="{d}"{rule} fill="url(#{along})"/>')
        add(_satin_grain(doc, shape, d))
        if q:
            add(_inner(doc, d, doc.clip(d), '#747A80', s * .031, s * .012, .46, dy=-s * .009,
                       layer='Rolled Edge', detail='Machined Bevel'))
        edge = doc.grad(['0 #FFFFFF 1', '.28 #FFFFFF .3', '.5 #FFFFFF 0', '.72 #7B8187 .15', '1 #7B8187 .6'], x2=.5, y2=1)
        rim('Rim', .6, edge, fine(.006))
        contour('#7F858B', .7)

    # ---- Polished: champagne silver. One painted studio: a warm lit field, a crisp edge, neutral shade. ----
    elif material == 'soft-polished-metal':
        # Broad softbox above a silver floor. Its lower edge turns with the two shoulders;
        # place the warm falloff on that same curve rather than tinting the shaded half.
        clip = doc.clip(d)
        cast(s * .055, s * .05, .2, dx=s * .012)
        contact(.22)
        body(f"url(#{doc.grad(['0 #C4C6C8', '.47 #8E9297', '.58 #A8AAAE', '.78 #C4C6C8', '1 #F2F3F4'], x2=.08)})")
        dip, drop = min(max(r * 1.55, s * .08), w * .5), min(max(r * .55, s * .04), h * .18)
        hy = y + h * .44
        horizon = (f'M{f(x - 1)} {f(hy + drop)}C{f(x + dip * .12)} {f(hy + drop * .28)} {f(x + dip * .54)} {f(hy)} {f(x + dip)} {f(hy)}'
                   f'H{f(x + w - dip)}C{f(x + w - dip * .48)} {f(hy)} {f(x + w - dip * .08)} {f(hy + drop * .16)} {f(x + w + 1)} {f(hy + drop * .73)}')
        sky = doc.grad(['0 #ADB1B6', '.19 #CDD0D3', '.49 #FFFFFF', '.65 #FFFCF4', '.81 #EDE3CF', '1 #CCCFD2'], x1=.37, x2=.55)
        falloff = doc.grad(['0 #EDE3CF .1', '.3 #E4CDA6', '.78 #EAD6B4', '1 #FFFCF4 .12'], x2=1, y2=0)
        spec = doc.grad(['0 #FFFFFF 0', '.16 #FFFFFF 1', '.62 #FFFFFF .96', '.98 #FFFFFF 0'], x2=1, y2=0)
        glint = doc.grad(['0 #FFFFFF 0', '.13 #FFFFFF 1', '.18 #FFFFFF .95', '.26 #FFFFFF 0'], x2=1, y2=1)
        add(f'<g data-layer="Studio Reflection" clip-path="url(#{clip})">'
            f'<path data-layer="Floor Bounce" {lune(shape, -s * .028, -s * .126)} fill-rule="evenodd" fill="#F8F9FA" '
            f'opacity=".88" filter="url(#{doc.blur(s * .038)})"/>'
            f'<path data-layer="Reflection" d="{horizon}V{f(y - h * .1)}H{f(x - 1)}Z" '
            f'fill="url(#{sky})" filter="url(#{doc.blur(s * .019)})"/>'
            f'<path data-layer="Horizon Falloff" d="{horizon}" fill="none" stroke="url(#{falloff})" '
            f'stroke-width="{f(s * .065)}" transform="translate(0 {f(-s * .037)})" filter="url(#{doc.blur(s * .018)})"/>'
            f'<path data-layer="Specular Horizon" d="{horizon}" fill="none" stroke="url(#{spec})" stroke-width="{f(max(.9, s * .012))}"/>')
        if outline:
            rim('Corner Glint', 0, glint, max(1, s * .015))
        else:
            add(f'<path data-layer="Corner Glint" d="{shape.d(r, s * .041)}" fill="none" stroke="url(#{glint})" '
                f'stroke-width="{f(max(1, s * .015))}" filter="url(#{doc.blur(s * .003)})"/>')
        add('</g>')
        if q:
            add(_inner(doc, d, clip, '#73777D', s * .059, s * .018, .56, dx=-s * .008, dy=-s * .012,
                       layer='Shaded Inner Rim', detail='Inner Shadow'))
        edge = doc.grad(['0 #FFFFFF 1', '.3 #FFFFFF .6', '.5 #FFFFFF .05', '.82 #FFFCF4 .25', '1 #FFFCF4 .75'], x2=1, y2=1)
        rim('Rim', .8, edge, fine(.008))
        contour('#777B80', .75)

    elif material == 'mirror-chrome':
        # Opt-in, high drama: a calm studio reflected in a still, gently convex face. One dark sweep that
        # drifts across the middle, a broad light above it, a floor bounce below.
        clip = doc.clip(d)
        cast(s * .06, s * .045, .28)
        base = doc.grad(['0 #FFFFFF', '.34 #D9D9D9', '.62 #919191', '1 #EBEBEB'], x2=.35, y2=1)
        body(f'url(#{base})')
        add(f'<g data-layer="Studio Reflection" clip-path="url(#{clip})">'
            f'<path data-layer="Reflection Sweep" d="M{f(x - w * .1)} {f(y + h * .57)}C{f(x + w * .30)} {f(y + h * .45)} {f(x + w * .62)} {f(y + h * .68)} {f(x + w * 1.1)} {f(y + h * .50)}'
            f'V{f(y + h * .68)}C{f(x + w * .62)} {f(y + h * .90)} {f(x + w * .30)} {f(y + h * .66)} {f(x - w * .1)} {f(y + h * .80)}Z" '
            f'fill="#1A1A1A" opacity=".9" filter="url(#{doc.blur(s * .02)})"/>'
            f'<path data-layer="Key Light" d="M{f(x - w * .1)} {f(y + h * .22)}C{f(x + w * .30)} {f(y + h * .12)} {f(x + w * .62)} {f(y + h * .30)} {f(x + w * 1.1)} {f(y + h * .16)}" '
            f'fill="none" stroke="#FFFFFF" stroke-width="{f(s * .17)}" opacity=".95" filter="url(#{doc.blur(s * .035)})"/>'
            f'<path data-layer="Floor Bounce" d="M{f(x)} {f(y + h * .97)}C{f(x + w * .35)} {f(y + h * .88)} {f(x + w * .65)} {f(y + h * 1.0)} {f(x + w)} {f(y + h * .90)}" '
            f'fill="none" stroke="#F6F6F6" stroke-width="{f(s * .09)}" opacity=".9" filter="url(#{doc.blur(s * .028)})"/>'
            # Fine structure a real mirror shows: a thin far-wall line, a crisp glint under the sweep, one hot spot.
            f'<path data-layer="Far-Wall Reflection" d="M{f(x - w * .1)} {f(y + h * .41)}C{f(x + w * .30)} {f(y + h * .31)} {f(x + w * .62)} {f(y + h * .50)} {f(x + w * 1.1)} {f(y + h * .35)}" '
            f'fill="none" stroke="#2F2F2F" stroke-width="{f(max(.8, s * .014))}" opacity=".45" filter="url(#{doc.blur(s * .005)})"/>'
            f'<path data-layer="Specular Sweep" d="M{f(x - w * .1)} {f(y + h * .845)}C{f(x + w * .30)} {f(y + h * .70)} {f(x + w * .62)} {f(y + h * .94)} {f(x + w * 1.1)} {f(y + h * .72)}" '
            f'fill="none" stroke="#FFFFFF" stroke-width="{f(max(.8, s * .012))}" opacity=".9" filter="url(#{doc.blur(s * .004)})"/>'
            f'<ellipse data-layer="Corner Glint" cx="{f(x + w * .27)}" cy="{f(y + h * .17)}" rx="{f(w * .08)}" ry="{f(h * .028)}" fill="#FFFFFF" '
            f'transform="rotate(-8 {f(x + w * .27)} {f(y + h * .17)})" filter="url(#{doc.blur(s * .006)})"/></g>')
        add(_inner(doc, d, clip, '#111111', s * .05, s * .015, .5, layer='Inner Rim', detail='Inner Shadow'))
        edge = doc.grad(['0 #FFFFFF .92', '.5 #FFFFFF .12', '1 #FFFFFF .78'], x2=1, y2=1)
        rim('Rim', .7, edge, 1.35)
        add(f'<path data-layer="Contour" d="{d}" fill="none" stroke="#5D5D5D" stroke-opacity=".65" stroke-width=".75"/>')

    elif material == 'liquid-chrome':
        # A bent studio card and its dark neighbour share one edge. The far
        # edge pinches at the inflection, then widens as it hooks up the side.
        blob = shape
        if specimen and not (shape.axo or shape.blob or shape.r is not None):
            blob = Shape(x, y, w, h, blob=.16, seed=shape.seed)
            d = blob.d(r)
        clip = doc.clip(d)
        cast(s * .06, s * .045, .24)
        contact(.2)
        floor = doc.glow(['0 #FFFFFF', '.19 #F3F4F5', '.39 #BEC0C4', '.61 #575B61',
                          '.85 #C4C6C8', '1 #F9FAFB'], .42, .84, .81)
        body(f'url(#{floor})')
        light = doc.glow(['0 #FFFFFF', '.26 #FFFCF4', '.45 #EDE3CF', '.61 #FBFCFD',
                          '.84 #8B8F94', '1 #51555A'], .37, .91, .91)
        flag = doc.grad(['0 #C4C6C8', '.16 #45494F', '.34 #93979D', '.53 #51555B', '.71 #393D42',
                         '.83 #60646A', '1 #989CA1 0'], x2=1, y2=.16)
        spec = doc.grad(['0 #FFFFFF 0', '.24 #FFFFFF 1', '.54 #FFFFFF 1', '.85 #FFFFFF .2', '1 #FFFFFF 0'],
                        x2=1, y2=0)
        # Limit the rise on tall parts and the width of the turn on capsules.
        turn = min(w, s * 1.35)
        rise = min(h, s * 1.35)
        cx, cy = x + w * .5, y + h * .5
        left, right = x - 1, x + w
        hook = right - turn * (.32 if blob.blob else .25)
        tilt = 0
        if s >= 48 and (shape.axo or shape.blob):
            # Follow the whole contour rather than either extreme knot,
            # which can jump across a concavity. Fit a centreline through
            # the turns and limit the sweep to the visible face.
            knots = list(_contour_knots(d))
            tilt = sum((u - cx) * (v - cy) for u, v, *_ in knots) / sum((u - cx)**2 for u, *_ in knots)
            right = max(knots)[0]
            turn = min(turn, right - min(knots)[0])
            rise = min(rise, max(p[1] for p in knots) - min(p[1] for p in knots))
            hook = right - turn * .34
        # End beyond the silhouette: a straight closing segment inside a tall
        # face would look like the cut edge of a sheet laid over the silver.
        def point(u, v):
            return f'{f(u)} {f(cy + v * rise + (u - cx) * tilt)}'
        seam = (f'M{point(left, -.23)}C{point(x + .08 * turn, .49)} {point(cx - .23 * turn, .07)} {point(cx, .006)}'
                f'C{point(cx + .23 * turn, -.058)} {point(right + .04 * turn, .22)} {f(hook)} {f(y - 1)}')
        return_edge = (f'C{point(right + .16 * turn, .32)} {point(cx + .26 * turn, -.012)} {point(cx, .054)}'
                       f'C{point(cx - .26 * turn, .12)} {point(x + .04 * turn, .82)} {point(left, -.23)}Z')
        add(f'<g data-layer="Flowing Reflection" clip-path="url(#{clip})">'
            f'<path data-layer="Reflected Softbox" d="{seam}H{f(left)}Z" fill="url(#{light})"/>'
            f'<path data-layer="Reflection Fold" d="{seam}{return_edge}" fill="url(#{flag})" filter="url(#{doc.blur(s * .005)})"/>'
            f'<path data-layer="Specular Fold" d="{seam}" fill="none" stroke="url(#{spec})" stroke-width="{f(max(.85, s * .012))}"/>')
        if s >= 48:
            shade = doc.grad(['0 #46494E 0', '.23 #484C52 .98', '.5 #6B6F74 .3', '.78 #73777C 0'], x2=.92, y2=.37)
            add(f'<path data-layer="Reflected Side" {lune(blob, s * .12, s * .14)} fill-rule="evenodd" '
                f'fill="url(#{shade})" filter="url(#{doc.blur(s * .012)})"/>')
            low = doc.grad(['0 #6C7076 0', '.32 #52565B .11', '.66 #43474D .94', '.9 #6D7177 0'], x2=1, y2=.1)
            add(f'<path data-layer="Floor Turn" {lune(blob, -s * .117, -s * .11)} fill-rule="evenodd" '
                f'fill="url(#{low})" filter="url(#{doc.blur(s * .008)})"/>')
            glancing(blob, 'Floor Glint', (.85, .88), s * .088, .12, .87, '#FFFFFF', .84, max(.85, s * .011))
        bounce = doc.grad(['0 #FFFFFF .1', '.31 #FFFFFF .49', '.59 #FFFFFF 1', '.84 #FFFFFF .76', '1 #FFFFFF .09'],
                          x1=.95, x2=.3)
        add(f'<path data-layer="Floor Bounce" {lune(blob, -s * .048, -s * .067)} fill-rule="evenodd" '
            f'fill="url(#{bounce})" filter="url(#{doc.blur(s * .011)})"/>'
            f'<path data-layer="Pale Reflex" {lune(blob, s * .045, s * .038)} fill-rule="evenodd" fill="#FFFFFF" '
            f'opacity=".89" filter="url(#{doc.blur(s * .009)})"/>')
        # A deep inset on a tight corner collapses the turn into a tick.
        glancing(blob, 'Corner Glint', (.14, .15), min(s * .115, r * .48), .24, .92,
                 '#FFFFFF', .98, max(.8, s * .023))
        add('</g>')
        add(_inner(doc, d, clip, '#6A6E73', s * .04, s * .014, .28, layer='Inner Rim', detail='Inner Shadow'))
        edge = doc.grad(['0 #FFFCF4 .95', '.45 #FFFFFF .1', '1 #FFFFFF .6'], x2=1, y2=1)
        if outline:
            rim('Rim', .7, edge, fine(.008))
        else:
            add(f'<path data-layer="Rim" d="{blob.d(r, .7)}" fill="none" stroke="url(#{edge})" stroke-width="{fine(.008)}"/>')
        contour('#5F6368', .65)

    elif material == 'glossy-enamel':
        # White lacquer under a clear coat. The body is calm and neutral; the coat shows one compact
        # highlight that takes its shape from the lit corner (broad along the top, a hairline down the
        # side), a thin lit top edge and a champagne bounce that hugs the lower contour.
        clip = doc.clip(d)
        cast(s * .055, s * .05, .18, dx=s * .012)
        contact(.2)
        if tint:
            body('@tint@')
            add(f"<path data-layer=\"Coat Shade\" d=\"{d}\"{rule} fill=\"url(#{doc.grad(['0 #FFFFFF .18', '.5 #FFFFFF 0', '1 #151515 .16'])})\"/>")
        else:
            body(f"url(#{doc.grad(['0 #D3D6D9', '.23 #E6E8EA', '.53 #F9F9F7', '.8 #D0D2D5', '1 #E3E4E5'], x2=.3)})")
        if q:
            add(_inner(doc, d, clip, '#85898F', s * .116, s * .052, .52, dx=-s * .014, dy=-s * .02,
                       layer='Shaded Inner Rim', detail='Inner Shadow'))
        add(f'<g data-layer="Low Reflection" clip-path="url(#{clip})">'
            f'<path data-layer="Champagne Bounce" {lune(shape, -s * .034, -s * .125)} fill-rule="evenodd" fill="#F7E8CB" opacity=".9" '
            f'filter="url(#{doc.blur(s * .031)})"/></g>')
        add(_inner(doc, d, clip, '#FFFFFF', s * .033, s * .008, .9, dy=s * .014,
                   layer='Lit Inner Rim', detail='Clear-Coat Highlight'))
        sheen = doc.grad(['0 #FFFFFF .1', '.11 #FFFFFF 1', '.22 #FFFFFF .98', '.34 #FFFFFF 0'], x2=1, y2=1)
        if outline:
            add(f'<g data-layer="Coat" clip-path="url(#{clip})">')
        add(f'<path data-layer="Specular Sheen" {lune(shape, s * .021, s * .087, s * .058)} fill-rule="evenodd" '
            f'fill="url(#{sheen})" filter="url(#{doc.blur(s * .004)})"/>')
        if outline:
            add('</g>')
        edge = doc.grad(['0 #FFFFFF .9', '.35 #FFFFFF 0', '.78 #FFFCF4 0', '1 #FFFCF4 .7'], x2=1, y2=1)
        rim('Rim', .8, edge, fine(.007))
        contour('#8A8D91', .65)

    # ---- Glassy: ice blue. A near-neutral centre; the colour gathers where the glass is thick. ----
    elif material == 'silver-glass':
        # The glass-design signature: a pale silvered pane. Its density gathers at the lateral edges as
        # slivers of the outline, fullest at mid height and gone at the corners, lighter on the lit side.
        # The rim is bright along the top, brightest at the lit corner, with a quieter reflex below. One
        # functional outline. A pane, not an object: no shadow.
        clip = doc.clip(d)
        face = doc.grad(['0 #EFF5F9', '.23 #FBFCFD', '.72 #E2EBF2', '.9 #EDF3F7', '1 #F9FCFF'], x2=.12)
        a = s * .116
        rw = min(s * .06, max(1.4, min(3, s * .014)))
        rim_paint = doc.grad(['0 #FFFFFF', '.14 #F9FCFF', '.32 #7C9BB1', '.7 #7C9BB1', '.9 #E5EFF7', '1 #F9FCFF'])
        lit = doc.grad(['0 #FFFFFF 1', '.2 #FFFFFF 0', '.84 #FFFFFF 0', '1 #FFFFFF .7'], x2=1, y2=1)
        glint = doc.grad(['0 #FFFFFF', '.26 #FFFFFF 0', '.78 #FFFFFF 0', '1 #FFFFFF .9'], x2=.35)
        backing = doc.grad(['0 #8EA9BD 0', '.24 #8EA9BD .84', '.56 #63839C', '.8 #8EA9BD .7', '1 #8EA9BD 0'])
        body(f'url(#{face})', ' stroke="#5F7C91" stroke-width="1.15"')
        add(f'<g data-layer="Silvered Edges" clip-path="url(#{clip})">'
            f'<path data-layer="Lit Side" {lune(shape, a, 0)} fill-rule="evenodd" fill="url(#{backing})" opacity=".54" filter="url(#{doc.blur(a * .4)})"/>'
            f'<path data-layer="Shaded Side" {lune(shape, -a, 0)} fill-rule="evenodd" fill="url(#{backing})" opacity=".79" filter="url(#{doc.blur(a * .37)})"/></g>')
        if q:
            add(_inner(doc, d, clip, '#8EA9BD', s * .07, s * .035, .2, layer='Inner Rim', detail='Inner Shade'))
        rim('Rim', rw * .5 + .6, rim_paint, f(rw))
        rim('Rim Light', rw * .5 + .6, lit, f(rw))
        rim('Specular Glint', rw + 1.6, glint, fine(.006))

    elif material == 'frosted-glass':
        # A sheet that scatters: the scene behind arrives softened, still legible as a shape, under a
        # milky veil that is whitest toward the light. The lip is denser, lit toward the light and ice
        # blue where it is thick. No grain.
        clip = doc.clip(d)
        lip = max(3, s * .045)
        cast(s * .045, s * .05, .12, dx=s * .01)
        contact(.1)
        if backdrop:
            add(f'<g data-layer="Frosted Backdrop" clip-path="url(#{clip})"><use data-layer="Diffused Backdrop Sample" '
                f'href="#{backdrop}" xlink:href="#{backdrop}" filter="url(#{doc.blur(max(2, s * .024))})"/></g>')
        veil = doc.grad(['0 #FFFFFF .74', '.52 #F9FCFF .32', '.84 #D6E6F2 .47', '1 #F9FCFF .59']
                        if backdrop else ['0 #FDFEFF', '1 #EAF2F8'], x2=.38)
        body(f'url(#{veil})')
        add(f"<path data-layer=\"Veil Highlight\" d=\"{d}\"{rule} fill=\"url(#{doc.glow(['0 #FFFFFF .62', '1 #FFFFFF 0'], .22, .16, .52)})\"/>")
        band = doc.grad(['0 #FFFFFF .95', '.31 #FFFFFF .48', '.58 #B6CEDF .28', '.83 #7C9BB1 .61', '1 #F9FCFF .8'], x2=.7)
        if outline:
            rim('Frosted Lip', 0, band, lip)
        else:
            seam = doc.grad(['0 #FFFFFF', '.46 #FFFFFF .06', '.74 #FFFFFF .7', '1 #7C9BB1 .3'], x2=.7)
            add(f'<path data-layer="Frosted Lip" d="{d}{shape.d(r, lip)}" fill-rule="evenodd" fill="url(#{band})"/>')
            add(f'<path data-layer="Lip Seam" d="{shape.d(r, lip)}" fill="none" stroke="url(#{seam})" stroke-width="{fine(.0045)}"/>')
        if q:
            add(_inner(doc, d, clip, '#8EA9BD', s * .113, s * .051, .56, dy=-s * .016, layer='Inner Rim', detail='Inner Shade'))
        edge = doc.grad(['0 #FFFFFF 1', '.18 #FFFFFF .6', '.5 #8EA9BD .75', '.82 #FFFFFF .55', '1 #FFFFFF .95'])
        rim('Rim', .9, edge, fine(.008))
        contour('#6F8798', .6 * k)

    elif material == 'liquid-glass':
        # The flat centre transmits in place. Tint and polish are concentrated at the rounded shoulder.
        # Limit the inset for micro shapes and the shallow altitude of steep axonometric plates.
        lip = min(max(3, s * .09), s * .20)
        if shape.axo:
            lip = min(lip, .10 * w * h / math.hypot(w, h))
        # Let oblique lines settle beyond the painted edge without thickening
        # the rim. Extend only where at least three such runs fit the radius.
        bending = backdrop and not outline and s >= 48
        reach = lip
        if bending and not (shape.axo or shape.blob):
            reach = max(lip, min(.12 * s, r / 3))
        clip = doc.clip(d)
        cast(s * .06, s * .05, .13, dx=s * .01)
        contact(.12)
        if backdrop:
            if outline:
                add(f'<g data-layer="Clear Face" clip-path="url(#{clip})">'
                    f'<use data-layer="Aligned Backdrop Sample" href="#{backdrop}" xlink:href="#{backdrop}"/>')
                if outline_samples is not None:
                    out.extend(outline_samples(doc, outline, backdrop, lip, s))
                add('</g>')
            else:
                out.extend(_liquid_samples(doc, shape, r, d, lip, reach, backdrop, trace_width))
            body('none')
        else:
            body(f"url(#{doc.grad(['0 #F9FCFF', '1 #E5EFF7'])})")
        # A blue grazing reflection and a narrow, broken pale return sit over the *same*
        # registered scene. The stops alternate with direction, not with screen distance.
        shoulder = doc.grad(['0 #547A9D .8', '.23 #8EAFC9 .52', '.47 #486F93 .27', '.68 #9ABBD5 .52',
                             '.86 #406687 .88', '1 #6285A2 .62'], x2=.61)
        # The strongest absorption lies *inside* the shoulder. Stacking it on the
        # outline would erase fine, low-contrast lines at grazing incidence.
        shoulder_d = d if outline else shape.d(r, lip * .31)
        add(_inner(doc, shoulder_d, clip, f'url(#{shoulder})', lip * (1.1 if outline else .48), lip * .23, .94,
                   layer='Liquid Lip', detail='Shoulder Shade'))
        glancing(shape, 'Specular Glint', (.12, .14), lip * .16, .06, .91, '#FFFFFF', .86, min(2.1, max(.92, lip * .09)))
        glancing(shape, 'Grazing Return', (.12, .87), lip * .32, .16, .85, '#F9FCFF', .52, max(.66, lip * .078))
        glancing(shape, 'Inner Caustic', (.87, .84), lip * .74, .16, .86, '#F0F7FC', .64, min(2, max(.7, lip * .085)))
        if not outline and s >= 56:
            add(_lip_striae(shape, r, lip, doc.clip(d + shape.d(r, reach))))
        # A dense outline masks one side of a fine transmitted stroke, then
        # the other, making its centre jump even when the sample is smooth.
        contour('#496B88', (.3 if bending else .56) * k)

    out.append('</g>')
    doc.add(doc.paint(''.join(out)).replace('@tint@', tint or ''))


# ---- Spatial: optional. Use it only when thickness or layering is itself the information. ----
# The turned edge of a plate, per material: left-to-right tones, and the contour colour if it has one.
_METAL = ['0 #202020', '.18 #969696', '.42 #F7F7F7', '.6 #626262', '.82 #ECECEC', '1 #202020']
_SOFT = ['0 #A8AAAE', '.22 #D5D6D7', '.44 #C4C6C8', '.5 #FFFCF4', '.56 #B9BBBE', '.85 #EDE3CF', '1 #A8AAAE']
WALL = {
    'flat': (['0 #F4F4F4', '1 #F4F4F4'], EDGE),
    'soft-clay': (['0 #E6E5E1', '.4 #DFDEDA', '.6 #CFCFCC', '1 #C3C4C3'], None),  # diffuse: lit left, shaded right
    'matte-ceramic': (['0 #F0F0EE', '.4 #E9E9E8', '.6 #D9DADA', '1 #CDCFD0'], None),
    'satin-metal': (['0 #9AA0A5', '.3 #E3E6E8', '.7 #C3C7CB', '1 #8E9499'], '#7F858B'),
    'soft-polished-metal': (_SOFT, '#777B80'),
    'mirror-chrome': (_METAL, '#555555'),
    'liquid-chrome': (_SOFT, '#777B80'),
    'glossy-enamel': (['0 #C9C6BE', '.35 #F3EEE2', '1 #B9B8B4'], '#8A8D91'),
    'silver-glass': (['0 #7C9BB1', '.3 #EAF2F8', '.7 #F9FCFF', '1 #7C9BB1'], '#5F7C91'),
    'frosted-glass': (['0 #8EA9BD .6', '.25 #FFFFFF .5', '.5 #FFFFFF .3', '1 #8EA9BD .65'], '#6F8798'),
    'liquid-glass': (['0 #8EA9BD .55', '.22 #FFFFFF .3', '.5 #FFFFFF .12', '.78 #FFFFFF .28', '1 #8EA9BD .6'], '#5F7C91'),
}


def plate(doc, material, shape, t, *, backdrop=None, shadow=True):
    """Spatial: a surface with visible thickness `t`: its turned edge below, the face on top."""
    r = shape.radius()
    low = shape.moved(0, t)
    half = shape.w / 2
    if shape.axo:  # the rounded tips stop short of the box
        half *= 1 - .2929 * max(.05, min(.9, r * 2.83 / shape.w))
    cx, cy = shape.x + shape.w / 2, shape.y + shape.h / 2
    sweep = shape.d(r) + low.d(r) + f'M{f(cx - half)} {f(cy)}H{f(cx + half)}v{f(t)}H{f(cx - half)}Z'
    stops, line = WALL[material]
    out = f'<g data-material="{material}" data-relief="spatial">'
    if shadow:
        k = doc.mode['edge_k']
        out += (_shadow(doc, low.d(r), shape.s * .10, shape.s * .09, .2 * k, layer='Cast Shadow')
                + _shadow(doc, low.d(r), shape.s * .02, shape.s * .02, .18 * k, layer='Contact Shadow'))
    out += f'<path data-layer="Turned Edge" d="{sweep}" fill="url(#{doc.grad(stops, x2=1, y2=0)})"/>'
    if line:  # the lower contour only: stroking the whole sweep would draw construction lines inside a glass edge
        out += f'<path data-layer="Lower Contour" d="{low.d(r)}" fill="none" stroke="{line}" stroke-width=".9" stroke-opacity=".7"/>'
    out += '</g>'
    doc.add(doc.paint(out))
    surface(doc, material, shape, backdrop=backdrop, shadow=False)


def layers(doc, parts, *, backdrop=None):
    """Spatial: plates that are real layers, listed bottom to top as (material, shape, thickness).
    Each glass layer samples the scene plus the layers already drawn beneath it."""
    below = backdrop
    for n, (material, shape, t) in enumerate(parts):
        doc.n += 1
        ident = f'layer{doc.n}'  # plate() advances doc.n, so fix this layer's number first
        doc.add(f'<g id="{ident}">')
        plate(doc, material, shape, t, backdrop=below, shadow=n == 0)
        doc.add('</g>')
        if backdrop and n < len(parts) - 1:
            doc.defs.append(f'<g id="{ident}-under"><use href="#{below}" xlink:href="#{below}"/>'
                            f'<use href="#{ident}" xlink:href="#{ident}"/></g>')
            below = f'{ident}-under'


def text(x, y, s, size, *, weight=400, fill=INK, anchor='start'):
    s = str(s).replace('&', '&amp;').replace('<', '&lt;')
    return f'<text x="{f(x)}" y="{f(y)}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


FONT = 'Inter, "Noto Sans", "Helvetica Neue", Arial, sans-serif'
ACCENT, ACCENT_INK = '#80C5FF', '#1C4B70'

def backdrop(doc, traces='', under='', ident='scene'):
    """The clean scene that Frosted and Liquid Glass sample by id: atmosphere, parents (`under`) and
    optional purposeful traces. Nothing that is information goes in here."""
    doc.add(f'<g id="{ident}"><g data-background="{doc.background}">{atmosphere(doc)}</g>{under}'
            + (f'<path data-layer="Backdrop Trace" d="{traces}" stroke="#66737F" stroke-width="4" stroke-linecap="round" fill="none"/>' if traces else '')
            + '</g>')
    return ident


def arrow_marker(doc, size=10):
    doc.defs.append(f'<marker id="arrow" viewBox="0 0 10 10" markerWidth="{f(size)}" markerHeight="{f(size)}" refX="9.5" refY="5" orient="auto" '
                    f'markerUnits="userSpaceOnUse"><path d="M0 0 10 5 0 10Z" fill="{doc.ink}"/></marker>')


PIP = {'matte': ('#E0E2E3', '#F7F7F5', '#A9AEB3'), 'polished': ('#FFFCF4', '#EDE3CF', '#A8AAAE'), 'glassy': ('#F9FCFF', '#B6CEDF', '#5F7C91')}


def pip(doc, family, cx, cy, size):
    """A small indicator in a family's identity colour: a supporting cue with no meaning. It is not a
    state and not an accent, and it greys with the material at tint strength 0."""
    top, low, line = PIP[family]
    doc.add(doc.paint(f'<g data-pip="{family}"><rect x="{f(cx - size * 1.1)}" y="{f(cy - size / 2)}" width="{f(size * 2.2)}" height="{f(size)}" '
                      f'rx="{f(size / 2)}" fill="url(#{doc.grad([f"0 {top}", f"1 {low}"])})" stroke="{line}" stroke-width=".8"/></g>'))


# ---- References. Each has its own purpose; none is a template. ----
def materials(contrast='balanced', background='haze', intensity=1.0, tint_strength=TINT_STRENGTH, dark=False):
    """Controlled test: preset study forms on one trace, plus small specimens."""
    doc = Doc(1536, 1000, 'Matter Design materials',
              'Nine material presets in three families, plus Flat: porcelain white Matte, champagne silver Polished, '
              'ice-blue Glassy. The same short trace runs under every tile; a small specimen sits beside each label.',
              contrast=contrast, background=background, intensity=intensity, tint_strength=tint_strength, dark=dark)
    tiles = [(40 + col * 496 + 36, 168 + row * 262) for col in range(3) for row in range(3)]
    # The trace stops just past each tile, so it cannot be read as a leader to the label.
    scene = backdrop(doc, ''.join(f'M{x - 30} {y + 150}L{x + 212} {y + 75.5}' for x, y in tiles))
    for col, mats in enumerate(FAMILIES.values()):
        px = 40 + col * 496
        for row, m in enumerate(mats):
            y = 168 + row * 262
            doc.add(f'<g id="surface-{m}">')
            surface(doc, m, Shape(px + 36, y, 200, 200), backdrop=scene, specimen=True)
            surface(doc, m, Shape(px + 270, y + 148, 44, 44), backdrop=scene, relief='planar', specimen=True)
            surface(doc, m, Shape(px + 334, y + 156, 28, 28, r=14), backdrop=scene, relief='planar')
            doc.add('</g>')
    surface(doc, 'flat', Shape(1536 - 40 - 150, 40, 110, 110))
    doc.add(f"<g font-family='{FONT}'>")
    names = {'matte': 'Porcelain white', 'polished': 'Champagne silver', 'glassy': 'Ice blue'}
    for col, (family, mats) in enumerate(FAMILIES.items()):
        px = 40 + col * 496
        doc.add(text(px + 36, 88, family.upper(), 44, weight=700, fill=doc.ink), text(px + 36, 130, names[family], 28, fill=doc.muted))
        for row, m in enumerate(mats):
            for i, word in enumerate(m.replace('-', ' ').title().split()):
                doc.add(text(px + 270, 168 + row * 262 + 30 + i * 34, word, 28, fill=doc.ink))
    doc.add(text(1536 - 40 - 165, 104, 'Flat', 28, anchor='end', fill=doc.ink), '</g>')
    return doc.svg()


def wire_path(points):
    """Canonical orthogonal geometry shared with the slide exporter."""
    d = 'M' + ' '.join(map(f, points[0]))
    for (_, y), (u, v) in zip(points, points[1:]):
        d += 'H' + f(u) if y == v else 'V' + f(v)
    return d


def handoff_slots(links):
    """Only sparse labels need an explicit mapping to the ordered wire paths."""
    slots = [str(i) for i, link in enumerate(links) if link.label]
    return ' '.join(slots) if 0 < len(slots) < len(links) else None


def draw_diagram(doc, scene, nodes, links, *, renderers, size=22, detail=18, label_weight=500,
                 label_obstacles=()):
    """Use only the project's kind → draw(doc, scene, placement) functions.

    Each function adds the body to doc and returns any separate foreground ink.
    Reserve (x, y, width, height) boxes around external ink for text placement only.
    Check the entire symbol set before adding anything to the document.
    """
    for node in nodes.values():
        kind = node.equipment.kind
        if not callable(renderers.get(kind)):
            raise ValueError(f'no project renderer for {kind!r}')
    links = tuple(links)
    paths = routes(nodes, links, doc.w, doc.h)
    weight = doc.mode['conn_w'] * detail / 18
    arrow = round(detail * .57)
    positions, handoffs = label_positions(nodes, links, paths, doc.w, doc.h, size, detail, weight, arrow,
                                          label_obstacles)
    if links:
        arrow_marker(doc, arrow)
    for key, placed in nodes.items():
        item = placed.equipment
        x, y, w, h = placed.box
        box = ' '.join(map(f, placed.box))
        doc.add(f'<g id="node-{key}" data-box="{box}" data-kind={quoteattr(item.kind)} '
                f'data-finish={quoteattr(item.material)} data-relief={quoteattr(item.relief)} '
                f'data-layer="Equipment / {key}" font-family=\'{FONT}\'>',
                f'<g id="surface-{key}" data-layer="Body">')
        ink = renderers[item.kind](doc, scene, placed)
        doc.add('</g>')
        if ink:
            doc.add(f'<g data-layer="Details">{ink}</g>')
        if item.artifact:
            doc.add(f'<circle cx="{f(x + w - 4)}" cy="{f(y + 4)}" r="6" fill="{ACCENT}" stroke="{ACCENT_INK}" stroke-width="1.5"/>')
        tx, ty, anchor = positions[key]
        doc.add(text(tx, ty, item.label, size, weight=600 if item.caption else label_weight,
                     anchor=anchor, fill=doc.ink))
        if item.caption:
            doc.add(text(tx, ty+detail+8, item.caption, detail, anchor=anchor, fill=doc.muted))
        doc.add('</g>')
    if not links:
        return

    labels = []
    doc.add(f'<g fill="none" stroke="{doc.ink}" stroke-width="{f(weight)}" marker-end="url(#arrow)">')
    for link in links:
        d = wire_path(paths[link.key])
        dash = f' stroke-dasharray="{round(detail*.4)} {round(detail*.28)}"' if link.dashed else ''
        doc.add(f'<path id="edge-{link.key}" d="{d}"{dash}/>')
        if link.label:
            x, y, anchor = handoffs[link.key]
            labels.append(text(x, y, link.label, detail, anchor=anchor, fill=doc.ink))
    doc.add('</g>')
    if labels:
        slots = handoff_slots(links)
        mapping = f' data-link-indices="{slots}"' if slots else ''
        doc.add(f'<g data-layer="Handoffs"{mapping} ' + f"font-family='{FONT}'>", *labels, '</g>')


def glass_registration():
    """Fixed lighting scene, reviewed separately from the automatic study exports."""
    doc = Doc(840, 420, 'Through glass',
              'A blue ribbon bends at the edge of a clear pane. The horizontal ruling stays level.')
    blue = doc.grad(['0 #162B4B', '.21 #213D67', '.37 #437DB1', '.46 #81C7FC', '.55 #568DC0',
                     '.67 #234872', '.77 #173456', '1 #396DA0'], x1=.27, x2=.64)
    silver = doc.grad(['0 #729EBF', '.32 #BDE4FF', '.58 #F2FBFF', '.73 #91C8F3', '1 #577FA4'], x2=1, y2=0)
    curve = 'M-260 380C-46 442 140 435 321 260C477 109 552 29 797 63C940 83 1020 175 1140 117'
    strokes = (('Ribbon', f'url(#{blue})', 78, 0), ('Inlay', f'url(#{silver})', 3, 28),
               ('Hairline', '#E5F3FF', 1.3, 35), ('Oblique ruling', '#183E62', 4, -82))
    ribbon = ''.join(f'<path data-layer="{name}" d="{curve}" fill="none" stroke="{paint}" '
                     f'stroke-width="{width}" transform="translate(0 {dy})"/>'
                     for name, paint, width, dy in strokes)
    scene = backdrop(doc, under=f'<g id="ribbon">{ribbon}</g>'
                     '<path data-layer="Level Rule" d="M-10 248H850" stroke="#142433" stroke-width="3" fill="none"/>')
    surface(doc, 'liquid-glass', Shape(202, 58, 436, 304, r=110), backdrop=scene, trace_width=4)
    return doc.svg()


def scale_study(contrast='balanced', background='haze', intensity=1.0, tint_strength=TINT_STRENGTH):
    """Keep the same bowed reflection legible from a large disc down to an indicator."""
    doc = Doc(960, 540, 'Polished at scale',
              'Soft Polished Metal discs at diameters of 200, 44 and 28 pixels. Each rule spans one diameter.',
              contrast=contrast, background=background, intensity=intensity, tint_strength=tint_strength)
    scene = backdrop(doc)
    doc.add(f"<g font-family='{FONT}'>",
            text(74, 62, 'SOFT POLISHED METAL', 16, weight=600, fill=doc.muted),
            text(72, 121, 'One reflection, three sizes', 46, weight=700, fill=doc.ink), '</g>')
    for cx, diameter in ((208, 200), (512, 44), (784, 28)):
        r = diameter / 2
        x = cx - r
        surface(doc, 'soft-polished-metal', Shape(x, 278 - r, diameter, diameter, r=r),
                backdrop=scene, relief='shallow' if diameter == 200 else 'planar')
        doc.add(f'<g data-layer="Diameter {diameter}">',
                f'<rect data-layer="Measure" x="{f(x)}" y="432" width="{diameter}" height="2" fill="{doc.muted}"/>',
                f'<path data-layer="Ticks" d="M{f(x)} 428v10M{f(x + diameter)} 428v10" fill="none" '
                f'stroke="{doc.ink}" stroke-width="{f(doc.mode["conn_w"])}" stroke-linecap="round"/>',
                f"<g font-family='{FONT}'>", text(cx, 475, f'{diameter} px', 22, anchor='middle',
                                                   weight=600, fill=doc.ink), '</g></g>')
    return doc.svg()


def finish_study(contrast='balanced', background='haze', intensity=1.0, tint_strength=TINT_STRENGTH):
    """Matched bare and covered fields show what changes at the edge of the glass."""
    doc = Doc(1600, 900, 'Liquid Glass: at the edge',
              'Identical marks cross two split-tone fields. The right field is covered by editable Liquid Glass: '
              'the centre stays in register, while the curved shoulder displaces the angled corner mark.',
              contrast=contrast, background=background, intensity=intensity, tint_strength=tint_strength)

    def registration(x, layer):
        marks = (f'M{x} 552L{x + 420} 457M{x} 598H{x + 420}M{x + 137} 397V423'
                 f'M{x + 124} 410H{x + 150}M{x + 323} 637V663M{x + 310} 650H{x + 336}')
        return (f'<g data-layer="{layer}">'
                f'<rect data-layer="Pale Field" x="{x}" y="325" width="420" height="370" fill="#DFE6E8"/>'
                f'<path data-layer="Ink Field" d="M{x + 242} 325H{x + 420}V695H{x + 173}Z" fill="#304652"/>'
                f'<path data-layer="Registration Halo" d="{marks}" fill="none" stroke="#F6F9FA" stroke-width="8"/>'
                f'<path data-layer="Registration Lines" d="{marks}" fill="none" stroke="#17252D" stroke-width="3"/>'
                f'<path data-layer="Corner Crossing" d="M{x + 32} 337L{x + 77} 452" fill="none" '
                f'stroke="#4E6470" stroke-width="2.5" stroke-linecap="round"/></g>')

    left, right = 250, 930
    detail = 21
    scene = backdrop(doc, under=registration(left, 'Bare Registration') + registration(right, 'Glass Registration'))
    surface(doc, 'liquid-glass', Shape(right + 32, 350, 356, 320, r=76), backdrop=scene)
    doc.add(f'<path data-layer="Editorial Rules" d="M250 251H1350M250 801H1350" fill="none" '
            f'stroke="{doc.tone["hair"]}" stroke-width="{f(doc.mode["parent_w"])}"/>',
            f"<g font-family='{FONT}'>",
            text(left, 88, 'MATTER DESIGN / OPTICAL STUDY', detail, weight=600, fill=doc.muted),
            text(left - 4, 170, 'Liquid Glass: at the edge', 67, weight=700, fill=doc.ink),
            text(left, 218, 'One set of marks, seen with and without glass.', detail, fill=doc.muted))
    for x, number, title, caption in (
        (left, '01', 'Bare reference', 'The unaltered registration marks.'),
        (right, '02', 'Through Liquid Glass', 'The centre aligns; the corner mark bends.'),
    ):
        doc.add(text(x, 299, title, 29, weight=600, fill=doc.ink),
                text(x + 420, 298, number, detail, weight=600, anchor='end', fill=doc.muted),
                text(x, 746, caption, detail, fill=doc.muted))
    doc.add(text(left, 843, 'Editable contour sampling, not ray tracing.', detail, fill=doc.muted))
    doc.add('</g>')
    return doc.svg()


def studio(contrast='balanced', background='haze', intensity=1.0, tint_strength=TINT_STRENGTH, dark=False):
    """One clean, curved silver rail behind an opaque disc and a transmitting one."""
    doc = Doc(1600, 900, 'Matter Design: across the rim',
              'Porcelain hides a silver ring and three blue rules. A clear disc transmits both, '
              'bending them only where its rim turns.', contrast, background, intensity, dark, tint_strength)
    hoop = Shape(452, 102, 696, 696, r=348)
    ring = hoop.d(348) + hoop.d(348, 148)
    # The same annulus is visible directly and through every optical sample. Keep its
    # reflection and its soft contact in clean geometry, without a nested surface or blur.
    floor = doc.glow(['.46 #20242A 0', '.56 #20242A .13', '.84 #20242A .17', '1 #20242A 0'], r=.5)
    studio_light = doc.glow(['.574 #92969C', '.60 #E7E8E9', '.67 #AAAEB3', '.74 #DBDDDF',
                             '.79 #FFFFFF', '.842 #E6CDA2', '.852 #FFFCF4', '.86 #FFFFFF',
                             '.874 #898D92', '.93 #B5B8BC', '.983 #F6F7F8', '1 #91969B'], r=.5)
    side = doc.grad(['0 #FFFFFF .58', '.34 #FFFFFF 0', '.7 #25282C .21', '1 #FFFFFF .12'], x2=.62)
    rule = 8
    scene = backdrop(doc, under=(
        f'<circle data-layer="Hoop Contact" cx="807" cy="471" r="395" fill="url(#{floor})"/>'
        '<path data-layer="Blue Ruling" d="M0 456L1600 380M0 494L1600 418M0 532L1600 456" '
        f'fill="none" stroke="#496FBC" stroke-width="{rule}"/>'
        f'<g data-layer="Silver Hoop"><path data-layer="Curved Reflection" d="{ring}" fill-rule="evenodd" fill="url(#{studio_light})"/>'
        f'<path data-layer="Side Shade" d="{ring}" fill-rule="evenodd" fill="url(#{side})"/></g>'))
    surface(doc, 'matte-ceramic', Shape(140, 241, 554, 554, r=277), backdrop=scene)
    surface(doc, 'liquid-glass', Shape(906, 105, 554, 554, r=277), backdrop=scene, trace_width=rule)
    return doc.svg()


def render_all(contrast=None, background=None, intensity=1.0, tint_strength=TINT_STRENGTH):
    """Render the material studies only. Project forms come from the caller."""
    bg = background or 'haze'
    out = {'materials': materials(contrast or 'balanced', bg, intensity, tint_strength),
           'studio': studio(contrast or 'balanced', bg, intensity, tint_strength),
           'scale-study': scale_study(contrast or 'balanced', bg, intensity, tint_strength),
           'finish-study': finish_study(contrast or 'balanced', bg, intensity, tint_strength)}
    out['materials-dark'] = materials(contrast or 'balanced', 'haze', intensity, tint_strength, dark=True)
    return out


if __name__ == '__main__':
    import argparse
    import pathlib
    import subprocess
    parser = argparse.ArgumentParser(description='Write the Matter Design material studies and controlled variants.')
    parser.add_argument('--output-dir', type=pathlib.Path, required=True)
    parser.add_argument('--png', action='store_true', help='also rasterize with rsvg-convert')
    parser.add_argument('--contrast', choices=MODES, help='override information contrast without changing the finish')
    parser.add_argument('--background', choices=BACKGROUNDS, help='override the background mode')
    parser.add_argument('--intensity', type=float, default=1.0, help='atmosphere strength, 0 to 1')
    parser.add_argument('--tint-strength', type=float, default=TINT_STRENGTH,
                        help='material colour identity, 0 (monochrome) to 1 (as authored); default %(default)s')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for stem, svg in render_all(args.contrast, args.background, args.intensity, args.tint_strength).items():
        path = args.output_dir / f'{stem}.svg'
        path.write_text(svg, encoding='utf-8')
        if args.png:
            subprocess.run(['rsvg-convert', path, '-o', path.with_suffix('.png')], check=True)
