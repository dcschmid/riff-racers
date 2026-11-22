"""Sprint 3 / AP-11: the effect priorities are decoration. These source guards pin what the Lua test (tests/vfx_priority.lua) cannot see: that the rank only decides who gets room when room runs out, that the
callers pass it, that it is read from positions only and written nowhere in the race, and that the census is development only."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))


def read(path):
    return (ROOT / path).read_text()


class VfxPriority(unittest.TestCase):
    def test_the_relevance_data_is_sane(self):
        rel = json.loads(read('game/content/foundation/vfx.json'))['global']['relevance']
        self.assertGreater(rel['near_radius'], 5)
        self.assertTrue(0 < rel['far'] <= rel['near'] <= 1)
        sparks = json.loads(read('game/content/foundation/vfx.json'))['sparks']
        self.assertLess(rel['near_radius'], sparks['near'], 'near is inside the reach of the effects')

    def test_every_consumer_of_the_gate_passes_the_rank(self):
        """Every gate.accept of a consumer (hits.lua, jumps.lua) carries the relevance as its last argument; gate.lua itself keeps nil = unrestricted (the old behaviour)."""
        for path in ('game/core/feedback/hits.lua', 'game/core/feedback/jumps.lua'):
            calls = re.findall(r'gate\.accept\(([^\n]*)\)', read(path))
            self.assertGreaterEqual(len(calls), 2, path)
            for call in calls:
                self.assertTrue(call.rstrip().endswith(',rank'), '%s: %s' % (path, call))
        gate = read('game/core/feedback/gate.lua')
        self.assertIn('function M.accept(state,kind,payload,now,surface,relevance)', gate)
        self.assertIn('local lesser=relevance and relevance<3', gate)
        self.assertIn('if not rel or limit<=1 then return limit end', gate)

    def test_the_rank_is_read_from_positions_and_writes_nothing_of_the_race(self):
        source = read('game/core/feedback/hits.lua')
        body = source[source.index('function M.relevance'):source.index('local function request')]
        code = '\n'.join(line.split('--')[0] for line in body.splitlines())
        self.assertNotRegex(code, r'\bk\.\w+\s*=[^=]')
        self.assertNotRegex(code, r'session\.\w+[\w\.\[\]]*\s*=(?!=)')
        self.assertNotRegex(code, r'events\.emit')
        # nothing outside the feedback modules reads a rank
        for p in (ROOT / 'game').rglob('*.lua'):
            if 'core/feedback' in str(p) or 'content/foundation' in str(p) or p.name == 'devcap.lua':
                continue
            self.assertNotIn('relevance', p.read_text(), str(p))

    def test_the_pool_never_gives_a_burst_a_spark_of_a_kart_that_matters_more(self):
        effects = read('game/core/feedback/effects.lua')
        self.assertIn('local function claim(state,rank,stamp)', effects)
        self.assertIn('if r<=rank and', effects)
        self.assertIn('if rank>=2 and drift then return drift end', effects)
        self.assertIn('size or 18', effects)
        creates = len(re.findall(r'factory\.create', effects))
        self.assertEqual(creates, 1, 'the pool is still the only object source')

    def test_the_census_is_development_only_and_read_only(self):
        devcap = read('game/main/devcap.lua')
        self.assertIn('cfg("cap_fx","0")=="1"', devcap)
        body = devcap[devcap.index('local function fx_sample('):devcap.index('local function sample(')]
        self.assertNotRegex(body, r'events\.emit')
        self.assertNotRegex(body, r'\b(k|f|t|session)\.\w+\s*=[^=]')
        smoke = read('game/render/tyre_smoke.lua')
        self.assertIn('M.FADE_NEAR,M.FADE_FAR=FADE_NEAR,FADE_FAR', smoke)

    def test_no_new_listener_or_object(self):
        """AP-11 adds no listener, no event and no object: the jump and landing listeners of AP-10 and the contact listeners of AP-09 are the only ones (counts pinned in tests/vfx_events.lua)."""
        for path in ('game/core/feedback/hits.lua', 'game/core/feedback/jumps.lua'):
            listened = re.findall(r'events\.on\(session\.bus,"(\w+)"', read(path))
            self.assertEqual(len(listened), len(set(listened)), path)
        self.assertNotIn('factory.create', read('game/core/feedback/hits.lua') + read('game/core/feedback/jumps.lua') + read('game/core/feedback/gate.lua'))


if __name__ == '__main__':
    unittest.main()
