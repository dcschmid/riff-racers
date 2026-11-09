#!/usr/bin/env python3
"""Declared partial-race native fixture: real entry/service/merge -> recorded pit crew replay. No finish injection."""
import os,sys,time
from pathlib import Path
from menu_probe import Run
from hud_shots_probe import press,capture,clean,to_race
out=Path('build/evidence/rewind/service');out.mkdir(parents=True,exist_ok=True)
run=Run('rewind-service','rewind-service-'+str(os.getpid()),('--config=racing.boot_mode=track_select','--config=racing.menu_window=960x600',
    '--config=racing.rewind_probe=1','--config=racing.rewind_service_probe=1','--config=racing.qa_scenario=pitstop',
    '--config=racing.cap_request=1','--config=racing.cap_continue=1','--config=racing.race_seed=3',
    '--config=racing.difficulty=headliner','--config=racing.weather=off'))
try:
    to_race(run);run.wait('REWIND_NATIVE session track=iron_chorus',90)
    run.wait('REWIND_NATIVE start',180);run.wait('REWIND_NATIVE crew',30);capture(out,'pit-service-animation');run.wait('REWIND_NATIVE peak=',30)
    capture(out,'pit-replay-peak')
    run.wait('SHELL_STATE TRACK_SELECT',90);run.wait('REWIND_NATIVE isolation=PASS',30)
    text=run.log.read_text()
    assert 'kind=pit' in text and 'SHELL_RESULTS_FINAL' not in text
    assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text
    print('REWIND SERVICE PASS: partial race, actual physical pit service, recorded crew/camera, natural playback, isolation and no progress commit',flush=True)
finally:
    (out/'engine.log').write_text(run.log.read_text());run.close();clean(run)
