"""tools/audio_pipeline/inventory.py (Sprint 4, S4-02): measurement, roles, findings and determinism on a tiny repository."""
import csv, hashlib, json, shutil, subprocess, sys, tempfile, unittest, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / 'tools/audio_pipeline/inventory.py'
HAVE_FFMPEG = shutil.which('ffmpeg') and shutil.which('ffprobe') and shutil.which('git')


def write_sine(path, seconds=.3, amplitude=.25, rate=44100):
    import math, struct
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b''.join(struct.pack('<h', int(amplitude * 32767 * math.sin(2 * math.pi * 440 * i / rate))) for i in range(int(seconds * rate))))


def make_repo(root, break_link=False):
    write_sine(root / 'assets/audio/processed/a/beep.wav')
    write_sine(root / 'assets/audio/processed/a/orphan.wav', amplitude=.1)
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(root / 'assets/audio/processed/a/beep.wav'), '-c:a', 'libvorbis',
                    str(root / 'assets/audio/processed/a/beep.ogg')], check=True)
    sound = root / 'game/content/audio/banks/a_beep_0_0.sound'
    sound.parent.mkdir(parents=True)
    sound.write_text('sound: "/assets/audio/processed/a/%s.ogg"\nlooping: 0\ngroup: "sfx"\n' % ('missing' if break_link else 'beep'))
    (root / 'game/content/audio/banks.lua').write_text('return {["race"]={["a_beep_0_0"]="game/content/audio/banks/a_beep_0_0.sound"}}\n')
    (root / 'game/content/audio/sounds.json').write_text(json.dumps({'beep': {
        'asset': '/assets/audio/processed/a/beep.wav', 'category': 'sfx', 'bank': 'race', 'gain': 1, 'loop': False, 'priority': 1, 'max_voices': 1}}))
    (root / 'game/main').mkdir(parents=True)
    (root / 'game/main/main.collection').write_text('embedded_instances { id: "x" data: "components { id: \\"a_beep_0_0\\" component: \\"/game/content/audio/banks/a_beep_0_0.sound\\" }\\n" }\n')
    (root / 'game/main/user.lua').write_text('local audio=require "x"\naudio.play_sfx("beep")\n')
    (root / 'assets/audio/processed/manifest.json').write_text(json.dumps({'assets/audio/processed/a/beep.wav': {
        'duration': .3, 'peak_db': -12.0, 'sha256': hashlib.sha256(b'stale').hexdigest()}}))
    for cmd in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'x']):
        subprocess.run(['git', '-C', str(root), *cmd], check=True)


def read_csv(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def run_tool(root, out):
    subprocess.run([sys.executable, '-I', str(TOOL), '--root', str(root), '--out', str(out), '--jobs', '2'], check=True, capture_output=True)
    rows = {r['path']: r for r in read_csv(out / 'audio-inventory.csv')}
    findings = json.loads((out / 'inventory-findings.json').read_text(encoding='utf-8'))['findings']
    return rows, findings


@unittest.skipUnless(HAVE_FFMPEG, 'ffmpeg, ffprobe and git are required')
class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_measures_roles_and_finds_faults(self):
        make_repo(self.tmp / 'repo')
        rows, findings = run_tool(self.tmp / 'repo', self.tmp / 'out')
        ogg, wav, orphan = (rows['assets/audio/processed/a/' + n] for n in ('beep.ogg', 'beep.wav', 'orphan.wav'))
        self.assertEqual((ogg['role'], wav['role'], orphan['role']), ('runtime', 'master_preserved', 'unreferenced'))
        self.assertEqual((ogg['codec'], ogg['sample_rate_hz'], ogg['channels'], ogg['decode_ok']), ('vorbis', '44100', '1', 'yes'))
        self.assertAlmostEqual(float(wav['duration_s']), .3, delta=.005)
        self.assertAlmostEqual(float(wav['sample_peak_dbfs']), -12.04, delta=.3)       # 0.25 of full scale
        self.assertIn('registry:beep(sfx/race)', wav['used_as'])
        kinds = {(f['kind'], f['subject']) for f in findings}
        self.assertIn(('hash_drift', 'assets/audio/processed/a/beep.wav'), kinds)       # manifest holds a stale hash
        self.assertIn(('orphan', 'assets/audio/processed/a/orphan.wav'), kinds)
        self.assertFalse([f for f in findings if f['kind'] == 'broken_link'])
        usage = read_csv(self.tmp / 'out/audio-registry-usage.csv')
        self.assertEqual((usage[0]['sound_id'], usage[0]['status'], usage[0]['components']), ('beep', 'referenced', '1'))

    def test_broken_link_and_missing_tracked_file(self):
        make_repo(self.tmp / 'repo', break_link=True)
        (self.tmp / 'repo/assets/audio/processed/a/orphan.wav').unlink()
        _, findings = run_tool(self.tmp / 'repo', self.tmp / 'out')
        kinds = {(f['kind'], f['subject']) for f in findings}
        self.assertIn(('broken_link', 'game/content/audio/banks/a_beep_0_0.sound'), kinds)
        self.assertIn(('tracked_file_missing', 'assets/audio/processed/a/orphan.wav'), kinds)

    def test_two_runs_are_byte_identical(self):
        make_repo(self.tmp / 'repo')
        run_tool(self.tmp / 'repo', self.tmp / 'one')
        run_tool(self.tmp / 'repo', self.tmp / 'two')
        for name in ('audio-inventory.csv', 'audio-registry-usage.csv', 'audio-music-assignments.csv', 'inventory-findings.json'):
            self.assertEqual((self.tmp / 'one' / name).read_bytes(), (self.tmp / 'two' / name).read_bytes(), name)


if __name__ == '__main__':
    unittest.main()
