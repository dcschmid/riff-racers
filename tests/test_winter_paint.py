"""The painted ice of the frost zones and the dark bed of the edge lines (tools/asset_import/winter_paint.py, Sprint 6 F05-T14).

The ice is what a driver steers by: it begins before the grip changes, it is nearly closed where the zone grips less, it has no straight front, it lies on the asphalt (never in it and never
hovering) and it hides no boost pad, no hazard and no painted lane. The last test reads the built track pieces: the paint of the data is the paint of the game."""
import json
import math
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import track_paths                                                          # noqa: E402
import winter_paint as paint                                                # noqa: E402

TRACK = json.loads((ROOT / 'game/worlds/metal/frostfire_run/track.json').read_text())
RIBBON = paint.Ribbon(TRACK)
ICE = {z['id']: paint.floes(TRACK, z, RIBBON) for z in TRACK['grip_zones']}


def length(zone):
    return sum(RIBBON.run[n - 1] for n in range(zone['from'], zone['to'] + 1))


def within(polygon, x, z):
    signs = [(b[0] - a[0]) * (z - a[2]) - (b[2] - a[2]) * (x - a[0]) for a, b in zip(polygon, polygon[1:] + polygon[:1])]
    return min(signs) >= 0 or max(signs) <= 0


def share(floes, zone, start, end, width):
    """Share of the road between two stations that is under ice, up to width / 2 from its middle: a grid of points half a metre apart."""
    hits = points = 0
    for i in range(int((end - start) * 2)):
        along = start + (i + .5) / 2
        near = [f['outer'] for f in floes if abs(f['along'] - along) < 5]
        for k in range(int(width * 2)):
            x, z, _ = RIBBON.at(zone['from'], along, -width / 2 + (k + .5) / 2)
            points += 1
            hits += any(within(o, x, z) for o in near)
    return hits / points


def positions(path):
    data = path.read_bytes()
    size = struct.unpack('<I', data[12:16])[0]
    doc, blob = json.loads(data[20:20 + size]), data[20 + size + 8:]
    found = {}
    for mesh in doc['meshes']:
        for part in mesh['primitives']:
            read = []
            for key, kind in (('POSITION', None), ('COLOR_0', None)):
                acc = doc['accessors'][part['attributes'][key]]
                view = doc['bufferViews'][acc['bufferView']]
                code, bytes_, scale = {5126: ('f', 4, 1), 5123: ('H', 2, 65535), 5121: ('B', 1, 255)}[acc['componentType']]
                n = {'VEC3': 3, 'VEC4': 4}[acc['type']]
                base, step = view.get('byteOffset', 0) + acc.get('byteOffset', 0), view.get('byteStride', n * bytes_)
                read.append([tuple(v / scale for v in struct.unpack_from('<%d%s' % (n, code), blob, base + i * step)) for i in range(acc['count'])])
            for p, c in zip(*read):
                found.setdefault((round(p[0], 1), round(p[2], 1)), []).append((p, c))
    return found


class WinterPaint(unittest.TestCase):
    def test_the_ice_is_seen_before_it_is_felt(self):
        for zone in TRACK['grip_zones']:
            with self.subTest(zone['id']):
                floes = ICE[zone['id']]
                before = [f for f in floes if f['along'] < 0]
                self.assertGreaterEqual(len(before), 6)
                self.assertLess(min(f['along'] for f in before), -7)
                self.assertGreater(share(floes, zone, -5, 0, zone['width']), .2)

    def test_the_zone_is_nearly_closed_and_has_no_straight_front(self):
        for zone in TRACK['grip_zones']:
            with self.subTest(zone['id']):
                floes, total = ICE[zone['id']], length(zone)
                inside = share(floes, zone, 5, total - 3, zone['width'])
                self.assertGreater(inside, .66)
                self.assertLess(share(floes, zone, -paint.FRONT, -4, zone['width']), .45 * inside)
                first = sorted(f['along'] for f in floes)[:8]
                self.assertGreater(first[-1] - first[0], 3)                                  # the first eight floes do not stand in a row

    def test_the_whole_road_shows_the_ice(self):
        """When it snows the weather ice takes the full width of the road, not only the zone."""
        for zone in TRACK['grip_zones']:
            with self.subTest(zone['id']):
                for side in (-1, 1):
                    self.assertGreaterEqual(sum(f['lateral'] * side > zone['width'] / 2 for f in ICE[zone['id']]), 4)

    def test_every_floe_lies_on_the_asphalt(self):
        for name, floes in ICE.items():
            for f in floes:
                node = f['node']
                near = RIBBON.pts[node - 1].get('y', 0)
                for x, y, z in f['outer'] + f['inner'] + [f['middle']]:
                    lift = y - RIBBON.top(x, z, near)
                    self.assertTrue(.03 <= lift <= .04, (name, node, lift))
                self.assertLess(abs(f['lateral']), RIBBON.half(node, 0) - paint.EDGE + .01)

    def test_floes_do_not_overlap(self):
        """Two floes in one plane would flicker."""
        for name, floes in ICE.items():
            for i, f in enumerate(floes):
                for g in floes[i + 1:]:
                    if math.dist(f['middle'], g['middle']) > 7:
                        continue
                    a, b = [(p[0], p[2]) for p in f['outer']], [(p[0], p[2]) for p in g['outer']]
                    self.assertTrue(apart(a, b) or apart(b, a), (name, f['along'], g['along']))

    def test_nothing_important_is_covered(self):
        stops, lanes = paint.blocked(TRACK, RIBBON), paint.lanes(TRACK)
        self.assertGreater(len(stops), 20)
        for floes in ICE.values():
            for f in floes:
                for x, _, z in f['outer'] + [f['middle']] + [[u + (v - u) * k / 8 for u, v in zip(p, q)] for p, q in zip(f['outer'], f['outer'][1:] + f['outer'][:1]) for k in range(1, 8)]:
                    self.assertFalse(paint.inside(stops, x, z))
                    self.assertFalse(paint.near_lane(lanes, x, z))

    def test_the_ice_runs_on_under_the_lead_of_a_route(self):
        """F05-T15: a route may begin further up the open road than its lane peels off. The lane is kept free from the fork on, FORK metres before its entry gate, not from the start of the lead."""
        lanes, leads = paint.lanes(TRACK), 0
        for r in TRACK['shortcuts']:
            a, b = r['points'][:2]
            whole = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
            first = next(l for l in lanes if (l[2], l[3]) == (b['x'], b['z']))
            to_gate = whole * r['entry_u'] - math.hypot(first[0] - a['x'], first[1] - a['z'])
            self.assertAlmostEqual(to_gate, min(paint.FORK, whole * r['entry_u']), 3, r['id'])
            leads += whole * r['entry_u'] > paint.FORK + 3
        self.assertEqual(leads, 3, 'High Road, Frostfire Leap and Glacier Cut have a lead')

    def test_the_colours_stay_apart_from_road_and_snow(self):
        pal = TRACK['palette']
        light = lambda c: .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
        for key in ('frost_core', 'frost_light', 'frost_rail'):
            self.assertGreater(max(abs(a - b) for a, b in zip(pal[key], pal['asphalt'])), .25, key + ' is not another shade of the asphalt')
        self.assertLess(light(pal['frost_light']), .62, 'the body of a floe stays darker than snow')
        self.assertLess(light(pal['edge_bed']), .04)

    def test_the_bed_runs_along_both_edge_lines(self):
        count = len(TRACK['points'])
        vertices, faces = paint.edge_bed(TRACK, 1, count, RIBBON)
        gaps = sum(1 for n in range(1, count + 1) if paint.deck_gap(TRACK, n))
        self.assertEqual(len(faces), 2 * count - gaps)
        for face in faces:
            for i in face:
                x, y, z = vertices[i]
                node = min(range(count), key=lambda k: (TRACK['points'][k]['x'] - x) ** 2 + (TRACK['points'][k]['z'] - z) ** 2 + 9 * (TRACK['points'][k].get('y', 0) - y) ** 2)
                self.assertLess(abs(y - RIBBON.top(x, z, TRACK['points'][node].get('y', 0))), .05)

    def test_the_built_track_pieces_carry_this_paint(self):
        """A change here moves no hash of the build manifest: the pieces themselves are compared."""
        folder, cache = ROOT / track_paths.for_id('frostfire_run').glb_dir, {}
        for name, floes in ICE.items():
            for f in floes:
                chunk = next(c['id'] for c in TRACK['chunks'] if c['nodes'] and c['nodes'][0] <= f['node'] <= c['nodes'][1])
                near = [c['id'] for c in TRACK['chunks'] if c['nodes'] and c['nodes'][0] - 2 <= f['node'] <= c['nodes'][1] + 2]
                x, y, z = f['middle']
                hit = []
                for cid in {chunk, *near}:
                    if cid not in cache:
                        cache[cid] = positions(folder / ('metal-circuit-%s.glb' % cid))
                    for dx in (-.1, 0, .1):
                        for dz in (-.1, 0, .1):
                            hit += [c for p, c in cache[cid].get((round(x + dx, 1), round(z + dz, 1)), []) if math.dist(p, (x, y, z)) < .02 and abs(c[3] - .75) < .02]
                self.assertTrue(hit, (name, f['node'], 'this floe is not in the built track: ./tools/assets build --track frostfire_run'))


def apart(a, b):
    """True when an edge of polygon a separates it from polygon b."""
    turn = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(a, a[1:] + a[:1])) > 0
    for p, q in zip(a, a[1:] + a[:1]):
        side = [(q[0] - p[0]) * (v[1] - p[1]) - (q[1] - p[1]) * (v[0] - p[0]) for v in b]
        if all(s <= .02 for s in side) if turn else all(s >= -.02 for s in side):
            return True
    return False


if __name__ == '__main__':
    unittest.main()
