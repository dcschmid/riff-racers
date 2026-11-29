"""S4-09: only owner-approved AND technically passed assets are in the runtime, each one traceable to its source, version and processing; the QA finds the defects it exists for."""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import asset_gate as ag  # noqa: E402
from audio_pipeline import approved, content, music  # noqa: E402

SR = 44100


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def vorbis(path, samples, channels=1):
    """A Vorbis file from float samples, like the game's own exports (ffmpeg, libvorbis q6)."""
    x = np.asarray(samples, dtype=np.float64)
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2')
    if channels == 2 and pcm.ndim == 1:
        pcm = np.stack([pcm, pcm], axis=1)
    wav = Path(str(path) + '.wav')
    with wave.open(str(wav), 'wb') as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-i', str(wav), '-c:a', 'libvorbis', '-q:a', '6', str(path)], check=True)


def burst(seconds=0.5, amp=0.25):
    t = np.arange(int(SR * seconds)) / SR
    rng = np.random.default_rng(3)
    env = np.exp(-t * 8) * np.minimum(1, t / 0.004) * np.minimum(1, (seconds - t) / 0.05)
    return amp * rng.standard_normal(len(t)) * env


class Gate(unittest.TestCase):
    def rows(self):
        with open(ag.APPROVED_CSV, newline='', encoding='utf-8') as f:
            return list(csv.DictReader(f))

    def test_manifest_lists_exactly_the_approved_runtime_assets_and_every_hash_is_current(self):
        rows = self.rows()
        self.assertEqual(ag.COLUMNS, list(rows[0].keys()))
        recipes = [r for r in json.loads(ag.RECIPES.read_text()) if r.get('synth') == 'approved']
        sfx = {r['runtime_file'] for r in rows if r['kind'] == 'sfx'}
        self.assertEqual({r['output'][:-4] + '.ogg' for r in recipes}, sfx)                       # no approved recipe without a row, no row without a recipe
        config = json.loads(ag.MUSIC.read_text())
        approved_masters = {k for k, m in config['masters'].items() if m.get('review_note', '').startswith('owner listening 2026-11-23')}
        music_rows = {r['runtime_file'] for r in rows if r['kind'] == 'music'}
        self.assertEqual({c['asset'].lstrip('/') for c in config['cues'].values() if c['master'] in approved_masters}, music_rows)
        self.assertEqual((21, 7), (len(sfx), len(music_rows)))
        for r in rows:
            self.assertEqual('PASS', r['qa_result'], r['asset_id'])
            self.assertTrue(r['listening_approval'].startswith('2026-11-23: "'), r['asset_id'])        # the technical pass alone never gets an asset in
            self.assertEqual(r['runtime_sha256'], sha(ROOT / r['runtime_file']), r['asset_id'])
            for key in ('source_ref', 'source_sha256', 'candidate_id', 'candidate_sha256', 'processing', 'processing_sha256', 'export_command', 'license_ref', 'license_stage', 'target_reference', 'wired'):
                self.assertTrue(r[key].strip(), (r['asset_id'], key))
            self.assertNotIn('/home/', ' '.join(r.values()))
            if r['kind'] == 'sfx':
                self.assertEqual(r['wav_sha256'], sha(ROOT / r['wav_file']), r['asset_id'])
        self.assertFalse([r for r in rows if r['candidate_id'] == 'crowd-finish-r2'])             # withdrawn for its provenance (S4-07)

    def test_the_runtime_content_checks_pass_and_every_new_source_is_registered_with_its_hash(self):
        self.assertEqual([], content.check())
        self.assertEqual([], music.check(ROOT))
        registry = {p['id']: p for p in json.loads(ag.REGISTRY.read_text())['packs']}
        for sid in ('764164', '829453', '398258', '397434', '645337'):
            pack = registry['audio-fs-' + sid]
            self.assertEqual('CC0-1.0', pack['license'])
            self.assertEqual(pack['sha256'], sha(ROOT / pack['source']))
            self.assertTrue(pack['provenance_note'] and pack['provenance_risk'] and pack['runtime_outputs'])
        for r in self.rows():
            if r['kind'] == 'music':
                self.assertTrue(music.project_generated(registry[r['source_ref']]), r['asset_id'])
                self.assertEqual(r['seed'], str(registry[r['source_ref']]['seed']))

    def test_the_gate_is_idempotent_and_skips_a_moment_nobody_has_heard(self):
        """A-19: the limiter moments are in MOMENTS but have no heard cut; running the gate must neither fail on them nor register their sounds nor reorder the files."""
        import shutil
        self.assertIn('pit-limiter-on', ag.MOMENTS)
        self.assertIn('pit-limiter-off', ag.MOMENTS)
        self.assertFalse([c for c in ag.approved_cuts() if c['piece'].startswith('pit-limiter')])
        with tempfile.TemporaryDirectory() as tmp:
            saved = (ag.RECIPES, ag.REGISTRY, ag.SOUNDS)
            copies = []
            for src in saved:
                dst = Path(tmp) / src.name
                shutil.copy2(src, dst)
                copies.append(dst)
            ag.RECIPES, ag.REGISTRY, ag.SOUNDS = copies
            try:
                result = ag.apply_sfx()
            finally:
                ag.RECIPES, ag.REGISTRY, ag.SOUNDS = saved
            for src, dst in zip(saved, copies):
                self.assertEqual(src.read_bytes(), dst.read_bytes(), '%s changes when the gate runs again' % src.name)
            self.assertEqual(len({c['piece'] for c in ag.approved_cuts()}), result['sounds'])
            self.assertNotIn('pit_limiter', copies[2].read_text(encoding='utf-8'))

    def test_a_heard_pyro_strike_would_become_a_registered_ambience_sound_of_the_right_bank(self):
        """S4-23 follow-up: the pyro strike is ready but empty. The day the owner has heard a cut, the gate writes the sound the cue override of razorline_riot.json looks for: the bank of the world's own ambience
        (metal_world_1), the category ambience, one entry with the heard cuts as variants. Run in a temporary tree with the heard result put into the ledger rows by hand (nothing of the repository changes)."""
        import shutil
        import recorded_sources
        if not recorded_sources.source_file(recorded_sources.store_root(), '637533').exists():
            self.skipTest('candidate store not present on this machine')
        cuts = [dict(c, owner_heard={'result': 'good', 'date': 'test'}) for c in json.loads(recorded_sources.MANIFEST.read_text())['cuts'] if c['piece'] == 'pyro-strike']
        self.assertEqual(3, len(cuts))
        with tempfile.TemporaryDirectory() as tmp:
            saved = (ag.RECIPES, ag.REGISTRY, ag.SOUNDS, ag.approved_cuts)
            copies = []
            for src in saved[:3]:
                dst = Path(tmp) / src.name
                shutil.copy2(src, dst)
                copies.append(dst)
            ag.RECIPES, ag.REGISTRY, ag.SOUNDS = copies
            ag.approved_cuts = lambda: cuts
            try:
                result = ag.apply_sfx(root=Path(tmp))
            finally:
                ag.RECIPES, ag.REGISTRY, ag.SOUNDS, ag.approved_cuts = saved
            sounds = json.loads(copies[2].read_text())
            entry = sounds['mw_flame_burst']
            self.assertEqual(('metal_world_1', 'ambience', 1, 65), (entry['bank'], entry['category'], entry['max_voices'], entry['priority']))
            self.assertEqual(['/assets/audio/processed/worlds/metal_world_1/flame_burst_r%d.wav' % n for n in (1, 2, 3)], entry['variants'])
            self.assertEqual((0.98, 1.02), (entry['pitch_min'], entry['pitch_max']))
            self.assertEqual({'pyro-strike': 3}, {m: sum(1 for c in cuts if c['piece'] == m) for m in ('pyro-strike',)})
            self.assertEqual(1, result['sounds'])
            recipes = json.loads(copies[0].read_text())
            self.assertEqual(3, sum(1 for r in recipes if r['output'].endswith(tuple('flame_burst_r%d.wav' % n for n in (1, 2, 3)))))
            packs = {p['id'] for p in json.loads(copies[1].read_text())['packs']}
            self.assertTrue({'audio-fs-637533', 'audio-fs-459884', 'audio-fs-412558'} <= packs)
        self.assertNotIn('mw_flame_burst', ag.SOUNDS.read_text(), 'the game itself knows no such sound')

    def test_alternation_is_native_for_the_effects(self):
        sounds = json.loads(ag.SOUNDS.read_text())
        counts = {'pit_wheel_off': 3, 'pit_wheel_laydown': 3, 'pit_wheel_fit': 3, 'wall_stone_hit': 3, 'wall_ice_hit': 3, 'crowd_start_swell': 2, 'crowd_last_lap_swell': 2, 'crowd_finish_swell': 2}
        for sid, n in counts.items():
            self.assertEqual(n, len(sounds[sid]['variants']), sid)
        voices = (ROOT / 'game/core/audio/voices.lua').read_text()
        self.assertIn('def.components[(start+i-1)%#def.components+1]', voices)                    # the allocator rotates through the components of a sound: the variants play alternately

    def test_nothing_is_wired_to_a_game_event_by_this_package_except_the_music_data(self):
        music_json = json.loads(ag.MUSIC.read_text())
        for t in ('iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'frostfire_run'):
            self.assertEqual('%s_final_lap' % t, music_json['tracks'][t]['final_lap'])
        # S4-29 round 4: Iron Chorus's cue and Thunderforge's second cue are PROVISIONAL (built in on the owner's instruction before listening): not approved, not in approved-assets.csv; the cue the owner
        # heard for Thunderforge stays in the build as the fallback
        self.assertEqual('machine_reign_final_lap_v2', music_json['tracks']['machine_reign']['final_lap'])
        self.assertEqual('reviewed', music_json['masters'][music_json['cues']['machine_reign_final_lap']['master']]['review_status'])
        for key in ('iron_chorus_final_lap', 'machine_reign_final_lap_v2'):
            master = music_json['masters'][music_json['cues'][key]['master']]
            self.assertEqual('provisional', master['review_status'], key)
            self.assertTrue(master['review_note'].startswith('owner instruction 2026-11-26'), key)
            self.assertNotIn('listening', master['review_note'].split(':')[0], key)
        # S4-27 wired the three crowd swells: the ONE place that plays them is game/core/audio/crowd.lua (the trigger of the swell, the wall sounds are in contact.lua STYLES, the pit sounds in pit.lua)
        wired = {p.relative_to(ROOT).as_posix() for p in (ROOT / 'game/core').rglob('*.lua') if 'crowd_start_swell' in p.read_text()}
        self.assertEqual({'game/core/audio/crowd.lua'}, wired)
        crowd = (ROOT / 'game/core/audio/crowd.lua').read_text()
        for name in ('crowd_start_swell', 'crowd_last_lap_swell', 'crowd_finish_swell'):
            self.assertIn('sound="%s"' % name, crowd)
        pit = (ROOT / 'game/core/audio/pit.lua').read_text()
        for name in ('pit_wheel_off', 'pit_wheel_laydown', 'pit_wheel_fit'):
            self.assertIn('sound="%s"' % name, pit)
        contact = (ROOT / 'game/core/audio/contact.lua').read_text()
        self.assertIn('sound="wall_stone_hit"', contact)
        self.assertIn('sound="wall_ice_hit"', contact)


class Qa(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def check(self, name, samples, expected=0.5, channels=1, expected_channels=1, kind='sfx'):
        path = self.dir / (name + '.ogg')
        vorbis(path, samples, channels)
        return ag.qa(path, kind, expected, expected_channels)

    def test_a_clean_one_shot_passes(self):
        metrics, fails = self.check('ok', burst() * 0.5)
        self.assertEqual([], fails, metrics)
        self.assertEqual((44100, 'vorbis'), (metrics['sample_rate'], metrics['codec']))

    def test_the_defects_it_exists_for_are_found(self):
        x = burst(amp=0.3)
        self.assertTrue(any('silent' in f for f in self.check('silent', x * 0)[1]))
        loud = np.clip(burst() * 40, -1, 1)
        fails = self.check('loud', loud)[1]
        self.assertTrue(any('true peak' in f or 'full scale' in f for f in fails), fails)
        self.assertTrue(any('channels' in f for f in self.check('stereo', x, channels=2)[1]))
        self.assertTrue(any('duration' in f for f in self.check('long', x, expected=0.9)[1]))
        hard = np.concatenate([np.full(200, 0.3), x * 0.5])                                           # starts at a hard level, no fade-in
        self.assertTrue(any('hard edge' in f for f in self.check('edge', hard, expected=len(hard) / SR)[1]))
        dc = x * 0.2 + 0.05
        self.assertTrue(any('DC offset' in f for f in self.check('dc', dc)[1]))

    def test_music_uses_its_own_ceiling(self):
        t = np.arange(int(SR * 2.0)) / SR
        tone = 0.82 * np.sin(2 * np.pi * 220 * t) * np.minimum(1, t / 0.05) * np.minimum(1, (2.0 - t) / 0.05)         # peak about -1.7 dBFS
        _, music_fails = self.check('m', tone, expected=2.0, channels=2, expected_channels=2, kind='music')
        _, sfx_fails = self.check('s', tone, expected=2.0, channels=2, expected_channels=2, kind='sfx')
        self.assertTrue(any('-2 dBTP' in f for f in music_fails), music_fails)                      # music keeps 2 dB of headroom (music.json) ...
        self.assertEqual([], sfx_fails)                                                              # ... a sound effect 1 dB

class Export(unittest.TestCase):
    def test_the_approved_export_is_deterministic_and_is_only_trim_fades_and_gain(self):
        recipe = [r for r in json.loads(ag.RECIPES.read_text()) if r.get('synth') == 'approved'][0]
        probe = dict(recipe, output='build/test-approved/probe.wav')
        out = ROOT / probe['output']
        try:
            first = approved.render(probe, ROOT)
            digest = sha(out)
            approved.render(probe, ROOT)
            self.assertEqual(digest, sha(out))
            self.assertAlmostEqual(probe['peak_db'], first['peak_db'], delta=0.01)                   # gain only: the peak lands where the recipe says
            self.assertAlmostEqual(probe['duration'], first['duration'], delta=0.002)
        finally:
            if out.exists():
                out.unlink()


if __name__ == '__main__':
    unittest.main()
