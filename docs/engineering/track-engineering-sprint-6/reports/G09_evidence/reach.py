"""G09: per track the animated crowd blocks and the most that are within the HIGH reach (280 m) of any point of the line, before frustum culling."""
import json, math, sys
sys.path[:0] = ['tools/asset_import', 'tools/validation']
import track_paths
from glb import GLB
from pathlib import Path
ROOT = Path('.').resolve()
tris = {}
def count(path):
    if path not in tris:
        g = GLB(ROOT / path)
        tris[path] = (sum(g.doc['accessors'][p['indices']]['count'] // 3 if 'indices' in p else g.doc['accessors'][p['attributes']['POSITION']]['count'] // 3 for m in g.doc['meshes'] for p in m['primitives']),
                      sum(len(m['primitives']) for m in g.doc['meshes']), len(g.doc.get('materials', [])))
    return tris[path]
for paths in track_paths.tracks(ROOT):
    track = json.loads((ROOT / paths.track_json).read_text()); life = json.loads((ROOT / paths.life_json).read_text())
    blocks = []
    for e in life:
        if e['asset'].startswith('crowd-'):
            mesh = (ROOT / f"game/content/environment/{e['asset']}.model").read_text().split('mesh: "')[1].split('"')[0].lstrip('/')
            blocks.append((e['position'], e['asset'], count(mesh)))
    most = max((sum(1 for p, _, _ in blocks if math.hypot(p[0] - n['x'], p[2] - n['z']) <= 280), sum(c[0] for p, _, c in blocks if math.hypot(p[0] - n['x'], p[2] - n['z']) <= 280)) for n in track['points'])
    print(paths.id, 'blocks', len(blocks), 'tris', sum(c[0] for _, _, c in blocks), 'variants', len({a for _, a, _ in blocks}), 'largest', max(c[0] for _, _, c in blocks),
          'prims', max(c[1] for _, _, c in blocks), 'materials', max(c[2] for _, _, c in blocks), '| within 280 m: blocks', most[0], 'tris', max(sum(c[0] for p, _, c in blocks if math.hypot(p[0] - n['x'], p[2] - n['z']) <= 280) for n in track['points']))
