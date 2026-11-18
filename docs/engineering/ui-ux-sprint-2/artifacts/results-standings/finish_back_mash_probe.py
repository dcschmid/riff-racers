#!/usr/bin/env python3
"""Package 12, finding Z-07 (= R-01 of package 00): a player who mashes Esc at the finish line must not lose the race.

Scratch probe, NOT part of the repository's gates. Same fixture as artifacts/measure/finish_back_probe.py (real autoplay race, Warm-Up, isolated profile,
640x360), with the two things that probe could not show on a fixed build:
  * Esc is sent as a short burst (down/up without waiting for the engine's acknowledgement) the moment SHELL_STATE RACE_FINISH is logged, so the first presses
    land in the 1.9 s coast (the original probe waited for an acknowledgement and on a slow frame the single Esc arrived after the coast);
  * the probe then waits for SHELL_RESULTS_FINAL (the unfinished field is classified after at most 20 s) before it closes the engine, and only then reads the
    persisted profile.
    xvfb-run -a -s '-screen 0 640x360x24' python3 finish_back_mash_probe.py <dmengine>
Prints FINISH_MASH lines; the verdict is printed last. Exit code 1 when the race was lost (no SHELL_RESULTS_FINAL, a MAIN_MENU after RACE_FINISH, or 0 Fans)."""
import os, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[5] / 'tools/validation'))
import menu_probe as fixture   # noqa: E402

profile = 'finish-mash-%d' % os.getpid()
run = fixture.Run('finish-mash', profile, ('--config=racing.boot_mode=track_select', '--config=racing.autoplay=1', '--config=display.width=640', '--config=display.height=360'))
fixture.run = run
ok = False
try:
    run.wait('SHELL_STATE TRACK_SELECT')
    fixture.tap('Return'); fixture.tap('Return'); run.wait('SHELL_STATE DIFFICULTY')
    fixture.tap('Left'); fixture.tap('Left'); run.wait('SHELL_DIFFICULTY warm_up')
    fixture.tap('Return'); run.wait('SHELL_STATE RACE')
    run.wait('SHELL_STATE RACE_FINISH', 1200)
    t0 = time.monotonic()
    taps = 0
    # eight Esc presses 0.15 s apart = 1.2 s, inside the 1.9 s coast
    for _ in range(8):
        fixture.key('Escape', 1); time.sleep(.04); fixture.key('Escape', 0); taps += 1
        time.sleep(.11)
    print('FINISH_MASH %d Esc presses in %.2f s from the first RACE_FINISH line' % (taps, time.monotonic() - t0), flush=True)
    run.wait('SHELL_RESULTS_FINAL', 90)
    time.sleep(2)
    text = run.log.read_text()
    start = text.rfind('SHELL_STATE RACE_FINISH')
    states = re.findall(r'SHELL_STATE (\w+)', text[start:])
    finals = re.findall(r'SHELL_RESULTS_FINAL[^\n]*', text)
    print('FINISH_MASH states after RACE_FINISH = %s' % states, flush=True)
    print('FINISH_MASH SHELL_RESULTS_FINAL lines = %s' % finals, flush=True)
    run.close()
    again = fixture.Run('finish-mash-persisted', profile)
    try:
        again.wait('SHELL_PROFILE'); again.wait('SHELL_CAMPAIGN_PROFILE')
        t2 = again.log.read_text()
        line = re.search(r'SHELL_PROFILE[^\n]*', t2).group(0)
        print('FINISH_MASH persisted %s' % line, flush=True)
        print('FINISH_MASH persisted %s' % re.search(r'SHELL_CAMPAIGN_PROFILE[^\n]*', t2).group(0), flush=True)
        fans = int(re.search(r'fans=(\d+)', line).group(1))
    finally:
        again.close()
    ok = bool(finals) and 'MAIN_MENU' not in states and fans > 0
    print('FINISH_MASH VERDICT %s' % ('PASS: the race was committed (%d Fans) and nothing left the finish' % fans if ok else 'FAIL: the race was lost'), flush=True)
finally:
    run.close()
    for line in run.log.read_text().splitlines():
        if 'SHELL_SAVE_PATH ' in line:
            p = Path(line.split('SHELL_SAVE_PATH ', 1)[1]); p.unlink(missing_ok=True); Path(str(p) + '.backup').unlink(missing_ok=True)
sys.exit(0 if ok else 1)
