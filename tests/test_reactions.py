"""Character-reaction clips and their data (docs/character-reactions.md): derived from the shipped idle clips, nothing else moves, loops close, drivers differ."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
from foundation import validate  # noqa: E402
from art_quality import check_driver_clips  # noqa: E402
import reaction_clips as rc  # noqa: E402

DATA = json.loads((ROOT / 'game/content/foundation/reactions.json').read_text())
DRIVERS = list(DATA['profiles'])
SEATED = list(DATA['clips']['seated'].values())
STANDING = list(DATA['clips']['standing'].values())
ALL = SEATED + STANDING + [DATA['clips']['select']]
HEAD_CHAIN = {'spine', 'chest', 'neck', 'head'}


def folder(driver):
    return ROOT / 'assets/processed/drivers' / (driver.replace('_', '-') + '-animations')


def angle(a, b):
    """Angle in degrees between two quaternion arrays (F,4), per frame."""
    dot = np.abs(np.sum(a * b, axis=-1)).clip(0, 1)
    return np.degrees(2 * np.arccos(dot))


class ShippedClips(unittest.TestCase):
    def test_every_driver_has_every_clip_and_the_rig_contract_holds(self):
        for driver in DRIVERS:
            slug = driver.replace('_', '-')
            mesh = ROOT / 'assets/processed/drivers' / f'{slug}.glb'
            clips = {name: folder(driver) / f'{name}.glb' for name in ALL}
            for name, path in clips.items():
                self.assertTrue(path.is_file(), f'{driver}/{name}')
            check_driver_clips(mesh, clips, list(clips))      # one animation, all joints, same hierarchy as the driver

    def test_clip_files_are_structurally_valid_gltf(self):
        """The Defold build runs the glTF validator: every accessor reference must point at the right kind of data (a stale skin accessor failed the first build)."""
        for driver in DRIVERS:
            for name in ALL:
                doc = rc.Clip(folder(driver) / f'{name}.glb').src.doc
                acc, views = doc['accessors'], doc['bufferViews']
                targets = len(doc['meshes'][0]['primitives'][0]['targets'])
                self.assertEqual(sum(-(-v['byteLength'] // 4) * 4 for v in views), doc['buffers'][0]['byteLength'], f'{driver}/{name}')       # views start on 4-byte limits
                for skin in doc.get('skins', []):
                    ibm = acc[skin['inverseBindMatrices']]
                    self.assertEqual((ibm['type'], ibm['componentType'], ibm['count']), ('MAT4', 5126, len(skin['joints'])), f'{driver}/{name}: inverse bind matrices')
                anim = doc['animations'][0]
                used = {}
                for sampler in anim['samplers']:
                    for key, kind in (('input', 'SCALAR'), ('output', None)):
                        self.assertLess(sampler[key], len(acc))
                        used.setdefault(sampler[key], set()).add(key)
                for skin in doc.get('skins', []):
                    self.assertNotIn(skin['inverseBindMatrices'], used, f'{driver}/{name}: the skin accessor is not animation data')
                for channel in anim['channels']:
                    out = acc[anim['samplers'][channel['sampler']]['output']]
                    path = channel['target']['path']
                    self.assertEqual(out['type'], {'rotation': 'VEC4', 'weights': 'SCALAR'}.get(path, 'VEC3'))
                    self.assertEqual(out['count'], acc[anim['samplers'][channel['sampler']]['input']]['count'] * (targets if path == 'weights' else 1))

    def test_only_the_head_chain_and_the_face_move(self):
        for driver in DRIVERS:
            seated, standing = rc.Clip(folder(driver) / 'drive_idle.glb'), rc.Clip(folder(driver) / 'standing_idle.glb')
            for name in ALL:
                clip = rc.Clip(folder(driver) / f'{name}.glb')
                base = standing if name == 'select_idle' else (standing if name.startswith('podium') else seated).cyclic(clip.frames)
                for joint, arr in clip.R.items():
                    if joint in HEAD_CHAIN:
                        continue
                    self.assertLess(np.abs(arr - base.R[joint]).max(), 1e-5, f'{driver}/{name}: rotation of {joint} must be the base clip')
                for joint, arr in clip.T.items():
                    self.assertLess(np.abs(arr - base.T[joint]).max(), 1e-5, f'{driver}/{name}: translation of {joint}')
                for joint, arr in clip.S.items():
                    self.assertLess(np.abs(arr - base.S[joint]).max(), 1e-5, f'{driver}/{name}: scale of {joint}')

    def test_gestures_start_and_end_on_the_base_pose(self):
        for driver in DRIVERS:
            seated, standing = rc.Clip(folder(driver) / 'drive_idle.glb'), rc.Clip(folder(driver) / 'standing_idle.glb')
            for name in SEATED + STANDING:
                clip = rc.Clip(folder(driver) / f'{name}.glb')
                base = (standing if name.startswith('podium') else seated).cyclic(clip.frames)
                self.assertEqual(clip.frames, DATA['clips']['frames'][name], f'{driver}/{name}')
                for joint in clip.R:
                    for frame in (0, clip.frames - 1):
                        self.assertLess(angle(clip.R[joint][frame], base.R[joint][frame]), .1, f'{driver}/{name}: {joint} frame {frame}')
                self.assertLess(np.abs(clip.W[[0, -1]] - base.W[[0, -1]]).max(), 1e-5, f'{driver}/{name}: the face ends as it began')

    def test_select_idle_is_a_closed_loop_of_the_base_loop(self):
        for driver in DRIVERS:
            standing, clip = (rc.Clip(folder(driver) / f'{name}.glb') for name in ('standing_idle', 'select_idle'))
            self.assertAlmostEqual(clip.length, standing.length, places=5, msg=driver)
            for joint in clip.R:
                self.assertLess(angle(clip.R[joint][0], clip.R[joint][-1]), .1, f'{driver}: {joint} must close the loop')

    def test_motion_is_calm_enough_for_a_driver_in_a_kart(self):
        for driver in DRIVERS:
            for name in SEATED:
                clip = rc.Clip(folder(driver) / f'{name}.glb')
                for joint, limit in (('head', 11.0), ('neck', 5.0), ('chest', 3.0)):
                    step = angle(clip.R[joint][1:], clip.R[joint][:-1])
                    self.assertLess(step.max(), limit, f'{driver}/{name}: {joint} turns {step.max():.1f} degrees in one frame')
                base = rc.Clip(folder(driver) / 'drive_idle.glb').cyclic(clip.frames)
                head_total = angle(clip.R['head'], base.R['head']).max()
                self.assertLess(head_total, 48, f'{driver}/{name}: head {head_total:.0f} degrees')
                for hand in ('hand.L', 'hand.R', 'forearm.L', 'forearm.R', 'upper_arm.L', 'upper_arm.R'):
                    self.assertLess(np.abs(clip.R[hand] - base.R[hand]).max(), 1e-5, f'{driver}/{name}: the hands stay on the wheel ({hand})')

    def test_drivers_are_not_the_same_gesture(self):
        peak = {}
        for driver in DRIVERS:
            clip = rc.Clip(folder(driver) / 'react_nod.glb')
            base = rc.Clip(folder(driver) / 'drive_idle.glb').cyclic(clip.frames)
            peak[driver] = float(angle(clip.R['head'], base.R['head']).max())
        self.assertGreater(peak['zoe_volt'], peak['sage_chen'] * 1.5)
        self.assertGreater(peak['leo_cruz'], peak['valen_koa'])
        self.assertGreaterEqual(len({round(v, 1) for v in peak.values()}), 7, 'amplitudes must differ per driver')
        gaze = {}
        for driver in ('mika_blaze', 'sage_chen'):
            clip = rc.Clip(folder(driver) / 'react_gaze_left.glb')
            base = rc.Clip(folder(driver) / 'drive_idle.glb').cyclic(clip.frames)
            gaze[driver] = float(angle(clip.R['head'], base.R['head']).max())
        self.assertGreater(gaze['mika_blaze'], gaze['sage_chen'])

    def test_gaze_turns_toward_the_requested_side(self):
        for driver in ('mika_blaze', 'nia_solara', 'daniel_stormforge'):
            seated = rc.Clip(folder(driver) / 'drive_idle.glb')
            axes = rc.Axes()
            for side, sign in (('left', 1), ('right', -1)):
                clip = rc.Clip(folder(driver) / f'react_gaze_{side}.glb')
                # forward of the head at the peak, in the driver's frame: positive component along `left` means a look to the left
                head = clip.world_rot('head')
                peak = int(np.argmax(angle(clip.R['head'], seated.cyclic(clip.frames).R['head'])))
                forward = rc.qrot(head[peak][None], axes.fwd[None])[0]
                self.assertGreater(float(np.dot(forward, axes.left)) * sign, .3, f'{driver}: look {side}')

    def test_generator_is_deterministic(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            for out in (a, b):
                target = Path(out)
                rc.build_driver('mika_blaze', DATA, folder('mika_blaze'), target)
            for name in ALL:
                self.assertEqual((Path(a) / f'{name}.glb').read_bytes(), (Path(b) / f'{name}.glb').read_bytes(), name)
                # The committed clips were generated on another CPU: float32 values may differ in the last bits (the first hosted CI run showed it), so
                # "up to date" means the same motion within a tight tolerance, not the same bytes. Two builds on one machine stay byte-identical (above).
                built, committed = rc.Clip(Path(a) / f'{name}.glb'), rc.Clip(folder('mika_blaze') / f'{name}.glb')
                self.assertEqual((built.names, built.bones, built.frames), (committed.names, committed.bones, committed.frames), name + ' is up to date')
                np.testing.assert_allclose(built.times, committed.times, atol=1e-6, err_msg=name)
                for channel in ('T', 'R', 'S'):
                    one, two = getattr(built, channel), getattr(committed, channel)
                    self.assertEqual(sorted(one), sorted(two), name + ' is up to date')
                    for joint in one: np.testing.assert_allclose(one[joint], two[joint], atol=1e-5, err_msg='%s %s %s' % (name, channel, joint))


class ReactionContent(unittest.TestCase):
    def invalid(self, change, message):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(ROOT / 'game/content', root / 'game/content')
            path = root / 'game/content/foundation/reactions.json'
            data = json.loads(path.read_text())
            change(data)
            path.write_text(json.dumps(data))
            self.assertTrue(any(message in e for e in validate(root)), message)

    def test_shipped_reactions_validate(self):
        self.assertEqual([e for e in validate(ROOT) if 'reaction' in e or 'relationship' in e], [])

    def test_a_driver_without_a_profile(self):
        self.invalid(lambda d: d['profiles'].pop('sage_chen'), 'exactly one reaction profile')

    def test_a_seventh_relationship(self):
        self.invalid(lambda d: d['relationships'].append(dict(d['relationships'][0], a='mika_blaze', b='daniel_stormforge')), 'six rivalry seed pairs')

    def test_a_relationship_that_is_no_longer_a_draft(self):
        self.invalid(lambda d: d['relationships'][0].update(status='canon'), 'creative draft')

    def test_an_unknown_gesture_weight(self):
        self.invalid(lambda d: d['profiles']['mika_blaze']['weights']['near_miss'].update(dance=3), 'invalid reaction weights')

    def test_a_missing_event(self):
        self.invalid(lambda d: d['events'].pop('close_duel'), 'missing reaction events')

    def test_an_unregistered_clip(self):
        self.invalid(lambda d: d['clips']['seated'].update(nod='react_missing'), 'frame count')

    def test_speech_must_stay_out(self):
        self.invalid(lambda d: d.update(note='relationship drafts'), 'no-speech note')

    def test_an_absurd_profile(self):
        self.invalid(lambda d: d['profiles']['zoe_volt'].update(frequency=9), 'invalid reaction profile')


if __name__ == '__main__':
    unittest.main()
