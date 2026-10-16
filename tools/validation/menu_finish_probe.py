#!/usr/bin/env python3
"""Validate the staged results and persistent rewards through an existing autoplay race."""
import os,time,re,json
from pathlib import Path
import menu_probe as fixture
profile='finish-probe-'+str(os.getpid())
run=fixture.Run('finish-actions',profile,
    ('--config=racing.boot_mode=track_select','--config=racing.autoplay=1',
     '--config=display.width=640','--config=display.height=360'))
fixture.run=run
try:
    run.wait('SHELL_STATE TRACK_SELECT')
    fixture.tap('Return');fixture.tap('Return');run.wait('SHELL_STATE DIFFICULTY')
    for _ in range(3):fixture.tap('Down')
    fixture.tap('Return');run.wait('SHELL_STATE RACE')
    # Difficulty now owns 3–11 laps; allow a full race under software rendering.
    run.wait('SHELL_STATE RACE_FINISH',1200);run.wait('SHELL_RESULTS_FINAL',60)
    # Solo opens on the RESULTS page once the field is classified; Confirm skips its reveal, the button arrives after a short guard.
    run.wait('SHELL_RESULT_PAGE results');time.sleep(.5);fixture.shot('results-staged')
    fixture.tap('Return');run.wait('SHELL_REVEAL ready',30);time.sleep(.4);fixture.shot('results-final')
    finish_text=run.log.read_text()
    placed=int(re.search(r'SHELL_CAMPAIGN track=\w+ position=(\d+)',finish_text).group(1))
    assert 'SHELL_REVEAL ready buttons=1' in finish_text,'RESULTS only continues'
    # RESULTS -> PERFORMANCE & REWARDS -> WHAT'S NEXT; the last page holds every way out and follows the result.
    fixture.continue_result('performance');time.sleep(2);fixture.shot('performance')
    fixture.continue_result('next');run.wait('SHELL_REVEAL ready',30);time.sleep(.4);fixture.shot('whats-next')
    next_text=run.log.read_text()
    assert 'SHELL_REVEAL ready buttons=%d'%(4 if placed<=3 else 3) in next_text,'button set must follow the result (NEXT TRACK only after a top-3 finish)'
    assert next_text.count('SHELL_REVEAL done')==3,'each of the three pages plays its own reveal exactly once'
    fixture.shot('finish-actions')
    # RETRY is first after a 4th place or worse, second behind NEXT TRACK.
    if placed<=3:fixture.tap('Down')
    fixture.tap('Return');run.wait('SHELL_STATE RACE');run.wait('SHELL_RACE_PHASE countdown')
    fixture.tap('Escape');run.wait('SHELL_STATE PAUSE')
    for _ in range(2):fixture.tap('Down')
    # A software-rendered frame may hold an acknowledged key long enough to repeat.
    # Select the intended row from the engine's actual focus before confirming it.
    for _ in range(6):
        focus=int(re.findall(r'SHELL_FOCUS PAUSE (\d+)',run.log.read_text())[-1])
        if focus==3:break
        fixture.tap('Up' if focus>3 else 'Down')
    assert focus==3,'pause track-select row was not reached'
    fixture.tap('Return');run.wait('SHELL_CONFIRM track_select');fixture.tap('Right');fixture.tap('Return')
    run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_SCENE showcase')
    awarded=int(re.search(r'SHELL_RESULTS_FINAL fans=(\d+)',run.log.read_text()).group(1))
    assert awarded>0
    # Campaign: the real race result is committed once; trophy and unlock exist exactly for a top-3 finish.
    text=run.log.read_text()
    found=re.search(r'SHELL_CAMPAIGN track=(\w+) position=(\d+) trophy=(\w+) improved=(\w+) unlocked=(\w+)',text)
    assert found,'campaign result line missing: '+text[-1500:]
    track,position,trophy,improved,unlocked=found.groups();position=int(position)
    expected_trophy={1:'gold',2:'silver',3:'bronze'}.get(position,'nil')
    assert track=='iron_chorus' and trophy==expected_trophy,(track,position,trophy)
    assert unlocked==('razorline_riot' if position<=3 else 'nil') and improved==('true' if position<=3 else 'false'),(position,unlocked,improved)
    assert text.count('SHELL_CAMPAIGN track=')==1,'a race must be applied to the campaign once'
    fixture.tap('Return');run.wait('SHELL_VIEW TRACK_SELECT track');time.sleep(1.2);fixture.shot('track-after-race')
    fixture.tap('Escape');run.wait('SHELL_VIEW TRACK_SELECT world');fixture.tap('Escape');run.wait('SHELL_STATE MAIN_MENU');run.close()
    run=fixture.Run('persistent-progression',profile);fixture.run=run
    run.wait('SHELL_PROFILE fans=');text=run.log.read_text()
    assert int(re.search(r'SHELL_PROFILE fans=(\d+)',text).group(1))==awarded,text[-1500:]
    assert 'version=4' in text
    run.wait('SHELL_CAMPAIGN_PROFILE');line=re.search(r'SHELL_CAMPAIGN_PROFILE (.*)',run.log.read_text()).group(1)
    assert ('iron_chorus=completed:%d:%s'%(position,trophy) if position<=3 else 'iron_chorus=unlocked:%d:-'%position) in line,line
    assert ('razorline_riot=unlocked' in line)==(position<=3) and 'cathedral_of_ash=locked' in line,line
    run.wait('SHELL_STATE TITLE');fixture.tap('Return');run.wait('SHELL_STATE MAIN_MENU')
    fixture.tap('Down');fixture.tap('Down');fixture.tap('Return');run.wait('SHELL_STATE GARAGE');run.wait('SHELL_GARAGE tab=kart');fixture.shot('garage')
    # A podium finish completed First Headliner, so the Iron Chorus Headliner title is unlocked and still NEW after the restart;
    # anything lower leaves it locked and Enter must not equip it.
    podium=position<=3
    fixture.tap('Tab');run.wait('SHELL_GARAGE tab=driver')
    fixture.tap('Up');fixture.tap('Up') # item -> category -> collection slots
    slots=json.loads((fixture.ROOT/'game/content/foundation/garage.json').read_text())['slots']
    for _ in range(next(i for i,slot in enumerate(slots) if slot['id']=='title')):fixture.tap('Right')
    fixture.tap('Return');run.wait('SHELL_GARAGE tab=driver row=default:title')
    fixture.tap('Down')
    run.wait('SHELL_GARAGE tab=driver row=title:iron_chorus_headliner state=%s new=%s'%(('unlocked','true') if podium else ('locked','false')))
    fixture.tap('Return');time.sleep(.3)
    if podium:run.wait('SHELL_GARAGE_EQUIP title:iron_chorus_headliner')
    else:assert 'SHELL_GARAGE_EQUIP' not in run.log.read_text(),'a locked reward must not equip'
    fixture.shot('garage-equipped')
    print('FINISH SHELL PASS: actual race finish, the three staged result pages and skip, retry/countdown and return to track select')
finally:
    run.close()
    for line in run.log.read_text().splitlines():
        if 'SHELL_SAVE_PATH ' in line:
            save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
