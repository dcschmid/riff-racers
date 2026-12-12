import json, sys, math, re
from pathlib import Path
ROOT = Path.cwd(); sys.path[:0] = [str(ROOT/'tools/asset_import'), str(ROOT/'tools/validation')]
import track_paths
from glb import GLB
from track_geometry import segments, pit_clearance
cache = {}
def low_box(path):
    """Plan box of the part of a model a kart could touch: vertices up to 3 m above its foot."""
    if path not in cache:
        g = GLB(path); d = g.doc
        pts = [p for me in d['meshes'] for pr in me['primitives'] for p in g.values(pr['attributes']['POSITION'])]
        foot = min(p[1] for p in pts); low = [p for p in pts if p[1] <= foot + 3]
        cache[path] = (min(p[0] for p in low), max(p[0] for p in low), min(p[2] for p in low), max(p[2] for p in low), foot, max(p[1] for p in pts))
    return cache[path]
def samples(box):
    x0, x1, z0, z1 = box
    nx, nz = max(1, int((x1-x0)/.5)), max(1, int((z1-z0)/.5))
    for i in range(nx+1):
        for j in range(nz+1):
            if i in (0, nx) or j in (0, nz) or (i % 3 == 0 and j % 3 == 0):
                yield x0+(x1-x0)*i/nx, z0+(z1-z0)*j/nz
def near(a, b, x, z):
    dx, dz = b['x']-a['x'], b['z']-a['z']
    u = max(0, min(1, ((x-a['x'])*dx+(z-a['z'])*dz)/((dx*dx+dz*dz) or 1e-9)))
    return math.hypot(x-a['x']-dx*u, z-a['z']-dz*u), a.get('y',0)+(b.get('y',0)-a.get('y',0))*u
def model_of(asset, source):
    if source == 'life':
        return Path(f'game/content/environment/{asset}.model').read_text().split('mesh: "')[1].split('"')[0].lstrip('/')
    f = asset.lstrip('/')
    if Path(f).is_file(): return f
    return str(next(Path('assets').rglob(Path(asset).stem+'.glb')))
SPECT = re.compile(r'^(crowd-|grandstand-|riot-stand|riot-alley-stand|cath-stand|ff-stand)')
out = {}
for p in track_paths.tracks(ROOT):
    t = json.loads(Path(p.track_json).read_text()); life = json.loads(Path(p.track_json).with_name('life.json').read_text())
    segs = segments(t); rows = []
    items = [('life', e['asset'], e['id'], e['position'], e.get('yaw',0), e.get('scale',1)) for e in life if SPECT.match(e['asset'])]
    for i in t.get('landmarks', []):
        a = Path(i.get('asset','')).stem
        if SPECT.match(a):
            q = i['position']; items.append(('landmark', i['asset'], i['id'], [q['x'], q.get('y',0), q['z']], i.get('yaw',0), i.get('scale',1)))
    for source, asset, ident, pos, yaw, scale in items:
        scale = scale if isinstance(scale,(int,float)) else 1
        x0,x1,z0,z1,foot,top = low_box(model_of(asset, source))
        s, c = math.sin(yaw), math.cos(yaw)
        bottom = pos[1]+foot*scale; upper = pos[1]+top*scale
        worst = {'road': 99.0, 'barrier': 99.0, 'route': 99.0, 'pit': 99.0}
        reach = math.hypot(max(abs(x0),abs(x1)), max(abs(z0),abs(z1)))*scale + 40
        close = [g for g in segs if math.hypot(g['p']['x']-pos[0], g['p']['z']-pos[2]) < reach]
        for lx, lz in samples((x0*scale, x1*scale, z0*scale, z1*scale)):
            wx, wz = pos[0]+c*lx+s*lz, pos[2]-s*lx+c*lz
            for g in close:
                d, y = near(g['p'], g['q'], wx, wz)
                if bottom < y+3 and upper > y-.5:
                    worst['road'] = min(worst['road'], d-g['width']/2)
                    worst['barrier'] = min(worst['barrier'], d-g['width']/2-t['shoulder'])
            for r in t.get('shortcuts', []):
                for a, b in zip(r['points'], r['points'][1:]):
                    if abs(a['x']-wx) > 45 or abs(a['z']-wz) > 45: continue
                    d, y = near(a, b, wx, wz)
                    if bottom < y+3 and upper > y-.5: worst['route'] = min(worst['route'], d-r['width']/2)
            if bottom < 3: worst['pit'] = min(worst['pit'], pit_clearance(t, wx, wz))
        rows.append({'source': source, 'asset': Path(asset).stem, 'id': ident, **{k: round(v,2) for k,v in worst.items()}})
    out[p.id] = rows
    print(f"{p.id:17} {len(rows):3} objects | closest to road edge {min(r['road'] for r in rows):6.2f} | to barrier line {min(r['barrier'] for r in rows):6.2f} | to a shortcut {min(r['route'] for r in rows):6.2f} | to the pit lane {min(r['pit'] for r in rows):6.2f}")
    for r in rows:
        if r['road'] < .5 or r['barrier'] < -.5 or r['route'] < .3 or r['pit'] < .3: print('    TIGHT', r)
json.dump(out, open('/tmp/claude-1000/s/990409388943/scratchpad/g09-clearance.json','w'), indent=1)
