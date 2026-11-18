#!/usr/bin/env python3
"""Load an explicitly saved native set, pause/resume, skip, verify no results commit and delete through the UI."""
import sys,os,time,json
from pathlib import Path
from menu_probe import Run
from hud_shots_probe import press,capture,clean
from virtual_gamepad import Gamepad
profile=sys.argv[2]
out=Path('build/evidence/rewind/library');out.mkdir(parents=True,exist_ok=True)
pad=Gamepad()
run=Run('rewind-library',profile,('--config=racing.menu_window=1280x800','--config=racing.boot_mode=track_select','--config=racing.rewind_probe=1','--config=racing.unlock_all=1'))
def button(code):
    pad.event(1,code,1);time.sleep(.15);pad.event(1,code,0);time.sleep(.25)
def library():
    run.wait('SHELL_STATE TRACK_SELECT');press(run,'Return');run.wait('SHELL_VIEW TRACK_SELECT track')
    press(run,'Down');press(run,'Down');press(run,'Return');run.wait('SHELL_STATE REWIND_LIBRARY');time.sleep(.35)
try:
    library();capture(out,'library')
    button(304);run.wait('REWIND_NATIVE start',90);run.wait('REWIND_NATIVE playing',30);time.sleep(.25);capture(out,'saved-play')
    button(315);run.wait('SHELL_STATE PAUSE',30);time.sleep(.3);capture(out,'pause')
    button(315);run.wait('SHELL_STATE REWIND_PLAY',30);time.sleep(.4)
    button(305);run.wait('SHELL_STATE TRACK_SELECT',30)
    run.wait('REWIND_NATIVE isolation=PASS',30)
    # Track Select returns to its track stage, preserving selection/focus. Refresh it once, then focus library.
    text=run.log.read_text()
    assert 'SHELL_RESULTS_FINAL' not in text,'Saved replay awarded progress'
    # Button focus is restored at the first action after changing screens.
    press(run,'Down');press(run,'Down');press(run,'Return');run.wait('SHELL_STATE REWIND_LIBRARY',30)
    # since package 14: the focus is a grid (Right reaches DELETE) and DELETE needs a second press
    press(run,'Right');press(run,'Return');press(run,'Return');time.sleep(.4);capture(out,'deleted')
    text=run.log.read_text();assert not list((Path.home()/'.local/share/riff-racers').glob(profile+'-rewind-v1-*.json')),'Delete left replay files'
    assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text
    (out/'engine.log').write_text(text)
    print('REWIND LIBRARY PASS: native load, gamepad Watch/Start pause/resume/B skip, isolation, no result commit, explicit delete',flush=True)
finally:
    (out/'engine.log').write_text(run.log.read_text());run.close();clean(run);pad.close()
