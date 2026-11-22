"""Sprint 3 / AP-19: the visibility LOD of the scenery is visual and read-only. These source guards pin what the Lua test (tests/vfx_lod.lua) cannot see: that the viewers helper only reads, that life.lua and
fx.lua no longer judge the distance by kart 1 alone, that no object is spawned, that the warning props stay outside every class, and that the profile dump switches are development-only."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text()


def code(path):
    return '\n'.join(line.split('--')[0] for line in read(path).splitlines())


class VfxLod(unittest.TestCase):
    def test_viewers_only_reads_the_session_and_fills_its_own_list(self):
        source = code('game/core/environment/viewers.lua')
        self.assertEqual(re.findall(r'\b(?:session|karts|k|humans|h)\.[\w\.\[\]]+\s*=(?!=)', source), [], 'nothing of the session or a kart is written')
        for forbidden in ('factory.', 'go.', 'msg.', 'particlefx.', 'math.random', 'audio', 'beat'):
            self.assertNotIn(forbidden, source, forbidden)

    def test_the_distance_rules_use_the_viewers_and_not_kart_one_alone(self):
        life = code('game/core/environment/life.lua').replace(' ', '')
        fx = code('game/core/environment/fx.lua').replace(' ', '')
        self.assertIn('viewers.list(session,state.viewers)', life)
        self.assertIn('viewers.d2(views,nviews,p[1],p[3])', life)
        self.assertNotIn('session.karts[session.devcap_target or 1]', read('game/core/environment/life.lua'), 'life.lua no longer picks kart 1 by hand')
        self.assertIn('viewers.list(session,state.viewers)', fx)
        self.assertIn('viewers.d2(views,nviews,source.x,source.z)', fx)
        # what still names kart 1: the CPU rain of the track's own fallback weather (a few emitters above the first kart) and the fallback of an empty viewer list
        self.assertEqual(len(re.findall(r'session\.karts\[1\]', fx)), 2)
        self.assertIn('views[1]orsession.karts[1]', fx)

    def test_nothing_new_is_spawned(self):
        life = code('game/core/environment/life.lua')
        self.assertEqual(len(re.findall(r'factory\.create', life)), 3, 'life.lua keeps its three create calls')
        self.assertNotIn('factory.create', code('game/core/environment/viewers.lua'))

    def test_the_lod_numbers_are_the_documented_ones(self):
        life = code('game/core/environment/life.lua').replace(' ', '')
        self.assertIn('localLOD_BAND,LOD_RATE,LOD_OFF=30,4,.02', life)
        self.assertIn('t*t*(3-2*t)', life, 'a smoothstep, not a ramp with a corner')
        self.assertIn('go.set_scale(.001,item.id)', life, 'a prop that is gone is still hidden the way it always was')

    def test_no_warning_or_hazard_asset_is_in_a_class(self):
        life = read('game/core/environment/life.lua')
        classes = life[life.index('local FIRE='):life.index('function M.class(asset)')]
        for word in ('beacon', 'lamp', 'jet', 'hazard', 'press', 'barrier', 'bell'):
            self.assertNotIn(word, classes, 'a warning or hazard prop must never be thinned by distance: ' + word)

    def test_the_profile_dump_switches_are_development_only(self):
        source = read('game/main/render_benchmark.lua')
        for key in ("racing.profile_static", "racing.profile_at"):
            self.assertRegex(source, r"config\('%s'" % re.escape(key), key + ' is read through build_info.dev_config (inert in a release)')
        self.assertIn('local config=require("game.core.build_info").dev_config', source)


if __name__ == '__main__':
    unittest.main()
