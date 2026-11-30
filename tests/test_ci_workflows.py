"""ALPHA-13: the GitHub Actions workflows can never publish, hold no secrets, are pinned; the toolchain installer and the run verifier refuse tampering."""
import hashlib
import io
import json
import re
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/ci'))
sys.path.insert(0, str(ROOT))
import install_jdk
import verify_run
from release import rc_manifest
from tests import test_releases

WORKFLOWS = ROOT / '.github/workflows'
ALLOWED_ACTIONS = {'actions/checkout', 'actions/setup-python', 'actions/upload-artifact'}


def text(name):
    return (WORKFLOWS / name).read_text()


def run_blocks(source):
    """The lines of every `run:` block (shell code), to prove no workflow expression is interpolated into a shell."""
    lines, blocks, i = source.splitlines(), [], 0
    while i < len(lines):
        match = re.match(r'^(\s*)(?:- )?run:\s*(.*)$', lines[i])
        if match:
            indent, first = len(match[1]), match[2]
            block = [first] if first not in ('|', '>', '|-', '>-', '') else []
            i += 1
            while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > indent):
                block.append(lines[i]); i += 1
            blocks.append('\n'.join(block))
        else: i += 1
    return blocks


class WorkflowPolicy(unittest.TestCase):
    def test_only_the_three_reviewed_workflows_exist(self):
        self.assertEqual(sorted(p.name for p in WORKFLOWS.glob('*')), ['ci.yml', 'release-build.yml', 'release-verify.yml'])

    def test_every_action_is_from_the_allowlist_and_pinned_to_a_commit(self):
        for path in WORKFLOWS.glob('*.yml'):
            uses = re.findall(r'^\s*(?:- )?uses:\s*(\S+)(.*)$', path.read_text(), re.M)
            self.assertTrue(uses, path.name)
            for target, rest in uses:
                name, _, ref = target.partition('@')
                self.assertIn(name, ALLOWED_ACTIONS, path.name)
                self.assertRegex(ref, r'^[0-9a-f]{40}$', '%s: %s is not pinned to a commit SHA' % (path.name, name))
                self.assertRegex(rest, r'#\s*v\d', '%s: %s lacks the version comment' % (path.name, name))

    def test_no_secrets_no_dangerous_triggers_no_write_permissions_no_store_upload(self):
        for path in WORKFLOWS.glob('*.yml'):
            source = path.read_text()
            self.assertNotIn('secrets.', source, path.name)
            self.assertNotRegex(source, r'(?i)BUTLER_API_KEY|butler\s+(push|login|status)', path.name)
            for trigger in ('pull_request_target', 'workflow_run', 'schedule:'):
                self.assertNotIn(trigger, source, path.name)
            self.assertNotRegex(source, r'(?m)^\s+tags:', path.name)
            self.assertNotRegex(source, r':\s*write\b', path.name)
            self.assertRegex(source, r'(?m)^permissions:\n  contents: read\n', path.name)
            self.assertNotRegex(source, r'(curl|wget)[^\n]*\|\s*(ba)?sh', path.name)
            self.assertNotIn('--publish', source); self.assertNotIn('--mode push', source)
            for block in run_blocks(source): self.assertNotIn('${{', block, '%s: an expression inside a shell block (injection risk)' % path.name)

    def test_triggers_ci_is_tests_only_and_release_workflows_are_manual(self):
        ci = text('ci.yml')
        self.assertRegex(ci, r'(?m)^on:\n  push:\n    branches: \[main, demo\]\n  pull_request:\n    branches: \[main, demo\]\n')
        self.assertNotIn('workflow_dispatch', ci); self.assertNotIn('upload-artifact', ci)
        for name in ('release-build.yml', 'release-verify.yml'):
            source = text(name)
            self.assertRegex(source, r'(?m)^on:\n  workflow_dispatch:\n', name)
            self.assertNotRegex(source, r'(?m)^  (push|pull_request):', name)
            self.assertRegex(source, r'cancel-in-progress: false', name)                  # a started release step is never cancelled
            self.assertIn('ACTOR" = "$OWNER"', source)                                     # only the repository owner
            self.assertIn('refs/heads/main|refs/heads/demo', source)
        self.assertRegex(text('release-verify.yml'), r'(?m)^permissions:\n  contents: read\n  actions: read\n')
        self.assertIn('--mode validate', text('release-verify.yml'))

    def test_jobs_have_timeouts_checkout_keeps_no_credentials_and_artifacts_expire(self):
        for path in WORKFLOWS.glob('*.yml'):
            source = path.read_text()
            self.assertEqual(source.count('timeout-minutes:'), len(re.findall(r'(?m)^  \w[\w-]*:\n    name:', source)), path.name)
            self.assertEqual(source.count('persist-credentials: false'), source.count('actions/checkout@'), path.name)
        build = text('release-build.yml')
        days = re.findall(r'retention-days: (\d+)', build)
        self.assertEqual(len(days), 1); self.assertLessEqual(int(days[0]), 14)             # GitHub Free stores little: keep artifacts short, archive them locally
        self.assertNotIn('"dist/$CHANNEL/$VERSION"', build.split('tar --sort')[1].split('\n')[0])   # not the whole tree with the unpacked bundles
        self.assertIn('if-no-files-found: error', build)
        for step in ('build-release.sh "$VERSION" "$CHANNEL" linux', 'build-release.sh "$VERSION" "$CHANNEL" windows'): self.assertIn(step, build)   # both platforms, built separately

    def test_toolchain_is_pinned_consistently(self):
        lock = json.loads((ROOT / 'tools/ci/toolchain.json').read_text())
        for name in ('ci.yml', 'release-build.yml', 'release-verify.yml'):
            source = text(name)
            self.assertIn("python-version: '%s'" % lock['python'], source, name)
            self.assertIn('runs-on: ' + lock['runner_image'], source, name)
        for name in ('ci.yml', 'release-build.yml'):
            self.assertIn('install -y --no-install-recommends ' + ' '.join(lock['apt_packages']), text(name), name)
        self.assertRegex(lock['jdk']['sha256'], r'^[0-9a-f]{64}$')
        self.assertIn(lock['jdk']['release'].replace('+', '%2B'), lock['jdk']['url'])
        requirements = (ROOT / 'tools/ci/requirements-ci.txt').read_text()
        pins = re.findall(r'(?m)^([A-Za-z0-9_.-]+)==([0-9][^\s\\]*)', requirements)
        self.assertGreaterEqual(len(pins), 7)
        self.assertEqual(len(re.findall(r'--hash=sha256:[0-9a-f]{64}', requirements)) >= len(pins), True)
        for line in requirements.splitlines():
            if line.startswith(tuple('abcdefghijklmnopqrstuvwxyz')): self.assertIn('==', line)
        defold = json.loads((ROOT / 'tools/defold-version.json').read_text())
        self.assertRegex(defold['bob_sha256'], r'^[0-9a-f]{64}$')                         # bob is pinned by hash and checked by tools/defold_build.py

    def test_yaml_structure_when_pyyaml_is_installed(self):
        try: import yaml
        except ImportError: self.skipTest('PyYAML is not installed in this interpreter')
        for path in WORKFLOWS.glob('*.yml'):
            document = yaml.safe_load(path.read_text())
            triggers = document.get('on', document.get(True))                              # YAML 1.1 reads `on` as True
            self.assertTrue(triggers, path.name)
            for job in document['jobs'].values(): self.assertTrue(job['steps'])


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


class RunVerifier(unittest.TestCase):
    """A synthetic release build and the answers GitHub would give; every tampering must fail before anything is trusted."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        self.full, self.commit, self.hashes = test_releases.Releases._itch_fixture(self, self.root)
        self.old = rc_manifest.ROOT; rc_manifest.ROOT = self.root

    def tearDown(self):
        rc_manifest.ROOT = self.old; self.tmp.cleanup()

    def make(self, strip_modes=False, tamper=None, manifest='rc-frozen.json'):
        work = self.root / 'artifact'; work.mkdir(exist_ok=True)
        tar_path = work / 'release.tar'
        with tarfile.open(tar_path, 'w') as bundle:
            def keep(info):
                if strip_modes and info.isfile(): info.mode = 0o644
                return info
            for part in ('packages', 'manifests'):                                       # as in the workflow: no unpacked bundle folders in the artifact
                bundle.add(self.root / 'dist/beta/0.1.0-alpha.9' / part, arcname='dist/beta/0.1.0-alpha.9/' + part, filter=keep)
        if tamper:
            data = tar_path.read_bytes(); tar_path.write_bytes(data)
        zip_path = work / 'artifact.zip'
        with zipfile.ZipFile(zip_path, 'w') as archive:
            archive.write(tar_path, 'release.tar'); archive.write(self.root / manifest, 'rc-manifest.json')
        digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        run = {'id': 7, 'status': 'completed', 'conclusion': 'success', 'event': 'workflow_dispatch', 'path': '.github/workflows/release-build.yml', 'head_branch': 'demo',
               'head_sha': self.commit, 'repository': {'full_name': 'o/r'}, 'head_repository': {'full_name': 'o/r'}}
        listing = {'artifacts': [{'name': verify_run.artifact_name(self.full), 'expired': False, 'digest': 'sha256:' + digest}]}
        return run, listing, zip_path

    def go(self, run, listing, zip_path, **override):
        (self.root / 'run.json').write_text(json.dumps(run)); (self.root / 'artifacts.json').write_text(json.dumps(listing))
        dest = self.root / ('out%d' % len(list(self.root.glob('out*'))))
        args = dict(run_json=str(self.root / 'run.json'), artifacts_json=str(self.root / 'artifacts.json'), zip=str(zip_path), dest=str(dest), repository='o/r',
                    workflow='.github/workflows/release-build.yml', channel='beta', version=self.full, commit=self.commit[:12], hash_windows=self.hashes['windows'], hash_linux=self.hashes['linux'])
        args.update(override)
        argv = []
        for key, value in args.items(): argv += ['--' + key.replace('_', '-'), value]
        argv += ['--branch', 'demo', '--branch', 'main']
        return verify_run.main(argv), dest

    def test_a_genuine_run_passes_and_keeps_the_execute_bits(self):
        code, dest = self.go(*self.make())
        self.assertEqual(code, 0)
        self.assertTrue((dest / 'dist/beta/0.1.0-alpha.9/linux/RiffRacers/RIFFRACERS.x86_64').stat().st_mode & 0o111)

    def test_every_tampering_fails_before_the_push(self):
        run, listing, zip_path = self.make()
        for change in ({'conclusion': 'failure'}, {'status': 'in_progress'}, {'event': 'push'}, {'path': '.github/workflows/ci.yml'}, {'head_branch': 'feature'},
                       {'head_repository': {'full_name': 'fork/r'}}, {'head_sha': 'b' * 40}):
            self.assertEqual(self.go({**run, **change}, listing, zip_path)[0], 1, change)
        artifact = listing['artifacts'][0]
        for bad in ({'artifacts': []}, {'artifacts': [artifact, dict(artifact)]}, {'artifacts': [{**artifact, 'expired': True}]}, {'artifacts': [{**artifact, 'digest': 'sha256:' + '0' * 64}]},
                    {'artifacts': [{k: v for k, v in artifact.items() if k != 'digest'}]}):
            self.assertEqual(self.go(run, bad, zip_path)[0], 1)
        self.assertEqual(self.go(run, listing, zip_path, hash_windows='0' * 64)[0], 1)         # approved hash differs
        self.assertEqual(self.go(run, listing, zip_path, hash_linux=self.hashes['windows'])[0], 1)
        self.assertEqual(self.go(run, listing, zip_path, commit='b' * 12)[0], 1)               # approved commit differs
        self.assertEqual(self.go(run, listing, zip_path, version='0.1.0-alpha.9+rc.2')[0], 1)
        self.assertEqual(self.go(run, listing, zip_path, repository='o/other')[0], 1)
        zip_path.write_bytes(zip_path.read_bytes() + b'x')                                     # the downloaded ZIP is not the recorded artifact
        self.assertEqual(self.go(run, listing, zip_path)[0], 1)

    def test_a_stale_manifest_a_swapped_package_or_a_changed_file_fail(self):
        self.assertEqual(self.go(*self.make(manifest='rc-stale.json'))[0], 1)                  # not frozen
        package = self.root / 'dist/beta/0.1.0-alpha.9/packages/Riff-linux.zip'
        original = package.read_bytes()
        with zipfile.ZipFile(package, 'w') as archive:                                         # same files, execute bits dropped: other bytes, so not the approved package
            for name in ('RiffRacers/RIFFRACERS.x86_64', 'RiffRacers/riff-racers'): archive.writestr(zipfile.ZipInfo(name), b'x')
        self.assertEqual(self.go(*self.make())[0], 1)
        package.write_bytes(original)
        (self.root / 'dist/beta/0.1.0-alpha.9/windows/RiffRacers/game.arcd').write_bytes(b'changed after the manifest')   # the folder the manifest was made from
        self.assertEqual(self.go(*self.make())[0], 0)                                          # the folder is rebuilt from the ZIP, so a stray local edit cannot matter
        manifest = json.loads((self.root / 'rc-frozen.json').read_text())
        manifest['bundles']['windows-x86_64'][0]['sha256'] = '0' * 64                          # the manifest disagrees with the ZIP content
        (self.root / 'rc-bad.json').write_text(json.dumps(manifest))
        self.assertEqual(self.go(*self.make(manifest='rc-bad.json'))[0], 1)


if __name__ == '__main__':
    unittest.main()
