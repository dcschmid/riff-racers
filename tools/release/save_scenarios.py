#!/usr/bin/env python3
"""Native save scenarios (ALPHA-15): the real engine against real save files in a throwaway profile (HOME), hashes before and after.

    python3 tools/release/save_scenarios.py [--out build/alpha15/native] [--only upgrade,damaged,...] [--bundle dist/beta/0.3.0-alpha.1/linux/RiffchargedRacing]

Every scenario copies fixtures from tests/fixtures/save (synthetic, real Defold files) into its own HOME, starts the development engine through media_capture.py
(`racing.settings_probe=1` makes the game print `SAVE_STATE ...`, `racing.menu_probe=1` its banners) and compares the state and the SHA-256 of every file in
~/.local/share/riff_racers before and after. Scenario `release-roundtrip` also starts a RELEASE bundle (no developer flags, so only its files are read) to prove that two builds
share one profile in both directions. Results: <out>/results.json. Nothing here touches your real profile: HOME is always a folder under <out>.
"""
import argparse
import concurrent.futures
import ctypes
import ctypes.util
import functools
import hashlib
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / 'tests/fixtures/save'
DEV_ARGS = ['--config=racing.boot_mode=shell', '--config=racing.settings_probe=1', '--config=racing.menu_probe=1', '--config=racing.preferences=']
SETTINGS_KEYS = 'Return:3;Down:.4;Down:.4;Down:.4;Down:.4;Return:3;'          # title to main menu, then four rows down is SETTINGS
LOWER_MASTER = 'Right:.5;Left:.5;Left:.5;Left:.5;Left:.5;sleep:2;'      # Right enters the options of the AUDIO category, whose first row is the MASTER slider; settings save by themselves


def save_dir(home): return Path(home) / '.local/share/riff_racers'


def digests(home):
    d = save_dir(home)
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in sorted(d.glob('*'))} if d.is_dir() else {}


def state(text):
    found = re.findall(r'(?<![A-Z_])SAVE_STATE (version=.*)', text)       # not SHELL_SETTINGS_SAVE_STATE
    out = dict(item.split('=', 1) for item in found[-1].split()) if found else {}
    protected = re.findall(r'SHELL_PROFILE_PROTECTED (\S+) restore=(\S+)', text)
    out['banner'] = protected[-1][0] + (' restore' if protected[-1][1] == 'true' else '') if protected else 'none'
    out['save_error'] = 'SAVE ERROR' in text
    out['protected_log'] = 'SAVE PROTECTED' in text
    return out


def start(name, out, home, engine='dev', keys='sleep:18', seconds=30, bundle=None, kill_on_tmp=0):
    """One engine run. kill_on_tmp=N: SIGKILL the engine at the N-th temporary file the game creates in the save directory (a write that never finishes)."""
    out = Path(out).resolve()
    run_dir = Path(out) / name / ('run-%d' % len(list((Path(out) / name).glob('run-*')) if (Path(out) / name).exists() else []))
    run_dir.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(ROOT / 'tools/release/media_capture.py'), '--engine', engine, '--out', str(run_dir), '--home', str(home), '--seconds', str(seconds), '--keys', keys]
    if engine == 'dev':
        for a in DEV_ARGS: cmd.append('--engine-arg=' + a)
    else: cmd += ['--bundle', str(bundle)]
    killed = []
    if kill_on_tmp:
        directory = save_dir(home); directory.mkdir(parents=True, exist_ok=True)
        threading.Thread(target=watch_and_kill, args=(directory, kill_on_tmp, killed, home), daemon=True).start()
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=seconds + 120)
    time.sleep(.5)
    log = (run_dir / 'engine.log').read_text(errors='replace') if (run_dir / 'engine.log').exists() else ''
    startup = ''
    for p in sorted((Path(home) / '.local/state/riff_racers').glob('startup.*/*')) if (Path(home) / '.local/state/riff_racers').is_dir() else []:
        startup += p.read_text(errors='replace') if p.is_file() else ''
    text = log + startup
    return dict(run=str(run_dir.relative_to(ROOT)), text=text, state=state(text), killed=killed, files=digests(home))


def engines_of(home):
    """The engine processes of one run, known by their HOME. Other Defold engines on this machine are none of our business."""
    found, mark = [], b'HOME=' + os.fsencode(str(Path(home).resolve()))
    for p in Path('/proc').glob('[0-9]*'):
        try:
            if mark in (p / 'environ').read_bytes().split(b'\0') and b'dmengine' in (p / 'cmdline').read_bytes().split(b'\0')[0]: found.append(int(p.name))
        except OSError: pass                      # gone in the meantime, or of another user
    return found


def watch_and_kill(directory, nth, killed, home):
    libc = ctypes.CDLL(ctypes.util.find_library('c'), use_errno=True)
    fd = libc.inotify_init1(0); libc.inotify_add_watch(fd, os.fsencode(str(directory)), 0x100)       # IN_CREATE
    seen = 0
    while True:
        data = os.read(fd, 4096); offset = 0
        while offset < len(data):
            _, _, _, length = struct.unpack_from('iIII', data, offset)
            name = data[offset + 16:offset + 16 + length].split(b'\0')[0].decode(errors='replace'); offset += 16 + length
            if 'defoldtmp' in name:
                seen += 1
                if seen == nth:
                    for pid in engines_of(home): os.kill(pid, signal.SIGKILL)
                    killed.append(name); return


def fresh(out, name, fixture=None, files=None):
    home = Path(out).resolve() / name / 'home'
    if home.exists(): shutil.rmtree(home)
    save_dir(home).mkdir(parents=True)
    if fixture: shutil.copy(FIX / fixture, save_dir(home) / 'preferences')
    return home


def result(name, expect, observed, ok): return dict(scenario=name, expect=expect, observed=observed, ok=bool(ok))


def sizes(home):
    d = save_dir(home)
    return {p.name: p.stat().st_size for p in sorted(d.glob('*'))} if d.is_dir() else {}


MENU_KEYS = 'sleep:14;Return:3;sleep:2'                                        # title to main menu (where the protection banner is drawn)
CHANGE_KEYS = 'sleep:14;' + SETTINGS_KEYS + LOWER_MASTER + 'Escape:2;sleep:1'    # open Settings, lower MASTER, leave


def g_first_install(out, bundle):
    R = []
    home = fresh(out, 'first-install')
    a = start('first-install', out, home)
    R.append(result('first install: starts on defaults; the first start saves the intro flag (profile and recovery copy)', 'version 5, not protected, fans 0, preferences + preferences.backup',
                    dict(a['state'], files=a['files']), a['state'].get('version') == '5' and a['state'].get('read_only') == 'false' and a['state'].get('fans') == '0'
                    and set(a['files']) == {'preferences', 'preferences.backup'}))
    b = start('first-install', out, home, keys=CHANGE_KEYS)
    R.append(result('a changed setting is saved: both files change', 'new hashes for preferences and preferences.backup', b['files'],
                    set(b['files']) == {'preferences', 'preferences.backup'} and b['files'] != a['files'] and b['files']['preferences'] == b['files']['preferences.backup']))
    c = start('first-install', out, home)
    R.append(result('restart: the choice is read back and no file is touched', 'master below 1, same hashes', dict(master=c['state'].get('master'), same=c['files'] == b['files']),
                    float(c['state'].get('master', 1)) < 1 and c['files'] == b['files']))
    return R


def g_upgrade(out, bundle, schemas=(1, 2, 3, 4)):
    R = []
    for n in schemas:
        name = 'upgrade-v%d' % n
        fx = 'schema1-unversioned.preferences' if n == 1 else 'schema%d.preferences' % n
        home = fresh(out, name, fx)
        before, before_size = digests(home), sizes(home)
        a = start(name, out, home)
        fans = '0' if n == 1 else '1500'
        ok = (a['state'].get('version') == '5' and a['state'].get('read_only') == 'false' and a['state'].get('fans') == fans and (n < 4 or a['state'].get('campaign') == '2')
              and a['state'].get('master') == '0.42' and 'preferences.migration-backup' in a['files'] and a['files'].get('preferences') != before['preferences'])
        R.append(result('upgrade from schema %d: migrates and keeps the data' % n, 'version 5, master 0.42, fans %s, an upgrade backup appears' % fans, dict(a['state'], files=a['files']), ok))
        # The backup must be a usable copy of the old file: a game started from it alone reaches the same state (Defold does not write table keys in a fixed order, so bytes may differ).
        back = fresh(out, name + '-from-backup')
        shutil.copy(save_dir(home) / 'preferences.migration-backup', save_dir(back) / 'preferences')
        b = start(name + '-from-backup', out, back)
        keys = ('version', 'master', 'fans', 'campaign', 'quality')
        R.append(result('schema %d: the upgrade backup is a valid copy of the old file (starting from it gives the same state)' % n, 'same version, master, fans, campaign',
                        dict(size_backup=sizes(home)['preferences.migration-backup'], size_old=before_size['preferences'], state=[b['state'].get(k) for k in keys]),
                        [b['state'].get(k) for k in keys] == [a['state'].get(k) for k in keys] and b['state'].get('read_only') == 'false'))
        again = start(name, out, home)
        R.append(result('schema %d: a restart does not migrate again and touches no file' % n, 'identical hashes', dict(state=again['state'].get('version'), same=again['files'] == a['files']),
                        again['files'] == a['files'] and again['state'].get('read_only') == 'false'))
    return R


def g_damaged(out, bundle):
    R = []
    home = fresh(out, 'damaged-no-copy', 'damaged.preferences'); before = digests(home)
    a = start('damaged-no-copy', out, home, keys=MENU_KEYS)
    R.append(result('damaged file, no copy: protected, defaults, the file stays byte for byte, the menu says so', 'read_only, unreadable, banner (no restore), same hash',
                    dict(a['state'], same=a['files'] == before), a['state'].get('read_only') == 'true' and a['state'].get('kind') == 'unreadable' and a['state']['banner'] == 'unreadable'
                    and a['files'] == before))
    keep = Path(out).resolve() / 'damaged-with-copy' / 'home'
    if keep.exists(): shutil.rmtree(keep)
    shutil.copytree(Path(out).resolve() / 'first-install' / 'home', keep); shutil.copy(FIX / 'damaged.preferences', save_dir(keep) / 'preferences'); before = digests(keep)
    a = start('damaged-with-copy', out, keep, keys=MENU_KEYS)
    R.append(result('damaged file with recovery copy: the copy is shown, protected, nothing written, the menu offers the restore', 'read_only, recovery, banner restore, master from the copy, same hashes',
                    dict(a['state'], same=a['files'] == before), a['state'].get('read_only') == 'true' and a['state'].get('recovery') == 'true' and a['state']['banner'] == 'unreadable restore'
                    and float(a['state'].get('master', 1)) < 1 and a['files'] == before))
    return R


def g_protected(out, bundle):
    R = []
    for fx, kind in (('schema99-newer.preferences', 'newer'), ('schema-invalid-version.preferences', 'invalid')):
        home = fresh(out, 'protected-' + kind, fx); before = digests(home)
        a = start('protected-' + kind, out, home, keys=CHANGE_KEYS)
        R.append(result('%s schema: protected, a changed setting in this session writes nothing' % kind, 'read_only, kind %s, banner, same hashes' % kind, dict(a['state'], same=a['files'] == before),
                        a['state'].get('read_only') == 'true' and a['state'].get('kind') == kind and a['state']['banner'] == kind and a['files'] == before))
    return R


def g_permission(out, bundle):
    R = []
    home = fresh(out, 'no-permission-save')
    os.chmod(save_dir(home), 0o555)
    a = start('no-permission-save', out, home, keys=CHANGE_KEYS)
    os.chmod(save_dir(home), 0o755)
    R.append(result('save directory not writable: the game keeps running, reports the failure, writes nothing', 'SAVE ERROR, no files, run completed',
                    dict(save_error=a['state']['save_error'], files=a['files']), a['state']['save_error'] and not a['files'] and a['state'].get('version') == '5'))
    home = fresh(out, 'no-permission-upgrade', 'schema2.preferences'); before = digests(home)
    os.chmod(save_dir(home), 0o555)
    a = start('no-permission-upgrade', out, home)
    os.chmod(save_dir(home), 0o755)
    R.append(result('upgrade without write permission: protected, the old file stays, the old progress is still shown', 'read_only, migration, same hash, fans 1500',
                    dict(a['state'], same=a['files'] == before), a['state'].get('read_only') == 'true' and a['state'].get('kind') == 'migration' and a['files'] == before and a['state'].get('fans') == '1500'))
    return R


def g_killed(out, bundle):
    R = []
    for nth, what in ((1, 'the upgrade backup'), (2, 'the replacement of the profile')):
        name = 'killed-during-write-%d' % nth
        home = fresh(out, name, 'schema2.preferences')
        a = start(name, out, home, kill_on_tmp=nth, seconds=40)
        b = start(name, out, home)
        R.append(result('process killed while writing %s: the next start recovers everything' % what, 'a temp file was seen, restart: version 5, fans 1500, not protected',
                        dict(killed=a['killed'], leftovers=sorted(p for p in a['files'] if 'defoldtmp' in p), after=b['state']),
                        bool(a['killed']) and b['state'].get('version') == '5' and b['state'].get('read_only') == 'false' and b['state'].get('fans') == '1500'))
    return R


def g_new_profile(out, bundle):
    """NEW PROFILE through the real Settings screen: open Settings, walk to the button, confirm the question, then check the kept files byte for byte and a clean restart."""
    R = []
    walk = 'sleep:14;' + SETTINGS_KEYS + 'Right:.5;' + 'Down:.3;' * 11          # to the last option row (RESET AUDIO)
    for name, setup, extra_downs, what in (('new-profile-newer', 'schema99-newer.preferences', 4, 'a save from a newer game'),
                                           ('new-profile-damaged', None, 5, 'a damaged save that has a recovery copy')):
        if setup: home = fresh(out, name, setup)
        else:
            home = Path(out).resolve() / name / 'home'
            if home.exists(): shutil.rmtree(home)
            shutil.copytree(Path(out).resolve() / 'first-install' / 'home', home); shutil.copy(FIX / 'damaged.preferences', save_dir(home) / 'preferences')
        before = {p.name: p.read_bytes() for p in save_dir(home).glob('*')}
        keys = walk + 'Down:.5;' * extra_downs + 'shot:np1-button;Return:2;shot:np2-dialog;Right:.5;shot:np3-yes;Return:3;shot:np4-done;sleep:2'
        a = start(name, out, home, keys=keys, seconds=60)
        after = {p.name: p.read_bytes() for p in save_dir(home).glob('*')}
        kept = {n: b for n, b in after.items() if '.kept-' in n}
        same = all(any(b == old and n.startswith(o + '.kept-') for n, b in kept.items()) for o, old in before.items())
        b = start(name, out, home)
        R.append(result('NEW PROFILE for %s: asks, keeps every old file byte for byte, starts empty, the next start is healthy' % what,
                        'kept copies of %s; a new profile exists; restart: not protected, fans 0' % sorted(before),
                        dict(kept=sorted(kept), new=sorted(n for n in after if '.kept-' not in n), restart=b['state']),
                        same and len(kept) == len(before) and 'preferences' in after and b['state'].get('read_only') == 'false' and b['state'].get('fans') == '0'))
    return R


def g_manual_restore(out, bundle):
    home = Path(out).resolve() / 'manual-restore' / 'home'
    if home.exists(): shutil.rmtree(home)
    shutil.copytree(Path(out).resolve() / 'first-install' / 'home', home)
    shutil.copy(save_dir(home) / 'preferences.backup', save_dir(home) / 'preferences')
    a = start('manual-restore', out, home)
    return [result('manual restore (copy preferences.backup over preferences): everything is back', 'not protected, master below 1', a['state'],
                   a['state'].get('read_only') == 'false' and float(a['state'].get('master', 1)) < 1)]


def g_release(out, bundle):
    if not bundle: return []
    home = fresh(out, 'release-roundtrip')
    a = start('release-roundtrip', out, home, engine='release', bundle=bundle, keys='sleep:16;' + SETTINGS_KEYS + LOWER_MASTER + 'Escape:2;sleep:1', seconds=40)
    b = start('release-roundtrip', out, home)
    c = start('release-roundtrip', out, home, engine='release', bundle=bundle, seconds=40)
    return [result('build A (release candidate) writes the profile, build B (this source) reads it', 'files from A; B not protected, master below 1',
                   dict(files_a=a['files'], b=b['state']), 'preferences' in a['files'] and b['state'].get('read_only') == 'false' and float(b['state'].get('master', 1)) < 1),
            result('rollback: build A starts on the profile build B left, reports no protection and touches nothing', 'same hashes, no SAVE PROTECTED in its log',
                   dict(same=c['files'] == b['files'], protected=c['state']['protected_log']), c['files'] == b['files'] and not c['state']['protected_log'])]


GROUPS = {'first-install': g_first_install, 'new-profile': g_new_profile, 'upgrade': g_upgrade, 'damaged': g_damaged, 'protected': g_protected, 'permission': g_permission, 'killed': g_killed,
          'manual-restore': g_manual_restore, 'release': g_release}
DEPENDS = {'damaged': ('first-install',), 'manual-restore': ('first-install',), 'new-profile': ('first-install',)}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', default=str(ROOT / 'build/alpha15/native')); p.add_argument('--bundle')
    p.add_argument('--only', default='', help='comma separated groups: ' + ', '.join(GROUPS))
    p.add_argument('--merge', action='store_true', help='keep results.json entries of groups that are not run now')
    p.add_argument('--jobs', type=int, default=1, help='scenario groups at the same time (each needs a hidden compositor and an engine; 5 is fine on 24 threads)')
    args = p.parse_args()
    out = Path(args.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    wanted = {g for g in args.only.split(',') if g}
    run = set(wanted)
    for g in list(run): run.update(DEPENDS.get(g, ()))
    results, jobs, done = {}, [], set()                        # jobs: (group, function), the results of a group stay in the order they are listed here
    if args.merge and (out / 'results.json').exists(): results = json.loads((out / 'results.json').read_text())
    for name, fn in GROUPS.items():
        if run and name not in run: continue
        if name == 'first-install': results[name] = fn(out, args.bundle)            # others copy its profile
        elif name == 'upgrade': jobs += [(name, functools.partial(g_upgrade, schemas=(n,))) for n in (1, 2, 3, 4)]
        else: jobs.append((name, fn))
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        for name, found in [(name, pool.submit(fn, out, args.bundle)) for name, fn in jobs]: results[name] = (results.get(name, []) if name in done else []) + found.result(); done.add(name)
    (out / 'results.json').write_text(json.dumps(results, indent=1) + '\n')
    flat = [r for group in GROUPS if group in results for r in results[group]]
    for r in flat: print('PASS' if r['ok'] else 'FAIL', r['scenario'])
    print('NATIVE SAVE SCENARIOS: %d of %d passed' % (sum(r['ok'] for r in flat), len(flat)))
    sys.exit(0 if all(r['ok'] for r in flat) else 1)


if __name__ == '__main__':
    main()
