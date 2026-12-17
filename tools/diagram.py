"""Small directed figures. Keep equipment, port semantics and placements independent."""
from dataclasses import dataclass
from itertools import combinations
import math
from typing import Optional
import unicodedata


@dataclass(frozen=True)
class Equipment:
    """A project-defined part. Its kind identifies a local renderer, not a library symbol."""
    kind: str
    label: str
    width: int
    height: int
    material: str = 'matte-ceramic'
    relief: str = 'planar'
    artifact: bool = False
    caption: str = ''

    def at(self, x, y, scale=1):
        """Place the upper left corner and scale both axes together."""
        return Placement(self, x, y, scale)


@dataclass(frozen=True)
class Placement:
    equipment: Equipment
    x: float
    y: float
    scale: float = 1

    @property
    def box(self):
        return self.x, self.y, self.equipment.width * self.scale, self.equipment.height * self.scale

    def port(self, side, fraction):
        x, y, w, h = self.box
        if not 0 <= fraction <= 1:
            raise ValueError('port must lie on the equipment boundary')
        if side in ('left', 'right'):
            return (x if side == 'left' else x + w, y + fraction * h)
        if side in ('top', 'bottom'):
            return (x + fraction * w, y if side == 'top' else y + h)
        raise ValueError(f'unknown port side: {side}')


@dataclass(frozen=True)
class Link:
    source: str
    target: str
    label: str = ''
    side: str = 'right'
    start: float = .5
    end: float = .5
    dashed: bool = False
    bend: Optional[float] = None

    @property
    def key(self):
        return f'{self.source}-{self.target}'

    @property
    def opposite(self):
        return {'left': 'right', 'right': 'left', 'top': 'bottom', 'bottom': 'top'}[self.side]

    def route(self, nodes):
        """Connect opposite box ports with a straight line or two elbows."""
        a = nodes[self.source].port(self.side, self.start)
        b = nodes[self.target].port(self.opposite, self.end)
        axis = 0 if self.side in ('left', 'right') else 1
        sign = 1 if self.side in ('right', 'bottom') else -1
        if (b[axis] - a[axis]) * sign <= 0:
            raise ValueError(f'{self.key}: ports face away from one another')
        if a[1-axis] == b[1-axis]:
            return a, b
        mid = self.bend if self.bend is not None else (a[axis] + b[axis]) / 2
        if not (a[axis] - mid) * (b[axis] - mid) < 0:
            raise ValueError(f'{self.key}: bend outside the gap')
        if axis == 0:
            return a, (mid, a[1]), (mid, b[1]), b
        return a, (a[0], mid), (b[0], mid), b


def routes(nodes, links, width, height):
    """Check a proposed layout, not a solver: never reroute around a missing node."""
    boxes = {}
    for key, node in nodes.items():
        x, y, w, h = node.box
        if not (0 <= x < x + w <= width and 0 <= y < y + h <= height):
            raise ValueError(f'{key}: outside the canvas')
        boxes[key] = x, y, x + w, y + h
    for (name, (x, y, r, b)), (other, (u, v, s, t)) in combinations(boxes.items(), 2):
        if x < s and u < r and y < t and v < b:
            raise ValueError(f'{name} and {other} overlap')
    segments = []
    paths = {}
    for link in links:
        if link.key in paths:
            raise ValueError(f'duplicate connection: {link.key}')
        points = link.route(nodes)
        for p, q in zip(points, points[1:]):
            x, y = map(min, p, q)
            r, b = map(max, p, q)
            for key, (u, v, s, t) in boxes.items():
                if key not in (link.source, link.target) and x <= s and u <= r and y <= t and v <= b:
                    raise ValueError(f'{link.key} intersects {key}')
            for other, u, v, s, t in segments:
                if other != link.key and x <= s and u <= r and y <= t and v <= b:
                    raise ValueError(f'{link.key} intersects {other}')
            segments.append((link.key, x, y, r, b))
        paths[link.key] = points
    return paths


def label_width(label, size):
    """Reserve ink, not a character count. Final fitting still needs the delivery font."""
    def em(c):
        if unicodedata.combining(c):
            return 0
        if unicodedata.east_asian_width(c) in 'WF' or c in 'MWmw@%':
            return 1
        if c in " ijlIft.,:;!|'`":
            return .38
        return .77 if c.isupper() else .64

    return (sum(map(em, label)) + .3) * size


def label_positions(nodes, links, paths, width, height, size, detail, stroke, arrow, label_obstacles=()):
    """Place required text around fixed bodies and wires. Never move a port to fit a label."""
    obstacles = []
    for i, region in enumerate(label_obstacles, 1):
        name = f'label obstacle {i}'
        if (not isinstance(region, (list, tuple)) or len(region) != 4
                or not all(type(n) in (int, float) and math.isfinite(n) for n in region)
                or region[2] <= 0 or region[3] <= 0):
            raise ValueError(f'{name}: expected finite (x, y, width, height) with positive dimensions')
        x, y, w, h = region
        obstacles.append((name, x-2, y-2, x+w+2, y+h+2))
    for key, node in nodes.items():
        x, y, w, h = node.box
        pad = 3 if node.equipment.artifact else 0
        obstacles.append((key, x, y-pad, x+w+pad, y+h))
    for key, path in paths.items():
        pad = stroke/2 + 2
        for (x, y), (u, v) in zip(path, path[1:]):
            obstacles.append((key, min(x,u)-pad, min(y,v)-pad, max(x,u)+pad, max(y,v)+pad))
        # The square marker is anchored at (9.5, 5) in its 10 × 10 viewBox.
        # Rotate its centre with the last leg, not a double-sized box about the tip.
        (u, v), (x, y) = path[-2:]
        cx = x - .45*arrow*((x > u) - (x < u))
        cy = y - .45*arrow*((y > v) - (y < v))
        half = arrow/2 + 2
        obstacles.append((key, cx-half, cy-half, cx+half, cy+half))

    def place(name, span, top, bottom, candidates):
        for x, y, anchor in candidates:
            left = x - {'middle': .5, 'start': 0, 'end': 1}[anchor] * span
            right, upper, lower = left + span, y - top, y + bottom
            if left < 0 or upper < 0 or right > width or lower > height:
                blocker = 'canvas boundary'
                continue
            for blocker, a, b, c, d in obstacles:
                if left < c and right > a and upper < d and lower > b:
                    break
            else:
                obstacles.append((name, left-2, upper-2, right+2, lower+2))
                return x, y, anchor
        raise ValueError(f'no clear position for {name!r} (blocked by {blocker}); leave more space')

    exits_below = {link.source for link in links if link.side == 'bottom'}
    bodies = {}
    for key, node in nodes.items():
        x, y, w, h = node.box
        item = node.equipment
        pitch = detail + 8 if item.caption else 0
        span = label_width(item.label, size)
        if item.caption:
            span = max(span, label_width(item.caption, detail))
        centre = y + h/2 + size/3 - pitch/2
        above = (x+w/2, y-12-pitch, 'middle')
        below = (x+w/2, y+h+size+8, 'middle')
        right = (x+w+size*.8, centre, 'start')
        left = (x-size*.8, centre, 'end')
        if item.caption:
            choices = (above, below, right, left)
        elif key in exits_below:
            choices = (right, left, above, below)
        else:
            choices = (below, above, right, left)
        if span <= w:
            first, second = (above, below) if item.caption else (below, above)
            choices += ((x, first[1], 'start'), (x+w, first[1], 'end'),
                        (x, second[1], 'start'), (x+w, second[1], 'end'))
        bodies[key] = place(item.label, span, .92*size, pitch + .28*(detail if pitch else size), choices)

    def along(path):
        for (x, y), (u, v) in zip(path, path[1:]):
            if y == v:
                yield (x+u)/2, y-detail*2/3, 'middle'
                yield (x+u)/2, y+detail*1.35, 'middle'
            else:
                yield x+14, (y+v)/2+detail*.58, 'start'
                yield x-14, (y+v)/2+detail*.58, 'end'

    handoffs = {link.key: place(link.label, label_width(link.label, detail), .92*detail, .28*detail,
                                along(paths[link.key])) for link in links if link.label}
    return bodies, handoffs
