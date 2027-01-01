"""The rig contract of drivers and karts (docs/engineering/defold-1.14.2/driver-rig-contract.md) against the shipped models and clips."""
import copy
import json
import re
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import driver_rig as dr  # noqa: E402
import lua_suite  # noqa: E402

CONTRACT = json.loads(dr.CONTRACT.read_text())


def clips_of(path):
    return re.findall(r'/drivers/[^/]+/([^/"]+)\.glb', path.read_text())


class ShippedRigs(unittest.TestCase):
    def test_all_drivers_and_karts_match_the_contract(self):
        self.assertEqual(dr.check(CONTRACT), [])

    def test_the_game_registers_exactly_the_contract_clips(self):
        for driver in CONTRACT['drivers']:
            name = dr.slug(driver) + '.animationset'
            self.assertEqual(sorted(clips_of(ROOT / 'game/content/drivers' / name)), sorted(CONTRACT['clips']['seated']), driver)
            self.assertEqual(sorted(clips_of(ROOT / 'game/ui/presentation' / name)), sorted(CONTRACT['clips']['standing']), driver)

    def test_the_motion_rules_know_every_seated_clip(self):
        text = (ROOT / 'game/core/racers/driver_motion.lua').read_text()
        named = set(re.findall(r'="(\w+)"', text[text.index('M.CLIP='):text.index('M.DURATION=')]))
        self.assertEqual(named, set(CONTRACT['clips']['seated']))

    def test_the_steering_tables_point_at_the_right_moment_of_the_clips(self):
        karts = json.loads((ROOT / 'game/content/racers.json').read_text())['karts']
        for driver, entry in CONTRACT['drivers'].items():
            _, _, mesh, clips = dr.paths(driver, entry['kart'])
            rig, steer = dr.Rig(mesh), karts[entry['kart']]['steer']
            for side, sign in (('left', 1), ('right', -1)):
                pose, time = rig.clip(clips / f'steer_{side}.glb')
                turn = dr.resample(pose, time, np.array(steer[side]) * time[-1])['rotation'][:, rig.at['steer_fl']]
                wanted = np.linspace(0, steer['lock'], len(steer[side]))
                self.assertLess(np.abs(sign * np.degrees(2 * np.arctan2(turn[:, 1], turn[:, 3])) - wanted).max(), .1, f'{driver}: {side}')

    def test_a_head_layer_leaves_the_hands_alone_and_a_body_layer_does_not(self):
        for driver, entry in CONTRACT['drivers'].items():
            rig = dr.Rig(dr.paths(driver, entry['kart'])[0])
            head, body = (rig.subtree(CONTRACT['layers'][n]['roots']) for n in ('head', 'body'))
            self.assertFalse({b for b in head if b.startswith(('hand', 'clavicle', 'chest'))}, driver)
            self.assertLessEqual({'hand.L', 'hand.R'} | head, body, driver)
            self.assertFalse(CONTRACT['layers']['body']['allowed'])


    def test_the_animation_controller_has_the_layers_of_the_contract(self):
        code, text, _ = lua_suite.run_source(lua_suite.PRELUDE + """package.path='./?.lua;'..package.path
        local function names(t) local o={};for k,v in pairs(t or {}) do o[#o+1]=type(k)=='number' and v or k end;table.sort(o);return table.concat(o,',') end
        for _,d in ipairs(require('game.core.racers.animation_layers').LAYERS) do
            print(table.concat({d.name,d.order,string.format('%g',d.weight*100),tostring(d.allowed~=false),names(d.bones),names(d.over),names(d.overlaps)},' | '))
        end""")
        self.assertEqual(code, 0, text)
        lua = {row[0]: row[1:] for row in (line.split(' | ') for line in text.strip().split('\n'))}
        mesh = dr.Rig(dr.paths('mika_blaze', 'hard_rock_kart')[0])
        below = {name: mesh.subtree(layer['roots']) for name, layer in CONTRACT['layers'].items()}
        for name, layer in CONTRACT['layers'].items():
            shared = ','.join(sorted(o for o in below if o != name and below[o] & below[name]))
            self.assertEqual(lua.pop(name), [str(layer['order']), '%g' % (100 * layer['weight']), str(layer['allowed']).lower(), ','.join(sorted(layer['roots'])),
                                             ','.join(sorted(layer.get('over', []))), shared], name)
        self.assertEqual(lua, {})


class Mistakes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mesh, _, kart, _ = dr.paths('mika_blaze', 'hard_rock_kart')
        cls.files = mesh, kart

    def rigs(self):
        return dr.Rig(self.files[0]), dr.Rig(self.files[1])

    def one(self, rig, krig, word, contract=CONTRACT):
        found = dr.check_rig('mika_blaze', rig, krig, contract)
        self.assertEqual(len(found), 1, found)
        self.assertIn(word, found[0])

    def test_a_missing_bone(self):
        rig, krig = self.rigs()
        del rig.at['forearm.L']
        self.one(rig, krig, 'forearm.L is missing')

    def test_a_bone_that_hangs_elsewhere(self):
        rig, krig = self.rigs()
        rig.parent['head'] = 'chest'
        self.one(rig, krig, 'head hangs on chest')

    def test_a_kart_without_a_steering_column(self):
        rig, krig = self.rigs()
        del krig.parent['steering_column']
        self.one(rig, krig, 'steering_column')

    def test_a_scaled_bone_and_a_moved_root(self):
        rig, krig = self.rigs()
        rig.rest['scale'][3] = 1.1
        self.one(rig, krig, 'scaled')
        rig, krig = self.rigs()
        rig.rest['translation'][rig.at['root']] = .5
        self.one(rig, krig, 'not at the origin')

    def test_an_allowed_layer_that_moves_the_hands(self):
        contract = copy.deepcopy(CONTRACT)
        contract['layers']['head']['roots'] = ['chest']
        self.one(*self.rigs(), 'would move the hands', contract)

    def test_a_layer_with_a_bone_only_some_drivers_have(self):
        contract = copy.deepcopy(CONTRACT)
        contract['layers']['head']['roots'] = ['neck', 'hoop.L']
        self.one(*self.rigs(), 'does not have', contract)

    def test_hands_that_leave_the_wheel_without_being_listed(self):
        contract = copy.deepcopy(CONTRACT)
        contract['drivers'] = {'mika_blaze': contract['drivers']['mika_blaze']}
        contract['drivers']['mika_blaze']['hands_leave_the_wheel'].pop('seated_victory')
        self.assertTrue(any('hands_leave_the_wheel' in line for line in dr.check(contract)))


class Measuring(unittest.TestCase):
    def test_the_distance_to_a_round_wheel(self):
        angle = np.radians(np.arange(0, 360, 10))
        ring = np.stack([.15 * np.cos(angle), 0 * angle, .15 * np.sin(angle)], -1)
        self.assertTrue(np.allclose(dr.distance(np.array([[.15, .02, 0], [0, 0, .1]]), ring), [.02, .05], atol=1e-3))

    def test_a_still_kart_clip_is_stretched_to_the_driver_clip(self):
        pose = {'rotation': np.array([[[0, 0, 0, 1.]], [[0, 0, 1., 0]]]), 'translation': np.array([[[0, 0, 0.]], [[2., 0, 0]]])}
        out = dr.resample(pose, np.array([0, 1.]), np.array([0, .5, 1, 2]))
        self.assertTrue(np.allclose(out['translation'][:, 0, 0], [0, 1, 2, 2]))
        self.assertTrue(np.allclose(np.linalg.norm(out['rotation'], axis=-1), 1))


if __name__ == '__main__':
    unittest.main()
