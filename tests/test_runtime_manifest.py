"""S4-36: the audio the game ships. audio-runtime-manifest.csv has one row per sound resource the bundle holds (written by tools/audio_pipeline/runtime_manifest.py from the build's resource graph and the files);
this test holds the rules on it: the format contract (Ogg Vorbis, 44.1 kHz, mono effects, stereo music, nothing else: the only decoders this engine has are the ones the ladder in the real engine proved),
loops without holes or clicks at the wrap, only validated files in the bundle (no candidate, no source, nothing from docs), every registry sound and every music cue present, and the numbers of the
real-engine bench (tests/fixtures/audio_formats_engine_1_14_1.json: which formats decode, what a load costs, what streaming does with the project's settings). The tool itself is tested on defects made here."""
import csv
import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
DOCS = ROOT / 'docs/engineering/audio-sprint-4'
MANIFEST = DOCS / 'audio-runtime-manifest.csv'
REPORT = DOCS / 'audio-runtime-report.json'
BENCH = ROOT / 'tests/fixtures/audio_formats_engine_1_14_1.json'

try:
    import numpy as np
    import soundfile  # noqa: F401
    import runtime_manifest as tool
    HAVE_TOOL = True
except ImportError:
    HAVE_TOOL = False


def rows():
    with open(MANIFEST, encoding='utf-8') as f:
        return list(csv.DictReader(f))


class Manifest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = rows()
        cls.report = json.loads(REPORT.read_text())

    def test_the_columns_and_the_order(self):
        with open(MANIFEST, encoding='utf-8') as f:
            header = next(csv.reader(f))
        self.assertEqual(['bundle_path', 'source_path', 'source_tracked', 'source_sha256', 'build_matches_source', 'archive_bytes', 'archive_stored_bytes', 'class'], header[:8])
        self.assertIn('findings', header)
        self.assertIn('notes', header)
        paths = [r['bundle_path'] for r in self.rows]
        self.assertEqual(sorted(paths), paths)
        self.assertEqual(len(paths), len(set(paths)))

    def test_every_file_is_in_the_format_contract(self):
        self.assertEqual(136, len(self.rows))                # + the two gust sounds (Sprint 6 F05-T10), + the three hot grate sounds (Sprint 6 I01-T10), - the fallback final-lap piece of Thunderforge (SOUND-01)
        for r in self.rows:
            music = '/music/' in r['source_path']
            self.assertEqual('vorbis', r['codec'], r['source_path'])
            self.assertEqual('ogg', r['container'], r['source_path'])
            self.assertEqual('44100', r['sample_rate_hz'], r['source_path'])
            self.assertEqual('2' if music else '1', r['channels'], r['source_path'])
            self.assertTrue(r['source_path'].endswith('.ogg'), r['source_path'])

    def test_no_row_has_a_finding(self):
        self.assertEqual([], [(r['source_path'], r['findings']) for r in self.rows if r['findings']])
        self.assertEqual({}, self.report['findings'])

    def test_what_is_in_the_archive_is_what_was_approved(self):
        for r in self.rows:
            self.assertEqual('yes', r['source_tracked'], r['source_path'])
            self.assertEqual('yes', r['build_matches_source'], r['source_path'])      # the decoded audio of the bundled file equals the decoded audio of the file in the repository
            self.assertEqual(r['source_sha256'], hashlib.sha256((ROOT / r['source_path']).read_bytes()).hexdigest(), r['source_path'])   # and the manifest is not older than the file

    def test_only_validated_runtime_files_are_in_the_bundle(self):
        allowed = re.compile(r'^/assets/(audio/processed/|processed/)')
        forbidden = ('/assets/audio/source/', '/docs/', '/tools/', '/.cache/', 'candidate', '/assets/audio/processed/music/metal/')
        for r in self.rows:
            self.assertRegex(r['bundle_path'], allowed)
            for word in forbidden:
                self.assertNotIn(word, r['bundle_path'])
        with open(DOCS / 'approved-assets.csv', encoding='utf-8') as f:
            approved = list(csv.DictReader(f))
        bundled = {r['source_path'] for r in self.rows}
        self.assertEqual([], [a['runtime_file'] for a in approved if a['runtime_file'] not in bundled])      # all 28 S4-09 files are shipped

    def test_every_file_has_a_reason_to_be_there(self):
        legacy = {'assets/processed/iron-chorus.ogg', 'assets/processed/ui/menu-cue.ogg', 'assets/processed/ui/menu-pulse.ogg'}
        for r in self.rows:
            self.assertTrue(r['registry_ids'] or r['music_cues'] or r['source_path'] in legacy, r['source_path'])
            self.assertGreaterEqual(int(r['components']), 1, r['source_path'])

    def test_every_registry_sound_and_every_music_cue_is_shipped(self):
        bundled = {r['source_path'] for r in self.rows}
        sounds = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
        missing = [(sid, a) for sid, e in sounds.items() for a in (e.get('variants') or [e['asset']]) if re.sub(r'\.wav$', '.ogg', a).lstrip('/') not in bundled]
        self.assertEqual([], missing)
        music = json.loads((ROOT / 'game/content/audio/music.json').read_text())['cues']
        self.assertEqual([], [c for c, e in music.items() if 'alias' not in e and e['asset'].lstrip('/') not in bundled])

    def test_the_loops_have_no_holes_and_no_clicks_at_the_wrap(self):
        limits = self.report['thresholds']
        loops = [r for r in self.rows if r['loop'] != 'no']
        self.assertGreaterEqual(len(loops), 45)
        for r in loops:
            self.assertLessEqual(float(r['lead_silence_ms']), limits['loop_edge_silence_ms'], r['source_path'])
            self.assertLessEqual(float(r['tail_silence_ms']), limits['loop_edge_silence_ms'], r['source_path'])
            if r['master_seam_ratio']:
                self.assertLessEqual(float(r['master_seam_ratio']), limits['master_seam_ratio'], r['source_path'])      # the pipeline's crossfade closes the loop in the master
                self.assertLessEqual(float(r['seam_vs_codec_error']), limits['seam_vs_codec_error'], r['source_path'])  # the codec leaves no step bigger than its own error
        # the soundtrack: the race songs are cut into loops on whole bars (SOUND-01), none has a large step at the wrap; one that had would be named here
        restart = [r['source_path'] for r in loops if 'MUSIC_LOOP_RESTART_STEP' in r['notes']]
        self.assertEqual([], restart)

    def test_the_report_adds_up(self):
        total = sum(int(r['archive_bytes']) for r in self.rows)
        self.assertEqual(total, self.report['audio_bytes'])
        self.assertEqual(136, self.report['audio_files'])
        self.assertEqual(total, sum(c['bytes'] for c in self.report['by_class'].values()))
        self.assertLess(self.report['audio_share_of_archive_pct'], 30)
        self.assertLessEqual(self.report['stored_bytes'], total)
        self.assertEqual(sum(1 for r in self.rows if r['stream_class'] == 'stream-candidate'), len(self.report['stream_candidates']))
        self.assertLess(self.report['resident_max']['files'], 160)           # sound.max_sound_data = 160 (game.project)

    @unittest.skipUnless((ROOT / 'build/default/game.graph.json').is_file(), 'no build: ./tools/defold build first')
    def test_the_manifest_is_the_build(self):
        graph = json.loads((ROOT / 'build/default/game.graph.json').read_text())
        built = sorted(n['path'] for n in graph if n['path'].endswith(('.oggc', '.wavc', '.opusc')))
        self.assertEqual(built, [r['bundle_path'] for r in self.rows])


@unittest.skipUnless(HAVE_TOOL, 'needs numpy and soundfile (.cache/ui-qa)')
class Tool(unittest.TestCase):
    """The checks of the tool, on defects made here."""
    RATE = 44100

    def sine(self, seconds=1.0, hz=220.0, amp=0.3):
        t = np.arange(int(seconds * self.RATE)) / self.RATE
        return (amp * np.sin(2 * np.pi * hz * t))[:, None]

    def test_edges_measure_silence_at_both_ends(self):
        x = np.concatenate([np.zeros((int(.03 * self.RATE), 1)), self.sine(0.5), np.zeros((int(.2 * self.RATE), 1))])
        lead, tail = tool.edges(x, self.RATE)
        self.assertAlmostEqual(30.0, lead, delta=1.0)
        self.assertAlmostEqual(200.0, tail, delta=1.5)

    def test_a_whole_period_loop_has_no_wrap_step_and_a_clicked_one_has(self):
        clean = self.sine(1.0, 441.0)                       # 441 whole periods: the first sample follows the last
        click = clean.copy()
        click[-200:] += 0.2                                 # a DC step at the end of the file: the wrap jumps
        _, clean_ratio = tool.wrap_miss(clean)
        miss, click_ratio = tool.wrap_miss(click)
        self.assertLess(clean_ratio, 1.0)
        self.assertGreater(click_ratio, 6.0)
        self.assertGreater(miss, 0.15)

    def test_a_level_step_at_the_wrap_is_larger_than_every_step_inside(self):
        t = np.arange(int(4.0 * self.RATE)) / self.RATE
        fading = self.sine(4.0, 220.0, 0.3) * np.exp(-t / 0.9)[:, None]       # a fade-out: the end of the file is 38 dB under its start, no single step inside is larger than 3 dB
        step, internal = tool.level_step(fading, self.RATE, 0.25)
        self.assertLess(step, -25)
        self.assertGreater(abs(step), internal + 1.0)
        self.assertLess(internal, 4.0)
        jump = self.sine(2.0, 220.0, 0.3)
        jump[-int(.5 * self.RATE):] *= 0.05                # a hard drop INSIDE the file is also a step: the wrap is then not the largest one
        step, internal = tool.level_step(jump, self.RATE, 0.25)
        self.assertLessEqual(abs(step), internal + 1.0)
        steady = self.sine(2.0)
        step, internal = tool.level_step(steady, self.RATE, 0.25)
        self.assertLess(abs(step), 0.5)

    def test_the_classes(self):
        self.assertEqual('music-loop', tool.classify('assets/audio/processed/music/gaf/x.ogg', True, 100.0))
        self.assertEqual('music', tool.classify('assets/audio/processed/music/gaf/x.ogg', False, 3.0))
        self.assertEqual('loop', tool.classify('assets/audio/processed/kart/engine/x.ogg', True, 1.7))
        self.assertEqual('one-shot', tool.classify('assets/audio/processed/kart/collision/x.ogg', False, 0.5))
        self.assertEqual('long', tool.classify('assets/audio/processed/race/x.ogg', False, 4.0))

    def test_the_archive_index_is_read_as_the_engine_writes_it(self):
        if not (ROOT / 'build/default/game.arci').is_file():
            self.skipTest('no build')
        index = tool.load_archive_index()
        graph = tool.load_graph()
        oggs = [n for p, n in graph.items() if p.endswith('.oggc')]
        self.assertTrue(all(n['hexDigest'] in index for n in oggs))
        for n in oggs[:5]:
            size, stored = index[n['hexDigest']]
            self.assertGreater(size, 1000)
            self.assertLessEqual(stored, size)


@unittest.skipUnless(BENCH.is_file(), 'no engine fixture of the format bench')
class EngineBench(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(BENCH.read_text())

    def test_the_formats_the_engine_decodes(self):
        ladder = {l['id']: l for l in self.doc['stream0']['analysis']['ladder']}
        for kind in ('sfx', 'music'):
            for fmt in ('wav16', 'wav_adpcm', 'vorbis_q4', 'vorbis_q6', 'vorbis_q8'):
                row = ladder['l_%s_%s' % (kind, fmt)]
                self.assertTrue(row['played'], row['id'])
                self.assertLess(abs(row['error_db']), 1.0, row['id'])          # the decoder gives the level of the reference WAV, to a codec error
            for fmt in ('opus_64k', 'opus_96k'):
                self.assertFalse(ladder['l_%s_%s' % (kind, fmt)]['played'], fmt)  # Opus: the engine cannot even create the sound component: not a runtime format
        self.assertEqual(4, len(self.doc['stream0']['ladder_fail']))

    def test_the_runtime_set_loads_and_every_file_plays(self):
        run = self.doc['stream0']
        self.assertTrue(run['done'])
        self.assertEqual(132, int(run['rt_loaded']['files']))
        self.assertEqual(132, run['rt_items_played'])
        self.assertLess(run['rt_loaded']['seconds'], 0.25)                     # a load of the whole set: tens of milliseconds, measured with a warm file cache

    def test_the_resident_cost_is_what_the_document_says(self):
        run = self.doc['stream0']
        rss = lambda key: run[key]['rss_kb']  # noqa: E731
        delta = rss('rt_loaded') - rss('rt_begin')
        self.assertGreater(delta, 40000)                                       # at least the 42.9 MB of sound data
        self.assertLess(delta, 130000)
        self.assertLess(rss('rt_unloaded'), rss('rt_loaded'))

    def test_streaming_with_the_projects_cache_fails_for_the_real_set(self):
        run = self.doc['stream1_project_cache']
        self.assertFalse(run['done'])
        self.assertTrue(any('Cannot fit sound data chunk' in k for k in run['error_kinds']))

    def test_the_engine_decodes_every_file_to_the_audio_of_the_file(self):
        rec = self.doc['recording']
        self.assertEqual(rec['sounds_in_recording'], rec['items_played'])      # every sound the script played is in the recording, in order
        self.assertEqual(132, rec['files_compared'])
        self.assertEqual([], rec['files_below_40_db'])                          # Ogg against the reference decode of the same file, through the same mixer
        self.assertGreaterEqual(rec['pair_snr_db_min'], 40.0)
        self.assertGreaterEqual(rec['pair_snr_db_median'], 55.0)
        self.assertEqual(132, len(rec['rows']))

    def test_the_settled_cost_is_about_the_size_of_the_data(self):
        run = self.doc['stream0']
        settled = run['rt_done']['rss_kb'] - run['rt_begin']['rss_kb']
        self.assertGreater(settled, 35000)
        self.assertLess(settled, 60000)                                         # 42.9 MB of sound data, about 1.0 x resident once the load buffers are gone


class Docs(unittest.TestCase):
    def test_the_assets_document_has_the_section(self):
        text = (DOCS / '03-audio-assets.md').read_text()
        self.assertIn('## 17. S4-36', text)
        for needle in ('Opus', 'IMA ADPCM', 'stb_vorbis', 'Bundlegröße', 'Ladezeit', 'stream_enabled', 'Rollback', 'audio-runtime-manifest.csv', 'Loop', 'q5', 'NOT TESTED'):
            self.assertIn(needle, text, needle)

    def test_nothing_that_is_not_measured_is_claimed(self):
        text = (DOCS / '03-audio-assets.md').read_text()
        section = text[text.index('## 17. S4-36'):]
        self.assertNotIn('{{', section)
        self.assertIn('nichts gehört', section.lower())

    def test_the_package_touches_only_audio_paths(self):
        base = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-35 audio options: the three schema lines', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not base:
            self.skipTest('the S4-35 base commit is not in this history')
        head = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-36', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not head:
            self.skipTest('the S4-36 commits are not made yet')
        changed = subprocess.run(['git', 'diff', '--name-only', base, head], cwd=ROOT, capture_output=True, text=True).stdout.split()
        allowed = re.compile(r'^(game/content/audio/|game/core/audio/|docs/engineering/audio-sprint-4/|tools/audio_pipeline/|tests/)')
        self.assertEqual([], sorted(f for f in changed if not allowed.match(f)))
        for forbidden in ('game.project', 'game/ui/', 'game/app/', 'game/core/preferences', 'assets/audio/processed/', 'assets/audio/recipes.json'):
            self.assertEqual([], [f for f in changed if f.startswith(forbidden)], forbidden)


if __name__ == '__main__':
    unittest.main()
