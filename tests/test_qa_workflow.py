"""Failure reporting and release isolation are QA correctness requirements."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from qa_lib.common import Blocked, isolated_command
from qa_lib.report import Report
from qa_lib.gpu import validate_sample, nvidia_glx_proof


class QAWorkflow(unittest.TestCase):
    def test_nvidia_glx_requires_matching_direct_renderer_and_dedicated_memory(self):
        selected = ['INFO:GRAPHICS: Renderer: NVIDIA RTX/PCIe/SSE2']
        evidence = ('direct rendering: Yes\nOpenGL vendor string: NVIDIA Corporation\n'
                    'OpenGL renderer string: NVIDIA RTX/PCIe/SSE2\nDedicated video memory: 8192 MB\n')
        self.assertTrue(nvidia_glx_proof(selected, evidence))
        for invalid in (evidence.replace('8192', '0'), evidence.replace('Yes', 'No'),
                        evidence.replace('renderer string: NVIDIA RTX', 'renderer string: Another GPU'),
                        evidence.replace('vendor string: NVIDIA Corporation', 'vendor string: Mesa')):
            self.assertFalse(nvidia_glx_proof(selected, invalid))

    def test_matrix_rejects_an_unsupported_targeted_case_before_build_or_lock(self):
        result = subprocess.run([sys.executable, str(ROOT / 'tools/qa'), 'smoke', '--matrix', '--case', 'pitstop'],
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 2)
        self.assertIn('overrides cannot be combined', result.stderr)

    def test_missing_isolation_blocks_instead_of_launching_on_lan(self):
        with patch('qa_lib.common.subprocess.run') as run:
            run.return_value.returncode = 1
            with self.assertRaises(Blocked):
                isolated_command(['engine'])

    def test_real_display_retains_network_isolation_without_xvfb(self):
        with patch('qa_lib.common.subprocess.run') as run:
            run.return_value.returncode = 0
            command = isolated_command(['owned-engine'], real_display=True)
        self.assertEqual(command[:3], ['unshare', '-rn', 'sh'])
        self.assertIn('ip link set lo up', command[4])
        self.assertEqual(command[-1], 'owned-engine')
        self.assertNotIn('xvfb-run', ' '.join(command))

    def test_gpu_sample_rejects_software_scaling_pause_and_short_measurements(self):
        sample = dict(hardware='hardware', selected_device_log=['Vulkan device selected: NVIDIA RTX', 'Type: discrete_gpu'],
                      backend='vulkan', width=1920, height=1080, render_width=1920, render_height=1080,
                      sample_scope='racing', seconds=20, frames=1200, racing_valid=True, warmup_seconds=5, race_elapsed_start=7.1,
                      race_elapsed_end=27.1, racers=12, quality='HIGH', debug=True)
        validate_sample(sample, (1920, 1080))
        validate_sample({**sample, 'backend': 'opengl'}, (1920, 1080), 'opengl')
        for invalid in ({'hardware': 'software'}, {'render_width': 960}, {'race_elapsed_end': 7.1},
                        {'backend': 'opengl'}, {'racing_valid': False}, {'warmup_seconds': 0}, {'seconds': 2}, {'frames': 10}):
            with self.subTest(invalid=invalid), self.assertRaises(Blocked):
                validate_sample({**sample, **invalid}, (1920, 1080))

    def test_failed_and_blocked_runs_keep_reports_and_escape_error_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'tools').mkdir()
            (root / 'tools/defold-version.json').write_text('{"version":"1.14.0"}')
            with patch('qa_lib.report.ROOT', root), patch('qa_lib.report.subprocess.check_output', return_value=b'abc'):
                for status in ('FAILED', 'BLOCKED'):
                    report = Report(status.lower())
                    report.check('Native test', status, reason='missing capability')
                    report.finish(status, '<script>unsafe</script>')
                    data = json.loads((report.out / 'report.json').read_text())
                    self.assertEqual(data['status'], status)
                    self.assertEqual(data['checks'][0]['status'], status)
                    page = (report.out / 'report.html').read_text()
                    self.assertNotIn('<script>', page)
                    self.assertIn('&lt;script&gt;', page)
                    self.assertTrue((root / 'build/qa/latest/report.json').is_file())

    def test_runtime_matrix_names_the_real_five_tracks(self):
        cases = json.loads((ROOT / 'tests/qa/runtime/cases.json').read_text())
        self.assertEqual([c['id'] for c in cases], ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'])
        self.assertEqual(cases[0]['case'], 'journey')
        self.assertEqual(len({c['id'] for c in cases}), 5)

    def test_production_bootstrap_and_dependencies_stay_out_of_qa(self):
        project = (ROOT / 'game.project').read_text()
        self.assertIn('main_collection = /game/app/app.collectionc', project)
        self.assertNotIn('deftest', project)
        self.assertNotIn('automation_bridge', project)
        self.assertNotIn('extension-imgui', project)


if __name__ == '__main__':
    unittest.main()
