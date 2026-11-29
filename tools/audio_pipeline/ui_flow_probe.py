#!/usr/bin/env python3
"""S4-32: the menu sounds in the real engine: taps, a held direction, a refused confirm pressed over and over, Back mashed through screens, the volume of the UI at zero.

    xvfb-run -a env RIFF_EXTRA_CONFIG=racing.audio_state=1[,racing.ui_governor=off] PYTHONPATH=tools/validation python3 tools/audio_pipeline/ui_flow_probe.py ENGINE OUTPUT_DIR LABEL

One engine, one throwaway profile, real keyboard input (XTest). The engine's own recorder (UI_SOUND lines: every request of a UI sound, with what the governor and the voice limit made of it) is the evidence; the probe cuts the log
at each phase (the offsets are printed as UI_FLOW lines) and writes <OUTPUT_DIR>/<LABEL>.json. With `racing.ui_governor=off` in RIFF_EXTRA_CONFIG the same journey runs on the behaviour before S4-32.

Phases (the screens are the real ones, the input the player's):
  taps      the main menu: Down x4 and Up x4, one every 0.35 s
  hold      the main menu: Down held for 4 s (the shell's own repeat: 0.32 s, then every 0.1 s), released
  refuse    the track select with a LOCKED track (a fresh profile owns the first track only): Confirm pressed 12 times, 0.12 s apart
  back      Settings entered and left: Confirm, Back, Confirm, Back (the swish and the answers)
  mash      Back mashed 6 times 0.1 s apart on the settings screen
  mute      Settings: the UI volume brought to zero with Left, then Tab / Down / Back: nothing may start
"""
import json
import os
import re
import sys
import time
from pathlib import Path

out = Path(sys.argv[2])
label = sys.argv[3]
out.mkdir(parents=True, exist_ok=True)
os.environ['RIFF_SHELL_EVIDENCE'] = str(out)
import menu_probe  # noqa: E402
from menu_probe import Run, key, main_focus  # noqa: E402

run = None
marks = {}


def log_size():
    return run.log.stat().st_size


def mark(name):
    marks[name] = log_size()
    print('UI_FLOW phase=%s offset=%d' % (name, marks[name]), flush=True)


def acknowledged(prefix, start, timeout=30):
    deadline = time.monotonic() + timeout
    while prefix not in run.log.read_text()[start:]:
        if run.process.poll() is not None:
            raise RuntimeError('engine exited')
        if time.monotonic() > deadline:
            raise RuntimeError('engine never acknowledged ' + prefix)
        time.sleep(.01)


def press(name, wait=.15):
    """One press that the engine saw (both edges), then `wait`."""
    start = log_size()
    key(name, 1)
    try:
        acknowledged('SHELL_INPUT', start)
    finally:
        key(name, 0)
    acknowledged('SHELL_RELEASE', start)
    time.sleep(wait)


def fast(name, count, every):
    """`count` presses `every` seconds apart WITHOUT waiting for the engine's acknowledgement (a mash): the frame may merge two of them, which is what a player's mash does too."""
    for _ in range(count):
        key(name, 1)
        time.sleep(.03)
        key(name, 0)
        time.sleep(max(0.0, every - .03))


def state_now():
    found = re.findall(r'SHELL_STATE (\w+)', run.log.read_text())
    return found[-1] if found else None


def to_settings():
    """Whatever screen a mash left the shell on (a Back on the main menu goes to the title): back to SETTINGS by the player's own keys."""
    for _ in range(6):
        now = state_now()
        if now == 'SETTINGS':
            return
        time.sleep(.8)
        now = state_now()
        if now == 'TITLE':
            press('Return', 1.0)
        elif now == 'MAIN_MENU':
            main_focus(run, 'settings', lambda name: press(name))
            press('Return', 1.0)
        elif now == 'INTRO':
            press('Return', 1.0)
    raise RuntimeError('could not get back to SETTINGS from ' + str(state_now()))


def held(name, seconds):
    start = log_size()
    key(name, 1)
    try:
        acknowledged('SHELL_INPUT', start)
        time.sleep(seconds)
    finally:
        key(name, 0)
    acknowledged('SHELL_RELEASE', start)


try:
    profile = 'ui-flow-' + str(os.getpid())
    run = Run('ui-flow-' + label, profile, ('--config=racing.boot_mode=track_select', '--config=racing.menu_window=1280x720', '--config=racing.settings_probe=1', '--config=racing.music_enabled=0'))
    menu_probe.run = run
    run.wait('SHELL_STATE TRACK_SELECT')
    run.wait('SHELL_SCENE showcase')
    time.sleep(.8)
    # the track select first: a locked track and a mashed Confirm on it
    press('Return', .4)                       # the world stage: Confirm opens the track stage (as in feedback_probe.py)
    run.wait('SHELL_VIEW TRACK_SELECT track')
    time.sleep(.6)
    mark('refuse')
    press('Right', .4)
    time.sleep(.5)
    fast('Return', 12, .12)
    time.sleep(.8)
    assert 'SHELL_STATE DIFFICULTY' not in run.log.read_text()[marks['refuse']:], 'the locked track must not launch'
    press('Escape')
    run.wait('SHELL_STATE MAIN_MENU')
    time.sleep(.8)
    mark('taps')
    for name in ('Down', 'Down', 'Down', 'Down', 'Up', 'Up', 'Up', 'Up'):
        press(name, .35)
    mark('hold')
    time.sleep(.6)
    held('Down', 4.0)
    time.sleep(.6)
    mark('back')
    main_focus(run, 'settings', lambda name: press(name))
    press('Return', .9)
    run.wait('SHELL_STATE SETTINGS')
    press('Escape', .9)
    run.wait('SHELL_STATE MAIN_MENU')
    main_focus(run, 'settings', lambda name: press(name))
    press('Return', .9)
    run.wait('SHELL_STATE SETTINGS')
    time.sleep(.6)
    mark('mash')
    fast('Escape', 6, .1)
    time.sleep(1.5)
    mark('mash-end')
    to_settings()
    time.sleep(.6)
    mark('mute')
    # AUDIO is the first category: master, music, sfx, ambience, ui: four Down to the UI row, then Left until the stored value is zero
    for _ in range(4):
        press('Down', .2)
    mark('mute-set')
    for _ in range(21):
        press('Left', .12)
    time.sleep(.5)
    mark('muted')
    for name in ('Up', 'Down', 'Down', 'Up'):
        press(name, .3)
    press('Tab', .5)
    press('Down', .3)
    press('Escape', .9)
    time.sleep(.8)
    mark('end')
    text = run.log.read_text()
    errors = [l for l in text.splitlines() if re.search(r'ERROR:SCRIPT', l)]
    assert not errors, errors[:3]
finally:
    if run:
        text = run.log.read_text()
        run.close()
        for line in text.splitlines():
            if 'SHELL_SAVE_PATH ' in line:
                p = Path(line.split('SHELL_SAVE_PATH ', 1)[1])
                p.unlink(missing_ok=True)
                Path(str(p) + '.backup').unlink(missing_ok=True)

order = ['refuse', 'taps', 'hold', 'back', 'mash', 'mash-end', 'mute', 'mute-set', 'muted', 'end']
doc = {'label': label, 'phases': {}}
LINE = re.compile(r'UI_SOUND (\d+\.\d+),(\w+),(started|denied|dropped),([^,]*),([\d.]+),(\S+)')
for i, name in enumerate(order[:-1]):
    a, b = marks[name], marks[order[i + 1]]
    chunk = open(run.log, 'rb').read()[a:b].decode(errors='replace')
    rows = [{'wall': float(m[1]), 'id': m[2], 'result': m[3], 'why': m[4], 'factor': float(m[5]), 'screen': m[6]} for m in LINE.finditer(chunk)]
    doc['phases'][name] = rows
(out / (label + '.json')).write_text(json.dumps(doc, indent=1) + '\n')
muted_rows = doc['phases'].get('muted', [])
print('UI_FLOW muted phase: %d requests, %d started' % (len(muted_rows), sum(1 for r in muted_rows if r['result'] == 'started')))
for name in order[:-1]:
    rows = doc['phases'][name]
    print('UI_FLOW %-9s requests %3d  started %3d  denied %3d  dropped %3d' % (name, len(rows), sum(r['result'] == 'started' for r in rows), sum(r['result'] == 'denied' for r in rows), sum(r['result'] == 'dropped' for r in rows)))
