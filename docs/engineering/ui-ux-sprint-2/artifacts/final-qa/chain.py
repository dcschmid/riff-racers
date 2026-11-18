#!/usr/bin/env python3
"""UI sprint 2, package 19: a guarded chain of engine runs. One-off measuring tool of this package, not a gate of the repository.

    chain.py GROUP [GROUP ...]          groups: F (functional + controller + regression), P (performance A/B), V (visual shots),
                                        T1 (the acceptance-critical steps of F and V in priority order), T2 (everything else of F and V)
    chain.py --list                     print every step without running it
    chain.py --only NAME [NAME ...]     run just these steps (names from --list)

Why a guard: while the laptop screen is off or locked, KWin gives the nested Xwayland game windows one frame callback per second, and every timed run, every
key press shorter than a frame and every screenshot taken then is INVALID (memory screen-lock-throttles-nested-xwayland, docs 10 A2). A step starts only after
the display has been On and unlocked for 10 s in a row, is sampled every 2 s while it runs, and is repeated (max 3 attempts) if any sample was bad. The lock
is never suppressed: the chain waits for the person to come back.
A step that exits non-zero on a GOOD display is repeated once more (twice more in group P, whose scripts time keys against log markers and can miss one);
every attempt keeps its own line in status.jsonl, so a pass on a later attempt is visible as such and never reported as a first-time pass.
Every step: log in <evidence>/logs/<name>.log, one JSON line in <evidence>/status.jsonl (exit code, attempts, bad samples, last lines)."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
EVIDENCE = Path(os.environ.get('PKG19_EVIDENCE', ROOT / 'build/evidence/pkg19'))
BASE_PROJECT = ROOT / 'build/pkg19-base-tree/build/default/game.projectc'      # 9c41263, built in a detached worktree (read-only reference)
AFTER_PROJECT = ROOT / 'build/default/game.projectc'
ENGINE = ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'
CLEAN_ENGINE = ROOT / 'build/pkg19-clean-engine/dmengine'          # the Debug engine of the 9c41263 worktree build: the same native extension, WITHOUT the Automation Bridge / ImGui extensions (see 11 U4)           # one engine binary for both archives: the native extension is identical (git diff 9c41263 HEAD)
DPMS = Path('/sys/class/drm/card1-eDP-1/dpms')
AB = ROOT / 'docs/engineering/ui-ux-sprint-2/artifacts/final-qa/ab_wrapper.py'
DRIVERS = ['mika_blaze', 'kira_pulse', 'tex_rivers', 'nia_solara', 'rhythm_kaur', 'zoe_volt', 'jax_monroe', 'luca_moretti', 'leo_cruz', 'sage_chen', 'valen_koa', 'imani_reed']
SIZES = ['1280x800', '1280x720', '1920x1080']
D = './tools/defold'


def display_ok():
    try:
        if DPMS.read_text().strip() != 'On':
            return False
    except OSError:
        return False
    out = subprocess.run(['ps', '-eo', 'args'], capture_output=True, text=True).stdout
    return not any(line.startswith('/usr/libexec/kscreenlocker_greet') for line in out.splitlines())


def steps():
    s = []

    def add(group, name, cmd, timeout=3600, env=None):
        s.append({'group': group, 'name': name, 'cmd': cmd, 'timeout': timeout, 'env': env or {}})

    # ---- F: gameplay no-regression, every controller path, regression matrix (12 drivers, 5 tracks, 5 difficulties).
    # Long probes are split into groups of cases of a few minutes each: the screen locks again after a few minutes without input and a step that does not
    # finish inside one unlocked window is invalid (every case of the unsplit probes runs on its own engine, so the split changes nothing but the grouping).
    tiers = ['warm_up', 'opening_act', 'headliner', 'encore', 'legendary_set']
    F = [('smoke', D + ' smoke'), ('input-smoke', D + ' input-smoke'), ('menu-smoke', D + ' menu-smoke'),
         ('menu-gamepad-smoke', D + ' menu-gamepad-smoke'), ('focus-gamepad-smoke', D + ' focus-gamepad-smoke'),
         ('championship-ui-pad', D + ' championship-ui-smoke --device gamepad'), ('championship-ui-kbd', D + ' championship-ui-smoke --device keyboard'),
         ('settings-smoke', D + ' settings-smoke'), ('settings-gamepad-smoke', D + ' settings-gamepad-smoke'), ('settings-hud-smoke', D + ' settings-hud-smoke'),
         ('settings-save-smoke', D + ' settings-save-smoke'), ('menu-finish-smoke', D + ' menu-finish-smoke'),
         ('menu-entry-smoke', D + ' menu-entry-smoke'), ('show-input-pad', D + ' show-input --device gamepad'),
         ('finish-call-smoke', D + ' finish-call-smoke'), ('intro-lifecycle-smoke', D + ' intro-lifecycle-smoke'), ('calm-smoke', D + ' calm-smoke'),
         ('assists-smoke', D + ' assists-smoke'), ('pit-gamepad-probe', D + ' pit-gamepad-probe'), ('pit-probe', D + ' pit-probe'),
         ('coop-smoke', D + ' coop-smoke'), ('championship-smoke', D + ' championship-smoke')]
    F += [('track-select-walk', D + ' track-select-smoke --cases walk-fresh,walk-mixed,walk-perfect'), ('track-select-levels-mouse', D + ' track-select-smoke --cases levels,mouse'),
          ('track-select-pad', D + ' track-select-smoke --cases pad')] + [('track-select-commit-' + t, D + ' track-select-smoke --cases commit-' + t) for t in tiers]
    F += [('driver-select-' + c, D + ' driver-select-smoke --cases ' + c) for c in ('browse', 'mouse', 'pad', 'leak', 'finale')]
    F += [('driver-commit-' + d, D + ' driver-select-smoke --cases commit-' + d) for d in DRIVERS]
    F += [('pre-race-' + n, D + ' pre-race-view-smoke --cases ' + c) for n, c in (
        ('grid', 'grid-rain-skip,grid-rain-show,grid-clear-skip,grid-snow-skip'), ('steer', 'steer-rain,held-rain,pad-rain'), ('flow', 'pause-rain,retry-rain,commit-snow'),
        ('auto-enter-click', 'auto-rain,enter-rain,click-rain'))]
    F += [('pre-race-pad', D + ' pre-race-view-smoke --cases pad-rain')]      # the controller-only case on its own (the group 'steer' also holds keyboard cases)
    F += [('results-' + n, D + ' results-standings-smoke --cases ' + c) for n, c in (
        ('finish', 'finish-win,finish-p7'), ('finish-dnf', 'finish-dnf,finish-dsq'), ('quick', 'quick-win,quick-p7,quick-mash'), ('tables', 'tables,tables-quick'),
        ('mash', 'mash-early,mash-ready,mash-click'), ('back-path', 'back-keys,standings-path'), ('pad', 'pad-win'))]
    F += [('rewind-' + c, D + ' rewind-access-smoke --cases ' + c) for c in ('empty', 'offer', 'mash-enter', 'mash-esc', 'keys', 'pad', 'mouse', 'library', 'followup')]
    F += [('demo-finale-' + c, D + ' demo-finale-smoke --cases ' + c) for c in ('recap', 'recap-calm', 'recap-lost', 'skip', 'pad', 'mouse', 'series')]
    F += [('champ-overview-' + n, D + ' championship-overview-smoke --cases ' + c) for n, c in (
        ('hubs', 'hub-new,hub-partial,hub-dnf,hub-late,hub-done'), ('hubs-refused', 'hub-damaged,hub-roster,hub-tracks,hub-roster-partial,hub-tracks-partial'),
        ('flow', 'resume,menu,back,finale'), ('blocked', 'blocked-table,blocked-enter'), ('confirm', 'confirm-damaged,confirm-roster,confirm-tracks,confirm-roster-partial'),
        ('pad', 'pad'), ('mouse', 'mouse'))]
    F += [('intro-pause-pad-' + c, D + ' intro-pause-smoke --devices pad --cases ' + c) for c in ('I', 'C', 'P')]      # one engine per run, about 20 minutes in one piece
    F += [('intro-pause-kbd-' + c, D + ' intro-pause-smoke --devices keyboard --cases ' + c) for c in ('I', 'C', 'P')]
    # one lap per tier: a full 12-racer race of 3 laps takes 876 s of wall time here and 11 laps over 45 minutes, longer than any unlocked window; the lap counts 3/5/7/9/11 are
    # proven by track-select-smoke commit-<tier> (a real race that runs exactly that many laps)
    F += [('foundation-' + t, D + ' foundation-smoke --laps 1 --difficulties ' + t) for t in tiers]
    for name, cmd in F:
        add('F', name, cmd, timeout=5400 if name == 'championship-smoke' else 2400)

    # ---- P: performance, baseline 9c41263 (A) against the final code (B), interleaved, one engine binary
    def perf(kind, label, size, run, track='iron_chorus'):
        project = BASE_PROJECT if label == 'A' else AFTER_PROJECT
        extra = ' --track %s' % track if kind == 'race' else ''
        name = '%s-%s-%s-r%d%s' % (kind, label, size, run, '' if track == 'iron_chorus' else '-' + track)
        out = EVIDENCE / 'perf'
        add('P', name, 'python3 %s ui_baseline.py %s --size %s --name %s --out %s%s' % (AB, kind, size, name, out, extra), timeout=1500,
            env={'AB_PROJECT': str(project), 'AB_ENGINE': str(ENGINE)})

    rounds = {'1280x800': 3, '1280x720': 2, '1920x1080': 2}
    for rnd in range(3):
        for size in SIZES:
            if rnd < rounds[size]:
                order = ['A', 'B'] if rnd % 2 == 0 else ['B', 'A']
                for label in order:
                    perf('race', label, size, rnd + 1)
    menu_rounds = {'1280x800': 2, '1280x720': 1, '1920x1080': 1}
    for rnd in range(2):
        for size in SIZES:
            if rnd < menu_rounds[size]:
                order = ['A', 'B'] if rnd % 2 == 0 else ['B', 'A']
                for label in order:
                    perf('menu', label, size, rnd + 1)
    for label in ('A', 'B'):
        project = BASE_PROJECT if label == 'A' else AFTER_PROJECT
        for scene in ('menu', 'race'):
            add('P', 'drawcalls-%s-%s' % (label, scene), 'python3 %s drawcalls.py %s --size 1280x800 --out %s' % (AB, scene, EVIDENCE / 'drawcalls' / label), timeout=1500,
                env={'AB_PROJECT': str(project), 'AB_ENGINE': str(ENGINE)})

    # ---- V: pictures of the final state at three sizes (each probe writes build/evidence/<probe>/<size>/)
    for probe in ('title-shots', 'menu-shots', 'select-shots', 'setup-shots', 'shell-shots', 'results-shots', 'coop-shots', 'ui-kit-shots'):
        for size in SIZES:
            extra = ' --cases gold' if probe == 'results-shots' and size == '1920x1080' else ''       # the baseline holds only `gold` at 1280x720 and 1920x1080
            add('V', '%s-%s' % (probe, size), '%s %s --sizes %s%s' % (D, probe, size, extra), timeout=2400)
    for size in SIZES:                                  # split: live (a real race) and preview (17 scenarios) are each a few minutes
        add('V', 'hud-live-%s' % size, '%s hud-shots --sizes %s --cases live' % (D, size), timeout=2400)
        add('V', 'hud-preview-%s' % size, '%s hud-shots --sizes %s --cases preview' % (D, size), timeout=2400)
    add('V', 'pit-shots-1280x800', D + ' pit-shots --sizes 1280x800', timeout=2400)
    # the same probe with the draw pinned: heavy rain makes every strategy ask for a stop (the dry draw of the first two runs produced none)
    add('V', 'pit-shots-rain', D + ' pit-shots --sizes 1280x800', timeout=2400, env={'RIFF_PIT_SHOTS_CONFIG': 'racing.weather=on racing.weather_state=heavy_rain racing.weather_seed=731 racing.race_seed=731'})
    LAYOUT = (('g1', 'main_menu,track_select,difficulty,assists,settings_all,credits,help'), ('g2', 'type,dialog,results,tracks'),
              ('g3', 'hud_race,hud_start,hud_callouts,hud_rivalry,hud_wrongway,hud_finish,hud_pit,hud_grid,hud_core_long,hud_core_final,hud_core_first'))   # = layout_probe.DEFAULT, split
    for size in SIZES:
        for group, cases in LAYOUT:
            add('V', 'layout-%s-%s' % (size, group), '%s layout-shots --strict --sizes %s --cases %s' % (D, size, cases), timeout=2400)
    for size in SIZES:
        add('V', 'show-review-%s' % size, '%s show-review --sizes %s' % (D, size), timeout=3000, env={'RIFF_SHOW_EVIDENCE': str(ROOT / 'build/evidence/show-review')})
    for size in SIZES:
        add('V', 'intro-pause-shots-%s' % size, '%s intro-pause-shots --sizes %s' % (D, size), timeout=2400)
    return s


# Priority order for the final pass: functional and controller evidence first, then the pictures of the main screens at three sizes.
T1 = (['smoke', 'input-smoke', 'menu-gamepad-smoke', 'focus-gamepad-smoke', 'championship-ui-pad', 'settings-gamepad-smoke', 'show-input-pad',
       'track-select-walk', 'track-select-levels-mouse', 'track-select-pad', 'driver-select-browse', 'driver-select-pad', 'driver-select-mouse', 'driver-select-finale', 'driver-select-leak',
       'intro-pause-pad-I', 'intro-pause-pad-C', 'intro-pause-pad-P', 'calm-smoke', 'settings-save-smoke', 'settings-smoke', 'pit-gamepad-probe']
      + ['results-' + n for n in ('finish', 'finish-dnf', 'quick', 'tables', 'mash', 'back-path', 'pad')]
      + ['pre-race-' + n for n in ('grid', 'steer', 'flow', 'auto-enter-click', 'pad')]
      + ['rewind-' + c for c in ('empty', 'offer', 'pad', 'keys', 'mash-enter', 'mash-esc', 'mouse', 'library', 'followup')]
      + ['demo-finale-' + c for c in ('recap', 'recap-calm', 'recap-lost', 'skip', 'pad', 'mouse', 'series')]
      + ['champ-overview-' + n for n in ('hubs', 'hubs-refused', 'flow', 'blocked', 'confirm', 'pad', 'mouse')]
      + ['track-select-commit-' + t for t in ('warm_up', 'opening_act', 'headliner', 'encore', 'legendary_set')]
      + ['driver-commit-' + d for d in DRIVERS]
      + ['foundation-' + t for t in ('warm_up', 'opening_act', 'headliner', 'encore', 'legendary_set')]
      + ['layout-%s-%s' % (size, g) for size in SIZES for g in ('g1', 'g2', 'g3')] + ['%s-%s' % (probe, size) for probe in ('title-shots', 'menu-shots', 'select-shots', 'setup-shots', 'shell-shots', 'results-shots') for size in SIZES]
      + ['hud-%s-%s' % (kind, size) for kind in ('live', 'preview') for size in SIZES] + ['menu-finish-smoke'])
T1 = [n for n in T1 if n != 'results-shots-1920x1080']
T1.insert(T1.index('menu-finish-smoke'), 'results-shots-1920x1080')       # the slowest picture run (16 min) goes after the HUD pictures


def run_step(step, status):
    log = EVIDENCE / 'logs' / (step['name'] + '.log')
    log.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, **step['env']}
    cmd = step['cmd']
    if cmd.startswith(D + ' ') and step['group'] in ('F', 'V') and CLEAN_ENGINE.is_file() and '--engine' not in cmd:
        # The standard build of 2026-11-17 produced an engine that also contains the Automation Bridge and ImGui extensions; their error spam interleaves with the
        # log lines the probes wait for (`...veERROR:DEFOLDIMDEBUG:SCRIPT: SHELL_INPUT...`) and fails marker-based probes. The clean engine does not.
        cmd += ' --engine ' + str(CLEAN_ENGINE)
    env['PATH'] = str(ROOT / 'build/scratch/bin') + os.pathsep + env['PATH']      # the Xwayland xvfb-run shim and the `import` shim (docs 10 A1)
    for attempt in range(1, 5):
        since = None
        while True:                                                                # wait for 10 s of good display
            if display_ok():
                since = since or time.monotonic()
                if time.monotonic() - since >= 10:
                    break
            else:
                since = None
            time.sleep(3)
        started = time.time()
        bad = 0
        with log.open('w') as stream:
            proc = subprocess.Popen(['bash', '-c', cmd], cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, env=env, start_new_session=True)
            while proc.poll() is None:
                if not display_ok():
                    bad += 1
                if time.time() - started > step['timeout']:
                    os.killpg(proc.pid, 15)
                    break
                time.sleep(2)
            code = proc.wait()
        tail = log.read_text(errors='replace').splitlines()[-4:]
        row = {'name': step['name'], 'group': step['group'], 'attempt': attempt, 'exit': code, 'display_bad_samples': bad, 'engine': 'clean' if '--engine' in cmd else 'default', 'seconds': round(time.time() - started), 'tail': tail}
        with status.open('a') as handle:
            handle.write(json.dumps(row) + '\n')
        print('%-34s attempt=%d exit=%s bad=%d %ds' % (step['name'], attempt, code, bad, row['seconds']), flush=True)
        if bad == 0 and (code == 0 or attempt >= (3 if step['group'] == 'P' else 2)):
            return code
        print('   %s, repeating' % ('display was off or locked during the run: invalid' if bad else 'exit %s on a good display' % code), flush=True)
        time.sleep(20)
    return None


def main():
    argv = sys.argv[1:]
    everything = steps()
    if '--list' in argv:
        for step in everything:
            print(step['group'], step['name'], step['cmd'])
        return
    if '--only' in argv:
        names = argv[argv.index('--only') + 1:]
        chosen = [x for x in everything if x['name'] in names]
    else:
        groups = argv or ['F']
        by_name = {x['name']: x for x in everything}
        chosen = []
        if 'T1' in groups:
            chosen += [by_name[n] for n in T1]
        if 'T2' in groups:
            rest = [x for x in everything if x['group'] in ('F', 'V') and x['name'] not in T1]
            chosen += [x for x in rest if x['name'] != 'championship-smoke'] + [x for x in rest if x['name'] == 'championship-smoke']     # the longest step last
        chosen += [x for x in everything if x['group'] in groups]
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    status = EVIDENCE / 'status.jsonl'
    if '--rerun' not in argv:                       # a step whose last status row is a clean pass is not run again
        last = {}
        for line in status.read_text().splitlines() if status.exists() else []:
            row = json.loads(line)
            last[row['name']] = row
        skipped = [x['name'] for x in chosen if last.get(x['name'], {}).get('exit') == 0 and last[x['name']]['display_bad_samples'] == 0]
        chosen = [x for x in chosen if x['name'] not in skipped]
        if skipped:
            print('already clean, not repeated:', ', '.join(skipped), flush=True)
    for step in chosen:
        run_step(step, status)
    print('CHAIN DONE', time.strftime('%F %T'), flush=True)


if __name__ == '__main__':
    main()
