#!/usr/bin/env python3
"""Prepare signed latest.json candidates locally. This command never publishes."""
import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlparse, quote
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from release.versioning import ROOT, dump
from release.runtime import sha256

DOMAIN = b'Riff Racers update manifest v1\0'


def sign(body, key, key_id):
    return dict(key_id=key_id, algorithm='ed25519', manifest_sha256=hashlib.sha256(body).hexdigest(), signature=base64.b64encode(key.sign(DOMAIN + body)).decode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version');parser.add_argument('channel', choices=('stable', 'beta'))
    parser.add_argument('--base-url', required=True);parser.add_argument('--notes', required=True, type=Path)
    parser.add_argument('--signing-key', required=True, type=Path);parser.add_argument('--key-id', required=True)
    parser.add_argument('--mandatory-reason')
    args = parser.parse_args()
    url = urlparse(args.base_url)
    if url.scheme != 'https' or not url.hostname or url.username or url.password or url.query or url.fragment: raise ValueError('Production base URL must be plain HTTPS')
    if not args.key_id or len(args.key_id) > 64: raise ValueError('Invalid signing key ID')
    if args.mandatory_reason is not None and (not args.mandatory_reason.strip() or len(args.mandatory_reason) > 2048): raise ValueError('Mandatory update needs a concise reason')
    key_path = args.signing_key.resolve()
    if key_path.is_relative_to(ROOT): raise ValueError('Private signing keys must live outside the repository')
    if key_path.stat().st_mode & 0o077: raise ValueError('Private key permissions must be 0600')
    key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    if not isinstance(key, Ed25519PrivateKey): raise ValueError('Expected an Ed25519 private key')
    output = ROOT / 'dist' / args.channel / args.version
    manifest = json.loads((output / 'manifests/release.json').read_text())
    if manifest['version'] != args.version or manifest['channel'] != args.channel: raise ValueError('Release identity mismatch')
    notes = json.loads(args.notes.read_text())
    if not isinstance(notes, list) or len(notes) > 100 or not all(isinstance(n, str) and len(n) <= 2048 for n in notes): raise ValueError('Notes must be a bounded JSON string array')
    manifest['notes'] = notes;manifest['mandatory'] = bool(args.mandatory_reason)
    if args.mandatory_reason: manifest['mandatory_reason'] = args.mandatory_reason
    manifest['platforms'] = {k:v for k,v in manifest['platforms'].items() if k != 'html5'}
    for artifact in manifest['platforms'].values():
        if artifact.get('distribution') != 'standalone': raise ValueError('Update feed needs explicit standalone builds')
        path = output / 'packages' / artifact['filename']
        if sha256(path) != artifact['sha256'] or path.stat().st_size != artifact['size']: raise ValueError('Release package changed')
        if not all(k in artifact for k in ('unpacked_size', 'file_count', 'inventory_sha256')): raise ValueError('Rebuild with package inventory support')
        artifact['url'] = args.base_url.rstrip('/') + '/' + args.channel + '/' + quote(args.version, safe='') + '/packages/' + quote(artifact['filename'], safe='')
    candidate = output / 'update-candidate/latest.json';dump(candidate, manifest)
    dump(candidate.with_suffix('.json.sig'), dict(schema_version=1, signatures=[sign(candidate.read_bytes(), key, args.key_id)]))
    print('Prepared signed candidate: ' + str(candidate.relative_to(ROOT)) + '\nNo files were published.')


if __name__ == '__main__': main()
