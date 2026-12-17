"""Experimental polygon refraction. Not a production finish or a visual reference.

From a full checkout, call faceted_glass(doc, box, outline=path, backdrop=scene,
feature_width=web) with a clean scene and the narrowest strip of glass. The
straight-sided bevel can produce an abrupt kink even when registration passes.
"""
from itertools import combinations
import math
import re

from tools.matter_svg import _surface, f


def faceted_glass(doc, shape, *, outline, backdrop, feature_width=None, relief='shallow', shadow=True):
    """Try a local bevel on a closed polygon without changing the standard renderer."""
    if not outline or not backdrop:
        raise ValueError('faceted glass needs a polygon outline and a clean backdrop')
    _surface(doc, 'liquid-glass', shape, backdrop=backdrop, shadow=shadow, relief=relief,
             outline=outline, feature_width=feature_width, outline_samples=_samples)


def _samples(doc, outline, backdrop, lip, span):
    """Resolve each clean sample before masking, so overlapping paints don't seam."""
    for mask, transform in _facets(outline, lip if span >= 48 else 0):
        path = 'M' + 'L'.join(f'{f(p.real)} {f(p.imag)}' for p in mask) + 'Z'
        matrix = ' '.join(f'{v:.8f}' for v in transform)
        yield (f'<g data-layer="Refracted Facet" clip-path="url(#{doc.clip(path)})">'
               f'<g data-layer="Contour Sample" filter="url(#{doc.blur(.3)})">'
               f'<use data-layer="Bent Backdrop Sample" href="#{backdrop}" xlink:href="#{backdrop}" '
               f'transform="matrix({matrix})"/></g></g>')


# Points are complex numbers: multiplication by 1j turns a tangent through 90°.
def _dot(a, b):
    return (a.conjugate() * b).real


def _cross(a, b):
    return (a.conjugate() * b).imag


def _corners(points):
    if points[-1] == points[0]:
        points.pop()
    corners = []
    for i, p in enumerate(points):
        a, b = p - points[i-1], points[(i+1) % len(points)] - p
        if abs(_cross(a, b)) > 1e-10 * abs(a) * abs(b):
            corners.append(p)
        elif _dot(a, b) < 0:
            raise ValueError('faceted outline doubles back along an edge')
    if len(corners) < 3:
        raise ValueError('faceted outline needs a closed polygon')
    return corners


_NUMBER = re.compile(r'[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?')


def _polygons(path):
    """Read straight segments only. The shared renderer checks closed subpaths."""
    if re.search('[CcSsQqTtAa]', path):
        raise ValueError('faceted glass needs straight edges (M, L, H, V, Z)')
    current = 0j
    points = []
    for cmd, args in re.findall(r'([MmLlHhVvZz])([^MmLlHhVvZz]*)', path):
        op = cmd.upper()
        if op == 'Z':
            current = points[0]
            yield _corners(points)
            points = []
            continue
        step = 1 if op in 'HV' else 2
        numbers = _NUMBER.findall(args)
        if (not numbers or len(numbers) % step or _NUMBER.sub('', args).strip(' ,\t\r\n')
                or re.search(r'^\s*,|,\s*,|,\s*$', args)):
            raise ValueError('invalid coordinates in faceted outline')
        for i in range(0, len(numbers), step):
            x = float(numbers[i])
            if op == 'H':
                current = current + x if cmd.islower() else complex(x, current.imag)
            elif op == 'V':
                current = current + x*1j if cmd.islower() else complex(current.real, x)
            else:
                p = complex(x, float(numbers[i+1]))
                current = current + p if cmd.islower() else p
            if not math.isfinite(abs(current)):
                raise ValueError('non-finite faceted outline')
            if not points or current != points[-1]:
                points.append(current)


def _distance(p, a, b):
    t = _dot(p-a, b-a) / abs(b-a)**2
    return abs(p - (a + (b-a) * max(0, min(t, 1))))


def _check_clearance(edges, width):
    if len(set(a for a, _ in edges)) != len(edges):
        raise ValueError('faceted outline contours must not touch')
    for (a, b), (c, d) in combinations(edges, 2):
        if b == c or d == a:
            continue
        if (_cross(b-a, c-a) * _cross(b-a, d-a) < 0 and
                _cross(d-c, a-c) * _cross(d-c, b-c) < 0):
            raise ValueError('faceted outline edges intersect')
        gap = min(_distance(a, c, d), _distance(b, c, d), _distance(c, a, b), _distance(d, a, b))
        if gap < 2 * width + 2:
            raise ValueError('faceted edges too close; use a narrower feature_width or aligned glass')


def _inside(p, edges):
    # Even-odd parity, including when the outer contour and holes wind the same way.
    x, y = p.real, p.imag
    return sum((a.imag > y) != (b.imag > y) and
               x < a.real + (y-a.imag) * (b-a).real / (b-a).imag for a, b in edges) % 2


def _taper(u, v):
    # Stay on our own side of the angle bisector even at an acute corner.
    return max(1, (abs(u)*abs(v) - _dot(u, v)) / abs(_cross(u, v)))


def _facets(path, width):
    """Yield destination masks and forward SVG matrices for a fixed-edge bevel."""
    loops = list(_polygons(path))
    if not width:  # Small faces still require valid polygon syntax, but have no bevel.
        return
    edges = [(loop[i-1], p) for loop in loops for i, p in enumerate(loop)]
    _check_clearance(edges, width)
    for loop in loops:
        for i, b in enumerate(loop):
            a = loop[i-1]
            length = abs(b-a)
            t = (b-a) / length
            n = t * 1j
            left = _taper(a-loop[i-2], t)
            right = _taper(t, loop[(i+1) % len(loop)]-b)
            w = min(width, length / (left + right + 1))
            if w < 1:
                continue
            if not _inside((a+b)/2 + .01*n, edges):
                n = -n
            c, d = a + w*(left*t+n), b + w*(n-right*t)
            p, q = c - .5*w*n, d - .5*w*n
            # Sample deeper at ridge p–q. The end triangles reduce displacement
            # to zero along a–c and b–d; the corner between bevels stays clear.
            k = min(.56, 18/w)
            for mask, gradient, offset in (
                ((a, b, q, p), n, 0), ((p, q, d, c), -n, w),
                ((a, p, c), t/left-n, 0), ((b, d, q), -t/right-n, length/right),
            ):
                # Invert source = destination + n*k*(gradient·(destination-a) + offset).
                move = n*k / (1 + k*_dot(n, gradient))
                x, y = 1-move*gradient.real, 1j-move*gradient.imag
                shift = move * (_dot(gradient, a)-offset)
                yield mask, (x.real, x.imag, y.real, y.imag, shift.real, shift.imag)
