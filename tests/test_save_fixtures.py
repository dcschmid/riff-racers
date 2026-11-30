"""ALPHA-15: the committed save fixtures are the files the notes describe (checksums), they are synthetic, and the recorded native results are all green."""
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests/fixtures/save'
RESULTS = ROOT / 'docs/releases/alpha/artifacts/alpha15/native-results.json'


class SaveFixtures(unittest.TestCase):
    def test_every_fixture_matches_its_recorded_checksum(self):
        recorded = {}
        for line in (FIXTURES / 'SHA256SUMS').read_text().splitlines():
            digest, name = line.split(None, 1)
            recorded[name.strip().lstrip('*')] = digest
        files = sorted(p.name for p in FIXTURES.glob('*.preferences'))
        self.assertEqual(sorted(recorded), files)
        self.assertGreaterEqual(len(files), 8)
        for name in files: self.assertEqual(hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest(), recorded[name], name)

    def test_the_fixtures_are_small_and_say_they_are_synthetic(self):
        self.assertIn('Synthetic', (FIXTURES / 'README.md').read_text())
        for path in FIXTURES.glob('*.preferences'): self.assertLess(path.stat().st_size, 8192, path.name)             # no bulk of real player data

    def test_the_recorded_native_results_are_complete_and_green(self):
        results = json.loads(RESULTS.read_text())
        flat = [r for group in results.values() for r in group]
        self.assertEqual(set(results), {'first-install', 'new-profile', 'upgrade', 'damaged', 'protected', 'permission', 'killed', 'manual-restore', 'release'})
        self.assertGreaterEqual(len(flat), 28)
        self.assertEqual([r['scenario'] for r in flat if not r['ok']], [])

    def test_the_scenario_runner_never_touches_the_real_profile(self):
        source = (ROOT / 'tools/release/save_scenarios.py').read_text()
        self.assertNotIn("expanduser", source); self.assertNotIn("Path.home", source)
        self.assertIn("'--home'", (ROOT / 'tools/release/media_capture.py').read_text())          # HOME is always a folder the caller names


if __name__ == '__main__':
    unittest.main()
