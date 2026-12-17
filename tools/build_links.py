"""Compare all nine finishes on the same three curves on light and dark paper."""
import argparse
from base64 import b64encode
from functools import partial
from io import BytesIO
from math import ceil, cos, radians, sin, tau
from pathlib import Path
from subprocess import check_output

import numpy as np
from PIL import Image, ImageFilter

# Radius of the circular sweep is one. Work at twice the final resolution.
WIDTH, HEIGHT = 2560, 1440
STEP = 5.81 / WIDTH
TUBE = 0.318
X = (np.arange(WIDTH, dtype=np.float32) + 0.5 - WIDTH / 2) * STEP
Y = (HEIGHT / 2 - 0.5 - np.arange(HEIGHT, dtype=np.float32)) * STEP


def link(index):
    """Centre and two unit axes. Adjacent links lie in perpendicular planes."""
    roll, yaw, tilt = map(radians, (12, 26, -56 if index == 1 else 34))
    along = np.array([cos(roll) * cos(yaw), sin(roll) * cos(yaw), sin(yaw)], np.float32)
    up = np.array([-sin(roll), cos(roll), 0], np.float32)
    across = up * cos(tilt) + np.cross(along, up) * sin(tilt)
    return (index - 1) * 1.327 * along, along, across


def front(pose):
    # Sweep a ball round the link. Keep the nearest depth, including at crossings.
    centre, u, v = pose
    depth = np.full((HEIGHT, WIDTH), -np.inf, np.float32)
    radius = ceil(TUBE / STEP) + 1
    for angle in np.linspace(0, tau, ceil(tau / (2 * STEP)), endpoint=False):
        x, y, z = centre + u * cos(angle) + v * sin(angle)
        col, row = round((x - X[0]) / STEP), round((Y[0] - y) / STEP)
        rows = slice(row - radius, row + radius + 1)
        cols = slice(col - radius, col + radius + 1)
        face = depth[rows, cols]
        height = TUBE**2 - (X[cols] - x)**2 - (Y[rows, None] - y)**2
        inside = height >= 0
        np.sqrt(height, where=inside, out=height)
        np.maximum(face, z + height, where=inside, out=face)
    return depth


def section(points, pose):
    """Vector from the nearest point on the circular axis to each sample."""
    centre, u, v = pose
    p = points - centre
    a, b = p @ u, p @ v
    return p - (a[:, None] * u + b[:, None] * v) / np.hypot(a, b)[:, None]


def gradient(position, stops):
    axis, *channels = zip(*stops)
    return np.stack([np.interp(position, axis, c) for c in channels], axis=1).astype(np.float32)


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def blend(base, colour, fraction):
    return base + (np.asarray(colour, np.float32) - base) * np.asarray(fraction, np.float32)[..., None]


def porcelain(nx, ny, nz):
    light = -0.46 * nx + 0.76 * ny + 0.45 * nz
    body = gradient(light, [(-1, 157, 162, 168), (-0.35, 202, 204, 209),
                            (0.22, 221, 222, 222), (0.57, 246, 246, 242), (1, 255, 255, 255)])
    body = blend(body, [251, 251, 249], 0.36 * (1 - nz)**3)
    return blend(body, [150, 154, 162], 0.73 * (1 - nz)**9)


def clay(nx, ny, nz):
    # Wrap the light across a broad, soft crown. No sharp return at grazing angles.
    light = smooth((-.46 * nx + .76 * ny + .45 * nz + .68) / 1.46)
    body = blend(np.array([155, 160, 166], np.float32), [250, 250, 247], light)
    return blend(body, [189, 192, 197], .68 * (1 - nz)**1.45)


def studio(nx, ny, nz):
    # Reflection of the orthographic viewing direction in the curved surface.
    rx, ry, rz = 2 * nx * nz, 2 * ny * nz, 2 * nz**2 - 1
    return rx, ry, 0.86 * ry - 0.42 * rx + 0.28 * rz


def silver(nx, ny, nz):
    rx, ry, horizon = studio(nx, ny, nz)
    # Silver floor, a narrow white glint and a warm falloff on the lit side only.
    metal = gradient(horizon, [
        (-1.05, 243, 244, 246), (-0.88, 215, 217, 221), (-0.59, 178, 179, 181),
        (-0.28, 168, 170, 174), (-0.127, 140, 145, 154), (-0.074, 156, 159, 164),
        (-0.022, 255, 254, 249), (-0.004, 255, 255, 255), (0.025, 225, 204, 167),
        (0.2, 237, 222, 192), (0.47, 255, 253, 246), (0.55, 255, 255, 255),
        (0.76, 210, 213, 215), (0.94, 158, 161, 166), (1.08, 184, 187, 192),
    ])
    metal = blend(metal, [255, 255, 255], 0.68 * np.exp(-((rx + 0.85) / 0.04)**2) * smooth(ry + 0.37))
    metal = blend(metal, [211, 212, 213], 0.23 * smooth((rx - 0.34) / 0.63))
    metal = blend(metal, [255, 255, 255], smooth((0.22 - nz) / 0.16) * (0.48 + 0.42 * ny))
    return blend(metal, [114, 118, 132], 0.92 * (1 - nz)**7)


def satin(nx, ny, nz, *, axis):
    rx, ry, _ = studio(nx, ny, nz)
    # A broad reflection stretched along the lay. Fine variations follow the tube.
    sweep = ry - .16 * rx
    body = gradient(sweep, [(-1, 212, 215, 218), (-.55, 164, 170, 175), (0, 201, 205, 209),
                            (.46, 253, 254, 254), (1, 183, 187, 190)])
    # A constant distance from the link plane follows a circumference, even where
    # the tube turns vertical. Vary the cut lengths and let them die out at grazing.
    lay = axis[0] * nx + axis[1] * ny + axis[2] * nz
    grain = np.sin(209 * lay + .7 * nx) + np.sin(157 * lay - 1.3 * ny)
    body += (grain * nz * (2.3 + 1.6 * np.sin(23 * nx + 37 * lay)))[:, None]
    return blend(body, [114, 120, 126], .72 * (1 - nz)**6)


def chrome(nx, ny, nz):
    # The reflected direction, not the position on the canvas, determines
    # where the studio card narrows and curls back on the other side of the tube.
    rx, ry, horizon = studio(nx, ny, nz)
    across = .86 * rx + .42 * ry
    fold = horizon + .32 * rx * ry - .21 * rx**2 + .15 * np.sin(4.1 * across)
    body = gradient(fold, [
        (-1.45, 144, 147, 151), (-1.03, 69, 73, 79), (-.90, 106, 109, 113),
        (-.77, 237, 239, 241), (-.61, 255, 255, 255), (-.32, 176, 179, 184),
        (-.08, 114, 117, 123), (0, 219, 221, 223), (.05, 255, 252, 244),
        (.18, 234, 220, 193), (.38, 255, 255, 255), (.58, 227, 229, 232),
        (.83, 77, 81, 86), (1.08, 199, 202, 204), (1.45, 249, 250, 251),
    ])
    width = .055 + .28 * smooth(np.abs(across - .12) * 1.35)
    flag = smooth((fold + width) / .036) * smooth(-fold / .017)
    body = blend(body, [59, 63, 68], flag * (.9 - .37 * rx**2))
    body = blend(body, [255, 255, 255], np.exp(-((fold - .009) / .017)**2))
    glint = np.exp(-((rx + .76 - .13 * ry) / .031)**2) * smooth((ry + .54) / .45)
    body = blend(body, [255, 255, 255], glint)
    return blend(body, [246, 248, 250], (.56 + .38 * ny) * (1 - nz)**5)


def enamel(nx, ny, nz):
    rx, ry, horizon = studio(nx, ny, nz)
    body = blend(porcelain(nx, ny, nz), [222, 225, 228], .42)
    body = blend(body, [248, 232, 199], .78 * np.exp(-((horizon + .74) / .16)**2))
    key = smooth((.38 - abs(rx + .32)) / .07) * smooth((.24 - abs(ry - .66)) / .07)
    return blend(body, [255, 255, 255], np.maximum(key, .83 * np.exp(-((nz - .27) / .045)**2)))


def silvered(image, rows, cols, nx, ny, nz):
    face = gradient(ny, [(-1, 251, 253, 255), (-.4, 222, 232, 240), (.6, 249, 252, 254), (1, 255, 255, 255)])
    face = blend(face, [98, 135, 165], nx**2 * (.78 + .2 * nx))
    face = blend(face, [255, 255, 255], .84 * np.exp(-((nz - .37) / .058)**2))
    image[rows, cols, :3] = blend(face, [87, 118, 144], .94 * (1 - nz)**12)
    image[rows, cols, 3] = 255


def frost(image, rows, cols, nx, ny, nz):
    # Blur premultiplied color: transparent paper must not bleed dark RGB into the ruling.
    scene = Image.fromarray(np.clip(image, 0, 255).astype(np.uint8)).convert('RGBa')
    haze = scene.filter(ImageFilter.GaussianBlur(.056 / STEP)).convert('RGBA')
    behind = np.asarray(haze)[rows, cols].astype(np.float32)
    lip = (1 - nz)**2
    milk = blend(porcelain(nx, ny, nz), [122, 159, 189], .14 + .73 * lip)
    density = .46 + .31 * smooth(.6 * ny - .36 * nx) + .22 * lip
    _transmit(image, rows, cols, behind, milk, density)


def glass(image, rows, cols, nx, ny, nz):
    # Displace the actual ruling and the silver behind the glass, never the highlights.
    shift = TUBE * (0.22 + 0.93 * (1 - nz)**0.71) / STEP
    u = np.clip(np.rint(cols + nx * shift).astype(int), 0, WIDTH - 1)
    v = np.clip(np.rint(rows - ny * shift).astype(int), 0, HEIGHT - 1)
    behind = image[v, u]
    rx, _, horizon = studio(nx, ny, nz)
    ice = gradient(nz, [
        (0, 63, 91, 121), (0.12, 94, 122, 151), (0.21, 198, 221, 239),
        (0.33, 114, 149, 183), (0.47, 175, 205, 228), (0.63, 194, 217, 234),
        (0.83, 229, 240, 250), (1, 227, 239, 248),
    ])
    ice = blend(ice, [75, 116, 159], (0.46 + 0.19 * nx) * smooth((0.74 - nz) / 0.4))
    ice = blend(ice, [113, 149, 180], 0.56 * np.exp(-((horizon - 0.79) / 0.085)**2))
    light = 0.65 * smooth((horizon - 0.5) / 0.125) * (1 - smooth((horizon - 0.73) / 0.038))
    light += 0.96 * np.exp(-((horizon + 0.018) / 0.038)**2) * smooth((1.2 - rx) * 0.76)
    light += 0.8 * np.exp(-((nz - 0.38 - 0.065 * ny) / 0.038)**2) * (0.55 + 0.45 * ny)
    light += 0.94 * np.exp(-((nz - 0.17) / 0.068)**2) * (0.65 - 0.33 * nx)
    light = np.minimum(1, light)
    density = 0.19 + 0.79 * smooth((1 - nz) * 1.53)
    density += light * (1 - density)
    ice = blend(ice, [255, 255, 255], light / density)
    _transmit(image, rows, cols, behind, ice, density)


def _transmit(image, rows, cols, behind, ice, density):
    alpha = density + (1 - density) * behind[:, 3] / 255
    image[rows, cols, :3] = blend(behind[:, :3], ice, density / alpha)
    image[rows, cols, 3] = 255 * alpha


def penumbra(mask, radius):
    matte = Image.fromarray(mask.astype(np.uint8) * 255)
    return np.asarray(matte.filter(ImageFilter.GaussianBlur(radius / STEP)))


def artwork(image):
    """Reduce the transparent scene once, before applying either paper."""
    layer = Image.fromarray(np.clip(image, 0, 255).astype(np.uint8))
    buffer = BytesIO()
    layer.resize((WIDTH // 2, HEIGHT // 2), Image.Resampling.LANCZOS).save(buffer, 'PNG')
    return b64encode(buffer.getbuffer())


def _geometry():
    links = [link(i) for i in range(3)]
    depths = [front(pose) for pose in links]
    return links, depths


def paint(left, middle, right, geometry):
    links, depths = geometry
    image = np.zeros((HEIGHT, WIDTH, 4), np.float32)
    image[:, :, :3] = [31, 36, 49]
    for index, depth in enumerate(depths):
        dx = round((0.03 + 0.02 * index) / STEP)
        dy = round((0.06 + 0.025 * index) / STEP)
        shadow = penumbra(np.isfinite(depth), 0.07 + 0.045 * index)
        image[dy:, dx:, 3] += shadow[:-dy, :-dx] * (0.15, 0.12, 0.075)[index]
    for line in (-0.125, 0, 0.125):
        image[np.abs(Y - line) < 0.016] = [73, 111, 188, 255]

    # The glass needs a complete view of the two opaque surfaces underneath it.
    for index, depth in enumerate(depths):
        visible = np.isfinite(depth)
        for other in range(2):
            if other != index:
                visible &= depth > depths[other]
        rows, cols = np.where(visible)
        points = np.stack([X[cols], Y[rows], depth[rows, cols]], axis=1)
        normal = section(points, links[index])
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        if index == 2:
            right(image, rows, cols, *normal.T)
            return artwork(image)
        colour = (left if index == 0 else middle)(*normal.T)
        neighbour = links[1 - index]
        gap = np.linalg.norm(section(points, neighbour), axis=1) - TUBE
        toward_light = points + np.array([-0.16, 0.25, 0.2], np.float32)
        clearance = np.linalg.norm(section(toward_light, neighbour), axis=1) - TUBE
        shade = 0.23 * np.exp(-5 * gap) + 0.15 * np.exp(-6 * np.maximum(clearance, 0))
        for other, layer in enumerate(depths):
            if other != index:
                shade += penumbra(layer > depth, 0.134)[rows, cols] * (0.28 if other == 2 else 0.53) / 255
        image[rows, cols, :3] = colour * (1 - shade[:, None])
        image[rows, cols, 3] = 255


def on_paper(layer, color):
    # Match the blog's 640 × 360 canvas at double size, including alpha rounding.
    wrapper = (b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
               b'width="640" height="360" viewBox="0 0 640 360">'
               b'<rect width="640" height="360" fill="%s"/>'
               b'<image width="640" height="360" xlink:href="data:image/png;base64,%s"/></svg>')
    return check_output(['rsvg-convert', '--width', '1280'], input=wrapper % (color, layer))


def build_study(directory):
    """Each column keeps its pose. Rows change only the three surface responses."""
    directory.mkdir(parents=True, exist_ok=True)
    geometry = _geometry()
    _, u, v = geometry[0][0]
    brushed = partial(satin, axis=np.cross(u, v))
    finishes = [(porcelain, silver, glass), (clay, chrome, frost), (brushed, enamel, silvered)]
    papers = {'links-study': b'#f5f5f5', 'links-study-dark': b'#141416'}
    sheets = {name: Image.new('RGB', (WIDTH // 2, len(finishes) * HEIGHT // 2)) for name in papers}
    for row, recipes in enumerate(finishes):
        layer = paint(*recipes, geometry)
        for name, paper in papers.items():
            with Image.open(BytesIO(on_paper(layer, paper))) as print_:
                sheets[name].paste(print_, (0, row * HEIGHT // 2))
    for name, sheet in sheets.items():
        sheet.save(directory / f'{name}.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    build_study(args.output_dir)
