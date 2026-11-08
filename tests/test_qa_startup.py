"""A debugger must never perturb a healthy or already exited timing sample."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from qa_lib.startup_diagnostics import capture


class StartupDiagnostics(unittest.TestCase):
    def test_ready_or_exited_engine_is_never_attached(self):
        with tempfile.TemporaryDirectory() as tmp, patch('qa_lib.startup_diagnostics.subprocess.run') as run:
            for code, text in ((0, ''), (None, 'SHELL_SAVE_PATH /tmp/profile'),
                               (None, 'RENDER_BENCHMARK_WARMUP {}')):
                process = Mock(pid=12345);process.poll.return_value = code
                self.assertFalse(capture(process, Path(tmp), 'sample', text, 31))
            run.assert_not_called()

    def test_missing_debugger_retains_process_evidence_and_excludes_timings(self):
        with tempfile.TemporaryDirectory() as tmp, patch('qa_lib.startup_diagnostics.shutil.which', return_value=None), \
                patch('qa_lib.startup_diagnostics.subprocess.run', return_value=Mock(stdout='owned threads', stderr='')):
            process = Mock(pid=12345);process.poll.return_value = None
            self.assertTrue(capture(process, Path(tmp), 'sample', 'native startup', 31))
            data = json.loads((Path(tmp) / 'sample-startup-diagnostic.json').read_text())
            self.assertEqual(data['pid'], process.pid)
            self.assertTrue(data['timing_sample_excluded'])
            self.assertEqual((Path(tmp) / 'sample-threads.txt').read_text(), 'owned threads')

    def test_debugger_timeout_is_recorded_without_changing_failure_into_success(self):
        with tempfile.TemporaryDirectory() as tmp, patch('qa_lib.startup_diagnostics.shutil.which', return_value='/usr/bin/gdb'), \
                patch('qa_lib.startup_diagnostics.subprocess.run') as run:
            run.side_effect = [Mock(stdout='threads', stderr=''), subprocess.TimeoutExpired(['gdb'], 15)]
            process = Mock(pid=12345);process.poll.return_value = None
            self.assertTrue(capture(process, Path(tmp), 'sample', 'native startup', 31))
            command = run.call_args.args[0]
            self.assertEqual(command[-2:], ['-p', str(process.pid)])
            self.assertEqual(run.call_args.kwargs['env']['DEBUGINFOD_URLS'], '')
            data = json.loads((Path(tmp) / 'sample-startup-diagnostic.json').read_text())
            self.assertIn('debugger_error', data)
            self.assertTrue(data['timing_sample_excluded'])


if __name__ == '__main__':
    unittest.main()
