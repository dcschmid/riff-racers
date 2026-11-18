#!/usr/bin/env python3
"""Toggle accessibility settings, retain difficulty, reload, then launch a real race."""
import os,time
from pathlib import Path
import menu_probe as fixture

profile='assists-probe-'+str(os.getpid())
runs=[]
try:
    run=fixture.Run('assists',profile,('--config=racing.boot_mode=track_select',))
    fixture.run=run;runs.append(run)
    run.wait('SHELL_STATE TRACK_SELECT')
    fixture.tap('Return');fixture.tap('Return');run.wait('SHELL_STATE DIFFICULTY')
    fixture.tap('Left');run.wait('SHELL_DIFFICULTY opening_act')
    fixture.tap('Down');fixture.tap('Left')
    fixture.tap('Return');run.wait('SHELL_STATE ASSISTS')
    fixture.tap('Return');fixture.tap('Down');fixture.tap('Return');fixture.shot('assists')
    fixture.tap('Escape');run.wait('SHELL_STATE DIFFICULTY');fixture.shot('difficulty-independent')
    run.close()
    run=fixture.Run('persistent-assists',profile,('--config=racing.boot_mode=track_select','--config=racing.scoring_debug=1'))
    fixture.run=run;runs.append(run)
    run.wait('difficulty=opening_act version=5')
    run.wait('SHELL_ASSISTS auto_recovery=false track_guidance=false')
    run.wait('SHELL_STATE TRACK_SELECT');fixture.tap('Return');fixture.tap('Return');run.wait('SHELL_STATE DIFFICULTY');time.sleep(.6)      # a Confirm <0.4 s after the previous one on a fresh screen is a double tap (package 02)
    fixture.tap('Return');run.wait('RIFF_GRID selected=12 requested=12 difficulty=opening_act')
    run.wait('SHELL_RACE_PHASE racing');fixture.shot('assists-off-race')
    print('ASSISTS PASS: both toggles persisted independently of Opening Act; selected difficulty launches twelve racers')
finally:
    for run in runs:
        if run.process.poll() is None:run.close()
        for line in run.log.read_text().splitlines():
            if 'SHELL_SAVE_PATH ' in line:
                save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
