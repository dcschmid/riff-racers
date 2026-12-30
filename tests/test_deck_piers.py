"""Deck piers never stand on a road below an overpass.

The steel piers under elevated decks (tools/blender/circuit_w1.piers) are cosmetic and have no collision. Sprint 6 I01-T16: after the spiral was tightened, one
landed in the middle of the Amp Canyon exit under the Iron Chorus overpass and the karts drove straight through it. The placement now skips every spot over a
road (tools/asset_import/deck_piers.py); this test checks the placed piers against every road of every World 1 track.
"""
import json, math, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
from deck_piers import deck_piers, pier_spots, under_road   # noqa: E402

TRACKS = sorted((ROOT / 'game/worlds/metal').glob('**/track.json'))


def distance_below(track, x, z, top):
    """Smallest plan distance from (x, z) to the centre line of a road more than 2 m under `top`, with that road's half width plus shoulder."""
    best = None
    roads = [(track['points'], True, track['width'])] + [(r['points'], False, r.get('width', track['width'])) for r in track.get('shortcuts', [])]
    for pts, loop, width in roads:
        for i in range(len(pts) if loop else len(pts) - 1):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            run = dx * dx + dz * dz
            u = max(0.0, min(1.0, ((x - a['x']) * dx + (z - a['z']) * dz) / run)) if run else 0.0
            if a.get('y', 0) + u * (b.get('y', 0) - a.get('y', 0)) < top - 2.0:
                d = math.hypot(a['x'] + u * dx - x, a['z'] + u * dz - z)
                edge = a.get('width', width) / 2 + a.get('shoulder', track['shoulder'])
                if best is None or d - edge < best[0] - best[1]:
                    best = (d, edge, i + 1)
    return best


class DeckPiers(unittest.TestCase):
    def test_tracks_found(self):
        self.assertGreaterEqual(len(TRACKS), 5)

    def test_no_pier_on_a_road_below(self):
        for path in TRACKS:
            track = json.loads(path.read_text())
            for x, z, top, _ in deck_piers(track):
                below = distance_below(track, x, z, top)
                with self.subTest(track=track['id'], pier=(round(x, 1), round(z, 1))):
                    self.assertTrue(below is None or below[0] >= below[1] + 1.0,
                                    f'pier {below and round(below[0], 2)} m from the centre of the road at node {below and below[2]} (edge {below and below[1]} m)')

    def test_iron_chorus_overpass_has_no_pier_in_the_canyon_exit(self):
        track = json.loads((ROOT / 'game/worlds/metal/track.json').read_text())
        skipped = [spot for spot in pier_spots(track) if under_road(track, spot[2], spot[3], spot[4])]
        self.assertTrue(skipped, 'the overpass crossing should drop at least one pier')
        for x, z, top, _ in deck_piers(track):
            for n in range(117, 146):                       # the lower road of overpass_1
                p = track['points'][n - 1]
                self.assertGreater(math.hypot(p['x'] - x, p['z'] - z), p['width'] / 2 + 1.0, f'pier at ({x:.1f}, {z:.1f}) on node {n}')


if __name__ == '__main__':
    unittest.main()
