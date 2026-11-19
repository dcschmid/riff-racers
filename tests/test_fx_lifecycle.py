import importlib.util
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class FxLifecycle(unittest.TestCase):
    def test_particle_lifecycle(self):
        """Restart, cut, dying-out rules of the world's particle effects (tests/fx_lifecycle.lua, Defold API mocked with the semantics measured in 1.14.1)."""
        spec = importlib.util.spec_from_file_location('lua_runner', ROOT / 'tools/validation/lua.py')
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        self.assertEqual(runner.run((ROOT / 'tests/fx_lifecycle.lua').read_text()), 0)

    @staticmethod
    def create_sites():
        """Every factory.create( in a file that uses particlefx (so the effect factories of fx.lua, life.lua and start_fx.lua, whatever they are called), with its next three lines."""
        sites = []
        for path in sorted((ROOT / 'game').rglob('*')):
            if path.suffix not in ('.lua', '.script', '.gui_script'):
                continue
            text = path.read_text(errors='replace')
            if 'particlefx.' not in text:
                continue
            lines = text.splitlines()
            for number, line in enumerate(lines):
                if 'factory.create(' in line:
                    sites.append((path.relative_to(ROOT).as_posix(), number + 1, '\n'.join(lines[number:number + 4])))
        return sites

    def test_no_play_in_the_frame_of_factory_create(self):
        """Measured in Defold 1.14.1 (tools/vfx_lifecycle_probe.py --mode create, docs/engineering/vfx-sprint-3/02-defold-particle-optimizations.md B1): an effect made by factory.create
        plays by itself; `create + stop` in the same frame is clean, but `create + play (+ stop)` in the same frame leaves a ghost emitter that never ends (20 to 40 particles, 4 s later
        still running). The game's own code only ever does `create + stop` and plays in a later frame; this keeps it that way."""
        offenders = ['%s:%d' % (name, number) for name, number, window in self.create_sites() if 'particlefx.play' in window]
        self.assertEqual(offenders, [], 'particlefx.play right after factory.create of an effect: %s' % offenders)

    def test_the_guard_sees_the_real_create_sites(self):
        """The guard above is only worth something if it looks at the real sites: sources, precipitation (fx.lua), dust (life.lua), start smoke (start_fx.lua)."""
        files = {}
        for name, _number, _window in self.create_sites():
            files[name] = files.get(name, 0) + 1
        self.assertGreaterEqual(files.get('game/core/environment/fx.lua', 0), 2, files)
        self.assertGreaterEqual(files.get('game/core/environment/life.lua', 0), 1, files)
        self.assertGreaterEqual(files.get('game/core/racers/start_fx.lua', 0), 1, files)


if __name__ == '__main__':
    unittest.main()
