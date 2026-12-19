"""Only the modules of docs/grip-contract.md may write a kart's grip multipliers; a further writer needs a decision, not a second formula."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOTS = {'grip_scale', 'yaw_scale', 'charge_scale', 'slide_scale', 'exit_scale', 'exit_time_scale', 'brake_scale', 'traction_scale',
         'drift_steer_scale', 'tyre_brake', 'lat_limit', 'speed_scale', 'yaw_kick'}
OWNERS = {'game/core/track/zones.lua', 'game/core/weather/gameplay.lua', 'game/core/weather/puddles.lua', 'game/main/runtime.lua'}
TARGETS = re.compile(r'((?:\w+\.\w+\s*,\s*)*\w+\.\w+)\s*=(?!=)')


def writes(path):
    code = re.sub(r'--.*', '', path.read_text())
    names = (target.strip().split('.') for found in TARGETS.findall(code) for target in found.split(','))
    return any(slot in SLOTS and table != 'wx' for table, slot in names)          # wx is the AI driver's own plan, not a kart


class GripOwners(unittest.TestCase):
    def test_only_the_named_modules_write_grip(self):
        files = [p for folder in ('game', 'main') if (ROOT / folder).is_dir() for p in (ROOT / folder).rglob('*') if p.suffix in ('.lua', '.script')]
        self.assertEqual({str(p.relative_to(ROOT)) for p in files if writes(p)}, OWNERS)


if __name__ == '__main__':
    unittest.main()
