"""S4-20: the sounds of a pit stop are bound to what the service really does (game/core/audio/pit.lua; tests/audio_pit.lua).

Three things are checked from outside the Lua test:
  * the technicians' own clip (assets/processed/pit/pit-technician.glb): the tool is visible, and the hands move fastest, where the markers of the service say the nuts are worked and the wheels leave;
  * the picture's own rule for which crews are shown (game/core/racers/pit_service.lua) is the rule the audio uses (the numbers of both files);
  * one complete stop of the player in the real engine (tests/fixtures/pit_stop_engine_1_14_1.json, recorded by tools/audio_pipeline/pit_stop_run.py): the order of the states, one sound per marker at the
    first frame at or after it, the tyre change of the game at the very moment of the seat, the request cue.
"""
import json
import os
import re
import shutil
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402

try:
    import numpy as np
except ImportError:                                           # pragma: no cover
    np = None

MARKS = {'tool_on_1': .14, 'wheels_off': .28, 'tool_off_1': .28, 'old_back': .44, 'old_down': .50, 'new_at_hub': .56, 'new_seated': .74, 'tool_on_2': .76, 'crew_back': .88, 'tool_off_2': .89}
SOUNDS = [('tool_on_1', 'pit_wrench'), ('wheels_off', 'pit_wheel_off'), ('old_down', 'pit_wheel_laydown'), ('new_at_hub', 'pit_wheel_fit'), ('new_seated', 'pit_mount'), ('tool_on_2', 'pit_wrench')]


def run_lane(prefix, interpreter=None):
    source = lua_suite.PRELUDE + prefix + "package.path='./?.lua;'..package.path\nrequire 'tests.audio_pit'"
    saved = os.environ.get('RIFF_QA_LUA')
    if interpreter:
        os.environ['RIFF_QA_LUA'] = interpreter
    try:
        code, output, _ = lua_suite.run_source(source)
    finally:
        if interpreter:
            if saved is None:
                os.environ.pop('RIFF_QA_LUA', None)
            else:
                os.environ['RIFF_QA_LUA'] = saved
    return code, output


class PitAudioModel(unittest.TestCase):
    def test_markers_cues_hearing_and_requests(self):
        code, output = run_lane('')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO PIT PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_under_the_engine_vm(self):
        code, output = run_lane('', 'luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO PIT PASS', output)


def load_glb(path):
    data = path.read_bytes()
    length = struct.unpack('<I', data[8:12])[0]
    offset, document, binary = 12, None, None
    while offset < length:
        size, kind = struct.unpack('<II', data[offset:offset + 8])
        chunk = data[offset + 8:offset + 8 + size]
        if kind == 0x4E4F534A:
            document = json.loads(chunk)
        elif kind == 0x004E4942:
            binary = chunk
        offset += 8 + size
    return document, binary


def accessor(document, binary, index):
    a = document['accessors'][index]
    view = document['bufferViews'][a['bufferView']]
    width = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
    return np.frombuffer(binary, dtype='<f4', count=a['count'] * width, offset=view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], width)


@unittest.skipUnless(np is not None, 'numpy is needed')
class TechnicianClip(unittest.TestCase):
    """The clip the four technicians are scrubbed through (cursor = the service fraction): its own keys carry the windows of the markers."""

    @classmethod
    def setUpClass(cls):
        cls.document, cls.binary = load_glb(ROOT / 'assets/processed/pit/pit-technician.glb')
        cls.names = [n.get('name') for n in cls.document['nodes']]

    def channels(self, clip):
        animation = next(a for a in self.document['animations'] if a['name'] == clip)
        out = {}
        for ch in animation['channels']:
            sampler = animation['samplers'][ch['sampler']]
            out[(self.names[ch['target']['node']], ch['target']['path'])] = (accessor(self.document, self.binary, sampler['input']).ravel(), accessor(self.document, self.binary, sampler['output']))
        return out

    def test_the_three_clips_are_one_service_of_the_same_length(self):
        self.assertEqual(['pit_service_low', 'pit_service_mid', 'pit_service'], [a['name'] for a in self.document['animations']])
        ends = {max(t.max() for t, _ in self.channels(a['name']).values()) for a in self.document['animations']}
        self.assertEqual(1, len(ends))
        self.assertAlmostEqual(4.033, ends.pop(), delta=.01)

    def test_the_tool_is_visible_where_the_markers_say_the_nuts_are_worked(self):
        for clip in ('pit_service_low', 'pit_service_mid', 'pit_service'):
            data = self.channels(clip)
            end = max(t.max() for t, _ in data.values())
            times, scale = data[('tool', 'scale')]
            on = scale.max(axis=1) > .5 * scale.max()
            windows, start = [], None
            for i, flag in enumerate(on):
                if flag and start is None:
                    start = times[i] / end
                if (not flag or i == len(on) - 1) and start is not None:
                    windows.append((start, times[i] / end))
                    start = None
            self.assertEqual(2, len(windows), clip)
            step = 1 / (len(times) - 1) + .006                                       # one key of the clip, and the rounding of the marker
            for (a, b), (on_marker, off_marker) in zip(windows, (('tool_on_1', 'tool_off_1'), ('tool_on_2', 'tool_off_2'))):
                self.assertAlmostEqual(MARKS[on_marker], a, delta=step, msg=clip)
                self.assertAlmostEqual(MARKS[off_marker], b, delta=step, msg=clip)

    def test_the_tool_starts_to_appear_exactly_at_the_markers(self):
        """The scale of the tool node ramps from 0.001 to 1 between two keys: the ramp STARTS at the last key at 0.001 before it. That is the first moment the tool can be seen."""
        for clip in ('pit_service_low', 'pit_service_mid', 'pit_service'):
            data = self.channels(clip)
            end = max(t.max() for t, _ in data.values())
            times, scale = data[('tool', 'scale')]
            full = scale.max(axis=1) > .5 * scale.max()
            onsets = [times[i - 1] / end for i in range(1, len(full)) if full[i] and not full[i - 1]]
            self.assertEqual(2, len(onsets), clip)
            self.assertAlmostEqual(MARKS['tool_on_1'], onsets[0], delta=.002, msg=clip)
            self.assertAlmostEqual(MARKS['tool_on_2'], onsets[1], delta=.002, msg=clip)

    def test_the_hands_move_fastest_when_the_wheels_leave_and_when_the_tools_go_back_on(self):
        data = self.channels('pit_service')
        end = max(t.max() for t, _ in data.values())
        for hand in ('handL', 'handR'):
            times, value = data[(hand, 'translation')]
            speed = np.linalg.norm(np.diff(value, axis=0), axis=1) / np.diff(times)
            peaks = [times[i] / end for i in range(1, len(speed) - 1) if speed[i] > speed[i - 1] and speed[i] >= speed[i + 1] and speed[i] > .5 * speed.max()]
            self.assertGreaterEqual(len(peaks), 2, hand)
            self.assertTrue(any(abs(p - MARKS['wheels_off']) < .02 for p in peaks), (hand, peaks))
            self.assertTrue(any(abs(p - MARKS['tool_on_2']) < .02 for p in peaks), (hand, peaks))


class PictureRules(unittest.TestCase):
    def test_the_crews_the_picture_shows_are_the_crews_the_audio_may_play_for(self):
        picture = (ROOT / 'game/core/racers/pit_service.lua').read_text()
        audio = (ROOT / 'game/core/audio/pit.lua').read_text()
        self.assertIn('p.stop-p.s<36', picture)
        self.assertIn('d<90^2', picture)
        self.assertIn('math.min(2,#selected)', picture)
        self.assertIn('ACTIVE={PIT_APPROACH=true,PIT_STOPPED=true,PIT_SERVICING=true,PIT_RELEASE=true}', picture)
        self.assertIn('M.VISIBLE_RANGE,M.VISIBLE_SERVICES,M.VISIBLE_LANE=90,2,36', audio)
        self.assertIn('ACTIVE={PIT_APPROACH=true,PIT_STOPPED=true,PIT_SERVICING=true,PIT_RELEASE=true}', audio)
        # S4-E5 (A-18): both files measure the distance from the karts a camera looks at, by the one shared helper (the capture target, else every human kart, else kart 1)
        self.assertIn('viewers.list(session,', picture)
        self.assertIn('viewers.d2(list,n,k.x,k.z)', picture)
        self.assertIn('viewers.list(session,scratch)', audio)
        self.assertIn('viewers.d2(seen,n,k.x,k.z)', audio)
        self.assertIn('require "game.core.environment.viewers"', picture)
        self.assertIn('require "game.core.environment.viewers"', audio)
        self.assertIn('session.devcap_target or 1', audio, 'the listener (pan, level of another racer\'s crew) stays the followed kart')

    def test_the_wheels_hands_and_tools_of_the_picture_move_by_the_function_the_markers_are_read_from(self):
        picture = (ROOT / 'game/core/racers/pit_service.lua').read_text()
        self.assertIn('local m=motion.sample(t)', picture)
        self.assertIn('local t=serving and (p.service or 0) or p.state=="PIT_RELEASE" and 1 or 0', picture)
        self.assertIn('go.set(model_url(c),"cursor",math.min(.9999,t))', picture)          # the technicians' clip is scrubbed by the same fraction
        audio = (ROOT / 'game/core/audio/pit.lua').read_text()
        self.assertIn('motion.sample(t)', audio)

    def test_every_sound_is_registered_positional_and_in_the_race_bank(self):
        sounds = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
        for _, name in SOUNDS:
            self.assertIn(name, sounds)
            self.assertEqual('race', sounds[name]['bank'], name)
            self.assertFalse(sounds[name]['loop'], name)
            self.assertTrue(sounds[name]['positional'], name)
        for name in ('pit_wheel_off', 'pit_wheel_laydown', 'pit_wheel_fit'):
            self.assertEqual(3, len(sounds[name]['variants']), name)


class EngineStop(unittest.TestCase):
    """One complete stop of the player in the real engine."""

    @classmethod
    def setUpClass(cls):
        cls.stop = json.loads((ROOT / 'tests/fixtures/pit_stop_engine_1_14_1.json').read_text())

    def test_the_states_of_a_complete_stop(self):
        self.assertEqual(['PIT_REQUESTED', 'PIT_ENTRY', 'PIT_SPEED_LIMITED', 'PIT_APPROACH', 'PIT_STOPPED', 'PIT_SERVICING', 'PIT_RELEASE', 'PIT_EXIT', 'PIT_MERGE', 'RACING'], self.stop['states'])
        events = [t['event'] for t in self.stop['timeline']]
        self.assertEqual(['fixture_initial_pose', 'RACING', 'PIT_ENTRY', 'PIT_SPEED_LIMITED', 'PIT_APPROACH', 'PIT_STOPPED', 'PIT_SERVICING', 'tyres_fitted', 'PIT_RELEASE', 'PIT_EXIT', 'PIT_MERGE', 'RACING'], events)

    def test_six_sounds_one_per_marker_at_the_first_frame_at_or_after_it(self):
        cues, duration = self.stop['cues'], self.stop['duration_s']
        self.assertEqual([m for m, _ in SOUNDS], [c['marker'] for c in cues])
        self.assertEqual([s for _, s in SOUNDS], [c['sound'] for c in cues])
        for cue in cues:
            at = MARKS[cue['marker']]
            self.assertGreaterEqual(cue['service'], at, cue)
            self.assertLessEqual((cue['service'] - at) * duration, 1 / 60 + 1e-3, cue)           # at most one frame late
            self.assertEqual('PIT_SERVICING', cue['state'])
            self.assertEqual(.75, cue['gain'])
            self.assertEqual(0, cue['pan'])
            self.assertEqual(duration, cue['duration'])
        self.assertEqual(sorted(c['t'] for c in cues), [c['t'] for c in cues])

    def test_the_times_on_the_race_clock_follow_the_service_clock(self):
        cues, duration = self.stop['cues'], self.stop['duration_s']
        servicing = next(t['time'] for t in self.stop['timeline'] if t['event'] == 'PIT_SERVICING')
        for cue in cues:
            self.assertAlmostEqual(servicing + cue['service'] * duration, cue['t'], delta=.05, msg=cue)

    def test_the_tyre_change_of_the_game_is_the_moment_of_the_seat(self):
        fitted = next(t['time'] for t in self.stop['timeline'] if t['event'] == 'tyres_fitted')
        seat = next(c['t'] for c in self.stop['cues'] if c['marker'] == 'new_seated')
        self.assertAlmostEqual(fitted, seat, delta=.05, msg='the fresh rubber and the sound of the wheels sitting are one moment')

    def test_the_release_comes_after_the_last_sound_and_the_crew_step_back_is_silent(self):
        release = next(t['time'] for t in self.stop['timeline'] if t['event'] == 'PIT_RELEASE')
        servicing = next(t['time'] for t in self.stop['timeline'] if t['event'] == 'PIT_SERVICING')
        self.assertGreater(release, max(c['t'] for c in self.stop['cues']))
        self.assertGreaterEqual(release - servicing, self.stop['duration_s'], 'the service runs its whole duration before the release')
        self.assertEqual({'tool_on_1', 'wheels_off', 'old_down', 'new_at_hub', 'new_seated', 'tool_on_2'}, {c['marker'] for c in self.stop['cues']}, 'no sound for the crew stepping back or the tools going away')

    def test_the_crew_of_another_racer_is_heard_from_its_distance_with_a_pan(self):
        crew = self.stop['ai_crew']
        cues, duration, distance = crew['cues'], crew['duration_s'], crew['distance_m']
        self.assertEqual([m for m, _ in SOUNDS], [c['marker'] for c in cues])
        self.assertEqual({3}, {c['kart'] for c in cues}, 'the sounds are the third kart\'s, not the player\'s')
        for cue in cues:
            at = MARKS[cue['marker']]
            self.assertLessEqual((cue['service'] - at) * duration, 1 / 60 + 1e-3, cue)
            self.assertAlmostEqual(.45 * (1 - distance / 32), cue['gain'], delta=.01, msg='linear to zero at 32 m, times 0.45: the loudness these crews always had')
            self.assertGreater(abs(cue['pan']), .5, 'a crew 7 m to the side is panned to that side')
        self.assertEqual({'services': 1, 'cues': 6, 'late': 0, 'unseen': 0, 'far': 0}, {k: crew['counts'][k] for k in ('services', 'cues', 'late', 'unseen', 'far')})

    def test_four_services_at_once_the_picture_shows_the_nearest_two_and_so_does_the_sound(self):
        crews = self.stop['staged']['crews']
        cues = crews['cues']
        self.assertEqual({3, 4}, {c['kart'] for c in cues}, 'the racers at 8 and 12.8 m are heard, the ones at 21.5 m (in hearing range) and 31 m are not')
        self.assertEqual(12, len(cues))
        for cue in cues:
            distance = crews['distances_to_the_player_m'][str(cue['kart'])]
            self.assertAlmostEqual(.45 * (1 - distance / 32), cue['gain'], delta=.01, msg=cue)
        self.assertEqual({'services': 4, 'cues': 12, 'unseen': 12, 'far': 0, 'late': 0}, {k: crews['counts'][k] for k in ('services', 'cues', 'unseen', 'far', 'late')}, 'twelve sounds of the two crews that are not in the picture stayed silent')
        self.assertEqual(0, crews['errors'])

    def test_the_second_human_hears_its_service_wherever_its_own_kart_is(self):
        """S4-E5 (A-18): pit_service.lua measures the distance from the kart of every camera, so the second human's crew is on ITS screen at 12 m and at 179 m from the first kart alike (before: 179 m made no crew and 0 sounds)."""
        near, far = self.stop['staged']['coop_near'], self.stop['staged']['coop_far']
        self.assertEqual({'2': 12.0}, near['distances_to_the_player_m'])
        self.assertEqual({'2': 179.0}, far['distances_to_the_player_m'])
        for run in (near, far):
            self.assertEqual([m for m, _ in SOUNDS], [c['marker'] for c in run['cues']])
            self.assertEqual({2}, {c['kart'] for c in run['cues']})
            self.assertEqual({.75}, {c['gain'] for c in run['cues']})
            self.assertEqual({'services': 1, 'cues': 6, 'late': 0, 'unseen': 0, 'far': 0, 'requests': 1, 'cancels': 0, 'picks': 0}, run['counts'])
            self.assertEqual(['confirm'], [r['sound'] for r in run['requests']], 'the request of the second human is heard as such')
            self.assertEqual(0, run['errors'])
            self.assertEqual([], run['limiter']['edges'], 'a kart staged inside a service engaged no limit just now')
            self.assertEqual({'on': 0, 'off': 0, 'silent': 0, 'refused': 0, 'joined': 1}, run['limiter']['counts'], 'it is bound by the limit (joined), silently')

    def test_the_natural_races_made_no_stop_so_the_natural_case_is_not_measured(self):
        runs = self.stop['natural']['runs']
        self.assertEqual(4, len(runs))
        self.assertEqual([0] * 4, [r['services'] for r in runs])
        self.assertEqual([0] * 4, [r['riff_pit_lines'] for r in runs])
        self.assertTrue(all(r['race_seconds'] > 500 for r in runs))
        self.assertEqual(0, self.stop['natural']['fixture_ai_pitstop']['riff_pit_lines'])

    def test_the_second_human_drives_itself_through_the_lane_and_hears_its_stop(self):
        run = self.stop['coop_drive']
        self.assertEqual(['PIT_REQUESTED', 'PIT_ENTRY', 'PIT_SPEED_LIMITED', 'PIT_APPROACH', 'PIT_STOPPED', 'PIT_SERVICING', 'PIT_RELEASE', 'PIT_EXIT', 'PIT_MERGE', 'RACING'], run['states'])
        self.assertEqual([m for m, _ in SOUNDS], [c['marker'] for c in run['cues']])
        self.assertEqual({2}, {c['kart'] for c in run['cues']}, 'the sounds are the second human\'s')
        self.assertEqual({.75}, {c['gain'] for c in run['cues']})
        self.assertEqual(['confirm'], [r['sound'] for r in run['requests']])
        self.assertEqual({'services': 1, 'cues': 6, 'heard': 6, 'refused': 0, 'masked': 0, 'taken': 0, 'late': 0, 'unseen': 0, 'far': 0}, {k: run['counts'][k] for k in ('services', 'cues', 'heard', 'refused', 'masked', 'taken', 'late', 'unseen', 'far')})
        self.assertEqual(0, run['errors'])
        times = {e['event']: e['time'] for e in self.stop['timeline']}
        self.assertEqual(['on', 'off'], [e['event'] for e in run['limiter']['edges']], 'the second human engages and releases the limit like the first')
        self.assertEqual(['PIT_SPEED_LIMITED', 'PIT_MERGE'], [e['state'] for e in run['limiter']['edges']])
        self.assertEqual({2}, {e['kart'] for e in run['limiter']['edges']})
        self.assertGreater(run['limiter']['edges'][1]['t'], run['limiter']['edges'][0]['t'] + 20, 'the release comes at the end of the lane, not at its start')
        service = run['sync'][0]
        self.assertLess(service['max_deviation_m'], .0005)
        for x in service['sounds']:
            self.assertGreaterEqual(x['lag_frames'], -.5, x)
            self.assertLessEqual(x['lag_frames'], self.stop['sync']['tolerance_frames'], x)

    def test_the_main_menu_in_the_middle_of_a_service_leaves_no_pit_voice_and_no_duck(self):
        lines = self.stop['menu']['lines']
        begin = next(l for l in lines if 'MENU in the middle' in l)
        self.assertIn('ducks=[pit_service]', begin)
        self.assertIn('duck=0.708', begin)
        self.assertIn('pit voices 1', begin, 'a wheel sound was sounding when the command came')
        after = lines[lines.index(begin) + 1:]
        stop = next(l for l in after if l.startswith('AUDIO_STOP'))
        reset = next(l for l in after if l.startswith('MUSIC_RESET'))
        self.assertIn('pit_voices before=1 after=0', stop)
        self.assertIn('ducks_before=[pit_service] duck_before=0.708', reset, 'the duck of the torn-down race was still there when the menu took over')
        self.assertIn('ducks_after=[] duck_after=1.000', reset)

    def test_the_sound_and_the_picture_are_in_step_frame_by_frame(self):
        sync = self.stop['sync']
        self.assertEqual(3, len(sync['stops']['services']))
        services = [(name, entry) for name in ('pit', 'crew', 'stops') for entry in sync[name]['services']]
        self.assertEqual(5, len(services))
        lags = []
        for name, entry in services:
            self.assertLess(entry['max_deviation_m'], .0005, 'the objects of the crew are where service_motion.sample puts them (the function the markers are read from)')
            self.assertGreater(entry['rows'], 150, 'one line per rendered frame of the service')
            self.assertEqual([m for m, _ in SOUNDS], [x['marker'] for x in entry['sounds']])
            for x in entry['sounds']:
                lags.append(x['lag_frames'])
                self.assertGreaterEqual(x['lag_frames'], -.5, (name, x))                     # the sound is never later than the picture
                self.assertLessEqual(x['lag_frames'], sync['tolerance_frames'], (name, x))
                self.assertTrue(x['granted'] is None or x['granted'], (name, x))
        self.assertEqual(30, len(lags))
        self.assertLessEqual(sum(1 for lag in lags if lag > .5), 4, 'at most one sound in six comes one frame before the picture; all others share its frame')
        self.assertLessEqual(max(lags), 1.1)

    def test_three_stops_in_a_row_each_with_its_six_sounds_and_nothing_left(self):
        lines = self.stop['stops']['lines']
        over = [l for l in lines if 'is over' in l]
        self.assertEqual(3, len(over))
        for n, line in enumerate(over, 1):
            self.assertIn('services=%d cues=%d heard=%d refused=0 masked=0 taken=0 late=0 unseen=0 far=0' % (n, 6 * n, 6 * n), line)
            self.assertIn('pit voices 0', line)
            self.assertIn('ducks=[]', line)
            self.assertIn('duck=1.000', line)

    def test_a_pause_does_not_move_the_service_and_an_abort_leaves_nothing(self):
        lines = {k: next(l for l in self.stop['abort']['lines'] if k in l) for k in ('PAUSE', 'RESUME', 'ABORT in', 'ABORT_CHECK')}
        self.assertIn('service 0.300 (was 0.300)', lines['RESUME'], 'two seconds of pause: the service stands where it stood')
        self.assertIn('cues=2', lines['PAUSE'])
        self.assertIn('cues=2', lines['RESUME'])
        self.assertIn('ducks=[pit_service]', lines['PAUSE'])
        floor = self.stop['music']['duck_floor_linear']
        for key in ('PAUSE', 'RESUME', 'ABORT in'):
            duck = float(re.search(r'duck=([\d.]+)', lines[key]).group(1))
            self.assertGreater(duck, .7, 'the music gives way by 3 dB and is never faded out')
            self.assertAlmostEqual(floor, duck, delta=.002)
        check = lines['ABORT_CHECK']
        self.assertIn('new session=true', check)
        self.assertIn('kart 1 pit state RACING', check)
        self.assertIn('services=0 cues=0', check)
        self.assertIn('ducks=[]', check)
        self.assertIn('duck=1.000', check)
        self.assertIn('pit voices 0', check)

    def test_the_music_gives_way_by_three_decibels_and_comes_back(self):
        ab = self.stop['music']['ab10']
        self.assertEqual(1, ab['services'])
        self.assertAlmostEqual(.8 * self.stop['music']['duck_floor_linear'], ab['duck_gain'], delta=.002)
        self.assertEqual(.8, ab['restored_gain'])

    def test_the_stop_lasts_what_the_game_says(self):
        t = {e['event']: e['time'] for e in self.stop['timeline'] if e['event'] in ('PIT_SERVICING', 'PIT_RELEASE')}
        self.assertAlmostEqual(self.stop['duration_s'] + .5, t['PIT_RELEASE'] - t['PIT_SERVICING'], delta=.03, msg='the service duration plus the chief\'s check of 0.5 s (pitstop.json release_check)')

    def test_the_limiter_edges_fall_on_the_states_of_the_real_stop(self):
        lim = self.stop['limiter']
        times = {e['event']: e['time'] for e in self.stop['timeline']}
        self.assertEqual(['on', 'off'], [e['event'] for e in lim['edges']])
        self.assertEqual(['PIT_SPEED_LIMITED', 'PIT_MERGE'], [e['state'] for e in lim['edges']], 'engaged on the one step of PIT_SPEED_LIMITED, released on the first step of PIT_MERGE')
        self.assertAlmostEqual(times['PIT_SPEED_LIMITED'], lim['edges'][0]['t'], delta=1 / 60 + .006)
        self.assertAlmostEqual(times['PIT_MERGE'], lim['edges'][1]['t'], delta=1 / 60 + .006)
        self.assertGreater(times['RACING'] - lim['edges'][1]['t'], 0, 'released before the kart is back on the track')
        self.assertLess(times['RACING'] - lim['edges'][1]['t'], .25, 'and not earlier than the last two metres of the lane')
        self.assertTrue(all(e['kart'] == 1 and not e['registered'] and not e['granted'] for e in lim['edges']), 'the player kart only; no sound is registered, so nothing was asked of the voice service')
        self.assertEqual({'on': 0, 'off': 0, 'silent': 2, 'refused': 0, 'joined': 0}, lim['counts'])
        self.assertEqual(6, self.stop['counts']['cues'], 'the limiter is no crew sound: the six sounds of the service are the same')

    def test_the_request_and_the_counters(self):
        self.assertEqual(['request'], [r['marker'] for r in self.stop['requests']])
        self.assertEqual('confirm', self.stop['requests'][0]['sound'])
        self.assertEqual({'services': 1, 'cues': 6, 'heard': 6, 'refused': 0, 'masked': 0, 'taken': 0, 'late': 0, 'unseen': 0, 'far': 0, 'requests': 1, 'cancels': 0, 'picks': 0}, self.stop['counts'])


class Wiring(unittest.TestCase):
    def test_the_session_carries_the_recorder_and_the_counters(self):
        session = (ROOT / 'game/core/audio/session.lua').read_text()
        self.assertIn('result.on_pit_cue=function(kart,marker,sound_id,gain,pan,service,pit_state,duration,granted,taken)', session)
        self.assertIn('AUDIO_STOP pit_voices before=%d after=%d voices_after=%d', session)
        music = (ROOT / 'game/core/audio/music.lua').read_text()
        self.assertIn('MUSIC_RESET preserve=%s ducks_before=[%s] duck_before=%.3f ducks_after=[%s] duck_after=%.3f', music)
        self.assertIn('AUDIO_PIT %.3f,%d,%s,%s,%.3f,%.2f,%.4f,%s,%.2f,%s,%s', session)
        self.assertIn('AUDIO_PIT_COUNTS services=%d cues=%d heard=%d refused=%d masked=%d taken=%d late=%d unseen=%d far=%d requests=%d cancels=%d picks=%d', session)
        self.assertIn('require("game.core.audio.pit").step(state,session)', session)
        self.assertIn('result.on_pit_limiter=function(kart,event,sound_id,pit_state,registered,granted)', session)
        self.assertIn('AUDIO_LIMITER %.3f,%d,%s,%s,%s,%s,%s', session)
        self.assertIn('AUDIO_LIMITER_COUNTS on=%d off=%d silent=%d refused=%d joined=%d', session)

    def test_no_word_the_sprint3_guards_forbid(self):
        text = (ROOT / 'game/core/audio/pit.lua').read_text()
        self.assertNotIn('puff', text)
        self.assertNotIn('relevance', text)


if __name__ == '__main__':
    unittest.main()
