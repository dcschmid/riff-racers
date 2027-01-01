#!/usr/bin/env python3
"""Checks the twelve drivers and karts against the rig contract (assets/driver-rig.json, docs/engineering/defold-1.14.2/driver-rig-contract.md).

    python3 tools/validation/driver_rig.py                       # check, read only
    python3 tools/validation/driver_rig.py --contact mika_blaze  # how far the nearest finger joint is from the steering wheel rim, per clip
    python3 tools/validation/driver_rig.py --write               # measure the entries under "drivers" again (after an import; read the diff)

It reads the shipped GLB files and poses them the way the engine does (local transforms, linear and spherical interpolation). Needs numpy, no Blender, no engine.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
from forma_racers import Source, moving  # noqa: E402
from forma_racers import rim as rim_of  # noqa: E402

CONTRACT = ROOT / 'assets/driver-rig.json'
FINGERS = ('index', 'middle', 'ring', 'pinky', 'thumb')


def slug(name):
    return name.replace('_', '-')


class Rig:
    """Skeleton of a driver or kart GLB: bone names, parents and the rest pose."""
    def __init__(self, path):
        g = Source(path)
        nodes = g.doc['skins'][0]['joints']
        self.source, self.bones = g, [g.names[i] for i in nodes]
        self.at = {n: i for i, n in enumerate(self.bones)}
        self.parent = {n: g.names[g.parent[i]] if g.names[g.parent[i]] in self.at else None for n, i in zip(self.bones, nodes)}
        rest = lambda key, default: np.array([g.nodes[i].get(key, default) for i in nodes], dtype=float)
        self.rest = {'translation': rest('translation', (0, 0, 0)), 'rotation': rest('rotation', (0, 0, 0, 1)), 'scale': rest('scale', (1, 1, 1))}

    def clip(self, path):
        """{property: values per frame and bone}, the key times. A track of two equal keys is a bone that stands still."""
        g = Source(path)
        animation = g.doc['animations'][0]
        keys = [g.read(s['input'])[:, 0].astype(float) for s in animation['samplers']]
        time = max(keys, key=len)
        pose = {p: np.repeat(v[None], len(time), 0) for p, v in self.rest.items()}
        for c in animation['channels']:
            prop, bone = c['target']['path'], g.names[c['target']['node']]
            if prop != 'weights' and bone in self.at:
                values = g.read(animation['samplers'][c['sampler']]['output']).astype(float)
                pose[prop][:, self.at[bone]] = values if len(values) == len(time) else values[:1]
        return pose, time

    def subtree(self, roots):
        """The bones an animation layer with these roots moves: Defold always takes all descendants too."""
        out = set(roots)
        while True:
            more = {b for b, p in self.parent.items() if p in out} - out
            if not more:
                return out
            out |= more

    def world(self, pose):
        x, y, z, w = np.moveaxis(pose['rotation'], -1, 0)
        local = np.zeros(x.shape + (4, 4))
        local[..., :3, :3] = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                                       2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(x.shape + (3, 3)) * pose['scale'][..., None, :]
        local[..., :3, 3], local[..., 3, 3] = pose['translation'], 1
        out = {}

        def matrix(bone):
            if bone not in out:
                own = local[:, self.at[bone]]
                out[bone] = own if self.parent[bone] is None else matrix(self.parent[bone]) @ own
            return out[bone]
        for bone in self.bones:
            matrix(bone)
        return out


def resample(pose, time, at):
    """A pose at other moments; the short clips of a kart that stands still have two keys only."""
    at = np.clip(at, 0, time[-1])
    k = np.clip(np.searchsorted(time, at, side='right') - 1, 0, max(0, len(time) - 2))
    n = np.minimum(k + 1, len(time) - 1)
    f = ((at - time[k]) / np.where(time[n] > time[k], time[n] - time[k], 1))[:, None, None]
    out = {p: v[k] + (np.where((v[k] * v[n]).sum(-1, keepdims=True) < 0, -v[n], v[n]) if p == 'rotation' else v[n]) * f - v[k] * f for p, v in pose.items()}
    out['rotation'] /= np.linalg.norm(out['rotation'], axis=-1, keepdims=True)
    return out


def rim(kart):
    return rim_of(kart.source)


def distance(points, line):
    a, d = line, np.roll(line, -1, 0) - line
    t = (((points[:, None] - a) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-12)).clip(0, 1)
    return np.linalg.norm(points[:, None] - (a + t[..., None] * d), axis=-1).min(1)


def paths(driver, kart, root=ROOT):
    base = root / 'assets/processed'
    return base / 'drivers' / (slug(driver) + '.glb'), base / 'drivers' / (slug(driver) + '-animations'), base / 'karts' / (slug(kart) + '.glb'), base / 'karts' / (slug(kart) + '-animations')


def contact(driver, kart, contract, rigs=None):
    """{clip: (left, right)}: the largest distance in mm between the rim and the finger joint nearest to it."""
    mesh, clips, kart_mesh, kart_clips = paths(driver, kart)
    rig, krig = rigs or (Rig(mesh), Rig(kart_mesh))
    line, out = rim(krig), {}
    for clip in contract['clips']['seated']:
        pose, time = rig.clip(clips / (clip + '.glb'))
        own = 'drive_idle' if clip in contract['clips']['reactions'] else clip            # under a reaction the kart keeps its idle
        kpose, ktime = krig.clip(kart_clips / (own + '.glb'))
        bones, column = rig.world(pose), np.linalg.inv(krig.world(resample(kpose, ktime, time))['steering_column'])
        out[clip] = tuple(1000 * float(np.min([distance((column @ m)[:, :3, 3], line) for b, m in bones.items() if b.endswith(side) and b.split('_')[0] in FINGERS], 0).max())
                          for side in ('.L', '.R'))
    return out


def measure(driver, kart, contract):
    """The entry of one driver: what differs from the common skeleton and the anchors in the cockpit."""
    mesh, clips, kart_mesh, kart_clips = paths(driver, kart)
    rig, krig = Rig(mesh), Rig(kart_mesh)
    seat = rig.world(rig.clip(clips / 'drive_idle.glb')[0])
    column = krig.world({p: v[None] for p, v in krig.rest.items()})['steering_column'][0]
    steer = krig.clip(kart_clips / 'steer_left.glb')[0]['rotation'][-1]
    angle = lambda bone: float(np.degrees(2 * np.arccos(min(1, abs((steer[krig.at[bone]] * krig.rest['rotation'][krig.at[bone]]).sum())))))
    off = contact(driver, kart, contract, (rig, krig))
    limit = contract['contact']['hand_leaves_mm']
    place = lambda m: [round(float(v), 3) + 0. for v in m[:3, 3]]
    return {'kart': kart, 'bones': len(rig.bones), 'extra_bones': {b: rig.parent[b] for b in rig.bones if b not in contract['bones']},
            'seat_pelvis': place(seat['pelvis'][0]), 'seat_head': place(seat['head'][0]), 'steering_column': place(column),
            'rim_radius': round(float(np.hypot(*rim(krig)[:, (0, 2)].T).max()), 3), 'wheel_degrees_per_lock_degree': round(angle('steering_column') / angle('steer_fl'), 2),
            'hands_leave_the_wheel': {c: ''.join(h for h, x in zip('LR', v) if x > limit) for c, v in off.items() if max(v) > limit}}


def check_rig(driver, rig, krig, contract):
    """Structure only: names, parents, scale, root and the roots of the layers."""
    bad = []
    for bone, parent in contract['bones'].items():
        if bone not in rig.at:
            bad.append(f'{driver}: bone {bone} is missing')
        elif rig.parent[bone] != parent:
            bad.append(f'{driver}: bone {bone} hangs on {rig.parent[bone]}, not on {parent}')
    for bone, parent in contract['kart_bones'].items():
        if krig.parent.get(bone, 'missing') != parent:
            bad.append(f'{driver}: kart bone {bone} is missing or hangs elsewhere')
    for name, r in (('driver', rig), ('kart', krig)):
        if np.abs(r.rest['scale'] - 1).max() > 1e-3:
            bad.append(f'{driver}: a bone of the {name} is scaled')
        if np.abs(r.rest['translation'][r.at['root']]).max() > 1e-3 if 'root' in r.at else True:
            bad.append(f'{driver}: the root of the {name} is not at the origin')
    for name, layer in contract['layers'].items():
        if not set(layer['roots']) <= set(rig.at):
            bad.append(f'{driver}: layer {name} names a bone this driver does not have')
        elif layer['allowed'] and any(b.startswith('hand.') for b in rig.subtree(layer['roots'])):
            bad.append(f'{driver}: layer {name} would move the hands')
    return bad


def gaps(clips):
    """`clips`: {name: Source}, all clips of one model. Bones that some clip moves and another has no track for: while that other clip comes in, Defold (1.14.2) holds such a
    bone in the old pose and lets it jump at the end (docs/engineering/defold-1.14.2/skinning-and-sync.md)."""
    motions = {}
    for name, clip in clips.items():
        a = clip.doc['animations'][0]
        motions[name] = {(c['target']['node'], c['target']['path']): clip.read(a['samplers'][c['sampler']]['output']) for c in a['channels'] if c['target']['path'] != 'weights'}
    nodes = next(iter(clips.values())).nodes
    needed = moving(nodes, motions.values())
    return [f'clip {name} has no {prop} track for {nodes[node]["name"]}' for name, motion in motions.items() for node, prop in sorted(needed - set(motion))]


def check(contract=None, root=ROOT):
    contract = contract or json.loads(CONTRACT.read_text())
    racers = json.loads((root / 'assets/forma-racers.json').read_text())['racers']
    bad = [] if list(racers) == list(contract['drivers']) else ['the contract does not name the twelve drivers of assets/forma-racers.json']
    for driver, entry in contract['drivers'].items():
        mesh, clips, kart_mesh, kart_clips = paths(driver, entry['kart'], root)
        found = check_rig(driver, Rig(mesh), Rig(kart_mesh), contract)
        found += [f'{driver}: clip {c} is missing' for c in contract['clips']['seated'] + contract['clips']['standing'] if not (clips / (c + '.glb')).is_file()]
        found += [f'{driver}: kart clip {c} is missing' for c in contract['clips']['seated'] if c not in contract['clips']['reactions'] and not (kart_clips / (c + '.glb')).is_file()]
        if not found:
            trophies = root / 'assets/processed/presentation' / slug(driver)
            for what, folders in (('', (clips, trophies)), ('kart ', (kart_clips,))):
                found += [f'{driver}: {what}{g}' for g in gaps({p.stem: Source(p) for folder in folders for p in sorted(folder.glob('*.glb'))})]
        if not found:
            now = measure(driver, entry['kart'], contract)
            found = [f'{driver}: {k} is {now[k]}, the contract says {entry.get(k)}' for k in now if now[k] != entry.get(k)]
        bad += found
    return bad


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--contact', metavar='DRIVER')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    contract = json.loads(CONTRACT.read_text())
    racers = json.loads((ROOT / 'assets/forma-racers.json').read_text())['racers']
    if args.contact:
        for clip, v in contact(args.contact, racers[args.contact]['kart'], contract).items():
            print('%-20s left %4.0f mm   right %4.0f mm' % (clip, *v))
        return 0
    if args.write:
        contract['drivers'] = {d: measure(d, r['kart'], contract) for d, r in racers.items()}
        CONTRACT.write_text(json.dumps(contract, indent=1) + '\n')
    bad = check(contract)
    print('\n'.join(bad) or 'DRIVER RIG PASS: %d drivers and karts match contract version %s' % (len(contract['drivers']), contract['version']))
    return int(bool(bad))


if __name__ == '__main__':
    raise SystemExit(main())
