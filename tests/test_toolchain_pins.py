"""ALPHA-13 (local reproducible builds): the pinned JDK installer refuses a mismatching archive, and the pins in tools/toolchain agree with each other."""
import hashlib
import io
import json
import re
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/toolchain'))
import install_jdk


class ToolchainPins(unittest.TestCase):
    def test_the_pins_are_complete_and_consistent(self):
        lock = json.loads((ROOT / 'tools/toolchain/toolchain.json').read_text())
        self.assertRegex(lock['jdk']['sha256'], r'^[0-9a-f]{64}$')
        self.assertIn(lock['jdk']['release'].replace('+', '%2B'), lock['jdk']['url'])
        self.assertTrue((ROOT / lock['python_requirements']).is_file())
        requirements = (ROOT / lock['python_requirements']).read_text()
        pins = re.findall(r'(?m)^([A-Za-z0-9_.-]+)==([0-9][^\s\\]*)', requirements)
        self.assertGreaterEqual(len(pins), 7)
        self.assertGreaterEqual(len(re.findall(r'--hash=sha256:[0-9a-f]{64}', requirements)), len(pins))      # every package carries at least one wheel hash
        defold = json.loads((ROOT / 'tools/defold-version.json').read_text())
        self.assertRegex(defold['bob_sha256'], r'^[0-9a-f]{64}$')                                           # bob is pinned by hash and checked by tools/defold_build.py


class ToolchainInstaller(unittest.TestCase):
    def _lock(self, root, archive):
        lock = root / 'toolchain.json'
        lock.write_text(json.dumps({'jdk': {'release': 'jdk-test', 'version_output': 'test', 'url': 'https://example.invalid/x', 'size': archive.stat().st_size,
                                            'sha256': hashlib.sha256(archive.read_bytes()).hexdigest()}}))
        return lock

    def _archive(self, root, with_java=True):
        archive = root / 'jdk.tar.gz'
        with tarfile.open(archive, 'w:gz') as bundle:
            info = tarfile.TarInfo('jdk-test/bin/java' if with_java else 'jdk-test/readme'); info.size = 3; info.mode = 0o755
            bundle.addfile(info, io.BytesIO(b'abc'))
        return archive

    def test_the_installer_checks_size_and_hash_before_unpacking_and_the_layout_after(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw); archive = self._archive(root); lock = self._lock(root, archive)
            home = install_jdk.install(root / 'ok', archive, lock, run_java=False)
            self.assertTrue((home / 'bin/java').is_file())
            bad = root / 'bad.tar.gz'; bad.write_bytes(archive.read_bytes() + b'x')
            with self.assertRaises(install_jdk.Refusal): install_jdk.install(root / 'bad-dest', bad, lock, run_java=False)
            self.assertFalse((root / 'bad-dest/unpacked').exists())                        # nothing unpacked from a mismatching archive
            with self.assertRaises(install_jdk.Refusal): install_jdk.install(root / 'ok', archive, lock, run_java=False)   # destination not empty
            odd = self._archive(root, with_java=False); odd_lock = self._lock(root, odd)
            with self.assertRaises(install_jdk.Refusal): install_jdk.install(root / 'odd', odd, odd_lock, run_java=False)


if __name__ == '__main__':
    unittest.main()
