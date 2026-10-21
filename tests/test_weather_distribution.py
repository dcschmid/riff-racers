"""The weather draw follows the configured climate of every track: each scenario and each scenario group lands within sampling noise of its weight, and a
sample of at least 50 race seeds per profile is reproducible (deterministic seeds, the Lua side asserts math.random stays untouched)."""
import subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class WeatherDistribution(unittest.TestCase):
    def test_distribution_follows_the_weights(self):
        done = subprocess.run([sys.executable, str(ROOT / 'tools/validation/weather_distribution.py'), '--seeds', '120'], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(done.returncode, 0, done.stdout[-1500:] + done.stderr[-500:])
        self.assertIn('DISTRIBUTION PASS: 600 races', done.stdout)

    def test_a_dry_race_stays_possible_and_common(self):
        done = subprocess.run([sys.executable, str(ROOT / 'tools/validation/weather_distribution.py'), '--seeds', '200', '--track', 'iron_chorus', '--track', 'frostfire_run'],
                              capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(done.returncode, 0, done.stdout[-1500:])
        for line in done.stdout.splitlines():
            if line.startswith('| stable_clear |'):
                share = float(line.split('|')[5].strip().rstrip('%'))
                self.assertGreater(share, 6.0, 'a fully clear race stays a real possibility: ' + line)


if __name__ == '__main__':
    unittest.main()
