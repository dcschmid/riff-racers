#!/usr/bin/env python3
"""Package 00, risk R-01: does Esc/Back during RACE_FINISH (the 1.9 s coast after the player crosses the line) lose the race result?

Scratch probe, NOT part of the repository's gates. Same fixture as tools/validation/menu_finish_probe.py (real autoplay race, Warm-Up, isolated profile).
    xvfb-run -a -s '-screen 0 640x360x24' python3 finish_back_probe.py <dmengine> [hazard|control]
hazard : press Esc right after SHELL_STATE RACE_FINISH, then restart the engine on the same profile and read the persisted profile.
control: let the finish run normally (result page appears), then restart on the same profile and read the persisted profile.
Prints FINISH_BACK lines; the verdict is printed last."""
import os, re, sys, time
from pathlib import Path
sys.path.insert(0, '/home/danielschmid/dev/github/riff-racers/tools/validation')
import menu_probe as fixture   # noqa: E402

mode = sys.argv[2] if len(sys.argv) > 2 else 'hazard'
profile = 'finish-back-%s-%d' % (mode, os.getpid())
run = fixture.Run('finish-back-' + mode, profile, ('--config=racing.boot_mode=track_select', '--config=racing.autoplay=1', '--config=display.width=640', '--config=display.height=360'))
fixture.run = run
states = []
try:
    run.wait('SHELL_STATE TRACK_SELECT')
    fixture.tap('Return'); fixture.tap('Return'); run.wait('SHELL_STATE DIFFICULTY')
    fixture.tap('Left'); fixture.tap('Left'); run.wait('SHELL_DIFFICULTY warm_up')
    fixture.tap('Return'); run.wait('SHELL_STATE RACE')
    run.wait('SHELL_STATE RACE_FINISH', 1200)
    t0 = time.monotonic()
    if mode == 'hazard':
        fixture.tap('Escape')
        print('FINISH_BACK pressed Esc %.2f s after RACE_FINISH was logged' % (time.monotonic() - t0), flush=True)
        time.sleep(6)
    else:
        run.wait('SHELL_RESULTS_FINAL', 60)
        time.sleep(2)
    text = run.log.read_text()
    start = text.rfind('SHELL_STATE RACE_FINISH')
    states = re.findall(r'SHELL_STATE (\w+)', text[start:])
    finals = re.findall(r'SHELL_RESULTS_FINAL[^\n]*', text)
    print('FINISH_BACK %s: states after RACE_FINISH = %s' % (mode, states), flush=True)
    print('FINISH_BACK %s: SHELL_RESULTS_FINAL lines = %s' % (mode, finals), flush=True)
    save = None
    for line in text.splitlines():
        if 'SHELL_SAVE_PATH ' in line:
            save = Path(line.split('SHELL_SAVE_PATH ', 1)[1])
    run.close()
    again = fixture.Run('finish-back-%s-persisted' % mode, profile)
    try:
        again.wait('SHELL_PROFILE'); again.wait('SHELL_CAMPAIGN_PROFILE')
        t2 = again.log.read_text()
        print('FINISH_BACK %s: persisted %s' % (mode, re.search(r'SHELL_PROFILE[^\n]*', t2).group(0)), flush=True)
        print('FINISH_BACK %s: persisted %s' % (mode, re.search(r'SHELL_CAMPAIGN_PROFILE[^\n]*', t2).group(0)), flush=True)
    finally:
        again.close()
finally:
    run.close()
    for line in run.log.read_text().splitlines():
        if 'SHELL_SAVE_PATH ' in line:
            p = Path(line.split('SHELL_SAVE_PATH ', 1)[1]); p.unlink(missing_ok=True); Path(str(p) + '.backup').unlink(missing_ok=True)
