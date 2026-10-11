"""GROUND: flagstone courtyards laid over the dark ground field wherever nothing else stands, so the infield and the strip beside the road read as old paving
(joints, moss) instead of one flat colour. Plates are decoration: no collision, they sit 8 cm over the field and keep clear of roads, routes, the pit lane, water and
every placed prop."""
import math
from track_geometry import main_distance, pit_clearance

STEP, NEAR, FAR = 27.0, 17.0, 115.0


def plates(P, ctx):
    g = P.track['ground']
    x0, z0 = g['x'] - g['width'] / 2, g['z'] - g['depth'] / 2
    routes = P.track.get('shortcuts', [])
    k = 0
    z = z0
    while z < z0 + g['depth']:
        x = x0 + ((int((z - z0) / STEP) % 2) * STEP / 2)
        while x < x0 + g['width']:
            d = main_distance(P.track, x, z)
            ok = NEAR <= d <= FAR and pit_clearance(P.track, x, z) > 20.0
            if ok:
                for r in routes:
                    if any(math.hypot(x - p['x'], z - p['z']) < 24.0 for p in r['points']):
                        ok = False
                        break
            if ok:
                ok = not any(math.hypot(x - ox, z - oz) < orad + 14.0 for ox, oz, orad in P.occupied if orad > 3.0)
            if ok:
                ok = not any(math.hypot(x - i['position']['x'], z - i['position']['z']) < 26.0 for i in P.items if 'cath-water' in i['asset'])
            if ok:
                P.put('ground_plate', 'cath-ground-plate-a' if (k * 7) % 3 else 'cath-ground-plate-b', x, z, ((k * 5) % 4) * math.pi / 2, y=0.0, spans=True, claim=False)
                k += 1
            x += STEP
        z += STEP
