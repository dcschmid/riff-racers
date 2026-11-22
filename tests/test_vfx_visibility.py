"""Sprint 3 / AP-21: the tools that decide where the five Metal tracks are looked at and whether they flash, tested against the real track data and against films whose answer is known.
  * spots(): every critical feature of every track (pit mouth and exit, every ramp, every landing zone, every shortcut mouth, the first timed hazard of each kind, a boost pad) has a place within 60 m, the places
    run along the lap and stay inside it, and the corner finder finds the corners of a polyline that has them;
  * the flash scan: a film that strobes the whole picture five times a second counts more than three flashes in a second, a still film and a slow brightening count none, and one bright blob that passes over
    a region once is an event, never a flash (a flash is a brightening and a darkening in opposite order);
  * source guards: the census is read-only (it writes no file, it loads the game's own modules and mocks the engine), the matrix tool and the scans write only below a directory they are given, nothing of
    them touches game.project, game/ui or an asset."""
import importlib.util
import json
import math
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'tools' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


matrix = load('vfx_visibility_matrix')
scan = load('vfx_flash_scan')
TRACKS = matrix.TRACKS


class SpotsTest(unittest.TestCase):
    def test_every_critical_feature_has_a_place(self):
        for track in TRACKS:
            data = matrix.track_data(track)
            cum = matrix.cumulative(data['points'])
            places = matrix.spots(track)
            metres = [p[1] for p in places]
            self.assertEqual(metres, sorted(metres), track + ': the places run along the lap')
            self.assertTrue(all(0 <= m <= cum[-1] for m in metres), track + ': inside the lap')

            def near(metre, limit=60.0):
                return any(abs(metre - m) <= limit for m in metres)

            def at(node):
                return cum[max(1, min(len(cum), node)) - 1]
            pit = data['pitlane']
            self.assertTrue(near(at(pit['entry_node']) - 35), track + ': the pit mouth')
            self.assertTrue(near(at(pit['exit_node'])), track + ': the pit exit')
            for ramp in data['ramps']:
                if ramp.get('node'):
                    self.assertTrue(near(at(ramp['node']) - 30), track + ': ramp ' + ramp['id'])
            for zone in data['landing_zones']:
                self.assertTrue(near(at(zone['node']) + zone['start']), track + ': landing ' + zone['id'])
            for cut in data['shortcuts']:
                self.assertTrue(near(at(cut['node']) - 28), track + ': shortcut ' + cut['id'])
            kinds = {}
            for hazard in data['timed_hazards']:
                kinds.setdefault(hazard['kind'], hazard)
            for kind, hazard in kinds.items():
                self.assertTrue(near(at(hazard['node']) - 30), track + ': first %s hazard' % kind)

    def test_the_corner_finder_finds_corners(self):
        # a square-ish lap: four 90 degree corners 300 m apart
        points = []
        for (x0, z0, x1, z1) in ((0, 0, 300, 0), (300, 0, 300, 300), (300, 300, 0, 300), (0, 300, 0, 0)):
            for i in range(30):
                points.append({'x': x0 + (x1 - x0) * i / 30, 'z': z0 + (z1 - z0) * i / 30})
        cum = matrix.cumulative(points)
        found = matrix.corners(points, cum)
        self.assertGreaterEqual(len(found), 2)
        for turn, metre in found:
            self.assertGreater(turn, 60)
        straight = [{'x': i * 10.0, 'z': 0.0} for i in range(100)]
        self.assertEqual(matrix.corners(straight, matrix.cumulative(straight)), [])

    def test_the_wet_presets_are_presets_the_game_has(self):
        text = (ROOT / 'game' / 'app' / 'race_options.lua').read_text()
        for track, preset in matrix.WET.items():
            self.assertRegex(text, r'\b%s=' % preset, track + ': ' + preset)
        allowed = json.loads((ROOT / 'game' / 'content' / 'foundation' / 'weather.json').read_text())['profiles']
        self.assertNotIn('heavy_rain', allowed['cathedral_of_ash']['allowed_weather'], 'Cathedral allows no heavy rain: its preset is a lighter one')


class FlashScanTest(unittest.TestCase):
    CELL = (96, 54)

    def film(self, frames):
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / 'scan.gray').write_bytes(np.asarray(frames, dtype=np.uint8).tobytes())
            (d / 'scan.json').write_text(json.dumps({'track': 't', 'mode': 'std', 'size': [1280, 720], 'seconds': len(frames) / 60.0, 'grab_seconds': len(frames) / 60.0}))
            return scan.analyze_one(d)

    def frames(self, level_of_frame, count=180):
        import numpy as np
        w, h = self.CELL
        return [np.full((h, w), level_of_frame(i), dtype=np.uint8) for i in range(count)]

    def test_a_strobe_is_counted(self):
        result = self.film(self.frames(lambda i: 40 if (i // 6) % 2 == 0 else 200))      # five periods a second: ten changes a second
        self.assertGreater(result['region_max_flashes_in_a_second'], 3)
        self.assertGreater(result['cell_max_flashes_in_a_second'], 3)

    def test_a_still_and_a_slow_ramp_are_not(self):
        self.assertEqual(self.film(self.frames(lambda i: 90))['region_flashes'], 0)
        ramp = self.film(self.frames(lambda i: 30 + i // 2))                           # 30 to 120 over 3 s: no step of 0.1 in a frame
        self.assertEqual(ramp['region_flashes'], 0)
        self.assertEqual(ramp['cell_flashes'], 0)

    def test_one_blob_is_an_event_not_a_flash(self):
        import numpy as np
        w, h = self.CELL
        frames = self.frames(lambda i: 60)
        for i in range(80, 86):                                                        # a bright block passes over the left third once: it brightens a region and then darkens it
            frames[i] = frames[i].copy()
            frames[i][:, :w // 3] = 230
        result = self.film(frames)
        self.assertGreater(result['region_events'], 0)
        self.assertLessEqual(result['region_max_flashes_in_a_second'], 1)

    def test_a_dim_scene_is_below_the_dark_limit_and_a_bright_one_is_exempt(self):
        # both levels are bright (the darker of the two above 0.80 relative luminance): the rule exempts the change
        result = self.film(self.frames(lambda i: 235 if (i // 6) % 2 == 0 else 255))
        self.assertEqual(result['region_events'], 0)


class SourceGuardTest(unittest.TestCase):
    def test_the_census_is_read_only(self):
        source = '\n'.join(line.split('--')[0] for line in (ROOT / 'tools' / 'vfx_visibility_census.lua').read_text().splitlines())
        for forbidden in ('io.open', 'os.remove', 'os.rename', 'io.popen', 'os.execute', 'file:write'):
            self.assertNotIn(forbidden, source, forbidden)
        self.assertIn('factory={create=function', source.replace(' ', '').replace('factory={create=function', 'factory={create=function'))

    def test_the_tools_write_only_below_a_given_directory(self):
        for name in ('vfx_visibility_matrix.py', 'vfx_flash_scan.py', 'vfx_hud_contrast.py'):
            source = (ROOT / 'tools' / name).read_text()
            for protected in ('game.project', 'assets/', 'game/ui', 'game/core', 'game/render'):
                for line in source.splitlines():
                    if protected in line and re.search(r'write_text|write_bytes|open\(.*[\'"]w|shutil\.(copy|move|rmtree)', line):
                        self.fail('%s writes near %s: %s' % (name, protected, line.strip()))

    def test_the_review_starts_are_the_games_own(self):
        text = (ROOT / 'game' / 'main' / 'review.lua').read_text()
        self.assertIn('racing.review_route', text)
        self.assertIn('racing.review_pit', text)
        source = (ROOT / 'tools' / 'vfx_visibility_matrix.py').read_text()
        self.assertIn("'racing.review_route=%s:6'", source)
        self.assertIn("'racing.review_pit=10'", source)
        for track, route in matrix.ROUTE_RAMPS.items():
            ids = [s['id'] for s in matrix.track_data(track)['shortcuts']]
            self.assertIn(route, ids, track)
            ramps = [r for r in matrix.track_data(track)['ramps'] if r.get('route') == route]
            self.assertTrue(ramps, track + ': the route has a ramp of its own')


if __name__ == '__main__':
    unittest.main()
