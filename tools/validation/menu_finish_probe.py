#!/usr/bin/env python3
"""A real autoplay finish: optional detail pages, direct retry, unchanged rewards and return navigation."""
import os,time,re
from pathlib import Path
import menu_probe as fixture
from results_shots_probe import choose,next_page
from pause_probe import focus as pause_focus
def skip_rewind_offer(run):
    """Riff Rewind offers the race highlights before the results (only when the race had some). The one-press SKIP (Esc = back) leaves the offer;
    this probe is about the results, so it takes that path. The offer state is printed right after RACE_FINISH, i.e. before the cursor the caller
    has already advanced to SHELL_RESULTS_FINAL, so the search starts at the finish. Returns True when an offer was shown."""
    deadline=time.monotonic()+8
    while time.monotonic()<deadline:
        text=run.log.read_text()
        finish=text.rfind('SHELL_STATE RACE_FINISH')
        if finish>=0 and text.find('SHELL_STATE REWIND_OFFER',finish)>=0:
            time.sleep(.6);fixture.tap('Escape');return True
        if text.find('SHELL_RESULT_PAGE podium',run.cursor)>=0:return False
        time.sleep(.1)
    return False
profile='finish-probe-'+str(os.getpid())
run=fixture.Run('finish-actions',profile,
    ('--config=racing.boot_mode=track_select','--config=racing.autoplay=1',
     '--config=display.width=640','--config=display.height=360'))
fixture.run=run
try:
    run.wait('SHELL_STATE TRACK_SELECT')
    fixture.tap('Return');fixture.tap('Return');run.wait('SHELL_STATE DIFFICULTY')
    fixture.tap('Left');fixture.tap('Left');run.wait('SHELL_DIFFICULTY warm_up')
    fixture.tap('Return');run.wait('SHELL_STATE RACE')
    run.wait('SHELL_STATE RACE_FINISH',1200);run.wait('SHELL_RESULTS_FINAL',60)
    skip_rewind_offer(run)
    run.wait('SHELL_RESULT_PAGE podium');run.wait('SHELL_REVEAL ready',30)
    fixture.shot('results-direct-actions')
    awarded=re.search(r'SHELL_RESULTS_FINAL fans=(\d+)',run.log.read_text()).group(1)
    for page in ('results','performance','next','podium'):
        next_page(run,page);run.wait('SHELL_REVEAL ready',30);time.sleep(.3)
    # Details can be revisited without awarding or unlocking a second time.
    assert run.log.read_text().count('SHELL_RESULTS_FINAL')==1,'detail navigation repeated the result commit'
    choose(run,'retry');fixture.tap('Return');run.wait('SHELL_STATE RACE')
    run.wait('SHELL_RACE_PHASE countdown',30);time.sleep(3)
    fixture.tap('Escape');run.wait('SHELL_STATE PAUSE')
    pause_focus(run,'track_select',fixture.tap);fixture.tap('Return');run.wait('SHELL_CONFIRM track_select')
    fixture.tap('Right');fixture.tap('Return');run.wait('SHELL_VIEW TRACK_SELECT track');run.wait('SHELL_SCENE showcase')
    fixture.tap('Escape');run.wait('SHELL_STATE MAIN_MENU')
    run.close()
    again=fixture.Run('finish-persisted',profile)
    try:
        again.wait('SHELL_PROFILE');text=again.log.read_text()
        assert 'fans='+awarded+' difficulty=warm_up' in text,'retry/navigation changed awarded Fans or selected difficulty'
        print('FINISH SHELL PASS: real twelve-racer finish, optional details, direct retry, one commit and persisted rewards')
    finally:again.close()
finally:
    run.close()
    for line in run.log.read_text().splitlines():
        if 'SHELL_SAVE_PATH ' in line:
            save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
