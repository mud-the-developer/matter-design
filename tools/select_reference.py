#!/usr/bin/env python3
"""Give structural advice and select only current material studies."""
import argparse
import hashlib
from pathlib import Path


EXAMPLES = Path(__file__).resolve().parents[1] / 'examples' / 'matter'
# A revision can replace a print in place. Pin the reviewed bytes, not its mtime.
LAYOUT = {
    'merge': (None, 'Draw the actual inputs on distinct ports. Check each route without the caption.'),
    'handoff': (None, 'Mark the ownership boundary. Label what crosses it and show the direction.'),
    'overview-detail': (None, 'Enlarge a subset of the same project drawing. Keep its ports and relative scale.'),
    'optical-path': (None, 'Construct rays from the optical path. Keep rays distinct from arrows and labels.'),
    'one-result': (None, 'Lead with the claim, unit and comparator. Omit an illustration that adds no evidence.'),
    'interface': (None, 'Start from the actual task, controls, states and content. Keep data flat.'),
    'crossing': ('links-study', 'Inspect occlusion and contact at each crossing, not the subject or composition.'),
}
DETAIL = {
    'equipment': (None, 'Use approved project geometry or inspect the real part. Compare flat silhouettes before applying light.'),
    'inputs': (None, 'Place terminals from the source. Keep labels clear of each distinct input at the smallest scale.'),
    'control': ('materials', 'Redraw the finish at the delivered size.'),
    'scale': ('scale-study', 'Compare a reflection at the actual delivery sizes.'),
    'curvature': ('links-study', 'Read the reflected width and transmission, not the ring shape.'),
    'refraction': ('finish-study', 'Compare a normal and an oblique crossing.'),
    'glass-quality': ('glass-registration', 'Follow the bend through the lit rim into the clear centre. Check the level line separately.'),
    'overlap': ('studio', 'Sample the clean rail, never the labels.'),
}
APPROVED = {
    'scale-study': '0b55d4ef2c04b751bbe01b2b94c502daaa6fc356064b7a5dde9317168416e931',
    'materials': '9fe0761b1f69145baa7f973d39192738032f6d2756ff6e22695cd56de24c71de',
    'links-study': '1aeb72318a136d507dc8c2dc8f1bcebcaae8042c717cb91daa05cc19778b975a',
    'finish-study': '441b552d41f93c3d8ffeb63aab2b0905f304f6203205ae6dae0d39b0e0c773bc',
    'glass-registration': '6e058ae4791238aaa502db310b86a10b1d2635fdda8cd98aa37531b6a590176a',
    'studio': 'b3f7567f6c46d354cd7d0b5a8dba58cc52c31d10f42c03e7f0ebc4111027256e',
}


def select(layout=None, detail=None, directory=EXAMPLES):
    result = []
    for role, choices, key in (('layout', LAYOUT, layout), ('detail', DETAIL, detail)):
        if key is None:
            continue
        if key not in choices:
            raise ValueError(f'no approved {role} for {key!r}')
        name, cue = choices[key]
        if name is None:
            result.append((role, None, cue))
            continue
        path = directory / (name + '.png')
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(65536), b''):
                digest.update(block)
        if digest.hexdigest() != APPROVED[name]:
            raise ValueError(f'unreviewed or stale print: {path}; check the resolved skill installation')
        result.append((role, path, cue))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('layout', nargs='?', choices=LAYOUT)
    parser.add_argument('--detail', choices=DETAIL)
    args = parser.parse_args()
    if not (args.layout or args.detail):
        parser.error('choose a layout or a detail')
    try:
        for purpose, path, cue in select(args.layout, args.detail):
            print(f'{purpose}: {cue}' if path is None else f'{purpose}: {path}\n  {cue}')
    except (OSError, ValueError) as error:
        parser.error(str(error))
