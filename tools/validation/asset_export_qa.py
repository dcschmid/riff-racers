"""Export QA over every shipped GLB: node/transform/collider rules, a hash + provenance asset list, advisory size notes (A09).

Read-only. Only the JSON chunk and the accessor headers of each GLB are parsed (vertex data is checked by art_quality.py), so the whole of
assets/processed takes a few seconds. Gate errors: collider/LOD-named nodes in a runtime GLB, a mesh node whose world transform is not identity
(unapplied scale/rotation/offset, mirrored), a QAL-licensed entry in the licence registry, a GLB that no registry entry names. Triangle counts are advisory only (docs/art-style.md: low-poly is no quota).
"""
import argparse
import csv
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIELDS = ('path', 'sha256', 'bytes', 'triangles', 'vertices', 'nodes', 'meshes', 'materials', 'bbox_min', 'bbox_max',
          'provenance', 'registry_ids', 'license', 'source')
# UCX_/UBX_/UCP_/USP_ (Unreal), COL/collision/collider/hitbox/phys parts, LOD copies: none of these may ride along as visible runtime mesh.
COLLIDER = re.compile(r'(^|[_\-. ])(ucx|ubx|ucp|usp|col|collision|collider|coll|phys|hitbox|lod\d*)([_\-. 0-9]|$)', re.I)
QAL = re.compile(r'quaternius[ _-]*asset[ _-]*licen[sc]e|\bQAL\b', re.I)
HIGH_TRIANGLES = 20000
IDENTITY = (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)


def read_doc(path):
    raw = Path(path).read_bytes()
    magic, version, length = struct.unpack_from('<4sII', raw)
    if magic != b'glTF' or version != 2 or length != len(raw):
        raise ValueError('Invalid GLB header')
    size, kind = struct.unpack_from('<I4s', raw, 12)
    if kind != b'JSON':
        raise ValueError('GLB must start with JSON')
    return json.loads(raw[20:20 + size]), raw


def matrix(node):
    """Column-major 4x4 of a glTF node, as a flat tuple of 16."""
    if 'matrix' in node:
        return tuple(node['matrix'])
    x, y, z, w = node.get('rotation', (0, 0, 0, 1)); sx, sy, sz = node.get('scale', (1, 1, 1)); tx, ty, tz = node.get('translation', (0, 0, 0))
    return ((1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
            2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
            2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, tx, ty, tz, 1)


def multiply(a, b):
    return tuple(sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4)) for c in range(4) for r in range(4))


def world_matrices(doc):
    nodes = doc.get('nodes', []); parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    cache = {}
    def world(i):
        if i not in cache:
            local = matrix(nodes[i]); cache[i] = multiply(world(parent[i]), local) if i in parent else local
        return cache[i]
    return world


def on_a_bone(doc, i, w):
    """The mesh node has no transform of its own, its parent is a joint of a skin in the file, and the pose is a pure rotation and offset."""
    joints = {j for skin in doc.get('skins', []) for j in skin['joints']}
    if not any(i in n.get('children', []) for k, n in enumerate(doc['nodes']) if k in joints): return False
    if max(abs(a - b) for a, b in zip(matrix(doc['nodes'][i]), IDENTITY)) > 1e-9: return False
    x, y, z = w[0:3], w[4:7], w[8:11]
    cross = (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])
    return abs(sum(a * a for a in x) - 1) < 1e-4 and abs(sum(a * a for a in y) - 1) < 1e-4 and max(abs(a - b) for a, b in zip(cross, z)) < 1e-4


def inspect(path, root=ROOT):
    """One GLB -> (record, errors). No vertex values are read."""
    path = Path(path); rel = str(path.relative_to(root)); errors = []
    doc, raw = read_doc(path); nodes = doc.get('nodes', []); meshes = doc.get('meshes', []); accessors = doc.get('accessors', [])
    triangles = vertices = 0; low = [math.inf] * 3; high = [-math.inf] * 3
    world = world_matrices(doc)
    for i, node in enumerate(nodes):
        name = node.get('name', '')
        if COLLIDER.search(name): errors.append('%s: node "%s" looks like a collider or LOD copy; keep it out of the runtime GLB' % (rel, name))
        if 'mesh' not in node: continue
        if COLLIDER.search(meshes[node['mesh']].get('name', '')) and not COLLIDER.search(name):
            errors.append('%s: mesh "%s" looks like a collider or LOD copy' % (rel, meshes[node['mesh']]['name']))
        w = world(i)
        # A skinned mesh node's own transform is ignored by glTF; only a static mesh must have its transform applied. A part hanging clean on a bone (the karts' body,
        # steering wheel and stub axles, docs/forma-racers.md) stands at that bone's pivot: the bone may be moved and turned, never scaled or mirrored.
        if 'skin' not in node and max(abs(a - b) for a, b in zip(w, IDENTITY)) > 1e-5 and not on_a_bone(doc, i, w):
            errors.append('%s: mesh node "%s" carries an unapplied transform (apply scale/rotation/location before export)' % (rel, name))
        for p in meshes[node['mesh']]['primitives']:
            position = accessors[p['attributes']['POSITION']]
            count = accessors[p['indices']]['count'] if 'indices' in p else position['count']
            if p.get('mode', 4) == 4: triangles += count // 3
            vertices += position['count']
            if 'min' in position and 'max' in position:
                for corner in range(8):
                    c = [position['max' if corner >> a & 1 else 'min'][a] for a in range(3)]
                    point = [sum(w[k * 4 + r] * (c[k] if k < 3 else 1) for k in range(4)) for r in range(3)]
                    low = [min(a, b) for a, b in zip(low, point)]; high = [max(a, b) for a, b in zip(high, point)]
    box = (low, high) if triangles else ([0, 0, 0], [0, 0, 0])
    return dict(path=rel, sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), triangles=triangles, vertices=vertices, nodes=len(nodes),
                meshes=len(meshes), materials=len(doc.get('materials', [])), bbox_min=' '.join('%.3f' % v for v in box[0]),
                bbox_max=' '.join('%.3f' % v for v in box[1])), errors


def expand(text):
    m = re.search(r'\{([^{}]*)\}', text)
    return [text] if not m else [r for alt in m.group(1).split(',') for r in expand(text[:m.start()] + alt + text[m.end():])]


def registry_index(registry):
    """([(path prefix, entry)], [(entry, text)]): the asset paths named in each `output` / `source` / `master` text, and all registry text for module names."""
    index, texts = [], []
    for kind in ('packs', 'local_assets'):
        for entry in registry.get(kind, []):
            texts.append((entry, ' '.join(str(v) for v in entry.values())))
            for field in ('output', 'source', 'master', 'modifications'):
                for token in re.findall(r'assets/[A-Za-z0-9_\-./{},]+', str(entry.get(field, ''))):
                    for t in expand(token.rstrip('.,;')):
                        # A manifest or readme under assets/processed named anywhere in the entry also names its folder; `modifications` counts for nothing else.
                        folder = t.startswith('assets/processed/') and t.endswith(('.json', '.md'))
                        if folder: index.append((t.rsplit('/', 1)[0] + '/', entry))
                        if field != 'modifications': index.append((t, entry))
    return index, texts


def provenance(rel, index_and_texts):
    """('REGISTRY', entries) when the registry names the file's module (whole word) or its longest matching path in exactly one entry; AMBIGUOUS for
    several entries; UNMAPPED for none. A module name beats a directory prefix."""
    index, texts = index_and_texts; stem = Path(rel).stem
    # Module names only for the multi-word props of assets/processed/metal/ (a stem like "victory" would match unrelated audio entries).
    named = {e['id']: e for e, text in texts if re.search(r'(?<![\w-])%s(?![\w-])' % re.escape(stem), text)} if '-' in stem and rel.startswith('assets/processed/metal/') else {}
    if named: return ('REGISTRY' if len(named) == 1 else 'AMBIGUOUS'), list(named.values())
    hits = [(len(t), e) for t, e in index if rel == t or rel.startswith(t if t.endswith('/') else t + '/') or (not t.endswith(('/', '.glb')) and rel.startswith(t))]
    if not hits: return 'UNMAPPED', []
    best = max(length for length, _ in hits); entries = {e['id']: e for length, e in hits if length == best}
    return ('REGISTRY' if len(entries) == 1 else 'AMBIGUOUS'), list(entries.values())


def registry_errors(registry, root=ROOT):
    errors = []
    for kind in ('packs', 'local_assets'):
        for entry in registry.get(kind, []):
            for field in ('license', 'license_file', 'creator', 'source', 'url'):
                if QAL.search(str(entry.get(field, ''))): errors.append('registry %s: QAL-licensed entry (%s); QAL assets must not enter the public repository (docs/asset-rules.md rule 5)' % (entry.get('id'), field))
    for text in sorted((root / 'assets/licenses').glob('*.txt')) + [root / 'assets/licenses/ASSETS.md']:
        body = text.read_text(errors='replace') if text.is_file() else ''
        if QAL.search(body) and not re.search(r'excluded|not used|forbid', body, re.I):
            errors.append('%s: mentions the Quaternius Asset License without marking it excluded' % text.relative_to(root))
    return errors


def scan(root=ROOT, registry=None):
    """-> (records, errors, advisories). Weather meshes are GPU-driven data, not Surface art (see validate.py) and are skipped."""
    registry = registry or json.loads((root / 'assets/licenses/registry.json').read_text()); index = registry_index(registry)
    records, errors, advisories = [], registry_errors(registry, root), []
    for path in sorted((root / 'assets/processed').rglob('*.glb')):
        if path.parent == root / 'assets/processed/weather': continue
        try: record, found = inspect(path, root)
        except (ValueError, KeyError, IndexError, TypeError, struct.error, OSError) as exc:
            errors.append('%s: unreadable (%s)' % (path.relative_to(root), exc)); continue
        errors.extend(found)
        status, entries = provenance(record['path'], index)
        if status == 'UNMAPPED': errors.append('%s: no entry in assets/licenses/registry.json names this file (docs/asset-rules.md rule 4)' % record['path'])
        record.update(provenance=status, registry_ids=' + '.join(e['id'] for e in entries), license=' + '.join(sorted({e.get('license', '') for e in entries})),
                      source=' + '.join(sorted({e.get('url') or e.get('source', '')[:120] for e in entries})))
        records.append(record)
    return records, errors, advisories


def advisories_for(records):
    """Notes only. Origins are not checked against the floor: pendulum, hammer, sweeper and hanging props keep their pivot there on purpose
    (bbox_min / bbox_max are in the list for anyone who wants to filter)."""
    high = [r for r in records if r['triangles'] > HIGH_TRIANGLES and 'metal-circuit' not in r['path']]
    counts = {s: sum(r['provenance'] == s for r in records) for s in ('REGISTRY', 'AMBIGUOUS', 'UNMAPPED')}
    return ['provenance: %(REGISTRY)d named by one registry entry, %(AMBIGUOUS)d by several (kits that share a folder), %(UNMAPPED)d by none' % counts,
            '%d GLBs (circuit chunks excluded) above %d triangles: advisory, no asset is rejected for its triangle count' % (len(high), HIGH_TRIANGLES)]


def write_csv(records, path):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='') as handle:
        writer = csv.DictWriter(handle, FIELDS); writer.writeheader(); writer.writerows(records)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--csv', type=Path, default=ROOT / 'build/evidence/asset-list.csv'); parser.add_argument('--list-unmapped', action='store_true')
    args = parser.parse_args(argv)
    records, errors, _ = scan()
    write_csv(records, args.csv)
    for note in advisories_for(records): print('ASSET EXPORT NOTE:', note)
    if args.list_unmapped:
        for r in records:
            if r['provenance'] != 'REGISTRY': print('  %s %s %s' % (r['provenance'], r['path'], r['registry_ids']))
    if errors:
        print('\n'.join('ASSET EXPORT FAIL: ' + e for e in errors)); return 1
    print('ASSET EXPORT QA PASS: %d GLBs, list with sha256 and provenance: %s' % (len(records), args.csv)); return 0


if __name__ == '__main__': sys.exit(main())
