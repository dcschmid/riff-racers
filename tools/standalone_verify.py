#!/usr/bin/env python3
"""Assemble and inspect local portable candidates; exercise signing without publishing."""
import argparse
import base64
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import jsonschema
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

sys.path.insert(0, str(Path(__file__).resolve().parent))
from release import packaging, standalone
from release.versioning import ROOT, dump


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract(archive, destination):
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for entry in z.infolist():
            parts = entry.filename.split('/')
            assert parts[0] == 'RiffRacers' and '..' not in parts and '\\' not in entry.filename
            path = Path(z.extract(entry, destination))
            if not entry.is_dir(): path.chmod((entry.external_attr >> 16) & 0o777 or 0o644)
    return destination / 'RiffRacers'


def signing_check(output, manifest):
    # Snapshot the actual CLI. Its repository root and private key are separate;
    # neither ephemeral secrets nor changes enter the working release directory.
    with tempfile.TemporaryDirectory(prefix='riff-sign-cli-') as temp:
        work = Path(temp); project = work / 'project'
        shutil.copytree(ROOT / 'tools/release', project / 'tools/release', ignore=shutil.ignore_patterns('__pycache__'))
        (project / 'scripts').mkdir()
        shutil.copy2(ROOT / 'scripts/prepare-update.sh', project / 'scripts/prepare-update.sh')
        release = project / 'dist' / manifest['channel'] / manifest['version']
        dump(release / 'manifests/release.json', manifest)
        (release / 'packages').symlink_to(output / 'packages', target_is_directory=True)
        key = Ed25519PrivateKey.generate(); key_path = work / 'signing.pem'
        key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        key_path.chmod(0o600)
        notes = work / 'notes.json'; notes.write_text('["FIXED: Local verification candidate"]')
        command = [str(project / 'scripts/prepare-update.sh'), manifest['version'], manifest['channel'],
                   '--base-url', 'https://example.invalid/local-qa', '--notes', str(notes),
                   '--signing-key', str(key_path), '--key-id', 'ephemeral-qa']
        result = subprocess.run(command, text=True, capture_output=True)
        assert result.returncode == 0, result.stderr
        candidate = release / 'update-candidate/latest.json'
        body = candidate.read_bytes(); sidecar = json.loads(candidate.with_suffix('.json.sig').read_text())
        signature = sidecar['signatures'][0]
        assert signature['manifest_sha256'] == hashlib.sha256(body).hexdigest()
        key.public_key().verify(base64.b64decode(signature['signature']), b'Riff Racers update manifest v1\0' + body)
        signed = json.loads(body)
        jsonschema.validate(signed, json.loads((ROOT / 'tools/release/release-manifest.schema.json').read_text()))
        assert all(a['url'].startswith('https://example.invalid/') for a in signed['platforms'].values())
        shutil.copytree(release / 'update-candidate', output / 'update-candidate', dirs_exist_ok=True)
        checks = {'valid_cli_signature': True}
        def reject(arguments, phrase):
            failed = subprocess.run(arguments, text=True, capture_output=True)
            assert failed.returncode != 0 and phrase in failed.stderr, failed.stderr
        key_path.chmod(0o644)
        reject(command, 'permissions must be 0600'); checks['key_permissions'] = True
        key_path.chmod(0o600)
        inside = project / 'forbidden.pem'; shutil.copy2(key_path, inside)
        bad = command.copy(); bad[bad.index('--signing-key') + 1] = str(inside)
        reject(bad, 'outside the repository'); checks['repository_key_rejected'] = True
        bad = command.copy(); bad[bad.index('--base-url') + 1] = 'http://127.0.0.1:8000'
        reject(bad, 'plain HTTPS'); checks['http_rejected'] = True
        tampered = json.loads(json.dumps(manifest))
        next(iter(tampered['platforms'].values()))['sha256'] = '0' * 64
        dump(release / 'manifests/release.json', tampered)
        reject(command, 'Release package changed'); checks['altered_package_metadata'] = True
        return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linux-release', type=Path, required=True)
    parser.add_argument('--windows-release', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=ROOT / 'build/standalone-candidate/0.1.1')
    args = parser.parse_args(); output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    sources = {'linux': args.linux_release.resolve(), 'windows': args.windows_release.resolve()}
    manifests = {p: json.loads((s / 'manifests/release.json').read_text()) for p, s in sources.items()}
    assert {k: v for k, v in manifests['linux'].items() if k != 'platforms'} == {k: v for k, v in manifests['windows'].items() if k != 'platforms'}
    keys = ('version', 'save_version', 'channel', 'distribution', 'commit', 'dirty', 'source_date_epoch', 'source_fingerprint', 'build_id')
    metadata = {k: manifests['linux'][k] for k in keys}
    artifacts = {}; portable = {}; evidence = {}
    (output / 'packages').mkdir(exist_ok=True)
    for platform, source in sources.items():
        artifact = manifests[platform]['platforms'][packaging.KEYS[platform]]
        raw = source / 'packages' / artifact['filename']
        assert digest(raw) == artifact['sha256'] and raw.stat().st_size == artifact['size']
        shutil.copy2(raw, output / 'packages' / raw.name)
        bundle = extract(raw, output / 'input' / platform)
        artifacts[platform] = artifact
        portable[platform] = standalone.package(output, bundle, artifact, metadata, platform)
        package = output / 'packages' / portable[platform]['filename']
        installation = extract(package, output / 'extracted' / platform)
        receipt = json.loads((installation / 'launcher-data/install.json').read_text())
        assert receipt['current']['artifact'] == artifact and receipt['pending'] is False
        game = installation / 'app/versions' / artifact['sha256']
        assert digest(game / 'package-files.json') == artifact['inventory_sha256']
        outer = json.loads((installation / 'package-files.json').read_text())
        assert any(e['path'].endswith('/package-files.json') for e in outer['files'])
        for entry in outer['files']:
            assert digest(installation / entry['path']) == entry['sha256']
        launcher = installation / ('RiffRacersLauncher.exe' if platform == 'windows' else 'RiffRacersLauncher')
        if platform == 'linux':
            assert launcher.stat().st_mode & 0o111 and (game / 'riff-racers').stat().st_mode & 0o111
            status = subprocess.run([str(launcher), '--status'], capture_output=True, text=True)
            assert status.returncode == 0 and json.loads(status.stdout)['current']['version'] == metadata['version'], status.stderr
            blocked = subprocess.run([str(launcher), '--config', '/unused', '--check'], capture_output=True, text=True)
            assert blocked.returncode != 0 and 'local-test' in blocked.stderr
        else:
            assert launcher.read_bytes()[:2] == b'MZ' and (game / 'RiffRacers.exe').read_bytes()[:2] == b'MZ'
        evidence[platform] = dict(package_bytes=package.stat().st_size, sha256=digest(package), files=len(outer['files']) + 1)
    manifest = packaging.manifests(output, metadata, artifacts, portable)
    jsonschema.validate(manifest, json.loads((ROOT / 'tools/release/release-manifest.schema.json').read_text()))
    for line in (output / 'checksums/SHA256SUMS.txt').read_text().splitlines():
        expected, path = line.split('  ', 1); assert digest(output / path) == expected
    evidence['signing_cli'] = signing_check(output, manifest)
    dump(output / 'reports/verification.json', evidence)
    print('PASS: Linux/Windows portable packages, inventories, checksums, Linux startup metadata, production override rejection and external-key signing CLI')
    print(json.dumps(evidence, indent=2))


if __name__ == '__main__': main()
