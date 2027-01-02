import json
import hashlib
import io
import re
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from release import packaging, versioning, validation
from release.runtime import fetch, sha256


class LicenceAuditDefaults(unittest.TestCase):
    def test_default_rights_list_is_the_current_one(self):
        import csv
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/release'))
        import license_audit
        path = Path(__file__).resolve().parents[1] / license_audit.DEFAULT_RIGHTS
        self.assertTrue(path.is_file(), 'the default audio rights list is missing')
        self.assertNotIn('alpha04', license_audit.DEFAULT_RIGHTS)
        with path.open() as handle: rows = list(csv.DictReader(handle))
        self.assertGreaterEqual(len(rows), 100)
        self.assertEqual({r['licence_stage'] for r in rows} - {'CLEAR', 'REVIEW'}, set())
        self.assertEqual([r['bundle_path'] for r in rows if r['hash_matches_manifest'] != 'yes'], [])


class Releases(unittest.TestCase):
    def test_version_request_and_channels(self):
        data = versioning.read_version()
        for channel in versioning.CHANNELS:
            self.assertEqual(versioning.validate_request(data['GAME_VERSION'], channel), data)
        with self.assertRaises(ValueError): versioning.validate_request('99.0.0', 'stable')
        with self.assertRaises(ValueError): versioning.validate_request(data['GAME_VERSION'], 'invalid')

    def test_deterministic_packages_modes_and_layout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory);bundle = root / 'bundle';bundle.mkdir()
            (bundle / 'riffcharged-racing').write_text('#!/bin/sh\n');(bundle / 'riffcharged-racing').chmod(0o755)
            (bundle / 'index.html').write_text('demo')
            first = root / 'a.zip';second = root / 'b.zip'
            packaging.package(bundle, first, 1700000001, 'linux')
            os.utime(bundle / 'index.html', (1800000000, 1800000000))
            packaging.package(bundle, second, 1700000001, 'linux')
            self.assertEqual(sha256(first), sha256(second))
            with zipfile.ZipFile(first) as archive:
                self.assertEqual(archive.namelist(), sorted(archive.namelist()))
                self.assertEqual(archive.getinfo('RiffchargedRacing/riffcharged-racing').external_attr >> 16 & 0o777, 0o755)
            packaging.package(bundle, second, 1700000001, 'html5')
            with zipfile.ZipFile(second) as archive: self.assertIn('index.html', archive.namelist())
            (bundle / 'unsafe').symlink_to('/etc/passwd')
            with self.assertRaises(ValueError): packaging.package(bundle, second, 1700000001, 'linux')

    def test_names_and_manifest_contract(self):
        self.assertEqual(packaging.filename('0.1.0', 'beta', 'windows'), 'RiffchargedRacing-Alpha-v0.1.0-beta-Windows-x86_64.zip')
        self.assertEqual(packaging.filename('0.1.0-alpha.1', 'beta', 'linux'), 'RiffchargedRacing-Alpha-v0.1.0-alpha.1-beta-Linux-x86_64.zip')
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            data = dict(version='0.1.0', save_version=4, channel='stable')
            artifact = dict(filename='demo.zip', sha256='a'*64, size=123)
            result = packaging.manifests(output, data, {'linux': artifact})
            self.assertFalse(result['mandatory']);self.assertEqual(result['platforms']['linux-x86_64'], artifact)
            self.assertNotIn('url', artifact)
            self.assertIn('packages/demo.zip', (output / 'checksums/SHA256SUMS.txt').read_text())
            self.assertEqual(result['edition'], 'alpha')
            rc = packaging.manifests(output, dict(data, rc=2), {'linux': artifact})
            self.assertEqual(rc['version_full'], '0.1.0+rc.2');self.assertEqual(rc['rc'], 2)

    def test_schema_accepts_all_generated_package_names(self):
        schema = json.loads((versioning.ROOT / 'tools/release/release-manifest.schema.json').read_text())
        pattern = schema['$defs']['artifact']['properties']['filename']['pattern']
        for channel in versioning.CHANNELS:
            for platform in versioning.PLATFORMS:
                self.assertIsNotNone(re.fullmatch(pattern, packaging.filename('0.1.0', channel, platform)))
        for invalid in ('../demo.zip', '/demo.zip', 'game.zip'):
            self.assertIsNone(re.fullmatch(pattern, invalid))

    def test_desktop_bundle_requires_resource_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            bundle = Path(directory)
            for name in ('game.projectc', 'game.arci', 'game.arcd'): (bundle / name).write_bytes(b'data')
            with self.assertRaisesRegex(ValueError, 'game.dmanifest'): validation.inspect_bundle(bundle, 'linux')

    def test_runtime_insecure_download_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError): fetch(dict(url='http://example.invalid/runtime.zip', sha256='a'*64), Path(directory))

    def test_runtime_client_identifies_itself_and_checks_download(self):
        with tempfile.TemporaryDirectory() as directory:
            item = dict(url='https://example.invalid/runtime.zip', sha256=hashlib.sha256(b'checked').hexdigest())
            with patch('release.runtime.urllib.request.urlopen', return_value=io.BytesIO(b'checked')) as download:
                path = fetch(item, Path(directory))
                self.assertEqual(download.call_args.args[0].get_header('User-agent'), 'RiffRacers-Release/1.0')
                self.assertEqual(path.read_bytes(), b'checked')
            path.unlink()
            with patch('release.runtime.urllib.request.urlopen', return_value=io.BytesIO(b'corrupt')):
                with self.assertRaises(ValueError): fetch(item, Path(directory))
            self.assertFalse(path.exists())

    def test_bob_build_output_is_relative(self):
        import defold_build
        with patch('defold_build.setup'), patch('release.versioning.settings'), patch('defold_build.subprocess.run') as run:
            defold_build.build(Path('/tmp/cache'), platform='wasm-web', data_output=versioning.ROOT / 'build/releases/test/data')
            command = run.call_args.args[0]
            self.assertEqual(command[command.index('--output')+1], 'build/releases/test/data')

    def test_music_size_uses_processed_music(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);music=root/'assets/audio/processed/music';music.mkdir(parents=True)
            (music/'song.ogg').write_bytes(b'audio');(music/'manifest.json').write_text('{}')
            with patch('release.packaging.ROOT', root): packaging.size_report(root, {}, {})
            report=json.loads((root/'reports/sizes.json').read_text())
            self.assertEqual(report['source_asset_bytes']['music'], 5)

    def test_package_inventory_binds_files_and_modes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);bundle=root/'game';bundle.mkdir()
            (bundle/'riffcharged-racing').write_bytes(b'entry');(bundle/'riffcharged-racing').chmod(0o755)
            (bundle/'game.arcd').write_bytes(b'assets')
            artifact=packaging.package(bundle,root/'game.zip',1700000000,'linux')
            inventory=json.loads((bundle/'package-files.json').read_text())
            self.assertEqual(artifact['inventory_sha256'],sha256(bundle/'package-files.json'))
            self.assertEqual(artifact['file_count'],len(inventory['files'])+1)
            self.assertEqual(artifact['unpacked_size'],sum(p.stat().st_size for p in bundle.iterdir()))
            self.assertTrue(next(e for e in inventory['files'] if e['path']=='riffcharged-racing')['executable'])
            with zipfile.ZipFile(root/'game.zip') as archive:
                self.assertIn('RiffchargedRacing/package-files.json',archive.namelist())

    def test_distribution_settings_disable_platform_managed_updater(self):
        provenance=dict(commit='fixture',dirty=False,source_fingerprint='a'*64,distribution='standalone')
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'release.settings'
            for distribution in ('standalone','steam','itch','web'):
                versioning.settings(path,'stable','windows',provenance,distribution)
                self.assertIn('distribution = '+distribution,path.read_text())
            versioning.settings(path,'beta','windows',provenance,'itch')
            self.assertIn('write_log_file = 2',path.read_text())        # A7-03: a local log of desktop release builds
            versioning.settings(path,'beta','html5',provenance,'itch')
            self.assertNotIn('write_log_file',path.read_text())
            versioning.settings(path,'dev','linux',provenance,'itch')
            self.assertNotIn('write_log_file',path.read_text())
            versioning.settings(path,'beta','linux',dict(provenance,rc=3),'itch')
            self.assertIn('rc = 3',path.read_text())
            versioning.settings(path,'beta','linux',provenance,'itch')
            self.assertNotIn('rc =',path.read_text())
            versioning.settings(path,'stable','html5',provenance,'standalone')
            self.assertIn('distribution = web',path.read_text())

    def test_alpha_licence_files_are_shipped_and_listed(self):
        root = versioning.ROOT
        notices = (root / 'THIRD_PARTY_NOTICES.txt').read_text()
        self.assertTrue((root / 'LICENSE.txt').read_text().startswith('RIFFCHARGED RACING - ALPHA TEST BUILD'))
        self.assertIn('Copyright (c) 2026 BrimFrame. All rights reserved.', (root / 'LICENSE.txt').read_text())
        for name in ('assets/audio/licenses/ace-step-MIT.txt', 'assets/audio/licenses/NOTICE-generated-audio.txt',
                     'assets/licenses/defold/zlib-SDL_GameControllerDB.txt'):
            self.assertTrue((root / name).is_file(), name)
            self.assertIn(name.replace('assets/audio/licenses/', 'licenses/audio/').replace('assets/licenses/', 'licenses/assets/'), notices)
        self.assertNotIn('Stability', notices)                 # the Stable Audio ambience beds were replaced by CC0-based recipes (ALPHA-08 audio swap)
        self.assertFalse((root / 'assets/audio/licenses/stable-audio-community.txt').exists())
        # the project's own work is not offered under an open licence
        registry = json.loads((root / 'assets/licenses/registry.json').read_text())
        for row in registry['local_assets']:
            if row['id'] != 'kenney-car-kit-processed': self.assertEqual(row['license'], 'LicenseRef-Project-Original', row['id'])
        self.assertNotIn('dedicated to CC0', (root / 'assets/licenses/ASSETS.md').read_text())

    def test_feedback_file_is_shipped_and_complete(self):
        text = (versioning.ROOT / 'FEEDBACK.txt').read_text()
        for needle in ('https://brimframe.itch.io/riffcharged-racing', 'Version:', 'System:', 'Hardware:', 'Input:', 'Steps:', 'Expected:', 'Actual:', 'THE GAME COLLECTS NOTHING'):
            self.assertIn(needle, text)
        self.assertEqual(len(re.findall(r'^  [1-5]\. ', text, re.M)), 5)        # five playtest questions
        self.assertIn("shutil.copy2(ROOT / 'FEEDBACK.txt'", (versioning.ROOT / 'tools/release/runtime.py').read_text())
        for name in ('known-issues.md', 'known-issues.de.md', 'feedback-template.md', 'triage-workflow.md'):
            self.assertTrue((versioning.ROOT / 'docs/releases/alpha' / name).is_file(), name)

    def test_the_itch_page_drafts_name_the_files_of_the_recorded_manifest(self):
        """ALPHA-08: file names, sizes and checksums in the store drafts are those of the recorded candidate manifest; after a rebuild both must be refreshed together."""
        root = versioning.ROOT / 'docs/releases/alpha'
        manifest = json.loads((root / 'artifacts/alpha06/release.json').read_text())
        checklist = (root / 'itch-metadata-checklist.md').read_text()
        for key, artifact in manifest['platforms'].items():
            self.assertIn(artifact['filename'], checklist, key)
            self.assertIn(artifact['sha256'], checklist, key)
            self.assertIn('{:,}'.format(artifact['size']).replace(',', ' '), checklist, key)
            self.assertIn(artifact['filename'], (root / 'install-notes.md').read_text(), key)
        self.assertIn(manifest['version_full'], checklist)
        self.assertIn('Public Alpha', (root / 'itch-store-page.md').read_text())

    def test_the_alpha_media_are_real_hashed_captures_with_alt_text(self):
        """ALPHA-09: every curated picture exists, matches its recorded hash, has alt text and names the engine that took it; the drafts publish nothing."""
        import hashlib
        media = versioning.ROOT / 'docs/releases/alpha/media'
        shots = json.loads((media / 'shots.json').read_text())
        self.assertGreaterEqual(len(shots), 30)
        names = set()
        for item in shots:
            path = media / 'screenshots' / (item['file'] + '.jpg')
            self.assertTrue(path.is_file(), item['file'])
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item['jpg_sha256'], item['file'])
            self.assertGreater(len(item['alt']), 30, item['file'])
            self.assertIn(item['engine'], ('release', 'dev'))
            self.assertNotIn('concept', item['file'].lower())
            self.assertNotIn('key-art', item['file'].lower())
            names.add(item['file'])
        self.assertEqual(len(names), len(shots))
        for track in ('iron-chorus', 'razorline-riot', 'cathedral-circuit', 'thunderforge', 'frostfire-run'):
            self.assertTrue(any(('gameplay-' + track) in n for n in names), track)
        for draft in ('devlog-first-public-alpha.md', 'social-drafts.md'):
            text = (media / 'drafts' / draft).read_text()
            self.assertNotRegex(text, r'https?://(?!brimframe\.itch\.io/riff-racers)')        # no invented links
        self.assertIn('publish: draft', (media / 'drafts/devlog-first-public-alpha.md').read_text())

    def test_rc_manifest_detects_every_change_and_the_gate_is_not_a_go(self):
        """ALPHA-10: verify() passes only for identical bundles; the filled gate lists G01..G20 with valid statuses and names no approval."""
        import hashlib
        import tempfile
        from pathlib import Path
        from release import rc_manifest
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            base = root / 'dist/beta/0.1.0-alpha.9'
            (base / 'linux/RiffchargedRacing').mkdir(parents=True); (base / 'packages').mkdir()
            (base / 'linux/RiffchargedRacing/game').write_bytes(b'one'); (base / 'linux/RiffchargedRacing/data.bin').write_bytes(b'two')
            import zipfile
            with zipfile.ZipFile(base / 'packages/a.zip', 'w') as archive:
                archive.writestr('RiffchargedRacing/game', b'one'); archive.writestr('RiffchargedRacing/data.bin', b'two')
            package = base / 'packages/a.zip'
            manifest = {'channel': 'beta', 'version': '0.1.0-alpha.9',
                        'archives': [{'platform': 'linux-x86_64', 'filename': 'a.zip', 'size': package.stat().st_size, 'sha256': hashlib.sha256(package.read_bytes()).hexdigest()}],
                        'bundles': {'linux-x86_64': rc_manifest.tree(base / 'linux')}}
            old = rc_manifest.ROOT; rc_manifest.ROOT = root
            try:
                self.assertEqual(rc_manifest.verify(manifest), [])
                (base / 'linux/RiffchargedRacing/data.bin').write_bytes(b'TWO')
                self.assertTrue(any('changed' in p for p in rc_manifest.verify(manifest)))
                (base / 'linux/RiffchargedRacing/data.bin').write_bytes(b'two'); (base / 'linux/RiffchargedRacing/extra').write_bytes(b'x')
                self.assertTrue(any('extra' in p for p in rc_manifest.verify(manifest)))
                self.assertTrue(any('not in the ZIP' in p for p in rc_manifest.verify(manifest)))        # leftovers of a test run inside the bundle folder
                (base / 'linux/RiffchargedRacing/extra').unlink(); (base / 'linux/RiffchargedRacing/game').unlink()
                self.assertTrue(any('missing' in p for p in rc_manifest.verify(manifest)))
            finally:
                rc_manifest.ROOT = old
        import re
        gate = (versioning.ROOT / 'docs/releases/alpha/release-gate.md').read_text()
        rows = re.findall(r'^\| (G\d\d) \|.*?\| \*\*(PASS|FAIL|NOT RUN|BLOCKED|N/A)\*\* \|', gate, re.M)
        self.assertEqual([r[0] for r in rows], ['G%02d' % i for i in range(1, 21)])
        decision = re.search(r'\*\*Entscheidung: (GO|NO-GO|BLOCKED)\*\*(.*?)\n\n', gate, re.S)
        self.assertIsNotNone(decision, 'the gate must state GO, NO-GO or BLOCKED')
        approval = re.search(r'\*\*Entwicklerfreigabe:\*\*([^\n]*)', gate)[1]
        if decision[1] == 'GO':
            # A GO is the developer's explicit decision: it needs a name, a date and the commit, and it must NAME every row that is not green (it never turns them green).
            self.assertRegex(approval, r'20\d\d-\d\d-\d\d'); self.assertRegex(approval, r'\b[0-9a-f]{40}\b'); self.assertNotIn('nicht erteilt', approval)
            named = set(re.findall(r'G\d\d', decision[2]))
            for first, last in re.findall(r'G(\d\d) bis G(\d\d)', decision[2]): named.update('G%02d' % n for n in range(int(first), int(last) + 1))
            open_rows = {g for g, status in rows if status not in ('PASS', 'N/A')}
            self.assertEqual(sorted(open_rows - named), [], 'a GO has to name every open row')
        else:
            self.assertIn('nicht erteilt', approval)
        stale = json.loads((versioning.ROOT / 'docs/releases/alpha/artifacts/alpha10/rc-manifest-candidate-dcc468cd-STALE.json').read_text())
        self.assertEqual(stale['status'], 'stale')

    def test_download_verifier_compares_files_not_the_zip_container(self):
        """ALPHA-11: a rebuilt ZIP container with the same files passes; a changed, missing, extra or non-executable file fails; the itch app's own files can be allowed."""
        import tempfile
        import zipfile
        from pathlib import Path
        from release import verify_download
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            files = {'RiffchargedRacing/game': (b'engine', 0o755), 'RiffchargedRacing/data.bin': (b'data', 0o644)}
            def build(path, entries):
                with zipfile.ZipFile(path, 'w', zipfile.ZIP_STORED) as archive:
                    for name, (content, mode) in entries.items():
                        info = zipfile.ZipInfo(name); info.external_attr = (0o100000 | mode) << 16; archive.writestr(info, content)
            build(root / 'original.zip', files)
            rebuilt = dict(reversed(list(files.items())))                                     # other order and compression: another container, same files
            with zipfile.ZipFile(root / 'rebuilt.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
                for name, (content, mode) in rebuilt.items():
                    info = zipfile.ZipInfo(name); info.external_attr = (0o100000 | mode) << 16; archive.writestr(info, content)
            members = verify_download.zip_members(root / 'original.zip')
            manifest = {'bundles': {'linux-x86_64': [{'path': n, 'size': members[n][0], 'sha256': members[n][1], 'executable': bool(files[n][1] & 0o111)} for n in sorted(files)]}}
            self.assertEqual(verify_download.compare(manifest, 'linux-x86_64', root / 'rebuilt.zip')[0], [])
            build(root / 'changed.zip', {**files, 'RiffchargedRacing/data.bin': (b'DATA', 0o644)})
            self.assertTrue(any('changed' in p for p in verify_download.compare(manifest, 'linux-x86_64', root / 'changed.zip')[0]))
            build(root / 'noexec.zip', {**files, 'RiffchargedRacing/game': (b'engine', 0o644)})
            self.assertTrue(any('executable' in p for p in verify_download.compare(manifest, 'linux-x86_64', root / 'noexec.zip')[0]))
            build(root / 'extra.zip', {**files, 'RiffchargedRacing/.itch.toml': (b'x', 0o644)})
            self.assertTrue(any('extra' in p for p in verify_download.compare(manifest, 'linux-x86_64', root / 'extra.zip')[0]))
            self.assertEqual(verify_download.compare(manifest, 'linux-x86_64', root / 'extra.zip', ['RiffchargedRacing/.itch.toml'])[0], [])
            folder = root / 'installed'; folder.mkdir()                                       # the itch app installs the contents without the top folder
            (folder / 'game').write_bytes(b'engine'); (folder / 'game').chmod(0o755); (folder / 'data.bin').write_bytes(b'data')
            self.assertEqual(verify_download.compare(manifest, 'linux-x86_64', folder)[0], [])
            before = {'bundles': {'linux-x86_64': [dict(f, path=f['path'].replace('RiffchargedRacing/', 'RiffRacers/')) for f in manifest['bundles']['linux-x86_64']]}}
            self.assertEqual(verify_download.compare(before, 'linux-x86_64', folder)[0], [])  # the recorded manifests of the two alphas before the rename

    def _itch_fixture(self, root, macos=False, names=('RiffchargedRacing', 'RIFFCHARGEDRACING', 'riffcharged-racing')):
        """A synthetic release 0.1.0-alpha.9+rc.1 (both bundles, ZIPs, release manifest, RC manifests, config, gate) under root."""
        import hashlib
        import zipfile
        from release import rc_manifest
        version, commit = '0.1.0-alpha.9', 'a' * 40
        out = root / 'dist/beta' / version
        (out / 'manifests').mkdir(parents=True); (out / 'packages').mkdir()
        platforms, archives, bundles = {}, [], {}
        every = (('windows', 'windows-x86_64'), ('linux', 'linux-x86_64')) + ((('macos-intel', 'macos-x86_64'), ('macos-arm64', 'macos-arm64')) if macos else ())
        for channel, key in every:
            folder = out / channel / names[0]; folder.mkdir(parents=True)
            if channel.startswith('macos'):
                import struct
                app = folder / 'RIFFCHARGED RACING.app'
                for name in ('Info.plist', 'Resources/game.projectc', 'Resources/game.arcd', 'Resources/game.dmanifest'): (app / 'Contents' / name).parent.mkdir(parents=True, exist_ok=True); (app / 'Contents' / name).write_bytes(name.encode())
                program = app / 'Contents/MacOS/dmengine'; program.parent.mkdir(parents=True)
                program.write_bytes(struct.pack('<Ii', 0xFEEDFACF, 0x01000007 if channel == 'macos-intel' else 0x0100000C) + b'code'); program.chmod(0o755)
                for name in ('README.txt', 'THIRD_PARTY_NOTICES.txt', 'LICENSE.txt', 'FEEDBACK.txt'): (folder / name).write_bytes(name.encode())
            else:
              for name in ('game.arcd', 'game.projectc', 'game.dmanifest', 'README.txt', 'THIRD_PARTY_NOTICES.txt', 'LICENSE.txt', 'FEEDBACK.txt'): (folder / name).write_bytes(name.encode())
            (folder / 'build-info.txt').write_text('GAME_VERSION=%s\nPLATFORM=%s\nCOMMIT=%s\n' % (version, channel, commit))
            if channel == 'linux':
                for name in (names[1] + '.x86_64', names[2]): (folder / name).write_bytes(b'\x7fELF' + name.encode()); (folder / name).chmod(0o755)
            elif channel == 'windows': (folder / (names[0] + '.exe')).write_bytes(b'MZ' + b'exe')
            package = out / 'packages' / ('Riff-%s.zip' % channel)
            with zipfile.ZipFile(package, 'w') as archive:
                for path in sorted(p for p in folder.rglob('*') if p.is_file()):
                    info = zipfile.ZipInfo(names[0] + '/' + path.relative_to(folder).as_posix()); info.external_attr = (0o100000 | (path.stat().st_mode & 0o777)) << 16; archive.writestr(info, path.read_bytes())
            digest = hashlib.sha256(package.read_bytes()).hexdigest()
            platforms[key] = {'distribution': 'itch', 'filename': package.name, 'sha256': digest, 'size': package.stat().st_size}
            archives.append({'platform': key, 'filename': package.name, 'size': package.stat().st_size, 'sha256': digest})
            bundles[key] = rc_manifest.tree(out / channel)
        (out / 'manifests/release.json').write_text(json.dumps({'version': version, 'version_full': version + '+rc.1', 'channel': 'beta', 'commit': commit, 'build_id': 'b1', 'dirty': False, 'platforms': platforms}))
        for status in ('frozen', 'stale'):
            (root / ('rc-%s.json' % status)).write_text(json.dumps({'status': status, 'version': version, 'channel': 'beta', 'commit': commit, 'build_id': 'b1', 'archives': archives, 'bundles': bundles}))
        (root / 'targets.json').write_text(json.dumps({'channels': dict(every if macos else every[:2]), 'targets': {'public': {'project': 'acct/page'}, 'test': {'project': 'acct/page-test'}}}))
        (root / 'gate.md').write_text('**Entscheidung: BLOCKED**\n**Entwicklerfreigabe:** nicht erteilt\n')
        return version + '+rc.1', commit, {c: platforms[k]['sha256'] for c, k in every}

    def test_itch_deploy_script_still_reads_a_build_with_the_earlier_name(self):
        """Riff Racers became Riffcharged Racing: a way back to 0.2.0-alpha.1 needs its old folder and program names."""
        import tempfile
        from pathlib import Path
        from release import publish_itch
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            self._itch_fixture(root, names=('RiffRacers', 'RIFFRACERS', 'riff-racers'))
            self.assertEqual(publish_itch.inspect('0.1.0-alpha.9', 'beta', public=True, root=root)[1], [])
            (root / 'dist/beta/0.1.0-alpha.9/windows/RiffRacers/RiffRacers.exe').unlink()
            self.assertTrue(any('executable missing' in p for p in publish_itch.inspect('0.1.0-alpha.9', 'beta', root=root)[1]))

    def test_the_public_name_is_the_same_in_the_project_the_packages_and_the_update_check(self):
        """The title may change, what players' files hang on may not: save folder, bundle identifier, log folder."""
        from release import stage_macos
        root = versioning.ROOT
        title = stage_macos.root_setting('project', 'title')
        self.assertEqual(title, 'RIFFCHARGED RACING'); self.assertEqual(stage_macos.root_setting('osx', 'bundle_name'), title)
        program = packaging.PROGRAMS[packaging.NAME]
        self.assertEqual(program['linux'], title.replace(' ', '') + '.x86_64')                               # Bob names the engine after the title
        self.assertEqual(versioning.public_itch_target(), 'brimframe/riffcharged-racing')
        self.assertIn('https://brimframe.itch.io/riffcharged-racing', (root / 'FEEDBACK.txt').read_text())
        for section, key in (('windows', 'app_icon'), ('osx', 'app_icon')): self.assertTrue((root / stage_macos.root_setting(section, key).lstrip('/')).is_file(), section)
        self.assertEqual(stage_macos.root_setting('osx', 'bundle_identifier'), 'brimframe.riffracers')       # kept: macOS knows the app by it
        self.assertIn('sys.get_save_file("riff_racers"', (root / 'game/core/progression/profile.lua').read_text())
        self.assertIn('/riff_racers\n', (root / 'tools/linux/riffcharged-racing').read_text())

    def test_itch_deploy_script_refuses_everything_unapproved_and_pushes_in_order(self):
        """ALPHA-12: no push without approval, wrong target/channel/version, missing or swapped bundle, hash drift, stale or duplicate content; network failure leaves INCOMPLETE."""
        import tempfile
        import types
        from pathlib import Path
        from release import publish_itch, rc_manifest
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            full, commit, hashes = self._itch_fixture(root)
            calls, fail = [], set()
            def butler(command):
                calls.append(command)
                if command[1] == 'push' and any(command[4].endswith(':' + ch) for ch in fail): return types.SimpleNamespace(returncode=1, stdout='', stderr='network error')
                if command[1] == 'status': return types.SimpleNamespace(returncode=0, stdout='\n'.join('| %s | #1 | \u2713 #2 | %s |' % (c, full) for c in ('windows', 'linux')), stderr='')
                return types.SimpleNamespace(returncode=0, stdout='', stderr='')
            ledger, base = root / 'ledger.json', ['0.1.0-alpha.9', 'beta']
            old = rc_manifest.ROOT; rc_manifest.ROOT = root
            def go(extra, args=None, ledger_file=ledger):
                return publish_itch.main((args or base) + extra, run=butler, root=root, config=root / 'targets.json', ledger_path=ledger_file, gate=root / 'gate.md', check_binary=False, sleep=lambda s: None)
            ok = ['--approve-version', full, '--approve-commit', commit[:12], '--approve-hash-windows', hashes['windows'], '--approve-hash-linux', hashes['linux']]
            try:
                self.assertEqual(go([]), 0); self.assertEqual(calls, [])                                   # default: local validation only, butler never called
                for bad in (['--mode', 'push'], ['--mode', 'push', '--target', 'test', '--rc-manifest', str(root / 'rc-frozen.json')]):
                    with self.assertRaises(publish_itch.Refusal): go(bad)                                  # no target / no approval
                for tweak in (['--approve-version', '0.1.0-alpha.9+rc.2'], ['--approve-commit', 'b' * 12], ['--approve-hash-windows', '0' * 64], ['--approve-hash-linux', hashes['windows']]):
                    with self.assertRaises(publish_itch.Refusal): go(['--mode', 'push', '--target', 'test', '--rc-manifest', str(root / 'rc-frozen.json')] + ok + tweak)
                for wrong in (['0.1', 'beta'], ['0.1.0-alpha.9', 'dev'], ['0.1.0-alpha.9', 'nightly'], ['0.1.0-alpha.8', 'beta']):
                    with self.assertRaises(publish_itch.Refusal): go([], wrong)                            # invalid version, wrong channel, unknown build
                with self.assertRaises(SystemExit): go(['--target', 'elsewhere'])                          # not in the allowlist
                self.assertEqual(calls, [])
                with self.assertRaises(publish_itch.Refusal): go(['--mode', 'push', '--target', 'test', '--rc-manifest', str(root / 'rc-stale.json')] + ok)   # stale manifest
                self.assertEqual(calls, [])
                # swapped build, missing bundle and drift after the manifest was recorded
                linux_exe = root / 'dist/beta/0.1.0-alpha.9/linux/RiffchargedRacing/RIFFCHARGEDRACING.x86_64'
                original = linux_exe.read_bytes(); linux_exe.write_bytes(b'MZ')
                with self.assertRaises(publish_itch.Refusal): go([])
                linux_exe.write_bytes(original)
                shutil_target = root / 'dist/beta/0.1.0-alpha.9/windows/RiffchargedRacing'
                moved = root / 'moved'; shutil_target.rename(moved)
                with self.assertRaises(publish_itch.Refusal): go([])
                moved.rename(shutil_target)
                (shutil_target / 'game.arcd').write_bytes(b'tampered')
                with self.assertRaises(publish_itch.Refusal): go(['--mode', 'push', '--target', 'test', '--rc-manifest', str(root / 'rc-frozen.json')] + ok)
                (shutil_target / 'game.arcd').write_bytes(b'game.arcd')
                # a network failure on the second channel: INCOMPLETE, windows is in the ledger, a rerun pushes only linux
                push = ['--mode', 'push', '--target', 'test', '--rc-manifest', str(root / 'rc-frozen.json')] + ok
                fail.add('linux')
                self.assertEqual(go(push), 2)
                pushes = [c for c in calls if c[1] == 'push']
                self.assertEqual([c[4] for c in pushes], ['acct/page-test:windows', 'acct/page-test:linux'])
                self.assertEqual(['windows', 'linux'], [c[4].split(':')[1] for c in pushes])                  # order, stable channel names, no version in the name
                self.assertTrue(all(c[3].endswith('RiffchargedRacing') and not c[3].endswith('.zip') for c in pushes))   # the bundle folder, not a ZIP
                self.assertEqual([e['status'] for e in json.loads(ledger.read_text())['entries']], ['pushed', 'failed'])
                fail.clear(); calls.clear()
                self.assertEqual(go(push), 0)
                self.assertEqual([c[4].split(':')[1] for c in calls if c[1] == 'push'], ['linux'])         # windows is never pushed twice
                # the same version with different content is refused
                (root / 'rc-frozen.json').write_text((root / 'rc-frozen.json').read_text().replace('"b1"', '"b1" '))
                with self.assertRaises(publish_itch.Refusal): go(push)
                # public: needs GO in the gate, --confirm-public and a finished rehearsal of exactly this manifest
                (root / 'rc-frozen.json').write_text((root / 'rc-frozen.json').read_text().replace('"b1" ', '"b1"'))
                public = ['--mode', 'push', '--target', 'public', '--rc-manifest', str(root / 'rc-frozen.json')] + ok
                with self.assertRaises(publish_itch.Refusal): go(public)                                   # no --confirm-public
                with self.assertRaises(publish_itch.Refusal): go(public + ['--confirm-public'])            # gate is BLOCKED
                (root / 'gate.md').write_text('**Entscheidung: GO**\n**Entwicklerfreigabe:** Daniel, 2026-11-30, 0.1.0-alpha.9+rc.1, aaaaaaaaaaaa\n')
                with self.assertRaises(publish_itch.Refusal): go(public + ['--confirm-public'], ledger_file=root / 'empty-ledger.json')   # no rehearsal on file
                # The owner may waive the rehearsal in writing: it needs a reason, is printed and stays in the ledger; every other gate still applies.
                with self.assertRaises(publish_itch.Refusal): go(public + ['--confirm-public', '--waive-rehearsal', '  '], ledger_file=root / 'waiver-ledger.json')
                (root / 'gate.md').write_text('**Entscheidung: BLOCKED**\n**Entwicklerfreigabe:** nicht erteilt\n')
                with self.assertRaises(publish_itch.Refusal): go(public + ['--confirm-public', '--waive-rehearsal', 'owner decision'], ledger_file=root / 'waiver-ledger.json')    # a waiver does not replace the GO
                (root / 'gate.md').write_text('**Entscheidung: GO**\n**Entwicklerfreigabe:** Daniel, 2026-11-30, 0.1.0-alpha.9+rc.1, aaaaaaaaaaaa\n')
                calls.clear()
                self.assertEqual(go(public + ['--confirm-public', '--waive-rehearsal', 'owner decision'], ledger_file=root / 'waiver-ledger.json'), 0)
                self.assertEqual([c[4] for c in calls if c[1] == 'push'], ['acct/page:windows', 'acct/page:linux'])
                waived = json.loads((root / 'waiver-ledger.json').read_text())['entries']
                self.assertTrue(waived and all(e['note'] == 'rehearsal waived: owner decision' for e in waived))
                calls.clear()
                self.assertEqual(go(public + ['--confirm-public']), 0)
                self.assertEqual([c[4] for c in calls if c[1] == 'push'], ['acct/page:windows', 'acct/page:linux'])
            finally:
                rc_manifest.ROOT = old

    def test_itch_deploy_knows_the_two_macos_channels(self):
        """S5U-11: a release with macOS builds pushes windows, linux, macos-arm64, macos-intel in that order; every channel needs its own approved hash; a bad Mach-O or a missing .app is refused."""
        import tempfile
        import types
        from pathlib import Path
        from release import publish_itch, rc_manifest
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            full, commit, hashes = self._itch_fixture(root, macos=True)
            self.assertEqual(sorted(hashes), ['linux', 'macos-arm64', 'macos-intel', 'windows'])
            calls = []
            def butler(command):
                calls.append(command)
                if command[1] == 'status': return types.SimpleNamespace(returncode=0, stdout='\n'.join('| %s | #1 | \u2713 #2 | %s |' % (c, full) for c in hashes), stderr='')
                return types.SimpleNamespace(returncode=0, stdout='', stderr='')
            old = rc_manifest.ROOT; rc_manifest.ROOT = root
            def go(extra, ledger_file=root / 'ledger.json'):
                return publish_itch.main(['0.1.0-alpha.9', 'beta'] + extra, run=butler, root=root, config=root / 'targets.json', ledger_path=ledger_file, gate=root / 'gate.md', check_binary=False, sleep=lambda s: None)
            ok = ['--approve-version', full, '--approve-commit', commit[:12], '--approve-hash-windows', hashes['windows'], '--approve-hash-linux', hashes['linux'],
                  '--approve-hash-macos-intel', hashes['macos-intel'], '--approve-hash-macos-arm64', hashes['macos-arm64']]
            push = ['--mode', 'push', '--target', 'test', '--rc-manifest', str(root / 'rc-frozen.json')]
            try:
                self.assertEqual(go([]), 0); self.assertEqual(calls, [])
                no_mac = [a for i, a in enumerate(ok) if not (a.startswith('--approve-hash-macos') or ok[i - 1].startswith('--approve-hash-macos'))]
                with self.assertRaises(publish_itch.Refusal): go(push + no_mac)                     # the macOS hashes are missing
                with self.assertRaises(publish_itch.Refusal): go(push + ok + ['--approve-hash-macos-arm64', hashes['linux']])
                with self.assertRaises(publish_itch.Refusal): go(push + ok + ['--only', 'macos-intel'])      # not a retry: nothing is pushed yet
                self.assertEqual(calls, [])
                app = root / 'dist/beta/0.1.0-alpha.9/macos-intel/RiffchargedRacing/RIFFCHARGED RACING.app'
                program = app / 'Contents/MacOS/dmengine'; good = program.read_bytes()
                program.write_bytes(good.replace(good[4:8], b'\x0c\x00\x00\x01', 1))               # arm64 code in the Intel folder
                with self.assertRaises(publish_itch.Refusal): go([])
                program.write_bytes(good); program.chmod(0o644)
                with self.assertRaises(publish_itch.Refusal): go([])                                   # lost the executable bit
                program.chmod(0o755)
                (app / 'Contents/Resources/game.arcd').unlink()
                with self.assertRaises(publish_itch.Refusal): go([])
                (app / 'Contents/Resources/game.arcd').write_bytes(b'Resources/game.arcd')
                self.assertEqual(go([]), 0)
                self.assertEqual(go(push + ok), 0)
                pushes = [c[4].split(':')[1] for c in calls if c[1] == 'push']
                self.assertEqual(pushes, ['windows', 'linux', 'macos-arm64', 'macos-intel'])
                self.assertEqual(go(push + ok), 0)                                                       # a rerun pushes nothing twice
                self.assertEqual(len([c for c in calls if c[1] == 'push']), 4)
            finally: rc_manifest.ROOT = old

    def test_itch_status_confirmation_reads_the_real_table_and_waits_a_bounded_time(self):
        """ALPHA-12 (found in the first real upload): butler status prints a table; a fresh build is pending until it shows a check mark."""
        import types
        from release import publish_itch
        table = '+---+\n| CHANNEL |  UPLOAD   |   BUILD    |      VERSION       |\n| windows | #20964171 | \u2713 #2551294 | 0.1.0-alpha.1+rc.1 |\n'
        self.assertTrue(publish_itch.confirmed(table, 'windows', '0.1.0-alpha.1+rc.1'))
        self.assertFalse(publish_itch.confirmed(table, 'linux', '0.1.0-alpha.1+rc.1'))                   # other channel
        self.assertFalse(publish_itch.confirmed(table, 'windows', '0.1.0-alpha.1+rc.2'))                 # other version
        self.assertFalse(publish_itch.confirmed(table.replace('\u2713 ', ''), 'windows', '0.1.0-alpha.1+rc.1'))   # still processing
        self.assertFalse(publish_itch.confirmed('No channel  found for a/b', 'windows', '0.1.0-alpha.1+rc.1'))
        answers = iter([table.replace('\u2713 ', ''), table.replace('\u2713 ', ''), table])
        waited = []
        run = lambda command: types.SimpleNamespace(returncode=0, stdout=next(answers), stderr='')
        self.assertTrue(publish_itch.wait_for_status(run, 'butler', 'a/b', 'windows', '0.1.0-alpha.1+rc.1', sleep=waited.append, tries=5, delay=7))
        self.assertEqual(waited, [7, 7])                                                                 # waited twice, then confirmed
        never = lambda command: types.SimpleNamespace(returncode=0, stdout='No channel  found', stderr='')
        waited.clear()
        self.assertFalse(publish_itch.wait_for_status(never, 'butler', 'a/b', 'windows', '0.1.0-alpha.1+rc.1', sleep=waited.append, tries=3, delay=7))
        self.assertEqual(len(waited), 2)                                                                  # bounded: gives up after the last try

    def test_the_itch_build_carries_the_update_target_and_nothing_else_does(self):
        """ALPHA-14: only the itch.io desktop release build gets release.update_target, taken from the public project of itch-targets.json (one source)."""
        provenance = dict(commit='fixture', dirty=False, source_fingerprint='a' * 64, distribution='itch')
        public = json.loads((versioning.ROOT / 'tools/release/itch-targets.json').read_text())['targets']['public']['project']
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'release.settings'
            for platform in ('linux', 'windows'):
                for channel in ('beta', 'stable'):
                    versioning.settings(path, channel, platform, provenance, 'itch')
                    lines = path.read_text().splitlines()
                    self.assertIn('update_target = ' + public, lines)
                    self.assertEqual(lines.index('[release]') + 1, lines.index('update_target = ' + public))        # inside [release]
            for channel, platform, distribution in (('dev', 'linux', 'itch'), ('beta', 'html5', 'itch'), ('beta', 'linux', 'standalone'), ('beta', 'windows', 'steam'), ('beta', 'linux', 'web')):
                versioning.settings(path, channel, platform, dict(provenance, distribution=distribution), distribution)
                self.assertNotIn('update_target', path.read_text(), (channel, platform, distribution))
        self.assertRegex(public, r'^[a-z0-9_-]+/[a-z0-9_-]+$')

    def test_semver_source_prerelease_rules(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path=root/'game/core/version.lua';path.parent.mkdir(parents=True)
            for version in ('0.10.0','1.0.0-beta.10','1.0.0+demo'):
                path.write_text('return {GAME_VERSION="'+version+'",SAVE_VERSION=4,BUILD_CHANNEL="beta"}')
                self.assertEqual(versioning.read_version(root)['GAME_VERSION'],version)
            path.write_text('return {GAME_VERSION="1.0.0-beta.01",SAVE_VERSION=4,BUILD_CHANNEL="beta"}')
            with self.assertRaises(ValueError): versioning.read_version(root)


class LinuxDesktopIntegration(unittest.TestCase):
    """S5U-04: the Linux package carries a PNG icon and an optional per-user menu entry; nothing is installed unless the player runs the installer."""
    META = dict(version='0.1.0-alpha.9', rc='', save_version=5, channel='beta', distribution='itch', build_id='b', commit='a' * 40, dirty=False, source_fingerprint='f' * 64)

    def _bundle(self, directory):
        from release import runtime
        bundle = Path(directory) / 'RiffchargedRacing'; bundle.mkdir()
        runtime.common_files(bundle, self.META, 'linux')
        return bundle

    def test_linux_common_files_carry_icon_template_and_installer(self):
        with tempfile.TemporaryDirectory() as directory:
            bundle = self._bundle(directory)
            self.assertEqual((bundle / 'riffcharged-racing.png').read_bytes()[:8], b'\x89PNG\r\n\x1a\n')
            self.assertTrue((bundle / 'install-desktop-entry').stat().st_mode & 0o111)
            self.assertFalse((bundle / 'riffcharged-racing.desktop.in').stat().st_mode & 0o111)
            self.assertIn('install-desktop-entry', (bundle / 'README.txt').read_text())
            self.assertIn('StartupWMClass=RIFFCHARGED RACING', (bundle / 'riffcharged-racing.desktop.in').read_text())      # measured: the window's WM_CLASS is the project title
            from release import runtime
            windows = Path(directory) / 'win'; windows.mkdir(); runtime.common_files(windows, self.META, 'windows')
            self.assertFalse((windows / 'riffcharged-racing.png').exists())

    def test_the_installer_writes_only_the_per_user_entry_with_the_real_folder(self):
        import subprocess
        with tempfile.TemporaryDirectory() as directory:
            bundle = self._bundle(directory)
            (bundle / 'riffcharged-racing').write_text('#!/bin/sh\n'); (bundle / 'riffcharged-racing').chmod(0o755)
            data = Path(directory) / 'xdg'
            env = dict(os.environ, XDG_DATA_HOME=str(data), HOME=str(Path(directory) / 'home'))
            run = lambda *a: subprocess.run([str(bundle / 'install-desktop-entry'), *a], env=env, capture_output=True, text=True, cwd='/')
            (data / 'applications').mkdir(parents=True); (data / 'applications/riff-racers.desktop').write_text('[Desktop Entry]\n')      # the menu entry of a build with the earlier name
            result = run(); self.assertEqual(result.returncode, 0, result.stderr)
            entry = (data / 'applications/riffcharged-racing.desktop').read_text()
            self.assertIn('Exec=' + str(bundle) + '/riffcharged-racing', entry)
            self.assertIn('Icon=' + str(bundle) + '/riffcharged-racing.png', entry)
            self.assertNotIn('@', entry)
            self.assertEqual(sorted(p.name for p in data.rglob('*') if p.is_file()), ['riffcharged-racing.desktop'])
            self.assertEqual(run('--remove').returncode, 0); self.assertFalse((data / 'applications/riffcharged-racing.desktop').exists())
            (bundle / 'riffcharged-racing.png').unlink()
            self.assertEqual(run().returncode, 2)

    def test_linux_bundle_check_rejects_a_missing_icon(self):
        with tempfile.TemporaryDirectory() as directory:
            bundle = self._bundle(directory)
            for name in ('game.projectc', 'game.arci', 'game.arcd', 'game.dmanifest'): (bundle / name).write_bytes(b'data')
            for name in ('RIFFCHARGEDRACING.x86_64', 'RIFFCHARGEDRACING.opengl.x86_64', 'riffcharged-racing'): (bundle / name).write_bytes(b'\x7fELF'); (bundle / name).chmod(0o755)
            (bundle / 'riffcharged-racing.png').unlink()
            with self.assertRaisesRegex(ValueError, 'icon'): validation.inspect_bundle(bundle, 'linux')


class MacosStaging(unittest.TestCase):
    """S5U-08: a Bob-built .app is staged next to the notices, checked against game.project/version.lua and its own settings, and zipped with its Unix modes."""

    @staticmethod
    def _macho(cpu, frameworks=('Metal', 'OpenGL')):
        import struct
        commands = [struct.pack('<IIIIII', 0x32, 24, 1, 12 << 16, 27 << 16, 0)]
        for name in frameworks:
            path = ('/System/Library/Frameworks/%s.framework/Versions/A/%s' % (name, name)).encode().ljust(80, b'\0')
            commands.append(struct.pack('<IIIIII', 0xC, 24 + len(path), 24, 0, 0, 0) + path)
        return struct.pack('<IiiIIIII', 0xFEEDFACF, cpu, 0, 2, len(commands), sum(map(len, commands)), 0, 0) + b''.join(commands)

    def _app(self, root, arch='intel', identifier=None, version=None, dirty='0', cpu=None, frameworks=('Metal', 'OpenGL')):
        import plistlib
        from release import stage_macos
        want = stage_macos.ARCH[arch]
        app = Path(root) / 'RIFFCHARGED RACING.app'
        (app / 'Contents/MacOS').mkdir(parents=True); (app / 'Contents/Resources').mkdir()
        current = versioning.read_version()['GAME_VERSION']
        (app / 'Contents/Info.plist').write_bytes(plistlib.dumps({'CFBundleIdentifier': identifier or stage_macos.root_setting('osx', 'bundle_identifier'), 'CFBundleExecutable': 'RIFFCHARGEDRACING',
                                                                  'CFBundleShortVersionString': version or current, 'CFBundleIconFile': 'icon.icns'}))
        (app / 'Contents/MacOS/RIFFCHARGEDRACING').write_bytes(self._macho(want['cpu'] if cpu is None else cpu, frameworks)); (app / 'Contents/MacOS/RIFFCHARGEDRACING').chmod(0o744)
        (app / 'Contents/Resources/icon.icns').write_bytes(b'icns')
        (app / 'Contents/Resources/game.projectc').write_text('[project]\nversion = %s\n\n[release]\nchannel = beta\narchitecture = %s\ncommit = %s\ndirty = %s\nbuild_id = b1\nsource_fingerprint = %s\ndistribution = itch\n' % (
            version or current, want['name'], 'a' * 40, dirty, 'f' * 64))
        return app

    def test_a_good_app_is_staged_with_the_program_file_executable_and_a_zip_that_keeps_it(self):
        from release import stage_macos
        with tempfile.TemporaryDirectory() as directory:
            app = self._app(directory)
            out, metadata = stage_macos.stage(app, 'intel', Path(directory) / 'stage')
            self.assertEqual(sorted(p.name for p in out.glob('*.app')), ['RIFFCHARGED RACING.app'])
            self.assertEqual((out / 'RIFFCHARGED RACING.app/Contents/MacOS/RIFFCHARGEDRACING').stat().st_mode & 0o777, 0o755)
            self.assertEqual((out / 'RIFFCHARGED RACING.app/Contents/Resources/game.projectc').stat().st_mode & 0o777, app.joinpath('Contents/Resources/game.projectc').stat().st_mode & 0o777)
            self.assertIn('Open Anyway', (out / 'README.txt').read_text())
            self.assertIn('ARCHITECTURE=x86_64', (out / 'build-info.txt').read_text())
            self.assertIn('PLATFORM=macos-intel', (out / 'build-info.txt').read_text())
            self.assertEqual(stage_macos.checksums(out), len([p for p in out.rglob('*') if p.is_file()]) - 1)
            archive = Path(directory) / 'x.zip'; stage_macos.archive(out, archive, 0)
            with zipfile.ZipFile(archive) as z:
                modes = {i.filename: (i.external_attr >> 16) & 0o777 for i in z.infolist()}
            self.assertEqual(modes['RIFFCHARGED RACING.app/Contents/MacOS/RIFFCHARGEDRACING'], 0o755)
            with self.assertRaisesRegex(ValueError, 'refusing to overwrite'): stage_macos.stage(app, 'intel', out)

    def test_an_app_that_does_not_match_is_refused_with_the_reason(self):
        from release import stage_macos
        cases = (('arm64 program file in an intel staging', dict(cpu=0x0100000C), 'CPU'), ('other bundle id', dict(identifier='example.unnamed'), 'CFBundleIdentifier'),
                 ('other version', dict(version='9.9.9'), 'CFBundleShortVersionString'), ('dirty build', dict(dirty='1'), 'dirty'),
                 ('no Metal', dict(frameworks=('OpenGL',)), 'graphics interface: Metal'), ('no OpenGL', dict(frameworks=('Metal',)), 'graphics interface: OpenGL'))
        for name, kwargs, word in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as directory:
                problems = stage_macos.check(self._app(directory, **kwargs), 'intel')
                self.assertTrue(any(word in p for p in problems), problems)
        with tempfile.TemporaryDirectory() as directory:
            app = self._app(directory)
            (app / 'Contents/Resources/dangling').symlink_to('missing')
            self.assertTrue(any('broken symlink' in p for p in stage_macos.check(app, 'intel')))
            with self.assertRaises(ValueError): stage_macos.stage(app, 'intel', Path(directory) / 'stage')

    def test_the_build_settings_name_the_processor(self):
        """The update notice picks its channel by `release.architecture`; until 6.5.07 it was edited by hand for every Apple Silicon build."""
        with tempfile.TemporaryDirectory() as directory:
            for platform, word in (('macos-arm64', 'arm64'), ('macos-intel', 'x86_64'), ('linux', 'x86_64'), ('windows', 'x86_64'), ('html5', 'wasm32')):
                path = Path(directory) / (platform + '.settings'); versioning.settings(path, 'beta', platform)
                self.assertIn('architecture = %s\n' % word, path.read_text())

    def test_the_other_platforms_keep_their_build_info(self):
        from release import runtime
        with tempfile.TemporaryDirectory() as directory:
            bundle = Path(directory); runtime.common_files(bundle, dict(version='0.1.0', rc='', save_version=5, channel='beta', build_id='b', commit='a' * 40, dirty=False, source_fingerprint='f' * 64), 'windows')
            self.assertIn('ARCHITECTURE=x86_64', (bundle / 'build-info.txt').read_text())

    def test_an_app_is_added_to_a_built_release_only_when_it_is_that_build(self):
        """S5U-11: the app joins `dist/<channel>/<version>` as its own folder, ZIP, manifest entry and checksum line; a foreign build or a second add is refused."""
        from release import stage_macos
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            version = versioning.read_version()['GAME_VERSION']
            output = root / 'release'; (output / 'manifests').mkdir(parents=True); (output / 'packages').mkdir(); (output / 'checksums').mkdir()
            (output / 'checksums/SHA256SUMS.txt').write_text('')
            manifest = dict(version=version, channel='beta', commit='a' * 40, build_id='b1', source_fingerprint='f' * 64, distribution='itch', source_date_epoch=1_700_000_000, platforms={})
            versioning.dump(output / 'manifests/release.json', manifest)
            app = self._app(root / 'one', arch='arm64') if (root / 'one').mkdir() is None else None
            folder, artifact = stage_macos.into_release(app, 'arm64', output)
            self.assertEqual(folder, output / 'macos-arm64' / 'RiffchargedRacing')
            self.assertTrue(artifact['filename'].endswith('-macOS-AppleSilicon.zip'))
            recorded = json.loads((output / 'manifests/release.json').read_text())['platforms']
            self.assertEqual(list(recorded), ['macos-arm64']); self.assertEqual(recorded['macos-arm64']['distribution'], 'itch')
            self.assertIn(artifact['sha256'] + '  packages/' + artifact['filename'], (output / 'checksums/SHA256SUMS.txt').read_text())
            with zipfile.ZipFile(output / 'packages' / artifact['filename']) as z:
                modes = {i.filename: (i.external_attr >> 16) & 0o777 for i in z.infolist()}
            self.assertEqual(modes['RiffchargedRacing/RIFFCHARGED RACING.app/Contents/MacOS/RIFFCHARGEDRACING'], 0o755)
            self.assertEqual(modes['RiffchargedRacing/RIFFCHARGED RACING.app/Contents/Resources/game.projectc'], 0o644)
            with self.assertRaisesRegex(ValueError, 'already part'): stage_macos.into_release(app, 'arm64', output)
            (root / 'two').mkdir(); other = self._app(root / 'two', arch='intel')
            text = (other / 'Contents/Resources/game.projectc'); text.write_text(text.read_text().replace('build_id = b1', 'build_id = other'))
            with self.assertRaisesRegex(ValueError, 'build_id'): stage_macos.into_release(other, 'intel', output)
            self.assertFalse((output / 'macos-intel').exists())
