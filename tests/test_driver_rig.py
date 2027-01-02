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
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import driver_rig as dr  # noqa: E402
import gestures  # noqa: E402
import lua_suite  # noqa: E402
import steering_grip as grip  # noqa: E402
from forma_racers import Source, rim  # noqa: E402
from reaction_clips import Clip, between, qrot  # noqa: E402

CONTRACT = json.loads(dr.CONTRACT.read_text())
DRIVING = ('drive_idle', 'accelerate', 'brake', 'steer_left', 'steer_right', 'drift_left', 'drift_right', 'bump_left', 'bump_right', 'jump_airborne', 'jump_landing')


def gap(clip, wheel, line, bone, length, half):
    """Metres between the skin of a finger's last part and the surface of the rim in every frame (negative: pressed in)."""
    start, along = np.array(line), np.roll(np.array(line), -1, axis=0) - np.array(line)
    best = np.full(clip.frames, np.inf)
    for share in (1 / 3, 2 / 3, 1):
        p = grip.on_wheel(wheel, clip.world_pos(bone) + qrot(clip.world_rot(bone), np.array([0, length * share, 0])))[:, None]
        t = np.clip(((p - start) * along).sum(-1) / (along * along).sum(-1), 0, 1)[..., None]
        best = np.minimum(best, np.linalg.norm(p - start - t * along, axis=-1).min(axis=1))
    return best - grip.RIM - half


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
        played = (ROOT / 'game/content/racers.lua').read_text()          # what the game reads: written from the JSON file by `./tools/assets data`
        for driver, entry in CONTRACT['drivers'].items():
            _, _, mesh, clips = dr.paths(driver, entry['kart'])
            rig, steer = dr.Rig(mesh), karts[entry['kart']]['steer']
            for side, sign in (('left', 1), ('right', -1)):
                self.assertIn(f'["{side}"]={{' + ','.join(map(str, steer[side])) + '}', played, f'{driver}: run ./tools/assets data')
                pose, time = rig.clip(clips / f'steer_{side}.glb')
                turn = dr.resample(pose, time, np.array(steer[side]) * time[-1])['rotation'][:, rig.at['steer_fl']]
                wanted = np.linspace(0, steer['lock'], len(steer[side]))
                self.assertLess(np.abs(sign * np.degrees(2 * np.arctan2(turn[:, 1], turn[:, 3])) - wanted).max(), .1, f'{driver}: {side}')
                # between the samples the game goes in a straight line (M.steer_cursor); with 17 of them the wheels were up to 1.1 degrees off beside the centre
                share = np.linspace(0, 1, 2001)
                cursor = np.interp(share, np.linspace(0, 1, len(steer[side])), steer[side])
                turn = dr.resample(pose, time, cursor * time[-1])['rotation'][:, rig.at['steer_fl']]
                self.assertLess(np.abs(sign * np.degrees(2 * np.arctan2(turn[:, 1], turn[:, 3])) - share * steer['lock']).max(), .55, f'{driver}: {side}, between the samples')

    def test_the_graphics_card_moves_the_drivers(self):
        """Local vertex space and the engine's skinning include. Without attributes per instance every driver keeps its own constants (shapes of the face, damage, fog)."""
        used = set()
        for model in (ROOT / 'game/content/drivers').glob('*.model'):
            used |= set(re.findall(r'material: "([^"]+)"', model.read_text()))
        self.assertGreaterEqual(len(used), 3)
        for material in used:
            text = (ROOT / material[1:]).read_text()
            program = (ROOT / re.search(r'vertex_program: "([^"]+)"', text)[1][1:]).read_text()
            self.assertIn('vertex_space: VERTEX_SPACE_LOCAL', text, material)
            self.assertIn('skinning.glsl', program, material)
            self.assertNotRegex(program, r'\bin\s+\w+\s+mat4\b', material)
            self.assertNotRegex(program, r'\bin\s+\w+\s+vec4\s+animation_data', material)

    def test_no_part_of_a_driver_has_a_box_of_its_own_that_the_bones_leave(self):
        """Defold leaves a mesh out by the box of the standing rest pose. Luca's lenses are 4 cm high: seated, their box hung half a metre above the head."""
        for driver, entry in CONTRACT['drivers'].items():
            source = dr.Source(dr.paths(driver, entry['kart'])[0])
            for mesh in source.doc['meshes']:
                for p in mesh['primitives']:
                    box = source.doc['accessors'][p['attributes']['POSITION']]
                    self.assertGreater(box['max'][1] - box['min'][1], 1, f'{driver}: {mesh["name"]}')

    def test_the_hands_hold_the_wheel_the_way_a_hand_can(self):
        """docs/forma-racers.md, "The grip on the wheel": in the package wrists bend by up to 64 degrees and thumbs stand up to 75 mm off the rim. Measured in every frame of the clips of driving."""
        self.assertEqual(sorted(grip.GRIP), sorted(CONTRACT['drivers']))
        self.assertEqual(sorted(grip.HAND), sorted(CONTRACT['drivers']))
        length = lambda v: np.linalg.norm(v, axis=-1)
        for driver, entry in CONTRACT['drivers'].items():
            _, folder, kart, kart_folder = dr.paths(driver, entry['kart'])
            line, hand = rim(Source(kart)), np.array(grip.HAND[driver]) / 1000
            for name in DRIVING:
                clip = Clip(folder / (name + '.glb'))
                wheel = Clip(kart_folder / (name + '.glb'), clip.times)
                for side in ('.L', '.R'):
                    shoulder, elbow, wrist = (clip.world_pos(b + side) for b in ('upper_arm', 'forearm', 'hand'))
                    knuckles = np.mean([clip.world_pos(f + '_01' + side) for f in grip.FINGERS], axis=0)
                    where = f'{driver}, {name}, {side}'
                    self.assertLess(np.degrees(between(wrist - elbow, knuckles - wrist)).max(), 50, where + ': the wrist is bent too far')
                    self.assertLess((length(wrist - shoulder) / (length(elbow - shoulder) + length(wrist - elbow))).max(), .95, where + ': the arm is stretched')
                    fingers = np.mean([gap(clip, wheel, line, f + '_02' + side, hand[2], hand[1]) for f in grip.FINGERS], axis=0)
                    thumb = gap(clip, wheel, line, 'thumb_02' + side, hand[4], hand[3])
                    for part, off in (('fingers', fingers), ('thumb', thumb)):
                        self.assertLess(off.max(), .001, where + f': {part} off the rim')
                        self.assertGreater(off.min(), -.016, where + f': {part} inside the rim')

    def test_the_gestures_stay_within_what_a_body_can_do(self):
        """docs/forma-racers.md, "Gestures put right": the package hit the air beside the wheel, bent wrists by up to 85 degrees and swung an arm 64 cm within one frame."""
        length = lambda v: np.linalg.norm(v, axis=-1)
        listed = json.loads((ROOT / 'assets/forma-racers.json').read_text())['racers']
        for driver, entry in CONTRACT['drivers'].items():
            _, folder, kart, kart_folder = dr.paths(driver, entry['kart'])
            trophy = ROOT / 'assets/processed/presentation' / dr.slug(driver)
            wanted = {name for who, name in (*gestures.WRISTS, *gestures.STARTS, *gestures.COATS) if who == driver}
            wanted |= {'seated_frustration'} if driver in gestures.STRIKES else set()
            wanted |= {'victory_jubilation'} if driver in gestures.SPINS else set()
            wanted |= set(gestures.WIND) if driver in gestures.BRAIDS else set()
            self.assertEqual(listed[driver]['gestures'], sorted(wanted), driver)
            raised = Clip(trophy / 'trophy_raise.glb').world_pos('hand.R')
            self.assertLess(length(np.diff(raised, axis=0)).max(), .12, driver + ': the arm with the cup jumps')
            if driver in gestures.STRIKES:
                clip = Clip(folder / 'seated_frustration.glb')
                wheel, line = Clip(kart_folder / 'seated_frustration.glb', clip.times), rim(Source(kart))
                sides, _, hits = gestures.STRIKES[driver][:3]
                for side in re.findall(r'\.[LR]', sides):
                    near = np.min([gap(clip, wheel, line, f + part + side, .02, grip.HAND[driver][1] / 1000) for f in grip.FINGERS for part in ('_01', '_02')], axis=0)
                    for hit in hits:
                        self.assertLess(near[hit], .01, f'{driver}, {side}: the hand misses the wheel in frame {hit}')
        for (driver, name), stretches in gestures.WRISTS.items():
            clip = Clip(dr.paths(driver, CONTRACT['drivers'][driver]['kart'])[1] / (name + '.glb'))
            for side, first, last, most, *_ in stretches:
                hand = 'hand' + side
                along = np.mean([clip.T[f + '_01' + side][0] for f in grip.FINGERS], axis=0)
                rest = np.array(clip.nodes[clip.index[hand]].get('rotation', (0, 0, 0, 1)), dtype=float)[None]
                bend = np.degrees(between(qrot(clip.R[hand], along), np.repeat(qrot(rest, along), clip.frames, 0)))
                inner = bend[first + gestures.EASE if first else 0:last - gestures.EASE if last else None]
                self.assertLess(inner.max(), most + 2, f'{driver}, {name}, {side}: the wrist is bent too far')
        for (driver, name), frames in gestures.STARTS.items():
            hand = Clip(dr.paths(driver, CONTRACT['drivers'][driver]['kart'])[1] / (name + '.glb')).world_pos('hand.R')
            self.assertLess(length(np.diff(hand[:frames], axis=0)).max(), .005, f'{driver}, {name}: the loop jumps at its start')
        for driver in gestures.SPINS:
            clip = Clip(dr.paths(driver, CONTRACT['drivers'][driver]['kart'])[1] / 'victory_jubilation.glb')
            turned = np.degrees(between(*(qrot(clip.R['root'][a:b], [1., 0., 0.]) for a, b in ((None, -1), (1, None)))))
            self.assertLess(turned.max(), 35, driver + ': the half turn is a flip')
            for first, last, before, after in gestures.SPINS[driver]:    # the feet stand still until they leave the floor and once they have landed
                for side in ('.L', '.R'):
                    step = length(np.diff(clip.world_pos('foot' + side)[:, [0, 2]], axis=0))
                    self.assertLess(max(step[before - 4:before].max(), step[after:after + 4].max()), .02, f'{driver}, {side}: the foot turns on the floor')
        for (driver, name), parts in gestures.COATS.items():
            clip = Clip(dr.paths(driver, CONTRACT['drivers'][driver]['kart'])[1] / (name + '.glb'))
            down = qrot(clip.world_rot('coat_back_01.L'), [0., 1., 0.])
            self.assertLess(np.degrees(between(down, np.repeat([[0., -1., 0.]], clip.frames, 0))).max(), 25, driver + ': the coat stands off')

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

    def test_a_clip_without_a_track_for_a_bone_that_moves_elsewhere(self):
        _, _, _, folder = dr.paths('tex_rivers', CONTRACT['drivers']['tex_rivers']['kart'])
        clips = {c: dr.Source(folder / (c + '.glb')) for c in ('steer_left', 'jump_airborne')}
        self.assertEqual(dr.gaps(clips), [])
        channels, nodes = clips['jump_airborne'].doc['animations'][0]['channels'], clips['jump_airborne'].nodes
        channels[:] = [c for c in channels if nodes[c['target']['node']]['name'] != 'steering_column']
        self.assertEqual(dr.gaps(clips), ['clip jump_airborne has no rotation track for steering_column'])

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
