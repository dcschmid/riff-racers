#!/usr/bin/env python3
"""UI sprint 2, package 19 (U-05): does a race of one draw (seed, weather) contain pit stops? Run it against the baseline archive and the final one and compare.

    PITAB_CONFIG="racing.weather=on racing.weather_state=heavy_rain racing.weather_seed=731" \
    RIFF_PROJECT_FILE=<game.projectc> RIFF_SHELL_EVIDENCE=<dir> xvfb-run -a -s "-screen 0 1280x800x24" \
        python3 pit_same_draw.py <engine> 1280x800 <label> <seed> [<max seconds>]

Measuring tool only (nothing ships). The counter of the first version looked for lines that START with RIFF_PIT, the engine log lines start with `DEBUG:SCRIPT: `, so every
`requests=` it printed in the runs of 2026-11-18 was 0; the numbers in data/pit-same-draw.txt were counted with grep over the engine logs, and this version (counter fixed) was not
run again. Real-time races (7 laps, about 9 to 10 minutes), valid only on an unlocked screen.
"""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[5] / 'tools' / 'validation'))   # docs/engineering/ui-ux-sprint-2/artifacts/final-qa -> the repository root
import menu_probe                         # noqa: E402
from menu_probe import Run                # noqa: E402
import pit_shots_probe as P               # noqa: E402

engine, size, label, seed = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
limit = float(sys.argv[5]) if len(sys.argv) > 5 else 900
run = Run(label, 'pitab-%s-%d' % (label, os.getpid()), ('--config=racing.menu_window=' + size, '--config=racing.boot_mode=track_select',
                                                      '--config=racing.autoplay=1', '--config=racing.race_seed=' + seed,
                                                      *['--config=' + c for c in os.environ.get('PITAB_CONFIG', '').split() if c]))
menu_probe.run = run
events = []
seen = 0
try:
    # the route of P.to_race with the 0.6 s pause before EVERY confirm (a Confirm < 0.4 s after a screen change is a double tap, package 02)
    real_sleep = time.sleep

    def press():
        def acknowledged(prefix, start):
            deadline = time.monotonic() + 30
            while prefix not in run.log.read_text()[start:]:
                if run.process.poll() is not None:
                    raise RuntimeError('Engine exited (%s) sending start' % run.process.returncode)
                if time.monotonic() > deadline:
                    raise RuntimeError('never acknowledged start (%s)' % prefix)
                real_sleep(.01)
        real_sleep(.7)
        start = run.log.stat().st_size
        menu_probe.key('Return', True)
        try:
            acknowledged('SHELL_INPUT', start)
        finally:
            menu_probe.key('Return', False)
        acknowledged('SHELL_RELEASE', start)
        real_sleep(.15)
    run.wait('SHELL_STATE TRACK_SELECT')
    press()
    run.wait('SHELL_VIEW TRACK_SELECT track', 60)
    press()
    run.wait('SHELL_STATE DIFFICULTY', 60)
    press()
    run.wait('SHELL_STATE RACE_LOADING', 120)
    run.wait('SHELL_RACE_PHASE racing', 180)
    t0 = time.monotonic()
    finished = None
    while time.monotonic() - t0 < limit:
        if run.process.poll() is not None:
            finished = 'engine exited %s' % run.process.returncode
            break
        text = run.log.read_text()
        lines = text.splitlines()
        for line in lines[seen:]:
            if 'RIFF_PIT' in line:
                events.append((round(time.monotonic() - t0, 1), line.strip()))
        seen = len(lines)
        if 'SHELL_RACE_PHASE finished' in text or 'SHELL_STATE RACE_FINISH' in text or 'SHELL_STATE RESULTS' in text:
            finished = 'race over after %.0f s' % (time.monotonic() - t0)
            break
        time.sleep(1)
    text = run.log.read_text()
    fmt = [l for l in text.splitlines() if l.startswith('SHELL_RACE_FORMAT') or l.startswith('RIFF_BUILD')]
    requests = sum(1 for _, l in events if 'PIT_REQUESTED' in l)
    entries = sum(1 for _, l in events if 'state=PIT_ENTRY' in l)
    print('PITAB', label, 'seed=%s' % seed, finished or 'time limit %.0f s' % limit, 'requests=%d entries=%d' % (requests, entries), flush=True)
    for line in fmt[:3]:
        print('   ', line.strip()[:160])
    for when, line in events:
        print('   %7.1f s  %s' % (when, line[:120]))
    errors = [l for l in text.splitlines() if 'ERROR:SCRIPT:' in l or 'ERROR:RESOURCE:' in l]
    print('   script errors:', len(errors))
finally:
    run.close()
    P.clean(run)
