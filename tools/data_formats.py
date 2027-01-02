#!/usr/bin/env python3
"""Do JSON and save files mean the same in another engine version? (Sprint 6.5, package 6.5.19)
  python3 tools/data_formats.py WORKDIR                                  # the pinned engine against the recorded results of Defold 1.14.1
  python3 tools/data_formats.py WORKDIR --bob OLD/bob.jar --record DIR   # record another engine: results.txt and twenty files of each kind
  python3 tools/data_formats.py WORKDIR --read FILE ...                  # also read these files (*.json or sys.save files); prints a short number, never the content
Builds the small project tools/data_formats and runs it hidden, without network and sound. WORKDIR: a new or empty folder outside the project.
Error messages may differ between versions, what counts is whether a case is refused. Results: docs/engineering/defold-1.14.2/saves-and-builds.md"""
import argparse, os, re, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; RECORDED = ROOT/'tests/fixtures/data_formats_engine_1_14_1'
HIDDEN = ['bwrap', '--dev-bind', '/', '/', '--unshare-net', '--die-with-parent']


def build(work, bob):
    project = work/'project'; shutil.copytree(ROOT/'tools/data_formats', project)
    run = subprocess.run([*HIDDEN, 'java', '-jar', str(bob), '--root', '.', '--platform', 'x86_64-linux', '--variant', 'debug', '--archive', '--bundle-output', str(work/'app'), 'resolve', 'build', 'bundle'],
                         cwd=project, capture_output=True, text=True, timeout=110)
    if run.returncode: sys.exit('Bob failed:\n'+(run.stdout+run.stderr)[-2000:])
    return work/'app/data-formats'


def play(app, out, read, number=1500):
    out.mkdir(); env = {k: v for k, v in os.environ.items() if k != 'WAYLAND_DISPLAY'}; env['PATH'] = str(ROOT/'.cache/ui-qa/xvfb/usr/bin')+':'+env['PATH']
    run = subprocess.run([*HIDDEN, '--tmpfs', '/dev/input', '--tmpfs', '/dev/snd', '--perms', '1777', '--tmpfs', '/tmp/.X11-unix', 'xvfb-run', '-n', str(number), '-s', '-screen 0 320x240x24',
        str(next(app.glob('*.x86_64'))), '--graphics-adapter=opengl', '--config=sound.device=null', '--config=data.out='+str(out), '--config=data.read='+';'.join(map(str, read))],
        cwd=app, env=env, capture_output=True, text=True, errors='replace', timeout=100)
    (out/'log.txt').write_text(run.stdout+run.stderr)
    if run.returncode or not (out/'results.txt').is_file(): sys.exit('the probe did not finish, exit %d:\n%s' % (run.returncode, (run.stdout+run.stderr)[-1500:]))
    print('\n'.join(re.findall(r'DATA_FORMATS_(?:TIME|ENGINE) .*', run.stdout)))
    return dict(l.split('\t', 1) for l in (out/'results.txt').read_text().splitlines())


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('work', type=Path); a.add_argument('--bob', type=Path, default=ROOT/'.cache/defold/bob.jar'); a.add_argument('--record', type=Path)
    a.add_argument('--read', type=Path, nargs='*', default=[]); a = a.parse_args(); work = a.work.resolve()
    if work.is_relative_to(ROOT): sys.exit('not inside the project')
    if work.exists() and any(work.iterdir()): sys.exit('the folder is not empty: '+str(work))
    work.mkdir(parents=True, exist_ok=True); app = build(work, a.bob.resolve())
    recorded = [] if a.record else sorted(RECORDED.glob('tree-*.json'))+sorted(RECORDED.glob('save-*.save'))
    got = play(app, work/'out', recorded+[p.resolve() for p in a.read])
    for p in a.read: print('%s: %s' % (p.name, got['file '+p.name]))
    if a.record:
        a.record.mkdir(parents=True, exist_ok=True)
        for p in [work/'out/results.txt', *(work/'out').glob('tree-*.json'), *(work/'out').glob('save-*.save')]: shutil.copy(p, a.record)
        print('recorded: %d lines' % len(got)); return
    want = dict(l.split('\t', 1) for l in (RECORDED/'results.txt').read_text().splitlines()); skip = {'file '+p.name for p in a.read}; bad = []
    for name in sorted(set(want) | set(got)-skip):
        if not name.startswith('file ') and want.get(name) != got.get(name): bad.append(name); print('DIFFERENT  %s\n   recorded %s\n   now      %s' % (name, str(want.get(name))[:300], str(got.get(name))[:300]))
    for p in recorded:
        if 'as written, same after writing it again' not in got['file '+p.name]: bad.append(p.name); print('DIFFERENT  file of the other engine: '+p.name, got['file '+p.name])
    print('DATA FORMATS %s: %d cases, %d files of the other engine read, %d different' % ('FAIL' if bad else 'PASS', len(want), len(recorded), len(bad))); sys.exit(bool(bad))


if __name__ == '__main__': main()
