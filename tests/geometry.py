"""In-memory geometry for attachment, clipping and registration assertions."""
from tools import matter_svg as m
from tools.diagram import Equipment, Link


def panel(doc, scene, placed):
    item = placed.equipment
    m.surface(doc, item.material, m.Shape(*placed.box, r=12 * placed.scale),
              relief=item.relief, backdrop=scene)


MERGE = {'a': Equipment('part', 'A', 80, 60).at(40, 70),
         'b': Equipment('part', 'B', 80, 60, 'liquid-glass').at(40, 310),
         'c': Equipment('part', 'C', 120, 120, 'soft-polished-metal', relief='shallow', caption='paired').at(400, 160),
         'd': Equipment('part', 'D', 80, 60, 'silver-glass').at(760, 190)}


def merge(contrast='sharp', *, nodes=MERGE):
    doc = m.Doc(900, 460, 'Merge', 'Two elbows and a dashed return.', contrast=contrast)
    links = (Link('a', 'c', end=.25, bend=240), Link('b', 'c', end=.75, bend=240),
             Link('d', 'c', 'return', side='left', dashed=True))
    m.draw_diagram(doc, m.backdrop(doc), nodes, links, renderers={'part': panel})
    return doc.svg()


TOP = Equipment('part', 'Top', 100, 80, 'liquid-glass')
LEFT = Equipment('part', 'Left', 100, 80, 'satin-metal')
JOIN = Equipment('part', 'Join', 140, 120, 'liquid-chrome', relief='shallow')
INPUTS = (Link('top', 'join', 'limit', side='bottom', dashed=True), Link('left', 'join', 'value'))
FLOW = (*INPUTS, Link('join', 'out'))
OVERVIEW = {'top': TOP.at(590, 90), 'left': LEFT.at(110, 420), 'join': JOIN.at(570, 400),
            'out': Equipment('part', 'Out', 100, 80).at(920, 420)}
DETAIL = {'top': TOP.at(550, 50, 1.5), 'left': LEFT.at(90, 390, 1.5), 'join': JOIN.at(520, 360, 1.5)}


def ports(detail=False, *, nodes=None, contrast='sharp'):
    if nodes is None:
        nodes = DETAIL if detail else OVERVIEW
    doc = m.Doc(1200, 640, 'Ports', 'Two perpendicular inputs.', contrast=contrast)
    x, y, w, h = nodes['top'].box
    scene = m.backdrop(doc, traces=f'M{x-30} {y+h}L{x+w+30} {y}')
    m.draw_diagram(doc, scene, nodes, INPUTS if detail else FLOW, renderers={'part': panel})
    return doc.svg()


def stripes():
    doc = m.Doc(720, 480, 'Registration', 'Three strokes with a turn inside the pane.')
    traces = ''.join(f'M0 {y}H362L1100 270' for y in (180, 270, 360))
    scene = m.backdrop(doc, traces=traces)
    for x, material in [(100, 'silver-glass'), (314, 'liquid-glass'), (528, 'frosted-glass')]:
        m.surface(doc, material, m.Shape(x, 110, 96, 320, r=48), backdrop=scene)
    return doc.svg()
