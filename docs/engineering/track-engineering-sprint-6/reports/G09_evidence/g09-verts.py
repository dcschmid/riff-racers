import json, math, sys
from pathlib import Path
sys.path[:0] = ['tools/asset_import', 'tools/validation']
from glb import GLB
from track_geometry import segments, pit_clearance, pit_segments
base = Path('game/worlds/metal/razorline_riot')
t = json.loads((base/'track.json').read_text()); life = json.loads((base/'life.json').read_text())
def verts(path):
    g = GLB(path)
    return [p for me in g.doc['meshes'] for pr in me['primitives'] for p in g.values(pr['attributes']['POSITION'])]
def world(pos, yaw, v):
    s, c = math.sin(yaw), math.cos(yaw)
    return pos[0]+c*v[0]+s*v[2], pos[1]+v[1], pos[2]-s*v[0]+c*v[2]
segs = segments(t)
def edge(x, z):
    best = 1e9
    for g in segs:
        p, q = g['p'], g['q']; dx, dz = q['x']-p['x'], q['z']-p['z']
        u = max(0, min(1, ((x-p['x'])*dx+(z-p['z'])*dz)/(dx*dx+dz*dz)))
        best = min(best, math.hypot(x-p['x']-dx*u, z-p['z']-dz*u)-g['width']/2)
    return best
e = next(e for e in life if e['id'] == 'crowd_4')
pts = [world(e['position'], e['yaw'], v) for v in verts('assets/processed/metal/crowd-riot-b.glb')]
low = [(x, y, z) for x, y, z in pts if y < 3]
print('crowd_4: low vertices', len(low), '| on the road', sum(edge(x,z) < 0 for x,y,z in low), '| inside the barrier line', sum(edge(x,z) < t['shoulder'] for x,y,z in low), '| deepest %.2f m past the road edge' % -min(edge(x,z) for x,y,z in low), '| heights on the road %s' % sorted({round(y,1) for x,y,z in low if edge(x,z) < 0})[:8])
i = next(i for i in t['landmarks'] if i['id'] == 'finale_stand_4')
q = i['position']
pts = [world((q['x'], q['y'], q['z']), i['yaw'], v) for v in verts('assets/processed/metal/riot-stand-e.glb')]
low = [(x, y, z) for x, y, z in pts if y < 3]
inside = [(x,y,z) for x,y,z in low if pit_clearance(t,x,z) <= 0]
print('finale_stand_4: low vertices', len(low), '| inside the pit footprint', len(inside), '| heights', sorted({round(y,1) for x,y,z in inside})[:8])
if inside:
    segsp = pit_segments(t); worst = 0; where = None
    for x,y,z in inside:
        for g in segsp:
            p = g['p']
            lat = (x-p['x'])*math.cos(g['yaw'])-(z-p['z'])*math.sin(g['yaw']); along = (x-p['x'])*math.sin(g['yaw'])+(z-p['z'])*math.cos(g['yaw'])
            if 0 <= along <= g['length'] and -g['left'] <= lat <= g['right']:
                depth = min(lat+g['left'], g['right']-lat)
                if depth > worst: worst, where = depth, (round(x,1), round(z,1), round(lat,2), g['left'], g['right'])
    print('  deepest %.2f m into the footprint at (x, z, lateral, left, right) %s' % (worst, where))

print('--- shift finale_stand_4 toward the road')
q = i['position']
# direction to the nearest point of the main line
best = None
for g in segs:
    p, r = g['p'], g['q']; dx, dz = r['x']-p['x'], r['z']-p['z']
    u = max(0, min(1, ((q['x']-p['x'])*dx+(q['z']-p['z'])*dz)/(dx*dx+dz*dz)))
    cx, cz = p['x']+dx*u, p['z']+dz*u
    d = math.hypot(q['x']-cx, q['z']-cz)
    if best is None or d < best[0]: best = (d, (cx-q['x'])/d, (cz-q['z'])/d)
base_pts = [world((q['x'], q['y'], q['z']), i['yaw'], v) for v in verts('assets/processed/metal/riot-stand-e.glb') if v[1] < 3]
for shift in (0, 1, 1.5, 2, 2.5, 3):
    moved = [(x+best[1]*shift, y, z+best[2]*shift) for x, y, z in base_pts]
    print('shift %.1f m: vertices in the pit footprint %4d | closest to pit %.2f m | closest to the barrier line %.2f m' % (shift,
        sum(pit_clearance(t,x,z) <= 0 for x,y,z in moved), min(pit_clearance(t,x,z) for x,y,z in moved[::7]), min(edge(x,z) for x,y,z in moved[::7]) - t['shoulder']))
