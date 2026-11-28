"""Sprint 4 / S4-03: the audio baseline tool (tools/audio_pipeline/baseline.py), tested with logs, samples and runs whose answer is known.
  * the log parser reads AUDIO_DEBUG (voices, loops, peak, audio update time), RENDER_BENCHMARK, the RR_EV phases (load time), the sound device and the problem lines,
    and counts a missing marker as missing;
  * the window statistics turn two process samples into cores per thread, audio-thread cores, RSS and GPU engine time, and a window with too few samples is NOT MEASURED;
  * the recording metrics find peak, loudness, clipping and silence of a known tone, and call an all-zero recording silent (a silent null sink must never count as audio);
  * a run that is not valid (screen locked, loud machine, no GPU proof) is never accepted and never enters the summary;
  * every scenario carries one fixed configuration: same seed, same profile, same resolution, no save, and the first-occurrence rule of Defold config keys cannot be defeated by a duplicate;
  * source guards: the tool writes below the directory it is given, never touches game.project, kills nothing by name."""
import contextlib
import csv
import io
import json
import shutil
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import baseline as bl  # noqa: E402

try:
    import numpy  # noqa: F401
    import soundfile  # noqa: F401
    HAVE_AUDIO = True
except ImportError:
    HAVE_AUDIO = False

LOG = '''INFO:GRAPHICS: Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)
INFO:SOUND:   nSamplesPerSec:   48000
INFO:SOUND:        useThread:   1
INFO:ENGINE: Initialised sound device 'default'
DEBUG:SCRIPT: RR_EV {"event":"phase","phase":"countdown","w":1010.5}
DEBUG:SCRIPT: RR_EV {"event":"phase","phase":"racing","w":1014.25}
DEBUG:SCRIPT: AUDIO_DEBUG speed=0.50 low=0.10 high=0.20 pitch=1.00 surface=road zone=arena voices=10 loops=9 tyre_loops=1 peak=12 update_ms=1.500 mean_ms=0.400 p95_ms=1.00
DEBUG:SCRIPT: AUDIO_DEBUG speed=0.90 low=0.10 high=0.20 pitch=1.50 surface=road zone=arena voices=14 loops=11 tyre_loops=2 peak=18 update_ms=4.250 mean_ms=0.450 p95_ms=1.00
DEBUG:SCRIPT: RENDER_BENCHMARK {"frames":6000,"fps":100.0,"median_ms":9.5,"p95_ms":15.0,"p99_ms":19.0,"max_ms":30.0,"racing_valid":true,"sample_scope":"racing","hardware":"hardware","width":1280,"height":720,"racers":12}
ERROR:DLIB: /x/socket_posix.cpp( 266 ): SOCKET: Unknown result code 19
WARNING:SOUND: bank race could not be loaded
AUDIO_FIXTURE_PASS peak=14
'''


def rows(start, seconds, ticks_per_s, rss=400000):
    """Process samples every 0.5 s: the Main thread burns one core, the `sound` thread 0.05 core, the system is 40 percent busy."""
    out = []
    for i in range(int(seconds * 2) + 1):
        t = start + i * .5
        out.append({'t': t, 'rss_kib': rss + i, 'hwm_kib': rss + i, 'threads': 18, 'busy': int(i * 50 * .40 * 24 / 10 * 10), 'total': int(i * 50 * 24 / 10 * 10),
                    'ticks': {'Main#1': int(i * .5 * ticks_per_s), 'sound#7': int(i * .5 * ticks_per_s * .05)},
                    'drm': {'driver': 'amdgpu', 'gfx_ns': int(i * .5 * 3e8), 'vram_kib': 170000, 'gtt_kib': 250000, 'clients': 1}})
    return out


class ParseLog(unittest.TestCase):
    def test_fields(self):
        r = bl.parse_log(LOG, 1000.0)
        self.assertEqual((r['audio_debug']['voices_median'], r['audio_debug']['voices_max'], r['audio_debug']['managed_peak']), (12.0, 14, 18))
        self.assertEqual((r['audio_debug']['update_ms_peak'], r['audio_debug']['loops_max'], r['audio_debug']['tyre_loops_max']), (4.25, 11, 2))
        self.assertEqual(r['load_s'], {'to_countdown': 10.5, 'to_racing': 14.25})
        self.assertEqual(r['sound_device'], {'rate': 48000, 'thread': True, 'device': 'default'})
        self.assertEqual(r['render_benchmark']['median_ms'], 9.5)
        self.assertEqual(r['gpu_log'], 'AMD Radeon 890M Graphics (RADV STRIX1)')
        self.assertTrue(r['markers']['AUDIO_FIXTURE_PASS'] and not r['markers']['MUSIC_MENU_PASS'])

    def test_problem_lines_split_audio_from_the_rest(self):
        r = bl.parse_log(LOG, 1000.0)
        self.assertEqual(r['problem_lines']['total'], 1)                 # the private-namespace socket noise is not a problem
        self.assertEqual(r['problem_lines']['audio_related'], 1)
        self.assertIn('bank race', r['problem_lines']['first'][0])

    def test_empty_log_is_not_measured_not_zero(self):
        r = bl.parse_log('', 5.0)
        self.assertIsNone(r['audio_debug'])
        self.assertIsNone(r['render_benchmark'])
        self.assertEqual(r['load_s'], {'to_countdown': None, 'to_racing': None})
        self.assertFalse(any(r['markers'].values()))


class Window(unittest.TestCase):
    def test_cores_threads_and_gpu(self):
        samples = rows(100.0, 30, bl.HZ)
        w = bl.window_stats(samples, 100.0, 130.0)
        self.assertAlmostEqual(w['cpu_cores_total'], 1.05, places=2)
        self.assertAlmostEqual(w['cpu_cores_audio_threads'], .05, places=2)       # only the thread named `sound`
        self.assertEqual(next(iter(w['cpu_top_threads'])), 'Main')
        self.assertAlmostEqual(w['gpu_gfx_busy_pct'], 30.0, places=1)              # 3e8 ns of engine time per second
        self.assertEqual((w['rss_mib_start'], w['threads_max']), (round(400000 / 1024, 1), 18))
        self.assertGreater(w['rss_mib_end'], w['rss_mib_start'])

    def test_a_replaced_thread_is_neither_negative_nor_lost(self):
        # the sound thread (tid 7) is replaced by a new one (tid 9) in the middle of the window; both burn 5 percent of a core while they exist
        samples = rows(100.0, 30, bl.HZ)
        for i, r in enumerate(samples):
            half = len(samples) // 2
            r['ticks'].pop('sound#7')
            if i < half:
                r['ticks']['sound#7'] = int(i * .5 * bl.HZ * .05)
            else:
                r['ticks']['sound#9'] = int((i - half) * .5 * bl.HZ * .05)
        w = bl.window_stats(samples, 100.0, 130.0)
        self.assertGreater(w['cpu_cores_audio_threads'], 0)
        self.assertAlmostEqual(w['cpu_cores_audio_threads'], .05, delta=.01)
        self.assertEqual(w['thread_churn'], 2)                                   # one thread gone, one new

    def test_raw_samples_are_kept_and_readable(self):
        import gzip
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 's.csv.gz'
            bl.save_samples(rows(0.0, 2, bl.HZ), path)
            with gzip.open(path, 'rt', newline='') as f:
                data = list(csv.DictReader(f))
        self.assertEqual(len(data), 5)
        self.assertEqual(json.loads(data[2]['ticks_by_thread'])['Main#1'], bl.HZ // 1)
        self.assertEqual(data[0]['gpu_gfx_ns'], '0')

    def test_too_few_samples(self):
        self.assertIsNone(bl.window_stats(rows(100.0, 0.5, bl.HZ), 100.0, 101.0))
        self.assertIsNone(bl.window_stats([], 0, 1))

    def test_other_cpu_is_system_busy_minus_the_engine(self):
        w = bl.window_stats(rows(0.0, 20, bl.HZ), 0.0, 20.0)
        self.assertGreater(w['system_busy_pct'], w['other_cpu_pct'])
        self.assertGreaterEqual(w['other_cpu_pct'], 0)


@unittest.skipUnless(HAVE_AUDIO and shutil.which('ffmpeg'), 'numpy, soundfile and ffmpeg are required')
class Recording(unittest.TestCase):
    def tone(self, path, seconds=4, amplitude=.25, rate=48000, silent_tail=0.0):
        import struct, math
        with wave.open(str(path), 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate)
            frames = bytearray()
            for i in range(int(seconds * rate)):
                v = int(amplitude * 32767 * math.sin(2 * math.pi * 440 * i / rate)) if i < int((seconds - silent_tail) * rate) else 0
                frames += struct.pack('<hh', v, v)
            w.writeframes(bytes(frames))

    def test_known_tone(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 't.wav'
            self.tone(p)
            m = bl.recording_metrics(p, 0.5, 3.5)
        self.assertAlmostEqual(m['peak_dbfs'], -12.04, delta=.2)
        self.assertEqual((m['clipped_samples'], m['silent']), (0, False))
        self.assertLess(m['window_integrated_lufs'], -10)
        self.assertLess(m['longest_silence_s'], .05)

    def test_silence_is_silent_and_a_gap_is_found(self):
        with tempfile.TemporaryDirectory() as d:
            z = Path(d) / 'z.wav'
            self.tone(z, amplitude=0)
            self.assertTrue(bl.recording_metrics(z, 0, 3)['silent'])
            g = Path(d) / 'g.wav'
            self.tone(g, seconds=6, silent_tail=2.5)
            m = bl.recording_metrics(g, 0.2, 5.8)
        self.assertFalse(m['silent'])
        self.assertGreater(m['longest_silence_s'], 2.0)


class Protocol(unittest.TestCase):
    def test_every_scenario_has_the_same_fixed_conditions(self):
        for s in bl.SCENARIOS:
            conf = dict(c.split('=', 1) for c in bl.configs_of(s))
            self.assertEqual(len(conf), len(bl.configs_of(s)), s['id'] + ': a duplicate key would be ignored by Defold (first occurrence wins)')
            self.assertEqual(conf['racing.race_seed'], '731')
            self.assertEqual(conf['racing.difficulty'], 'legendary_set' if s['id'] == 'AB-12' else 'headliner')            # AB-12 (S4-39) is the eleven-lap race: the one named exception
            self.assertIn(conf['racing.preferences'], ('audio-baseline', 'audio_probe'))            # never the player's own save
            self.assertEqual((conf['display.width'], conf['display.height'], conf['display.fullscreen']), ('1280', '720', '0'))
            self.assertEqual(conf['racing.audio_debug'], '1')
            self.assertEqual(conf['racing.track'], s['track'])
            self.assertEqual(conf['profiler.port'], '0')

    def test_ids_are_unique_and_tiers_cover_the_package_cases(self):
        ids = [s['id'] for s in bl.SCENARIOS]
        self.assertEqual(len(ids), len(set(ids)))
        cases = ' '.join(s['cases'] for s in bl.SCENARIOS if s['tier'] == 1)
        for needed in ('Einzelkart', 'volles Feld', 'Pitstop', 'Final Lap', 'Menüs', 'Neustart'):
            self.assertIn(needed, cases)

    def test_bench_scenarios_measure_a_60_second_window_after_30_seconds(self):
        conf = dict(c.split('=', 1) for c in bl.configs_of(bl.BY_ID['AB-01']))
        self.assertEqual((conf['racing.benchmark_warmup'], conf['racing.benchmark_seconds'], conf['racing.benchmark_racing']), ('30', '90', '1'))
        self.assertEqual(conf['racing.vsync'], '0')

    def test_probe_scenarios_name_their_pass_marker(self):
        for s in bl.SCENARIOS:
            if s['kind'] != 'bench':
                self.assertTrue(s.get('marker'), s['id'])


class Report(unittest.TestCase):
    def run_json(self, label, scenario, accepted, fps):
        return {'label': label, 'scenario': scenario, 'kind': 'bench', 'track': 'iron_chorus', 'wall_s': 120.0, 'accepted': accepted,
                'render_benchmark': {'fps': fps, 'median_ms': 1000 / fps, 'p95_ms': 15.0, 'p99_ms': 19.0, 'max_ms': 30.0, 'racers': 12, 'render_width': 1280, 'render_height': 720},
                'window': {'rss_mib_start': 400.0, 'rss_mib_end': 410.0, 'rss_mib_max': 411.0, 'cpu_cores_total': 1.05, 'cpu_cores_audio_threads': .05, 'gpu_gfx_busy_pct': 30.0, 'threads_max': 18, 'other_cpu_pct': 3.0},
                'audio_debug': {'voices_median': 12.0, 'voices_max': 14, 'loops_max': 11, 'tyre_loops_max': 2, 'managed_peak': 18, 'update_ms_peak': 4.25, 'update_ms_mean': .45, 'update_ms_p95_bucket': 1.0},
                'load_s': {'to_countdown': 10.5, 'to_racing': 14.25}, 'problem_lines': {'total': 0, 'audio_related': 0}, 'script_errors': 0,
                'recording': {'peak_dbfs': -7.6, 'window_integrated_lufs': -22.0, 'window_true_peak_dbtp': -7.5, 'clipped_samples': 0, 'longest_silence_s': .9, 'window_rms_dbfs': -24.0},
                'screen_bad_samples': 0, 'host': {'gpu': 'AMD Radeon 890M Graphics (RADV STRIX1)'}, 'checks': {'exit_zero': True, 'quiet_start': accepted}}

    def test_only_accepted_runs_enter_the_summary(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            for label, ok, fps in (('AB-01_r1', True, 100.0), ('AB-01_r2', True, 110.0), ('AB-01_r3', True, 90.0), ('AB-01_r4', False, 20.0)):
                (out / 'raw' / label).mkdir(parents=True)
                (out / 'raw' / label / 'run.json').write_text(json.dumps(self.run_json(label, 'AB-01', ok, fps)))
            with contextlib.redirect_stdout(io.StringIO()):
                bl.cmd_report(type('A', (), {'out': str(out)}))
            summary = json.loads((out / 'summary.json').read_text())['AB-01']
            self.assertEqual((summary['valid_runs'], summary['rejected_runs']), (3, 1))
            self.assertEqual((summary['fps']['median'], summary['fps']['min'], summary['fps']['max']), (100.0, 90.0, 110.0))      # the 20 fps run of the rejected attempt is not in it
            with open(out / 'runs.csv', newline='') as f:
                self.assertEqual(len(list(csv.DictReader(f))), 4)


class Combine(unittest.TestCase):
    def series(self, folder, fps_values, cpu):
        folder.mkdir(parents=True)
        header = ['run', 'scenario', 'accepted', 'fps', 'median_ms', 'p95_ms', 'p99_ms', 'max_ms', 'rss_mib_end', 'rss_mib_max', 'cpu_cores', 'cpu_cores_audio_threads', 'gpu_gfx_busy_pct',
                  'voices_median', 'voices_max', 'loops_max', 'voices_managed_peak', 'audio_update_ms_mean', 'audio_update_ms_peak', 'load_to_countdown_s', 'load_to_racing_s',
                  'rec_window_lufs', 'rec_window_true_peak_dbtp', 'rec_clipped_samples', 'audio_problem_lines']
        with open(folder / 'runs.csv', 'w', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(header)
            for i, fps in enumerate(fps_values):
                w.writerow(['AB-01_r%d' % (i + 1), 'AB-01', 'True', fps, 1000 / fps, 15, 20, 30, 400, 401, cpu, .04, 30, 12, 14, 11, 20, .45, 8, 2.7, 5.7, -22.1, -7.0, 0, 0])
            w.writerow(['AB-01_r9', 'AB-01', 'False', 5, 200, 0, 0, 0, 0, 0, 9, 9, 9, 99, 99, 99, 99, 9, 9, 9, 9, 0, 0, 0, 0])      # a rejected run must not count

    def test_series_are_compared_and_a_wrong_cpu_series_is_not_used(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            self.series(out / 's1', [80.0, 90.0, 100.0], 1.03)
            self.series(out / 's2', [72.0, 81.0, 90.0], 1.04)
            with contextlib.redirect_stdout(io.StringIO()):
                bl.cmd_combine(type('A', (), {'out': str(out / 'o'), 'series': ['s1=' + str(out / 's1'), 's2=' + str(out / 's2')], 'cpu_invalid': ['s1']}))
            data = json.loads((out / 'o' / 'baseline-summary.json').read_text())
            one = data['scenarios']['AB-01']
        self.assertEqual(one['s1']['valid_runs'], 3)
        self.assertEqual(one['s1']['fps'], {'median': 90.0, 'min': 80.0, 'max': 100.0, 'n': 3})          # the rejected 5 fps run is not in it
        self.assertTrue(one['s1']['cpu_cores'].startswith('NOT MEASURED'))                                  # the series with the wrong CPU columns
        self.assertEqual(one['s2']['cpu_cores']['median'], 1.04)
        rep = data['repeatability']['AB-01']['fps']
        self.assertEqual((rep['median_a'], rep['median_b'], rep['difference_pct']), (90.0, 81.0, -10.0))
        self.assertAlmostEqual(rep['spread_a_pct'], 22.22, places=1)
        self.assertEqual(data['repeatability']['AB-01']['voices_median']['difference_pct'], 0.0)


class SourceGuards(unittest.TestCase):
    def test_the_tool_does_not_edit_the_game_or_kill_by_name(self):
        text = (ROOT / 'tools/audio_pipeline/baseline.py').read_text()
        self.assertNotRegex(text, r'write_text\([^)]*game\.project')
        self.assertNotIn('pkill', text)
        self.assertNotIn('killall', text)
        self.assertIn("ensure_private_netns", text)                                 # a debug engine's service listens on every interface
        self.assertIn('VK_DRIVER_FILES', text)                                      # the NVIDIA driver is never opened by the engine


if __name__ == '__main__':
    unittest.main()
