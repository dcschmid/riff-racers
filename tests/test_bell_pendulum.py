"""Sprint 6 C03-T09: the Cathedral's hazard H1, the Bell Pendulum (`bell_pendulum`, node 293). The pass changed no number of how the bell swings or hits; it made the bell honest and readable:
the visible bell swung against the one that hit (no `sign`), and the bell was the only hazard of the track without a light or a shadow. The behaviour is proved by tests/hazard_orientation.lua
(real quaternions, the real scene module) and tests/hazard_contract.lua; this file pins the data and the placement."""
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORLD = ROOT / 'game/worlds/metal/cathedral_of_ash'
TRACK = json.loads((WORLD / 'track.json').read_text())
LIFE = {e['id']: e for e in json.loads((WORLD / 'life.json').read_text())}
POINTS = TRACK['points']
BEAT = 60.0 / 74
KART_RADIUS = .85                  # game/core/kart/tuning.lua


def hazard(ident='bell_pendulum'):
    return next(h for h in TRACK['timed_hazards'] if h['id'] == ident)


def frame(node, x, z):
    """(forward, lateral) of a world point in the road frame of a Lua node (1-based), the frame of landings.frame."""
    p, q = POINTS[node - 1], POINTS[node]
    yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
    dx, dz = x - p['x'], z - p['z']
    return dx * math.sin(yaw) + dz * math.cos(yaw), dx * math.cos(yaw) - dz * math.sin(yaw)


def lap_distances():
    out, total = [0.0], 0.0
    for a, b in zip(POINTS, POINTS[1:] + POINTS[:1]):
        total += math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        out.append(total)
    return out, total


def low_pass_seconds(h):
    """How long one pass of the bell is low enough to hit (the rim under `clear`), from the same formulas as gimmicks.swing_state."""
    step, low = 1 / 2000, 0.0
    for i in range(int(h['period'] / step)):
        angle = h['amplitude'] * math.sin(i * step / h['period'] * 2 * math.pi)
        low += step if h['pivot'] - h['arm'] * math.cos(angle) - h['drop'] < h['clear'] else 0.0
    return low / 2


class BellPendulum(unittest.TestCase):
    def test_how_the_bell_swings_and_hits_is_unchanged(self):
        h = hazard()
        for key, value in dict(node=293, side=1, kind='swing', period=3.243, arm=8.0, pivot=9.85, drop=1.4, radius=1.7, amplitude=.96, clear=1.4, penalty=.7, lateral=4.2, reach=8.75, length=11.0).items():
            self.assertEqual(h[key], value, key)
        self.assertNotIn('telegraph', h, 'it stays a free pendulum: the bell itself is the warning, the cues are added to it')

    def test_the_beacon_leads_by_half_a_beat_and_the_lead_is_shorter_than_a_low_pass(self):
        h = hazard()
        self.assertAlmostEqual(h['lead'], .5 * BEAT, places=3)
        self.assertLess(h['lead'], low_pass_seconds(h), 'warning and the low pass join into one lit window')
        cooldown = (h['period'] - 2 * low_pass_seconds(h)) / 2
        self.assertGreaterEqual(cooldown - h['lead'], .5, 'the beacon stays dark for at least half a second between two passes')

    def test_the_visible_bell_swings_the_way_it_hits(self):
        entry = LIFE['bell_pendulum']
        animation = entry['environment_animation']
        self.assertTrue(animation['swing'] and animation['axis'] == 'x' and animation['hazard'] == 'bell_pendulum')
        self.assertEqual(animation.get('sign'), -1, 'the bell faces forward: a positive angle would carry it back without the sign (tests/hazard_orientation.lua proves the direction)')
        h = hazard()
        forward, lateral = frame(h['node'], entry['position'][0], entry['position'][2])
        self.assertAlmostEqual(forward, 0.0, delta=.05)
        self.assertAlmostEqual(lateral, h['lateral'], delta=.05)
        self.assertAlmostEqual(entry['position'][1] - POINTS[h['node'] - 1]['y'], h['pivot'], delta=.01)

    def test_the_footprint_patch_belongs_to_the_bell(self):
        h = hazard()
        entry = LIFE['bell_pendulum_shadow']
        self.assertEqual(entry['asset'], 'cath-rubble-shadow', 'the kit module of the track\'s own rockfall warning, no new asset')
        animation = entry['environment_animation']
        self.assertTrue(animation['shadow'] and animation['hazard'] == 'bell_pendulum' and animation['type'] == 'timed')
        forward, lateral = frame(h['node'], entry['position'][0], entry['position'][2])
        self.assertAlmostEqual(forward, 0.0, delta=.05)
        self.assertAlmostEqual(lateral, h['lateral'], delta=.05)
        self.assertAlmostEqual(entry['position'][1] - POINTS[h['node'] - 1]['y'], animation['lift'], delta=.01)
        # full size it covers what hits: the reach of the bell plus the radius of a kart (the model is 5.7 m across, 4.8 along the road)
        self.assertGreaterEqual(entry.get('scale', 1) * 5.7 / 2, h['radius'] + KART_RADIUS - .3)
        # the node is on a descent: the patch lies on the grade (+ tips the model's +z end down)
        p, q = POINTS[h['node'] - 1], POINTS[h['node']]
        grade = (p['y'] - q['y']) / math.hypot(q['x'] - p['x'], q['z'] - p['z'])
        self.assertGreater(grade, .02)
        self.assertAlmostEqual(entry['pitch'], math.atan(grade), delta=.03)

    def test_the_beacon_stands_on_the_barrier_line_before_the_portal(self):
        h = hazard()
        entry = LIFE['bell_pendulum_beacon']
        self.assertEqual(entry['asset'], 'cath-beacon-lamp')
        animation = entry['environment_animation']
        self.assertTrue(animation['lamp'] and animation['fixed'] and animation['hazard'] == 'bell_pendulum')
        forward, lateral = frame(h['node'], entry['position'][0], entry['position'][2])
        self.assertAlmostEqual(forward, -(h['length'] / 2 + 8.0), delta=.3, msg='the beacon stands where the other traps put theirs: 8 m before the footprint')
        p = POINTS[h['node'] - 1]
        wall = p['width'] / 2 + TRACK['shoulder'] - .25
        self.assertAlmostEqual(lateral, h['side'] * (wall + .1), delta=.05, msg='on the barrier line, on the side of the bell')
        # the road height under it (the road before the bell drops by 9 % in four nodes)
        before = POINTS[h['node'] - 3]['y'], POINTS[h['node'] - 2]['y']
        self.assertTrue(min(before) - .2 <= entry['position'][1] <= max(before) + .2, 'the post stands on the ground of its own place, not on the height of the portal node')
        self.assertLess(entry['position'][1], POINTS[h['node'] - 2]['y'] + .2)

    def test_the_cues_are_the_lamp_and_shadow_of_this_track_not_a_new_system(self):
        for ident in ('bell_pendulum_shadow', 'bell_pendulum_beacon'):
            entry = LIFE[ident]
            self.assertEqual(entry['environment_animation']['type'], 'timed', 'it follows the race clock like every other part of a hazard')
            self.assertTrue((ROOT / 'game/content/environment' / (entry['asset'] + '.factory')).is_file(), entry['asset'] + ' is an existing catalog model')
        # the same two modules already warn of the track's rockfalls: one warning language
        rockfall = {LIFE['ruin_fall_1_shadow']['asset'], LIFE['ruin_fall_1_beacon']['asset']}
        self.assertEqual(rockfall, {LIFE['bell_pendulum_shadow']['asset'], LIFE['bell_pendulum_beacon']['asset']})

    def test_a_safe_line_always_exists_and_no_other_trap_is_near(self):
        h = hazard()
        half = TRACK['points'][h['node'] - 1]['width'] / 2 - KART_RADIUS
        free = (h['lateral'] - h['radius'] - KART_RADIUS) - (-half)
        self.assertGreaterEqual(free, 8.0, 'a kart keeps 8 m of road the bell never reaches (the contract measures 8.3 m)')
        d, total = lap_distances()
        here = d[h['node'] - 1]
        for other in TRACK['timed_hazards']:
            if other['id'] != h['id']:
                gap = abs(d[other['node'] - 1] - here)
                self.assertGreater(min(gap, total - gap), 100, other['id'] + ' is far from the bell: no row, no shared lane')
        jump = next(r for r in TRACK['ramps'] if r['id'] == 'bell_normal')['node']
        self.assertGreater(d[jump - 1] - here, 50, 'the Bell Tower Jump follows 50 m or more behind the bell: the take-off is clear of its footprint')


if __name__ == '__main__':
    unittest.main()
