#!/usr/bin/env python3
"""S4-31: the music of the co-op result table after a Riff Rewind detour, in the real engine (the real co-op journey of tools/validation/coop_probe.py up to the finish, then the part that probe skips:
the replay is WATCHED, then the edit is skipped and the table opens).

    xvfb-run -a env RIFF_EXTRA_CONFIG=racing.audio_state=1 PYTHONPATH=tools/validation python3 tools/audio_pipeline/coop_rewind_probe.py ENGINE OUTPUT_DIR

The engine's own lines are the evidence (MUSIC_CUE: which cue plays, in which mode and scene; SHELL_STATE: which screen); the verdict is printed as COOP_REWIND_AUDIO lines and the exit code.
Expected after the fix: the results music before the replay, `global_riff_rewind` while it plays, and `results_main` again (mode results) on the co-op table; before the fix the replay's loop kept playing under it.
The keyboard and one virtual pad join as in coop_probe.py; the finish is the probe's own fixture key F8 (every kart finishes), nothing is claimed about human-driven laps.
"""
import os
import re
import sys
import time
from pathlib import Path

out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path('build/s431/coop_rewind')
out.mkdir(parents=True, exist_ok=True)
os.environ['RIFF_SHELL_EVIDENCE'] = str(out)
import menu_probe as fixture  # noqa: E402
from virtual_gamepad import Gamepad  # noqa: E402

run = None
pads = []


def tap(name):
    fixture.run = run
    fixture.tap(name)


def button(pad, code=304, binding='pad_confirm'):
    start = run.log.stat().st_size
    pad.event(1, code, 1)
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        if any('SHELL_INPUT' in line and '[' + binding + ']' in line for line in run.log.read_text()[start:].splitlines()):
            break
        time.sleep(.02)
    else:
        raise RuntimeError('No controller acknowledgement ' + binding)
    pad.event(1, code, 0)
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        if any('SHELL_RELEASE' in line and '[' + binding + ']' in line for line in run.log.read_text()[start:].splitlines()):
            break
        time.sleep(.02)
    else:
        raise RuntimeError('No controller release acknowledgement ' + binding)
    time.sleep(.25)


def key(name):
    binding = {'F8': 'probe_finish'}[name]
    start = run.log.stat().st_size
    fixture.key(name, 1)
    deadline = time.monotonic() + 8
    try:
        while time.monotonic() < deadline:
            if any('SHELL_INPUT' in line and '[' + binding + ']' in line for line in run.log.read_text()[start:].splitlines()):
                break
            time.sleep(.02)
        else:
            raise RuntimeError('No fixture key acknowledgement ' + name)
    finally:
        fixture.key(name, 0)
    time.sleep(.3)


def state_seen(marker, since, timeout=40):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        text = run.log.read_text()
        if 'ERROR:SCRIPT:' in text:
            raise RuntimeError('script error: ' + text[-1500:])
        if text.find(marker, since) >= 0:
            return text.find(marker, since)
        time.sleep(.1)
    raise RuntimeError('timeout waiting for ' + marker)


try:
    profile = 'coop-rewind-' + str(os.getpid())
    run = fixture.Run('coop-rewind', profile, ('--config=racing.coop_probe=1', '--config=racing.input_debug=1'))
    fixture.run = run
    run.wait('SHELL_STATE INTRO')
    tap('Return')
    run.wait('SHELL_STATE TITLE')
    tap('Return')
    run.wait('SHELL_STATE MAIN_MENU')
    fixture.main_focus(run, 'coop_lobby', tap)
    tap('Return')
    run.wait('SHELL_STATE COOP_LOBBY')
    tap('Return')
    tap('Return')
    pad = Gamepad()
    pads.append(pad)
    time.sleep(1)
    button(pad)
    pad.close()
    run.wait('SHELL_DISCONNECTED COOP_LOBBY')
    pad = Gamepad()
    pads.append(pad)
    time.sleep(1)
    button(pad)
    tap('Return')
    run.wait('SHELL_STATE COOP_SELECT')
    time.sleep(.6)
    tap('Down')
    tap('Return')
    run.wait('SHELL_STATE DIFFICULTY')
    tap('Down')
    tap('Return')
    run.wait('SHELL_STATE RACE_INTRO')
    tap('Return')
    run.wait('SHELL_STATE RACE')
    run.wait('SHELL_RACE_PHASE racing', 30)
    time.sleep(1.5)
    text = run.log.read_text()
    mark = len(text)
    key('F8')
    run.wait('COOP_FIXTURE_ALL_FINISHED')
    run.wait('SHELL_RESULTS_FINAL', 30)
    # the offer comes before the table: WATCH it (the first, focused button), let it start, skip the edit, and the table opens
    state_seen('SHELL_STATE REWIND_OFFER', mark)
    time.sleep(.8)
    tap('Return')
    state_seen('SHELL_STATE REWIND_PLAY', mark)
    time.sleep(2.5)                      # the replay's music is the music of the screen
    tap('Escape')
    state_seen('SHELL_STATE REWIND_SAVE', mark)
    time.sleep(.8)
    tap('Escape')
    state_seen('SHELL_STATE RESULTS', mark)
    time.sleep(3.0)
    log = run.log.read_text()[mark:]
finally:
    if run and run.process.poll() is None:
        run.close()
    for pad in pads:
        pad.close()

cues = re.findall(r'MUSIC_CUE (\d+\.\d+),(\w+),mode=(\w+),scene=(\w+)', log)
states = re.findall(r'SHELL_STATE (\w+)', log)
print('COOP_REWIND_AUDIO states=' + ','.join(states))
print('COOP_REWIND_AUDIO cues=' + ','.join('%s(%s/%s)' % (c[1], c[2], c[3]) for c in cues))
names = [c[1] for c in cues]
ok = 'global_riff_rewind' in names and names[-1] == 'results_main' and cues[-1][2] == 'results' and names.index('global_riff_rewind') < len(names) - 1
print('COOP_REWIND_AUDIO result=' + ('PASS: the results music is back on the co-op table after the replay' if ok else 'FAIL: the last cue is %s' % (names[-1] if names else 'none')))
(out / 'coop-rewind-audio.txt').write_text('\n'.join([l for l in log.splitlines() if re.search(r'SHELL_STATE|MUSIC_CUE|MUSIC_STING|SHELL_MUSIC_HOOK|REWIND', l)]) + '\n')
sys.exit(0 if ok else 1)
