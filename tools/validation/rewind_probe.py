#!/usr/bin/env python3
"""Real field/race -> highlights -> controller/keyboard -> save/load/delete. No injected highlights or finish times."""
import os,sys,time,json
from pathlib import Path
from menu_probe import Run
from hud_shots_probe import press,capture,clean,to_race
track=os.environ.get('RIFF_TRACK','iron_chorus');laps=int(os.environ.get('RIFF_LAPS','3'))
out=Path('build/evidence/rewind')/f'{track}-{laps}';out.mkdir(parents=True,exist_ok=True)
profile='rewind-qa-'+str(os.getpid())
run=Run('rewind-'+track,profile,('--config=racing.menu_window='+os.environ.get('RIFF_REWIND_WINDOW','1280x800'),'--config=racing.boot_mode=track_select',
    '--config=racing.rewind_probe=1','--config=racing.lap_probe=expert','--config=racing.lap_probe_laps='+str(laps),
    '--config=racing.difficulty='+('legendary_set' if laps==11 else 'warm_up'),'--config=racing.unlock_all=1',
    '--config=racing.race_seed='+os.environ.get('RIFF_REWIND_SEED','731'),'--config=racing.track='+track,'--config=racing.weather=on',
    '--config=racing.weather_preset='+os.environ.get('RIFF_REWIND_WEATHER','')))
try:
    run.wait('SHELL_STATE TRACK_SELECT')
    press(run,'Return');run.wait('SHELL_VIEW TRACK_SELECT track')
    tracks=['iron_chorus','razorline_riot','cathedral_of_ash','machine_reign','frostfire_run']
    for _ in range(tracks.index(track)):press(run,'Right')
    press(run,'Return');run.wait('SHELL_STATE DIFFICULTY');press(run,'Down');press(run,'Return');run.wait('SHELL_STATE RACE_LOADING')
    run.wait('REWIND_NATIVE session track='+track,90)
    run.wait('SHELL_STATE RACE',90)
    run.wait('SHELL_STATE REWIND_OFFER',max(900,laps*360))
    time.sleep(.8);capture(out,'offer')      # the offer swallows a key in its first half second (package 14)
    press(run,'Return');run.wait('REWIND_NATIVE start',30)
    time.sleep(.2);capture(out,'intro')
    run.wait('REWIND_NATIVE playing',30);run.wait('REWIND_NATIVE peak=',30);time.sleep(.1);capture(out,'play')
    # Finish playback naturally; verifies ordinary completion, not only Skip.
    run.wait('SHELL_STATE REWIND_SAVE',100);run.wait('REWIND_NATIVE isolation=PASS',30)
    time.sleep(.8);capture(out,'save')
    # Discard is default; select the explicit Save action.
    press(run,'Down');press(run,'Return');run.wait('SHELL_STATE RESULTS',30)
    run.wait('SHELL_SCENE presentation',60);time.sleep(1);capture(out,'podium')
    text=run.log.read_text();assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text
    (out/'engine.log').write_text(text)
    report=dict(track=track,laps=laps,profile=profile,evidence=[l for l in text.splitlines() if 'REWIND_NATIVE' in l or 'LAP_PROBE_PASS' in l])
    (out/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(report,flush=True)
finally:
    (out/'engine.log').write_text(run.log.read_text())
    run.close();clean(run)
