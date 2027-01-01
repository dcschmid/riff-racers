#!/usr/bin/env python3
"""Optional content as a local package: prototype for Defold 1.14.2 archive manifests (Sprint 6.5, package 6.5.18).
The game does not use any of this. Results, rules and the plan: docs/engineering/defold-1.14.2/dlc-packages.md

  python3 tools/dlc_prototype.py WORKDIR [--keep] [--shots] [--older PACKAGE]      # WORKDIR: an empty or new folder outside the project

Bundles the tiny project tools/dlc_prototype with the pinned Bob (one base, one optional world), without any network, and runs the bundled game hidden
through every case: no package, a good one, a damaged one, one for another game or engine ... Exit 1 when a case does not do what is written beside it."""
import argparse, collections, concurrent.futures, json, os, random, re, shutil, subprocess, sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from tools import defold_output
BOB = ROOT/'.cache/defold/bob.jar'; FIXTURE = ROOT/'tools/dlc_prototype'; PACK = 'world_06'; PIECE = 1 << 20
ENGINE = json.loads((ROOT/'tools/defold-version.json').read_text())['sha1']
NUMBER = 960; VARIANT = 'debug'
OFFLINE = ['bwrap', '--dev-bind', '/', '/', '--unshare-net', '--die-with-parent']


def bundle(work, name, pairs=(), rename=(), options=('--all-packages',)):
    """A copy of the fixture with (file, old, new) replaced and files renamed, bundled. -> exit code, output of Bob"""
    project = work/name/'project'; shutil.copytree(FIXTURE, project)
    for f, a, b in pairs:
        p = project/f; s = p.read_text(); assert a in s, (f, a); p.write_text(s.replace(a, b))
    for a, b in rename: (project/a).rename(project/b)
    run = subprocess.run([*OFFLINE, 'java', '-jar', str(BOB), '--root', '.', '--platform', 'x86_64-linux', '--variant', VARIANT, *options, '--bundle-output', str(work/name/'app'),
        '--bundle-report-html', str(work/name/'report.html'), 'resolve', 'build', 'bundle'], cwd=project, capture_output=True, text=True, timeout=110)
    (work/name/'bob.log').write_text(run.stdout+run.stderr); return run.returncode, run.stdout+run.stderr


def missing_from_base(project, app):
    """What the game itself reaches (through its collection proxies too) and the base does not contain. Bob 1.14.2 moves such files into a package without a word."""
    graph = json.loads((project/'build/default/game.graph.json').read_text()); nodes = {n['path']: n for n in graph['nodes']}
    seen, todo = set(), list(graph['bootstrap'])
    while todo:
        p = todo.pop()
        if p not in seen: seen.add(p); todo += nodes[p]['children'] if p in nodes else []
    manifest = dict(defold_output._fields((app/'game.dmanifest').read_bytes()))[1]
    inside = {dict(defold_output._fields(e))[3] for number, e in defold_output._fields(manifest) if number == 3}         # the hash of the path; a release manifest has no path
    return sorted(p for p in (seen | set(graph['custom'])) & set(graph['outputs']) if hash64(p.encode()) not in inside)


def hash64(data):
    """hash() of the engine (64 bit murmur). Slow in Python, fine for a tiny package; for a real one use com.dynamo.bob.util.MurmurHash out of bob.jar."""
    m = 0xc6a4a7935bd1e995; full = (1 << 64)-1; h = 0
    def mix(h, k): k = k*m & full; k ^= k >> 47; return (h*m & full) ^ (k*m & full)
    n = len(data)//8*8
    for i in range(0, n, 8): h = mix(h, int.from_bytes(data[i:i+8], 'little'))
    h = mix(mix(h, int.from_bytes(data[n:], 'little')), len(data)); h ^= h >> 47; h = h*m & full; return h ^ h >> 47


def label(package, project):
    """The label beside a package: what has to fit before the engine may see the file."""
    about = json.loads((project/'worlds'/PACK/'pack.json').read_text()); data = package.read_bytes()
    return {**about, 'engine': ENGINE, 'size': len(data), 'pieces': ['%016x' % hash64(data[i:i+PIECE].replace(b'\1', b'\1\1').replace(b'\0', b'\1\2')) for i in range(0, len(data), PIECE)]}


def play(app, packs, number, *config, shots=None):
    env = {k: v for k, v in os.environ.items() if k != 'WAYLAND_DISPLAY'}; env['PATH'] = str(ROOT/'.cache/ui-qa/xvfb/usr/bin')+':'+env['PATH']
    game = [str(next(app.glob('*.x86_64'))), '--graphics-adapter=opengl', '--config=sound.device=null', '--config=prototype.packs='+str(packs), '--config=prototype.out='+str(packs/'out.txt'), *config]
    if shots:                                                                       # a picture of each world, two seconds apart
        game = ['sh', '-c', '"$@" & sleep 2.2; import -window root %s/world_01.png; sleep 2.6; import -window root %s/world_06.png; wait $!' % (shots, shots), 'sh', *game, '--config=prototype.hold=2.4']
    run = subprocess.run([*OFFLINE, '--tmpfs', '/dev/input', '--tmpfs', '/dev/snd', '--perms', '1777', '--tmpfs', '/tmp/.X11-unix', 'xvfb-run', '-n', str(number), '-s', '-screen 0 960x540x24', *game],
        cwd=app, env=env, capture_output=True, text=True, errors='replace', timeout=60)
    errors = [l for l in (run.stdout+run.stderr).splitlines() if re.search(r'ERROR|FATAL|CRASH', l) and 'SOCKET' not in l]; out = packs/'out.txt'
    return run.returncode, (out.read_text() if out.is_file() else '')+'\n'.join(errors)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('work', type=Path); a.add_argument('--keep', action='store_true'); a.add_argument('--shots', action='store_true')
    a.add_argument('--release', action='store_true', help='the engine players get, instead of the debug engine')
    a.add_argument('--fuzz', type=int, default=0, metavar='N', help='additionally N packages with one random byte changed, given to the engine without a check')
    a.add_argument('--older', type=Path, help='a Live Update package written by an earlier Defold version'); a = a.parse_args()
    global VARIANT, NUMBER
    if a.release: VARIANT, NUMBER = "release", 1100
    work = a.work.resolve()
    if work.is_relative_to(ROOT): sys.exit('not inside the project')
    if work.exists() and any(work.iterdir()): sys.exit('the folder is not empty: '+str(work))
    work.mkdir(parents=True, exist_ok=True)
    failed = []
    def verdict(ok, name, text): print(('PASS  ' if ok else 'FAIL  ')+name+': '+text, flush=True); ok or failed.append(name)
    M = 'content.archivemanifest'; own = '/worlds/world_06/(world[.]collection|pack[.]json)'; scenes = ['worlds/%s/world.collection' % w for w in ('world_01', PACK)]
    rest = '  rules { name: "everything the game itself reaches" operation: REMOVE path: "/base/main[.]collection" no_match: ERROR }\n'
    builds = {'good': {}, 'whole': {'options': ()},
        'greedy': {'pairs': [(M, rest, ''), ('shared/rules.lua', 'version=1', 'version=2')]},                                   # the second rule forgotten
        'later': {'pairs': [(f, '/shared/shared.atlas', '/shared/karts.atlas') for f in scenes], 'rename': [('shared/shared.atlas', 'shared/karts.atlas')]},   # a later state of the game
        'typo': {'pairs': [(M, own, '/worlds/world_6/.*')]}, 'gap': {'pairs': [(M, '"/base/main[.]collection"', '"/base/main[.]collection|/worlds/world_06/track[.]lua"')]}}
    with concurrent.futures.ThreadPoolExecutor(3) as pool: bob = dict(zip(builds, pool.map(lambda n: bundle(work, n, **builds[n]), builds)))
    project = {n: work/n/'project' for n in builds}; app = {n: work/n/'app/dlc-prototype' for n in builds}; package = {n: project[n]/('build/packages/%s.zip' % PACK) for n in builds}
    for n in ('good', 'whole', 'greedy', 'later'):
        if bob[n][0]: sys.exit('Bob failed for "%s", see %s' % (n, work/n/'bob.log'))
    size = lambda n: sum(f.stat().st_size for f in app[n].glob('game.*'))
    verdict(not missing_from_base(project['good'], app['good']), 'base is complete', 'base %d bytes, package %d bytes, in one piece %d bytes' % (size('good'), package['good'].stat().st_size, size('whole')))
    verdict(not package['whole'].exists(), 'no package option', 'one game with everything in it, no package written')
    lost = missing_from_base(project['greedy'], app['greedy']); verdict('/shared/rules.luac' in lost, 'trap: second rule forgotten', 'Bob says nothing, but the base lost '+', '.join(lost))
    verdict(bob['typo'][0] != 0 and 'match' in bob['typo'][1], 'trap: rule without a match', 'Bob stops (no_match: ERROR)')
    verdict(bob['gap'][0] != 0 and 'absent from the base and all packages' in bob['gap'][1], 'trap: a file in neither part', 'Bob stops')
    # ---- the packages a player could have
    good = package['good'].read_bytes(); right = label(package['good'], project['good']); cases = {}
    def case(name, data, about=right, app_of='good', expect=(), never=(), config=()):
        folder = work/'packs'/re.sub(r'\W+', '-', name); folder.mkdir(parents=True)
        if data is not None: (folder/(PACK+'.zip')).write_bytes(data)
        if about: (folder/(PACK+'.json')).write_text(about if isinstance(about, str) else json.dumps(about))
        cases[name] = (app[app_of], folder, config, expect, never)
    BASE = 'world world_01: running, track=first_track laps=3 shared rules=1'; EXTRA = 'world world_06: running, track=extra_track laps=5 shared rules=1'; RAW = ('--config=prototype.scenario=raw',)
    with zipfile.ZipFile(package['good']) as z: big = max(z.infolist(), key=lambda i: i.compress_size); inside = big.header_offset+30+len(big.filename)+big.compress_size//2
    flip = lambda data, at: data[:at]+bytes([data[at] ^ 0xff])+data[at+1:]
    case('no package at all', None, None, expect=[BASE, 'package world_06: missing (no package)', 'END'], never=[EXTRA])
    case('good package', good, expect=[BASE, 'package world_06: ready', EXTRA, 'unmount: true, mounted now: false', 'world world_06: not loaded, proxy_error', 'END'])
    case('unmounted while it runs', good, config=['--config=prototype.scenario=early'], expect=[EXTRA, 'unmount while the world runs: true', 'world goes on', 'END'])
    case('label without package', None, expect=[BASE, 'missing (label without package)', 'END'])
    case('package without label', good, None, expect=[BASE, 'damaged (label)', 'END'], never=[EXTRA])
    case('label is not JSON', good, '{"id": ', expect=[BASE, 'damaged (label)', 'END'], never=[EXTRA])
    case('cut off', good[:len(good)//2], expect=[BASE, 'damaged (size)', 'END'], never=[EXTRA])
    case('one byte changed', flip(good, inside), expect=[BASE, 'damaged (content)', 'END'], never=[EXTRA])
    case('for other game content', good, {**right, 'base_api': 2}, expect=[BASE, 'incompatible (made for game content 2, this is 1)', 'END'], never=[EXTRA])
    case('for another engine', good, {**right, 'engine': '0'*40}, expect=[BASE, 'incompatible (made for another engine)', 'END'], never=[EXTRA])
    case('label of another version', good, {**right, 'version': 2}, expect=[BASE, 'damaged (label and package do not belong together)', 'END'], never=[EXTRA])
    # ---- what the engine itself notices, without our check
    case('engine alone: no file', None, None, config=RAW, expect=[BASE, 'END'], never=[EXTRA])
    case('engine alone: not a package', b'no package'*50, None, config=RAW, expect=[BASE, 'END'], never=[EXTRA])
    case('engine alone: cut off', good[:len(good)//2], None, config=RAW, expect=[BASE, 'END'], never=[EXTRA])
    case('engine alone: one byte changed', flip(good, inside), None, config=RAW, expect=[BASE, 'package world_06: ready', 'END'])
    if a.older: case('engine alone: made with an older Defold', a.older.read_bytes(), None, config=RAW, expect=[BASE, 'package world_06: ready', 'END'])
    else: print('NOT_RUN  engine alone: made with an older Defold (--older PACKAGE)')
    case('engine alone: package for an earlier game', good, None, app_of='later', config=RAW, expect=[BASE, 'package world_06: ready', 'END'], never=[EXTRA])
    case('engine alone: package with shared files', package['greedy'].read_bytes(), None, config=['--config=prototype.scenario=rawfirst'],          # the package wins over the game, and its Lua stays
        expect=['track=extra_track laps=5 shared rules=2', 'track=first_track laps=3 shared rules=2', 'END'])
    with concurrent.futures.ThreadPoolExecutor(6) as pool: runs = dict(zip(cases, pool.map(lambda x: play(x[1][0], x[1][1], NUMBER+x[0], *x[1][2]), enumerate(cases.values()))))
    for name, (code, text) in runs.items():
        expect, never = cases[name][3:]; (cases[name][1]/'run.txt').write_text(text+'\nexit %d\n' % code)
        verdict(code == 0 and all(e in text for e in expect) and not any(n in text for n in never), name, next((l for l in text.splitlines() if l.startswith('package ')), '-')+('' if code == 0 else ' | exit %d' % code))
    if a.fuzz:
        rnd = random.Random(6518); tally = collections.Counter()
        def one(i):
            folder = work/'fuzz'/str(i); folder.mkdir(parents=True); (folder/(PACK+'.zip')).write_bytes(flip(good, spots[i])); return play(app["good"], folder, NUMBER+40+i, *RAW)
        spots = [rnd.randrange(len(good)) for _ in range(a.fuzz)]
        with concurrent.futures.ThreadPoolExecutor(6) as pool: results = list(pool.map(one, range(a.fuzz)))
        for code, text in results: tally['crash or hang' if code else 'package refused' if 'package world_06: failed' in text else 'mounted, world runs' if EXTRA in text else 'mounted, world does not load'] += 1
        verdict(not tally['crash or hang'], 'engine alone: %d packages with one random byte changed' % a.fuzz, ', '.join('%s %d' % x for x in tally.most_common()))
    if a.shots: (work/'shots').mkdir(); play(app['good'], cases['good package'][1], NUMBER+30, shots=work/'shots')
    if not a.keep:
        for n in builds: shutil.rmtree(work/n)
    print('DLC PROTOTYPE '+('FAIL: '+', '.join(failed) if failed else 'PASS: %d cases' % (5+len(cases)))); sys.exit(bool(failed))


if __name__ == '__main__': main()
