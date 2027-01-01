"""S4-37: the lifecycle of the audio across the whole game. The engine journeys (tools/audio_pipeline/life_journey.py: boot, a tour over five tracks twice, the same track eight times, a real finished race with the
Riff Rewind replay) were recorded by game/core/audio/life.lua; tests/fixtures/audio_lifecycle/*.log hold their AUDIO_LIFE lines, docs/engineering/audio-sprint-4/audio-lifecycle-log.csv and
audio-lifecycle-report.json are made from them (life_report.py). This test holds: the Lua suite (the regression of the race music kept as the menu bed, the recorder's line) on both interpreters; the report tool on
defects made here; the committed CSV against a fresh run over the committed logs; the acceptance numbers; the wiring (the recorder is development only and writes nothing of the game); the paths the package touches."""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import lua_suite  # noqa: E402
import life_report as report_tool  # noqa: E402

DOCS = ROOT / 'docs/engineering/audio-sprint-4'
CSV_PATH = DOCS / 'audio-lifecycle-log.csv'
REPORT_PATH = DOCS / 'audio-lifecycle-report.json'
LOGS = ROOT / 'tests/fixtures/audio_lifecycle'
LIFE = (ROOT / 'game/core/audio/life.lua').read_text()
SERVICE = (ROOT / 'game/core/audio/service.lua').read_text()
SESSION = (ROOT / 'game/core/audio/session.lua').read_text()
MUSIC = (ROOT / 'game/core/audio/music.lua').read_text()


def code_of(text):
    return re.sub(r'--[^\n]*', '', text)


def run_lane(suite, interpreter=None):
    source = lua_suite.PRELUDE + "package.path='./?.lua;'..package.path\nrequire '%s'" % suite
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


class LuaSuite(unittest.TestCase):
    def test_the_lifecycle_suite_runs_on_both_interpreters(self):
        code, output = run_lane('tests.audio_lifecycle')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO LIFECYCLE PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_lifecycle_suite_under_the_engine_vm(self):
        code, output = run_lane('tests.audio_lifecycle', 'luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO LIFECYCLE PASS', output)


def line(**kw):
    """One AUDIO_LIFE line as game/core/audio/life.lua writes it; the keywords override a clean menu snapshot."""
    f = dict(seq=1, tag='quiet', t=1000.0, shell='MAIN_MENU', rev=3, voices=1, loops=1, sfx=0, ambience=0, ui=0, music_voices=1, by_bank='music_menu:1', components=1, without_id=0, dups=0, engines='0/0/0',
             started=1, ended=0, stopping=0, unconfirmed=0, stale=0, play_failures=0, stop_failures=0, denied=0, evictions=0, peak=3, stops_pending='-', stops_lost='-', banks='music_menu,ui', mode='menu',
             cur='menu_main:yes', out='-:-', menu='-:-', sting='-:-', dest='-', fade=0, sting_out=0, loaded='music_menu', retiring='-', loading='-', pending='-', lua_kb=8000, audio_entries=900,
             audio_top='music:100', rss_kb=300000, hwm_kb=320000)
    f.update(kw)
    return 'DEBUG:SCRIPT: AUDIO_LIFE ' + ' '.join('%s=%s' % (k, v) for k, v in f.items())


def rows_for(*lines):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'boot.log'
        path.write_text('\n'.join(lines) + '\n')
        return report_tool.check_rows(report_tool.rows_of('boot', path))


class ReportTool(unittest.TestCase):
    """The checks of the report tool, on defects made here."""

    def codes(self, **kw):
        return rows_for(line(**kw))[0]['findings'].split()

    def test_a_clean_menu_has_no_finding(self):
        self.assertEqual([], self.codes())

    def test_a_loop_that_started_and_never_ended_is_an_account_error(self):
        self.assertIn('LOOP_ACCOUNT', self.codes(started=5, ended=2, loops=1))

    def test_a_voice_without_an_id_or_two_on_one_component(self):
        self.assertIn('HANDLES', self.codes(without_id=1))
        self.assertIn('HANDLES', self.codes(dups=1))

    def test_an_engine_started_twice(self):
        self.assertIn('ENGINE_DOUBLE', self.codes(shell='RACE', engines='2/1/4', banks='race,iron_chorus', by_bank='iron_chorus:2', voices=10, loops=10, started=10))

    def test_an_engine_left_over_in_a_menu(self):
        self.assertIn('ENGINE_LEFT', self.codes(engines='1/1/0'))

    def test_the_race_bank_left_attached_in_a_menu(self):
        self.assertIn('RACE_BANK_LEFT', self.codes(banks='music_menu,race,ui'))
        self.assertIn('RACE_VOICES_LEFT', self.codes(by_bank='iron_chorus:2,music_menu:1', voices=3, loops=3, started=3))

    def test_a_crossfade_that_never_ended(self):
        self.assertIn('CROSSFADE_REST', self.codes(out='old_cue:yes'))
        self.assertIn('CROSSFADE_REST', self.codes(fade=1))
        self.assertIn('CROSSFADE_REST', self.codes(sting='victory_sting:yes'))
        self.assertIn('CROSSFADE_REST', self.codes(retiring='music_x'))

    def test_a_stop_still_waiting_at_a_quiet_point(self):
        self.assertIn('STOP_PENDING', self.codes(stopping=1, stops_pending='confirmx1'))
        self.assertNotIn('STOP_PENDING', self.codes(stopping=1, stops_pending='engine_lowx1'))      # a race that was torn down: its collection takes the stops with it

    def test_a_lost_stop_of_a_menu_sound_is_a_finding_of_a_race_sound_a_note(self):
        self.assertIn('STOP_UNCONFIRMED', self.codes(unconfirmed=1, stops_lost='confirmx1'))
        rows = rows_for(line(unconfirmed=1, stops_lost='engine_low(paused)x1'))
        self.assertEqual('', rows[0]['findings'])
        self.assertIn('STOP_LOST_WITH_COLLECTION', rows[0]['notes'])

    def test_every_sound_of_a_race_bank_is_a_race_sound_and_no_menu_sound_is(self):
        """The registry says what belongs to a race, so a sound added later is not taken for a menu sound (`press_thud`, Sprint 6.5)."""
        sounds = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
        self.assertEqual([], [n for n, entry in sounds.items() if entry['bank'] != 'ui' and not report_tool.race_sound(n)])
        self.assertTrue(report_tool.race_sound('press_thud'))
        self.assertFalse(report_tool.race_sound('confirm'))
        self.assertFalse(report_tool.race_sound('razorline_riot_preview'))

    def test_the_last_race_remembered_weakly_is_not_counted_as_held_by_the_sound_modules(self):
        """`presentation` keeps the last race by a weak reference; the recorder follows it (Sprint 6.5)."""
        ends = [line(tag='end', seq=i, t=1000.0 + i, audio_entries=900 + (60000 if i % 2 else 0), audio_top='presentation:60000,music:100' if i % 2 else 'music:100') for i in range(20)]
        grown = report_tool.growth(rows_for(*ends))['race_end']
        self.assertEqual([900, 900], grown['audio_entries'])
        self.assertEqual(0, grown['audio_entries_slope_per_race'])

    def test_engine_instances_nothing_accounts_for_are_a_leak(self):
        flood = line(tag='flood') + ' engine_free=40 engine_held=8 unmanaged=7 pending_stops=0 flood_plays=60'
        self.assertIn('UNMANAGED_INSTANCES', rows_for(flood)[0]['findings'].split())
        ok = line(tag='flood') + ' engine_free=47 engine_held=1 unmanaged=0 pending_stops=0 flood_plays=60'
        self.assertEqual('', rows_for(ok)[0]['findings'])
        explained = line(tag='flood') + ' engine_free=45 engine_held=3 unmanaged=2 pending_stops=2 flood_plays=60'
        self.assertEqual('', rows_for(explained)[0]['findings'])         # two stops that are still on their way hold their instances until they are answered

    def test_the_lost_stops_are_booked_to_the_end_of_the_race_that_caused_them(self):
        def row(tag, shell, unconfirmed=0, started=1):
            return dict(journey='j', tag=tag, shell=shell, unconfirmed=unconfirmed, started=started)
        rows = [row('end', 'RACE_INTRO', 0), row('end', 'RACE_INTRO', 0), row('end', 'TRACK_SELECT', 0), row('quiet', 'TRACK_SELECT', 9), row('end', 'RACE_LOADING', 9, started=0)]
        result = report_tool.lost_stops(rows)
        self.assertEqual({'RACE_INTRO': 2, 'TRACK_SELECT': 1}, result['race_ends_into'])
        self.assertEqual({'TRACK_SELECT': 9}, result['lost_stops_after_end_into'])

    def test_the_resource_listing_of_the_engine_is_read(self):
        import struct

        def text(s):
            raw = s.encode()
            return struct.pack('<H', len(raw)) + raw
        data = text('RESS') + text('/a/b.oggc') + text('.oggc') + struct.pack('<III', 1000, 900, 2) + text('/a/c.soundc') + text('.soundc') + struct.pack('<III', 40, 40, 3)
        rows = report_tool.parse_resources(data)
        self.assertEqual([('/a/b.oggc', '.oggc', 1000, 900, 2), ('/a/c.soundc', '.soundc', 40, 40, 3)], rows)
        summary = report_tool.resource_summary(rows)
        self.assertEqual((1, 1000, 2), (summary['sound_data_count'], summary['sound_data_bytes'], summary['sound_data_refs']))
        self.assertEqual((1, 40), (summary['sound_count'], summary['sound_bytes']))
        with self.assertRaises(ValueError):
            report_tool.parse_resources(text('NOPE'))

    def test_a_sound_resource_that_survives_a_scene_change_is_a_difference(self):
        def row(count, size, components):
            return dict(shell='MAIN_MENU', banks='music_menu,ui', music_loaded='music_menu', sound_data=count, sound_data_bytes=size, sound_components=components)
        same = report_tool.engine_resources([row(13, 1032928, 14), row(13, 1032928, 14), row(13, 1032928, 14)])
        self.assertEqual([], same['differences'])
        leak = report_tool.engine_resources([row(13, 1032928, 14), row(14, 1040000, 15), row(13, 1032928, 14)])
        self.assertEqual(1, len(leak['differences']))
        self.assertEqual([(13, 1032928, 14), (14, 1040000, 15)], leak['differences'][0]['seen'])

    def test_the_slope_of_a_series(self):
        self.assertAlmostEqual(2.0, report_tool.slope([1, 3, 5, 7, 9]), places=6)
        self.assertEqual(0.0, report_tool.slope([4, 4, 4, 4]))
        self.assertEqual(0.0, report_tool.slope([1, 2]))


@unittest.skipUnless(LOGS.is_dir() and CSV_PATH.is_file(), 'no committed journeys')
class Journeys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(csv.DictReader(open(CSV_PATH, encoding='utf-8')))
        cls.report = json.loads(REPORT_PATH.read_text())

    def test_the_committed_csv_is_made_from_the_committed_logs(self):
        rows, report = report_tool.build(LOGS)
        with tempfile.TemporaryDirectory() as tmp:
            report_tool.write(rows, report, Path(tmp) / 'a.csv', Path(tmp) / 'a.json')
            self.assertEqual((Path(tmp) / 'a.csv').read_bytes(), CSV_PATH.read_bytes())
            self.assertEqual((Path(tmp) / 'a.json').read_bytes(), REPORT_PATH.read_bytes())

    def test_every_journey_of_the_task_was_run(self):
        journeys = self.report['journeys']
        for name in ('boot', 'tour', 'endurance', 'finish'):
            self.assertIn(name, journeys)
        shells = set().union(*(set(j['screens']) for n, j in journeys.items() if n != 'before_fix'))
        for shell in ('INTRO', 'TITLE', 'MAIN_MENU', 'SETTINGS', 'CREDITS', 'TRACK_SELECT', 'DIFFICULTY', 'RACE_LOADING', 'RACE_INTRO', 'RACE', 'PAUSE', 'RACE_FINISH', 'REWIND_OFFER', 'REWIND_PLAY', 'RESULTS'):
            self.assertIn(shell, shells, shell)
        self.assertGreaterEqual(journeys['tour']['snapshots'], 150)
        self.assertGreaterEqual(journeys['endurance']['snapshots'], 1000)

    def test_no_journey_has_a_finding(self):
        for name, journey in self.report['journeys'].items():
            if name == 'before_fix':
                continue
            self.assertEqual({}, journey['findings'], name)
        self.assertEqual([], [(r['journey'], r['seq'], r['findings']) for r in self.rows if r['findings'] and r['journey'] != 'before_fix'])

    def test_the_engine_holds_nothing_the_registry_does_not_know(self):
        floods = 0
        for name, journey in self.report['journeys'].items():
            u = journey['unmanaged']
            if u.get('floods'):
                floods += u['floods']
                self.assertEqual(0, u['max'], name)
                self.assertGreaterEqual(u['engine_free_min'], 30, name)        # the 48 instances: the most a race holds is 15 (peak 33 voices managed)
        self.assertGreaterEqual(floods, 250)

    def test_the_acceptance_criteria_of_the_endurance_run_all_pass(self):
        criteria = self.report['criteria']
        self.assertEqual({'teardown_clean', 'entries_flat_at_teardown', 'voices_floor_constant', 'rss_plateau', 'sound_resources_exact', 'unmanaged_zero'}, set(criteria))
        for name, c in criteria.items():
            self.assertTrue(c.get('pass'), name)
        g = self.report['journeys']['endurance']['growth']['pause_first']
        self.assertEqual(40, g['cycles'])
        floor = g['voices_floor_first_last_third']
        self.assertLessEqual(floor[1], floor[0])                              # a leaked voice never goes away: the floor would rise
        self.assertLess(g['rss_mb_slope_per_cycle'], 0.57)                       # no growth after the warm-up (it is falling: -0.55)
        self.assertLess(g['rss_mb_head_tail'][1] - g['rss_mb_head_tail'][0], 0.57 * (g['warm_cycles'] - 5))
        e = self.report['journeys']['endurance']['growth']['race_end']
        self.assertEqual(120, e['cycles'])
        self.assertLess(abs(e['audio_entries_slope_per_race']), 1)

    def test_the_main_menu_never_plays_a_race_cue_after_the_fix(self):
        menu = [r for r in self.rows if r['journey'] != 'before_fix' and r['shell'] in ('MAIN_MENU', 'TRACK_SELECT', 'DIFFICULTY') and r['tag'] in ('quiet', 'flood')]
        self.assertGreaterEqual(len(menu), 80)
        for r in menu:
            self.assertTrue(r['music_current'].startswith(('menu_main', 'razorline_riot_preview', 'iron_chorus_preview', 'cathedral_of_ash_preview', 'machine_reign_preview', 'frostfire_run_preview')), (r['journey'], r['seq'], r['music_current']))

    def test_every_journey_ran_on_the_reference_gpu(self):
        for name, journey in self.report['journeys'].items():
            self.assertIn('Radeon 890M', journey['device'], name)           # not the NVIDIA card, not a software rasteriser

    def test_the_engines_own_sound_resources_are_the_same_every_time_a_state_comes_round(self):
        points = 0
        for name, journey in self.report['journeys'].items():
            r = journey['engine_resources']
            self.assertEqual([], r['differences'], name)
            points += r['points']
            if name != 'before_fix':
                self.assertEqual([[13, 1032928, 14]], r['main_menu'], name)    # the main menu holds the same 13 sound files after any number of races as after the cold start
        self.assertGreaterEqual(points, 400)

    def test_stops_are_lost_only_where_the_race_collection_is_unloaded(self):
        for name in ('tour', 'endurance'):
            lost = self.report['journeys'][name]['lost_stops']
            self.assertEqual(['RACE_INTRO', 'TRACK_SELECT'], sorted(lost['race_ends_into']))
            self.assertNotIn('RACE_INTRO', lost['lost_stops_after_end_into'])     # a restart keeps the collection: every stop is answered
            self.assertEqual({'TRACK_SELECT'}, set(lost['lost_stops_after_end_into']))
            self.assertEqual(lost['race_ends_into']['RACE_INTRO'], lost['race_ends_into']['TRACK_SELECT'])

    def test_a_refused_start_is_the_rule_of_the_registry_not_a_shortage(self):
        for name, journey in self.report['journeys'].items():
            refused = journey['refused_starts']
            for kind in ('category_full', 'no_bank', 'paused', 'no_component'):
                self.assertNotIn(kind, refused['kinds'], name)
        self.assertLessEqual(self.report['journeys']['finish']['refused_starts']['total'], 3)

    def test_the_same_track_gives_the_same_voices_every_time_it_comes_round(self):
        tracks = self.report['journeys']['tour']['by_track']
        self.assertEqual(5, len(tracks))
        for name, track in tracks.items():
            self.assertEqual(2, track['visits'], name)
            self.assertEqual(1, len(track['voices']), name)                    # the same number of voices on both visits
            self.assertLessEqual(max(track["audio_entries"]) - min(track["audio_entries"]), 60, name)          # the ambience state depends on the zone the kart is in 3 s into the race (up to 37 entries); the endurance run, always the same zone, is flat

    def test_every_loop_that_starts_ends_exactly_once(self):
        for name, journey in self.report['journeys'].items():
            if name == 'before_fix':
                continue
            last = journey['last']
            self.assertEqual(0, last['stopping'], name)
            self.assertEqual(0, last['play_failures'] + last['stop_failures'], name)
        for r in self.rows:
            if r['journey'] != 'before_fix':
                self.assertEqual(int(r['started']) - int(r['ended']), int(r['loops']), (r['journey'], r['seq']))

    def test_only_a_race_collection_swallows_a_stop(self):
        for r in self.rows:
            if r['notes']:
                self.assertTrue(set(re.findall(r'[A-Z_]+', r['notes'])) <= {'STOP_LOST_WITH_COLLECTION'}, r['notes'])

    def test_the_run_before_the_fix_shows_the_defect_and_the_runs_after_it_do_not(self):
        before = self.report['journeys'].get('before_fix')
        self.assertIsNotNone(before)
        self.assertGreaterEqual(before['findings'].get('MUSIC_WRONG_BED', 0), 1)          # the race track's own music on the main menu
        self.assertEqual({}, self.report['journeys']['tour']['findings'])


class Wiring(unittest.TestCase):
    def test_the_recorder_is_development_only_and_off_by_default(self):
        self.assertIn('build.dev_config("racing.audio_life","0")', LIFE)
        self.assertIn('if life.enabled() then life.update(dt) end', SERVICE)
        self.assertIn('require("game.core.audio.life").snapshot("begin")', SESSION)
        self.assertIn('require("game.core.audio.life").snapshot("end")', SESSION)
        self.assertTrue(re.search(r'function M\.snapshot\(tag,extra\)\s*\n\s*if not M\.enabled\(\) then return end', LIFE))

    def test_the_recorder_writes_nothing_of_the_game(self):
        code = code_of(LIFE)
        for word in ('go.set', 'go.delete', 'msg.post', 'physics.', 'sys.save', 'collectionfactory', 'audio.play', 'audio.start_loop', 'audio.stop_loop', 'session.race', 'require("game.app'):
            self.assertNotIn(word, code, word)
        # the only voices it starts are the flood's, only under the switch value `flood`, and they are stopped by id
        self.assertEqual(1, code.count('pcall(sound.play'))
        self.assertIn('if setting()=="flood" and', code)
        self.assertIn('pcall(sound.stop,f.url,{play_id=id})', code)

    def test_the_music_fix_is_the_one_condition(self):
        self.assertIn('M.state.current and M.state.current.id==M.menu_cue then player.suspend_menu(M.state) end', MUSIC)

    def test_the_package_touches_only_audio_paths(self):
        base = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-36 runtime formats, loops and bundle size: scope note', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not base:
            self.skipTest('the S4-36 base commit is not in this history')
        head = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-37', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not head:
            self.skipTest('the S4-37 commits are not made yet')
        changed = subprocess.run(['git', 'diff', '--name-only', base, head], cwd=ROOT, capture_output=True, text=True).stdout.split()
        allowed = re.compile(r'^(game/core/audio/|docs/engineering/audio-sprint-4/|tools/audio_pipeline/|tests/)')
        self.assertEqual([], sorted(f for f in changed if not allowed.match(f)))
        for forbidden in ('game.project', 'game/ui/', 'game/app/', 'game/main/', 'game/core/preferences', 'game/core/rewind', 'game/core/race', 'game/core/pit', 'game/core/progression', 'game/content/audio/'):
            self.assertEqual([], [f for f in changed if f.startswith(forbidden)], forbidden)


class Docs(unittest.TestCase):
    def test_the_qa_document_is_there_and_complete(self):
        text = (DOCS / '13-qa-results.md').read_text()
        for needle in ('Befund', 'audio-lifecycle-log.csv', 'Rollback', 'Endurance', 'life.lua', 'CROSSFADE_REST', 'Vorschau', 'NOT TESTED', 'nichts gehört', 'Abnahme'):
            self.assertIn(needle, text, needle)
        self.assertNotIn('{{', text)


if __name__ == '__main__':
    unittest.main()
