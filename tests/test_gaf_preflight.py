"""Sprint 4 / S4-04: tools/audio_pipeline/gaf_preflight.py on small trees whose answer is known.
  * model files are judged against the production record: identical, different, not in the record, recorded but missing;
  * a generator checkout without a LICENSE file is reported as such (audiogen.cpp is that case on the real machine), one with a LICENSE reports its hash;
  * a missing generator, binary or CLI is MISSING, never an error or an assumption;
  * untracked and tracked changes of the GAF repository are listed apart;
  * the VRAM verdict compares free memory with what a music generation needs;
  * no home path and no user name reach the published file;
  * source guards: the tool starts no generator and no GPU job (binaries only go to ldd) and calls nvidia-smi under a hard timeout."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import gaf_preflight as gp  # noqa: E402


def git_init(path, files):
    path.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (path / name).parent.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(text)
    for cmd in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'x']):
        subprocess.run(['git', '-C', str(path), *cmd], check=True)


class Models(unittest.TestCase):
    def test_verdicts(self):
        found = {'a.gguf': {'bytes': 10, 'sha256': 'aa'}, 'b.gguf': {'bytes': 10, 'sha256': 'bb'}, 'c.gguf': {'bytes': 5, 'sha256': 'cc'}}
        recorded = {'a.gguf': {'bytes': 10, 'sha256': 'aa'}, 'b.gguf': {'bytes': 10, 'sha256': 'XX'}, 'gone.gguf': {'bytes': 1, 'sha256': 'gg'}}
        self.assertEqual(gp.compare_models(found, recorded), {'a.gguf': 'IDENTICAL', 'b.gguf': 'DIFFERS', 'c.gguf': 'NOT IN PRODUCTION RECORD', 'gone.gguf': 'RECORDED BUT MISSING'})

    def test_same_hash_but_other_size_is_different(self):
        self.assertEqual(gp.compare_models({'a': {'bytes': 11, 'sha256': 'aa'}}, {'a': {'bytes': 10, 'sha256': 'aa'}}), {'a': 'DIFFERS'})


class Vram(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(gp.vram_verdict(8000), 'ENOUGH')
        self.assertEqual(gp.vram_verdict(gp.VRAM_NEED_MIB), 'ENOUGH')
        self.assertTrue(gp.vram_verdict(3712).startswith('TOO LITTLE (3712 MiB free'))
        self.assertEqual(gp.vram_verdict(None), 'NOT MEASURED')


class Sanitize(unittest.TestCase):
    def test_no_home_path_and_no_user_name(self):
        text = gp.sanitize('%s/dev/x and /home/someone/else and %s/tools' % (gp.HOME, gp.ROOT))
        self.assertNotIn(gp.HOME, text)
        self.assertNotIn('/home/', text)
        self.assertIn('<repo>/tools', text)


class FakeTree(unittest.TestCase):
    def build(self, d):
        gaf = Path(d) / 'gaf'
        git_init(gaf, {'README.md': 'x', 'config/gaf.json': json.dumps({'music': {'lm_model': 'm', 'synth_model': 's', 'duration': 5, 'device': 'CUDA0', 'output_format': 'wav16'},
                                                                          'sfx': {'backend': 'sa3'}, 'ffmpeg': {}}), 'presets/music/p.json': '{}'})
        (gaf / 'tools').mkdir()
        git_init(gaf / 'tools/acestep.cpp', {'LICENSE': 'MIT License\n\nCopyright (c) test\n', 'models/m.gguf': 'abc'})
        git_init(gaf / 'tools/audiogen.cpp', {'README.md': 'Apache-2.0 claimed only here\n'})
        (gaf / 'riff-racers-music').mkdir()
        (gaf / 'riff-racers-music/x.sh').write_text('echo')
        (gaf / 'README.md').write_text('changed')
        return gaf

    def test_report_on_a_small_gaf(self):
        with tempfile.TemporaryDirectory() as d:
            gaf = self.build(d)
            out = Path(d) / 'report.json'
            code = subprocess.run([sys.executable, '-I', str(ROOT / 'tools/audio_pipeline/gaf_preflight.py'), '--gaf', str(gaf), '--out', str(out), '--skip-gpu'], capture_output=True).returncode
            self.assertEqual(code, 0)
            text = out.read_text()
            r = json.loads(text)
        self.assertEqual(r['repository']['untracked'], ['riff-racers-music/', 'tools/'])         # (the real GAF ignores tools/ in .gitignore)
        self.assertEqual(r['repository']['tracked_changes'], [' M README.md'])
        self.assertEqual(r['repository']['presets'], ['presets/music/p.json'])
        self.assertEqual(list(r['generators']['acestep.cpp']['license_files']), ['LICENSE'])
        self.assertEqual(r['generators']['acestep.cpp']['license_files']['LICENSE']['first_line'], 'MIT License')
        self.assertTrue(r['generators']['audiogen.cpp']['license_files'].startswith('NONE'))      # a README claim is not a licence file
        self.assertEqual(r['generators']['sa3.cpp'], 'MISSING')
        self.assertEqual(set(r['binaries'].values()), {'MISSING'})
        self.assertEqual(r['models']['against_production_record']['m.gguf'], 'NOT IN PRODUCTION RECORD')
        self.assertEqual(r['cli'], 'MISSING scripts/gaf')
        self.assertEqual(r['gpu'], {'skipped': True})
        self.assertNotIn('/home/', text)

    def test_missing_gaf_is_blocked_not_a_crash(self):
        code = subprocess.run([sys.executable, '-I', str(ROOT / 'tools/audio_pipeline/gaf_preflight.py'), '--gaf', '/nonexistent/gaf', '--skip-gpu', '--out', '/tmp/x.json'], capture_output=True).returncode
        self.assertEqual(code, 2)


class SourceGuards(unittest.TestCase):
    def test_no_generator_is_started(self):
        text = (ROOT / 'tools/audio_pipeline/gaf_preflight.py').read_text()
        self.assertNotRegex(text, r'run\(\[str\(p\)')                      # a binary is never executed, only given to ldd
        self.assertIn("run(['ldd', str(p)]", text)
        self.assertNotIn('sa3-generate --', text)
        self.assertNotIn('ace-synth --', text)
        self.assertRegex(text, r"run\(\['nvidia-smi'.*timeout=20")          # hard timeout: the NVIDIA driver hung once on this machine


if __name__ == '__main__':
    unittest.main()
