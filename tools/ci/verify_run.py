#!/usr/bin/env python3
"""Check that a release artifact comes from a trusted, approved GitHub Actions run, then unpack it (ALPHA-13). Offline: it reads files only.

    python3 tools/ci/verify_run.py --run-json run.json --artifacts-json artifacts.json --zip artifact.zip --dest DIR \
        --repository owner/repo --workflow .github/workflows/release-build.yml --branch demo --branch main \
        --channel beta --version 0.1.0-alpha.1+rc.1 --commit <12+ hex> --hash-windows H --hash-linux H

The JSON files are the answers of `gh api repos/<repo>/actions/runs/<id>`, `.../runs/<id>/artifacts` and the ZIP of `.../actions/artifacts/<id>/zip`
(workflows/release-verify.yml fetches them; you can fetch them yourself). Checked before anything is unpacked: the run finished with success, was started by hand
(workflow_dispatch) from the release-build workflow of this repository (no fork), on an allowed branch, at the approved commit; exactly one artifact of the expected
name, not expired, and the ZIP's SHA-256 equals the digest GitHub recorded for it. After unpacking (the bundle folders are rebuilt from the ZIPs, with the execute bits from the ZIP attributes): release manifest equals the
approved version, commit and both package hashes, and the RC manifest is `frozen`, names the run's commit and passes `rc_manifest.py verify` file by file.
Nothing is built or uploaded, no secret is read. A failure of any check exits 1: nothing may be pushed from that artifact.
"""
import argparse
import hashlib
import json
import sys
import tarfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from release import rc_manifest


def artifact_name(version):
    base, _, rc = version.partition('+rc.')
    return 'riff-racers-release-%s-rc%s' % (base, rc or '0')


def check_run(run, repository, workflow, branches, commit):
    problems = []
    if run.get('status') != 'completed' or run.get('conclusion') != 'success': problems.append('the run is not a finished success (status %r, conclusion %r)' % (run.get('status'), run.get('conclusion')))
    if run.get('event') != 'workflow_dispatch': problems.append('the run was not started by hand (event %r)' % run.get('event'))
    if str(run.get('path', '')).split('@')[0] != workflow: problems.append('the run belongs to workflow %r, not %s' % (run.get('path'), workflow))
    if (run.get('repository') or {}).get('full_name') != repository or (run.get('head_repository') or {}).get('full_name') != repository: problems.append('the run does not come from %s (fork or other repository)' % repository)
    if run.get('head_branch') not in branches: problems.append('the run is on branch %r, allowed: %s' % (run.get('head_branch'), ', '.join(branches)))
    if len(commit) < 12 or not str(run.get('head_sha', '')).startswith(commit): problems.append('the run built commit %s, not the approved %s' % (str(run.get('head_sha'))[:12], commit))
    return problems


def check_artifact(listing, name):
    found = [a for a in listing.get('artifacts', []) if a.get('name') == name]
    if len(found) != 1: return None, ['expected exactly one artifact named %s, found %d' % (name, len(found))]
    artifact, problems = found[0], []
    if artifact.get('expired'): problems.append('the artifact has expired')
    if not str(artifact.get('digest', '')).startswith('sha256:'): problems.append('GitHub recorded no SHA-256 digest for the artifact')
    return artifact, problems


def check_zip(path, artifact):
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return [] if 'sha256:' + digest == artifact.get('digest') else ['the downloaded ZIP is not the artifact GitHub recorded (digest differs)']


def extract_bundle(package, target):
    """Unpack one release ZIP into target; the execute bits come from the ZIP's own file attributes, paths cannot leave target."""
    target = Path(target).resolve(); target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(package) as archive:
        for info in archive.infolist():
            path = (target / info.filename).resolve()
            if target not in path.parents and path != target: raise ValueError('unsafe path in a package: %s' % info.filename)
            if info.is_dir(): path.mkdir(parents=True, exist_ok=True); continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.read(info))
            mode = (info.external_attr >> 16) & 0o777
            path.chmod(mode or 0o644)


def unpack(zip_path, dest, channel, version):
    """The artifact holds the ZIPs, manifests and logs (GitHub Free stores little); the bundle folders are rebuilt from the ZIPs so the folder check is real."""
    dest = Path(dest); dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        names = set(archive.namelist())
        if not {'release.tar', 'rc-manifest.json'} <= names: raise ValueError('the artifact lacks release.tar or rc-manifest.json')
        archive.extract('release.tar', dest); archive.extract('rc-manifest.json', dest)
    with tarfile.open(dest / 'release.tar') as bundle:
        bundle.extractall(dest, filter='data')                          # refuses paths outside dest
    base = version.split('+', 1)[0]
    release = json.loads((dest / 'dist' / channel / base / 'manifests/release.json').read_text())
    for key, artifact in release['platforms'].items():
        extract_bundle(dest / 'dist' / channel / base / 'packages' / artifact['filename'], dest / 'dist' / channel / base / rc_manifest.DIRECTORY[key])
    return json.loads((dest / 'rc-manifest.json').read_text())


def check_release(dest, manifest, channel, version, commit, hashes, run_commit):
    problems = []
    base = version.split('+', 1)[0]
    release = json.loads((Path(dest) / 'dist' / channel / base / 'manifests/release.json').read_text())
    if release.get('version_full') != version: problems.append('the release manifest holds %s, not the approved %s' % (release.get('version_full'), version))
    if not release.get('commit', '').startswith(commit) or release.get('commit') != run_commit: problems.append('the release manifest commit does not match the approved commit and the run')
    for platform, key in (('windows', 'windows-x86_64'), ('linux', 'linux-x86_64')):
        if release['platforms'][key]['sha256'] != hashes[platform]: problems.append('the %s package hash differs from the approved hash' % platform)
    for archive in manifest.get('archives', []):
        wanted = hashes['windows' if archive['platform'].startswith('windows') else 'linux']
        if archive['sha256'] != wanted: problems.append('the RC manifest holds another %s package hash than the approved one' % archive['platform'])
        package = Path(dest) / 'dist' / channel / base / 'packages' / archive['filename']
        if not package.is_file() or hashlib.sha256(package.read_bytes()).hexdigest() != wanted: problems.append('the %s package file does not have the approved hash' % archive['platform'])
    if manifest.get('status') != 'frozen': problems.append('the RC manifest is %s, not frozen' % manifest.get('status'))
    if manifest.get('commit') != run_commit: problems.append('the RC manifest names another commit than the run')
    problems += ['RC manifest: ' + p for p in rc_manifest.verify(manifest, Path(dest))[:10]]
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('run-json', 'artifacts-json', 'zip', 'dest', 'repository', 'workflow', 'channel', 'version', 'commit', 'hash-windows', 'hash-linux'): parser.add_argument('--' + name, required=True)
    parser.add_argument('--branch', action='append', required=True)
    args = parser.parse_args(argv)
    run = json.loads(Path(args.run_json).read_text())
    problems = check_run(run, args.repository, args.workflow, args.branch, args.commit)
    artifact, more = check_artifact(json.loads(Path(args.artifacts_json).read_text()), artifact_name(args.version)); problems += more
    if artifact: problems += check_zip(args.zip, artifact)
    if problems:
        for line in problems: print('PROBLEM', line)
        print('RUN VERIFY: FAIL, %d problems; nothing was unpacked' % len(problems)); return 1
    manifest = unpack(args.zip, args.dest, args.channel, args.version)
    problems = check_release(args.dest, manifest, args.channel, args.version, args.commit, {'windows': args.hash_windows, 'linux': args.hash_linux}, run['head_sha'])
    for line in problems: print('PROBLEM', line)
    print('RUN VERIFY: %s (%s, commit %s, run %s)' % ('PASS' if not problems else 'FAIL, %d problems' % len(problems), args.version, run['head_sha'][:12], run.get('id')))
    return 0 if not problems else 1


if __name__ == '__main__':
    try: sys.exit(main())
    except (ValueError, KeyError, OSError, json.JSONDecodeError, tarfile.TarError, zipfile.BadZipFile) as error:
        print('RUN VERIFY REFUSED: %s' % error, file=sys.stderr); sys.exit(1)
