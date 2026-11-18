"""The release builder runs the full gate once per tree: tools/release/validation.py full_gate() and its build/validation-stamp.json."""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from release import validation


class FakeProcess:
    def __init__(self, code=0): self.stdout = iter(['VALIDATION PASS\n']); self.returncode = code
    def wait(self): return self.returncode


class FullGate(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.patches = [mock.patch.object(validation, 'STAMP', self.tmp / 'stamp.json'),
                        mock.patch.object(validation, 'STAMP_LOG', self.tmp / 'stamp.log'),
                        mock.patch.object(validation, 'tree_key', side_effect=lambda: self.key)]
        for patch in self.patches: patch.start()
        self.addCleanup(lambda: [patch.stop() for patch in self.patches])
        self.key = 'a' * 64

    def gate(self, code=0, **options):
        with open(self.tmp / 'out.log', 'w') as log, mock.patch.object(validation.subprocess, 'Popen', return_value=FakeProcess(code)) as popen:
            result = validation.full_gate(log, **options)
        return result, popen.call_count, (self.tmp / 'out.log').read_text()

    def test_first_run_validates_and_writes_the_stamp(self):
        ran, calls, text = self.gate()
        self.assertEqual((ran, calls), (True, 1))
        self.assertIn('VALIDATION PASS', text)
        self.assertEqual(json.loads(validation.STAMP.read_text())['key'], self.key)

    def test_same_tree_reuses_the_stamp_and_keeps_the_log(self):
        self.gate()
        ran, calls, text = self.gate()
        self.assertEqual((ran, calls), (False, 0))
        self.assertIn('VALIDATION REUSED', text)
        self.assertIn('VALIDATION PASS', text)

    def test_changed_tree_validates_again(self):
        self.gate()
        self.key = 'b' * 64
        ran, calls, _ = self.gate()
        self.assertEqual((ran, calls), (True, 1))
        self.assertEqual(json.loads(validation.STAMP.read_text())['key'], self.key)

    def test_force_validates_again(self):
        self.gate()
        self.assertEqual(self.gate(force=True)[:2], (True, 1))

    def test_a_failing_gate_leaves_no_stamp(self):
        with self.assertRaises(subprocess.CalledProcessError): self.gate(code=1)
        self.assertFalse(validation.STAMP.exists())

    def test_a_failure_after_a_pass_does_not_keep_the_old_stamp_valid_for_new_content(self):
        self.gate()
        self.key = 'c' * 64
        with self.assertRaises(subprocess.CalledProcessError): self.gate(code=1)
        self.key = 'c' * 64
        self.assertEqual(self.gate()[:2], (True, 1))


class TreeKey(unittest.TestCase):
    def test_key_is_a_stable_sha256(self):
        key = validation.tree_key()
        self.assertEqual(len(key), 64)
        self.assertEqual(key, validation.tree_key())


if __name__ == '__main__':
    unittest.main()
