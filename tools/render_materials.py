"""Bake glass onto a project-supplied scene (NumPy and Pillow 10.1+)."""

import math
from dataclasses import dataclass
from operator import index
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageFilter


ROOT = Path(__file__).resolve().parents[1]
WHITE = '#FCFEFF'
MODES = ('silver', 'frosted', 'liquid')
CAST_COLOR = '#182934'
LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
SHADOW_CUTOFF = 1 / 1024


@dataclass
class SurfaceLayers:
    body: np.ndarray
    mask: np.ndarray
    shadow_alpha: np.ndarray
    shadow_origin: tuple[int, int]


def rgb(color):
    return np.array(ImageColor.getrgb(color), dtype=np.float32) / 255


def from_image(image):
    return np.asarray(image, dtype=np.float32) / 255


def to_image(scene):
    return Image.fromarray(np.rint(np.clip(scene, 0, 1) * 255).astype(np.uint8))


def padded_bounds(scene, box, padding):
    x, y, w, h = box
    height, width = scene.shape[:2]
    return max(0, x - padding), max(0, y - padding), min(width, x + w + padding), min(height, y + h + padding)


def blur_region(scene, bounds, radius):
    """Blur just the required output region with the real scene as its halo."""
    x, y, right, bottom = bounds
    if not radius:
        return np.asarray(scene[y:bottom, x:right], dtype=np.float32)
    # Pillow uses three extended box filters. Each has support within
    # ceil(radius + 1), including its fractional endpoint.
    x0, y0, x1, y1 = padded_bounds(scene, (x, y, right - x, bottom - y), 3 * math.ceil(radius + 1))
    image = to_image(np.asarray(scene[y0:y1, x0:x1], dtype=np.float32)).filter(ImageFilter.GaussianBlur(radius))
    return from_image(image.crop((x - x0, y - y0, right - x0, bottom - y0)))


def grid(shape):
    h, w = shape[:2]
    return np.arange(h, dtype=np.float32)[:, None], np.arange(w, dtype=np.float32)[None, :]


def sample(scene, x, y):
    """Bilinear coordinate sampling; values, not board elements, are distorted."""
    h, w = scene.shape[:2]
    x = np.clip(np.asarray(x, dtype=np.float32), 0, w - 1)
    y = np.clip(np.asarray(y, dtype=np.float32), 0, h - 1)
    fx, fy = np.floor(x), np.floor(y)
    u, v = (x - fx)[..., None], (y - fy)[..., None]
    i, j = fx.astype(np.intp), fy.astype(np.intp)
    i1, j1 = np.minimum(i + 1, w - 1), np.minimum(j + 1, h - 1)

    def tap(row, col):
        return scene[row, col].astype(np.float32, copy=False)

    return ((1 - v) * ((1 - u) * tap(j, i) + u * tap(j, i1))
            + v * ((1 - u) * tap(j1, i) + u * tap(j1, i1)))


def mix(a, b, t):
    return a + (b - a) * np.asarray(t, dtype=np.float32)[..., None]


def bell(x, spread):
    return np.exp(-0.5 * np.square(x / spread))


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def light_vector(angle):
    angle = math.radians(angle)
    return math.cos(angle), math.sin(angle)


def noise(shape, seed):
    field = np.random.default_rng(seed).random(shape, dtype=np.float32)
    field *= 2
    field -= 1
    return field


def box_center(box):
    x, y, w, h = box
    return x + (w - 1) / 2, y + (h - 1) / 2


def scene_light(scene, box, fallback):
    """Estimate the light direction from a fully supported nearby ellipse."""
    cx, cy = box_center(box)
    _, _, w, h = box
    # When the outer ring meets a page edge, contract it symmetrically into
    # the clean scene. Clamping isolated samples would invent a bright side;
    # discarding the whole ring would miss real light behind a full-width pane.
    height, width = scene.shape[:2]
    rx = min(.73 * w, cx, width - 1 - cx)
    ry = min(.73 * h, cy, height - 1 - cy)
    angles = np.arange(24, dtype=np.float32) * (math.tau / 24)
    ux, uy = np.cos(angles), np.sin(angles)
    luma = (sample(scene, cx + rx * ux, cy + ry * uy) @ LUMA
            + sample(scene, cx + .84 * rx * ux, cy + .84 * ry * uy) @ LUMA)
    total = float(luma.sum())
    if total > 0:
        vx, vy = float(luma @ ux), float(luma @ uy)
        # The first harmonic must exceed 2.5% of the total luminance. This
        # ignores weak texture and cancelled light regardless of exposure.
        if math.hypot(vx, vy) > .025 * total:
            # Each harmonic component scales with its sampling radius; divide
            # back out so wide, tall, or edge-contracted rings keep screen angle.
            gx = vx / rx if rx > 0 else 0.0
            gy = vy / ry if ry > 0 else 0.0
            magnitude = math.hypot(gx, gy)
            if magnitude > 0:
                return gx / magnitude, gy / magnitude
    return light_vector(fallback)


def pane_geometry(box, radius, bounds):
    """Rounded-box depth and normals, on a one-pixel halo even at scene edges."""
    _, _, w, h = box
    cx, cy = box_center(box)
    x, y, right, bottom = bounds
    qx = np.abs(np.arange(x - 1, right + 1, dtype=np.float32)[None, :] - cx) - (w / 2 - radius)
    qy = np.abs(np.arange(y - 1, bottom + 1, dtype=np.float32)[:, None] - cy) - (h / 2 - radius)
    depth = radius - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)
    nx = .5 * (depth[1:-1, :-2] - depth[1:-1, 2:])
    ny = .5 * (depth[:-2, 1:-1] - depth[2:, 1:-1])
    norm = np.maximum(np.hypot(nx, ny), 1e-6)
    nx /= norm
    ny /= norm
    return depth[1:-1, 1:-1], nx, ny


def backdrop_fields(scene, box, mode, p, d, nx, ny, u, v, lx, ly, rim_size):
    x0, y0, w, h = box
    short = min(w, h)
    limit = short * p['refraction_strength']
    x, y, right, bottom = padded_bounds(scene, box, math.ceil(limit))
    local = blur_region(scene, (x, y, right, bottom), p['diffusion'] * short)
    if limit:
        # The lip compresses the scene while a gentler, opposite curvature
        # affects the center. Together their displacements stay within limit.
        inset = bell(d, max(2 * rim_size, .051 * short))
        curve = .31 * (1 - inset) / np.maximum(np.hypot(u, v), 1)
        yy, xx = grid((h, w))
        local = sample(local, xx + (x0 - x) + limit * (curve * u - inset * nx),
                       yy + (y0 - y) + limit * (curve * v - inset * ny))

    x, y, right, bottom = x0, y0, x0 + w, y0 + h
    light = fill = None
    if mode == 'liquid':
        cx, cy = box_center(box)
        height, width = scene.shape[:2]
        kx = min(max(cx + lx * .73 * w, 0), width - 1)
        ky = min(max(cy + ly * .73 * h, 0), height - 1)
        fx = min(max(cx - lx * .76 * w, 0), width - 1)
        fy = min(max(cy - ly * .76 * h, 0), height - 1)
        x, y = min(x, math.floor(min(kx, fx))), min(y, math.floor(min(ky, fy)))
        right, bottom = max(right, math.ceil(max(kx, fx)) + 1), max(bottom, math.ceil(max(ky, fy)) + 1)
    ambient = blur_region(scene, (x, y, right, bottom), .27 * short)
    if mode == 'liquid':
        light, fill = sample(ambient, kx - x, ky - y), sample(ambient, fx - x, fy - y)
    ambient = ambient[y0 - y:y0 - y + h, x0 - x:x0 - x + w]
    # Diffusion sets the local scene detail, transmission mixes that detail
    # with broad ambient color, and opacity separately sets the veil coverage.
    return ambient, mix(ambient, local, p['transmission']), light, fill


def surface_layers(scene, box, mode, p, *, radius=None, illuminated_from=None):
    """Return the glass body, coverage, and cast without painting foregrounds.

    The clean sRGB scene is H×W×3 in [0, 1]. The integer (x, y, w, h) box
    must lie within it; its center is (x + (w-1)/2, y + (h-1)/2). Radius
    is in pixels, from zero through half the shorter side; the default scales
    with that side. Light is clockwise from screen right. An explicit angle
    takes precedence over the scene estimate, then the preset.

    Body (h×w×3), mask (h×w), and the padded, scene-clipped cast alpha are
    float32 in [0, 1]. Paint the CAST_COLOR at shadow_origin with shadow_alpha,
    then clip the opaque body (by the mask or equivalent native shape).
    """
    box = x0, y0, w, h = tuple(map(index, box))
    height, width = scene.shape[:2]
    if not (0 <= x0 < x0 + w <= width and 0 <= y0 < y0 + h <= height):
        raise ValueError('box must be nonempty and contained in the scene')
    short = min(w, h)
    radius = p['corner_radius'] * short if radius is None else float(radius)
    if not 0 <= radius <= short / 2:
        raise ValueError('radius must be between zero and half the shorter side')
    lx, ly = (scene_light(scene, box, p['light_direction']) if illuminated_from is None
              else light_vector(illuminated_from))
    rim_size = p['rim_thickness'] * short
    softness = p['shadow_softness'] * short
    shade, rough = p['internal_shading'], p['surface_roughness']
    lobe_power = 2.8 - 2 * rough
    spread, offset = max(.65, softness), .29 * softness
    strength = shade * (.10 if mode == 'liquid' else .16)
    padding = (math.ceil(offset + spread * math.sqrt(2 * math.log(strength / SHADOW_CUTOFF)))
               if strength > SHADOW_CUTOFF else 0)
    bounds = padded_bounds(scene, box, padding)
    left, top, _, _ = bounds
    depth, nx, ny = pane_geometry(box, radius, bounds)
    facing = np.clip(nx * lx + ny * ly, -1, 1)
    favor = (.5 + .5 * facing) ** lobe_power
    shadow = bell(depth + offset, spread) * (strength * (.38 + .62 * (1 - favor)))
    keep = np.s_[y0 - top:y0 - top + h, x0 - left:x0 - left + w]
    depth, nx, ny, favor, facing = depth[keep], nx[keep], ny[keep], favor[keep], facing[keep]
    mask = smooth(depth + .5)
    d = np.maximum(depth, 0)
    yy, xx = grid((h, w))
    u, v = (xx - (w - 1) / 2) / (w / 2), (yy - (h - 1) / 2) / (h / 2)
    along, across = u * lx + v * ly, v * lx - u * ly
    tint, light_color, dark_color = rgb(p['material_tint']), rgb(WHITE), rgb(CAST_COLOR)
    rim_coverage = min(1., 2 * rim_size)
    rim = rim_coverage * bell(d - max(.48, .28 * rim_size), max(.32, .38 * rim_size))
    crown = rim_coverage * bell(d - 1.15 * rim_size, max(.40, (.65 + rough) * rim_size))
    soft_edge = bell(d - .19 * softness, max(.55, (.35 + rough) * softness))

    ambient, transmitted, light, fill = backdrop_fields(scene, box, mode, p, d, nx, ny, u, v, lx, ly, rim_size)
    if mode == 'silver':
        body = mix(transmitted, tint, p['opacity'])
        horizontal = np.abs(ny) ** 2.4
        tilt = (np.clip(-v, -1, 1) + 1) / 2
        body *= (1 - shade * (.10 + .29 * (1 - tilt)))[..., None]
        body = mix(body, dark_color, shade * (.28 * soft_edge + .74 * rim) * (1 - horizontal))
        body = mix(body, light_color, horizontal * (p['rim_luminance'] * rim +
                   p['specular_intensity'] * crown * (.3 + .7 * favor)))
    elif mode == 'frosted':
        backdrop_luma = ambient @ LUMA
        body = mix(mix(transmitted, tint, p['opacity']), dark_color, shade * (.36 * soft_edge * (1 - favor) +
                   .2 * (1 - along.clip(-1, 1)) + .47 * rim * backdrop_luma))
        gleam = p['rim_luminance'] * rim * (.17 + .72 * favor) + p['specular_intensity'] * crown * favor * .46
        body = mix(body, light_color, gleam)
    else:
        # A lens sees its own environment; the cold/warm balance is not a fixed
        # color effect painted over the scene. Shoulder reflection is separate
        # from the directional rim, and the opposite direction can catch fill.
        light_luma, fill_luma = light @ LUMA, fill @ LUMA
        facing_veil = bell(along - .79, .36 + .30 * rough)
        ambient_luma = ambient @ LUMA
        local_luma = transmitted @ LUMA
        bright_site = smooth((ambient_luma - .10) / .62)
        density = np.clip(p['opacity'] * (.43 + .4 * ambient_luma + .1 * local_luma + .75 * facing_veil), 0, 1)
        # Keep a dark ray dark rather than coloring it from the broad ambient
        # field. Preserve the scene's hue before blending with the base tint.
        veil = mix(tint, .67 * transmitted, .68)
        transmitted += .28 * (transmitted - ambient) + .32 * (transmitted - local_luma[..., None])
        body = mix(transmitted, veil, density)
        shade_color = mix(dark_color, ambient * .56, .42)
        shoulder = bell(d - 3.7 * rim_size, max(.8, softness * (.8 + .58 * light_luma)))
        crest = bell(across + .14, .36 + .50 * rough)
        spill_shape = (.08 + .92 * crest) * favor
        body = mix(body, shade_color, shade * ((.35 * soft_edge + .32 * shoulder) *
                   (1 - .5 * bright_site) * (1 - spill_shape) + .14 * facing_veil + .04))
        body = mix(body, mix(light_color, light, .64),
                   (.61 + .92 * light_luma) * p['specular_intensity'] * shoulder * spill_shape)
        # A counter-reflection takes its color from the far side but is more
        # localized than the key. Cross-lit and unlit facets can recede.
        kick = (.5 - .5 * facing) ** (1.22 * lobe_power)
        kick *= bell(across - .18, .34 + .46 * rough) * (
            .24 + .54 * fill_luma + .28 * (1 - bright_site) * light_luma)
        body = mix(body, mix(light_color, fill, .70), p['specular_intensity'] * shoulder * kick * .68)
        spec = (.13 + .87 * bell(across + .02, .49 + .44 * rough)) * favor * (1 - .17 * bright_site)
        rim_response = .025 + 1.13 * spec + kick
        body = mix(body, mix(light_color, mix(fill, light, favor), .21), p['rim_luminance'] * rim * rim_response)

    if p['microtexture_intensity']:
        body += (p['microtexture_intensity'] * (.38 + .62 * soft_edge) * noise(depth.shape, 19))[..., None]

    np.clip(body, 0, 1, out=body)
    return SurfaceLayers(body, mask, shadow, (left, top))


def _paint(canvas, box, layers):
    def blend(patch, color, alpha):
        values = np.asarray(patch, dtype=np.float32)
        if values is patch:
            patch[:] = mix(values, color, alpha)
        else:
            np.copyto(patch, mix(values, color, alpha), where=alpha[..., None] != 0)

    x, y = layers.shadow_origin
    h, w = layers.shadow_alpha.shape
    blend(canvas[y:y + h, x:x + w], rgb(CAST_COLOR), layers.shadow_alpha)
    x, y, w, h = box
    blend(canvas[y:y + h, x:x + w], layers.body, layers.mask)


def surface(scene, box, mode, p, *, radius=None, illuminated_from=None, canvas=None):
    """Composite onto a fresh frame, sampling from scene, never from canvas."""
    layers = surface_layers(scene, box, mode, p, radius=radius, illuminated_from=illuminated_from)
    rendered = (scene if canvas is None else canvas).copy()
    _paint(rendered, box, layers)
    return rendered
