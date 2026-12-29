"""Where a shortcut crosses the asphalt of the main road, on all five tracks (after Sprint 6 F01).

F01 measured 179 m of raised yellow kerbs (28 cm) of the bridge routes on the driving surface of four tracks, without a collider, so karts drove through them; and painted lane marks of the routes on
Thunderforge and Frostfire up to .39 m under the asphalt or .41 m over it. The checks draw the routes with the functions of the Blender build (tools/blender/circuit_masonry.py, no Blender needed)."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/asset_import'), str(ROOT / 'tools/blender')]
import circuit_masonry, track_paths                                     # noqa: E402
from track_geometry import main_distance, road_slabs, route_geometry, segments      # noqa: E402


def drawn(track):
    """Every piece the routes of a track draw: (name, x, y, z, w, h, d, yaw, pitch)."""
    out, palette = [], track.get('palette', {})

    def cube(name, x, y, z, w, h, d, _color, yaw=0, pitch=0):
        out.append((name, x, y, z, w, h, d, yaw, pitch))
        return {}

    def col(name, default):
        return palette.get(name, default)
    circuit_masonry.corridor_floor(track, cube, col)
    circuit_masonry.gallery(track, cube, col)
    if circuit_masonry.steel(track):
        circuit_masonry.fork_marks(track, cube, col)
    return out


def along(piece, step=.25):
    """Points of the centre line of a piece: (x, height of its middle, z)."""
    _name, x, y, z, _w, _h, d, yaw, pitch = piece
    n = max(2, math.ceil(d / step))
    for k in range(n + 1):
        at = -d / 2 + k * d / n
        yield x + math.sin(yaw) * math.cos(pitch) * at, y - math.sin(pitch) * at, z + math.cos(yaw) * math.cos(pitch) * at


class RouteMarksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tracks = {}
        for p in track_paths.tracks(ROOT):
            track = json.loads((ROOT / p.track_json).read_text())
            cls.tracks[p.id] = (track, drawn(track), [slab for slab, _ in road_slabs(track)])

    def test_no_raised_kerb_lies_on_the_asphalt(self):
        self.assertEqual(len(self.tracks), 5)
        for name, (track, pieces, _roads) in self.tracks.items():
            segs = segments(track)
            kerbs = [p for p in pieces if p[0] in ('gallery-kerb', 'corridor-kerb')]
            self.assertGreater(len(kerbs), 12, name + ': the kerbs were drawn')
            for p in kerbs:
                inside = max(-main_distance(track, x, z, segs) for x, _y, z in along(p))
                self.assertLess(inside, .35, '%s: a %s reaches %.2f m onto the asphalt near (%.1f, %.1f)' % (name, p[0], inside, p[1], p[3]))

    def test_the_paint_lies_on_the_surface(self):
        for name, (track, pieces, roads) in self.tracks.items():
            if not circuit_masonry.steel(track):
                continue
            decks = [q for q in pieces if q[0] == 'solo-deck']
            paint = [p for p in pieces if p[0] in ('route-line', 'route-arrow')]
            self.assertGreater(len(paint), 60, name)
            for p in paint:
                points = list(along(p)) if p[0] == 'route-line' else [(p[1], p[2], p[3])]
                for x, y, z in points:
                    ground = circuit_masonry.top_of(roads + [q[1:] for q in decks], x, z)
                    if ground is None:
                        continue            # the end of a dash just beside the asphalt
                    self.assertTrue(-.004 < y + .01 - ground < .09, '%s: a %s lies %+.3f m from the surface at (%.1f, %.1f)' % (name, p[0], y + .01 - ground, x, z))

    def test_every_bridge_route_is_painted_where_it_lies_on_the_road(self):
        for name, (track, pieces, _roads) in self.tracks.items():
            if not circuit_masonry.steel(track):
                continue                    # the stone of the Cathedral: test_mouths_and_merges.py
            segs = segments(track)
            lines = [(p[1], p[3]) for p in pieces if p[0] == 'route-line']
            for route in track['shortcuts']:
                points = route['points']
                for a, b in list(zip(points, points[1:])):
                    if a.get('air'):
                        continue
                    n = max(1, round(math.hypot(b['x'] - a['x'], b['z'] - a['z']) / 2))
                    for k in range(n):
                        x, z = a['x'] + (b['x'] - a['x']) * (k + .5) / n, a['z'] + (b['z'] - a['z']) * (k + .5) / n
                        if main_distance(track, x, z, segs) < -.5:
                            near = min(math.hypot(x - u, z - v) for u, v in lines)
                            self.assertLess(near, route['width'] / 2 + 5, '%s %s: no paint near (%.1f, %.1f)' % (name, route['id'], x, z))

    def test_the_deck_ends_at_the_edge_of_the_road(self):
        """Beside the asphalt every leg of a steel bridge route has its deck over the whole width of the lane, so a kart never drives on something that is not drawn (the shoulder lies up to
        .13 m lower), and no plate of it lies on the asphalt."""
        for name, (track, pieces, _roads) in self.tracks.items():
            if not circuit_masonry.steel(track):
                continue
            segs = segments(track)
            decks = [p[1:] for p in pieces if p[0] == 'solo-deck']
            for route in track['shortcuts']:
                if route['kind'] == 'corridor':
                    continue
                floors = route_geometry({'shortcuts': [route]})
                for box in floors:
                    near = [(q[0], q[1], q[2], q[3] + .02, q[4], q[5] + .02, q[6], q[7]) for q in decks if math.hypot(q[0] - box[0], q[2] - box[2]) < (q[5] + box[5]) / 2 + 6]
                    for offset in (-box[3] / 2 + .4, 0, box[3] / 2 - .4):
                        for x, _y, z in along(('leg',) + box, .5):
                            x, z = x + math.cos(box[6]) * offset, z - math.sin(box[6]) * offset
                            if circuit_masonry.top_of(floors, x, z) is not None and main_distance(track, x, z, segs) > .7:
                                self.assertIsNotNone(circuit_masonry.top_of(near, x, z), '%s %s: no deck at (%.1f, %.1f)' % (name, route['id'], x, z))
            for x, y, z, w, h, d, yaw, pitch in decks:
                for side in (-w / 2, w / 2):
                    for px, _y, pz in along(('deck', x, y, z, w, h, d, yaw, pitch), .5):
                        inside = -main_distance(track, px + math.cos(yaw) * side, pz - math.sin(yaw) * side, segs)
                        self.assertLess(inside, .06, '%s: a deck plate reaches %.2f m onto the asphalt at (%.1f, %.1f)' % (name, inside, px, pz))


if __name__ == '__main__':
    unittest.main()
