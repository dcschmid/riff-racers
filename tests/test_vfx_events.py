import importlib.util
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EMIT = [re.compile(r'events["\)]*\.emit\(\s*[^,()]+\s*,\s*"(\w+)"'), re.compile(r'(?<![\w.])emit\(\s*"(\w+)"')]


def emit_sites():
    """Every literal event name the game puts on a bus: events.emit(<bus>, "name", ...) (also written require("game.core.audio.events").emit(...) in body.script) and the kart controller's emit("name", ...) callback."""
    sites = {}
    for path in sorted((ROOT / 'game').rglob('*')):
        if path.suffix not in ('.lua', '.script', '.gui_script'):
            continue
        for number, line in enumerate(path.read_text(errors='replace').splitlines(), 1):
            for pattern in EMIT:
                for name in pattern.findall(line):
                    sites.setdefault(name, []).append('%s:%d' % (path.relative_to(ROOT).as_posix(), number))
    return sites


class VfxEvents(unittest.TestCase):
    def test_lua_suite(self):
        """tests/vfx_events.lua: profiles, cue gate against the real event sources, one listener set per bus, race unchanged by a listening effect."""
        spec = importlib.util.spec_from_file_location('lua_runner', ROOT / 'tools/validation/lua.py')
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        self.assertEqual(runner.run((ROOT / 'tests/vfx_events.lua').read_text()), 0)

    def test_every_bus_source_of_a_profile_really_exists(self):
        """A profile may only name an event that some code emits (no invented data source); events that do not exist must be marked, not listed as bus sources."""
        profiles = json.loads((ROOT / 'game/content/foundation/vfx.json').read_text())['profiles']
        sites = emit_sites()
        missing = sorted({p['source']['event'] for p in profiles.values() if p['source']['type'] == 'bus' and p['source']['event'] not in sites})
        self.assertEqual(missing, [], 'profiles name events nothing emits: %s' % missing)

    def test_missing_sources_are_not_secretly_emitted(self):
        """The required signals that have no bus event (overtake, drift end, final lap, finish, race start) must stay marked as missing or as state: if code starts emitting one, the profile must follow."""
        sites = emit_sites()
        for name in ('overtake', 'drift_end', 'final_lap', 'finish', 'race_start', 'lap'):
            self.assertNotIn(name, sites, '%s is emitted now (%s): update vfx.json' % (name, sites.get(name)))

    def test_known_duplicate_emitters_stay_documented(self):
        """`jump` has two emit sites (ramp, controller input) and `significant_collision` two (kart contact, Bullet wall): 06-vfx-architecture.md tells why each is safe or gated."""
        sites = emit_sites()
        self.assertEqual(sorted(s.split(':')[0] for s in sites['jump']), ['game/core/kart/controller.lua', 'game/main/runtime.lua'])
        self.assertEqual(sorted(s.split(':')[0] for s in sites['significant_collision']), ['game/core/kart/body.script', 'game/core/race/contact.lua', 'game/core/race/contact.lua'])

    def test_effect_modules_never_publish_on_the_race_bus(self):
        """Decoration is decoupled from the race: the visual feedback modules only listen."""
        offenders = []
        for path in sorted((ROOT / 'game/core/feedback').glob('*.lua')) + sorted((ROOT / 'game/core/environment').glob('fx.lua')) + sorted((ROOT / 'game/render').glob('*.lua')):
            for number, line in enumerate(path.read_text(errors='replace').splitlines(), 1):
                if re.search(r'events\.emit\(|\bsession\.race\.[\w.\[\]]*\s*=[^=]|\bkarts\[[^\]]*\]\.\w+\s*=[^=]', line):
                    offenders.append('%s:%d' % (path.relative_to(ROOT).as_posix(), number))
        self.assertEqual(offenders, [], 'effect code writes to the race: %s' % offenders)


if __name__ == '__main__':
    unittest.main()
