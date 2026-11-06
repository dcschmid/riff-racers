#!/usr/bin/env python3
"""Real keyboard / uinput ceremony, trophy room and next-race controls; isolated writable fixture."""
import ctypes,json,os,re,sys,time
import menu_probe as fixture
pad=None
mode=sys.argv[2] if len(sys.argv)>2 else 'keyboard'
if mode=='gamepad':
    from virtual_gamepad import Gamepad
    pad=Gamepad()

def press(name):
    if not pad:return fixture.tap(name)
    kind,code,value={'Return':(1,304,1),'Escape':(1,305,1),'Right':(3,16,1),'Page_Down':(1,311,1)}[name]
    start=run.log.stat().st_size;pad.event(kind,code,value)
    try:
        deadline=time.monotonic()+6
        while 'SHELL_INPUT' not in run.log.read_text()[start:]:
            if time.monotonic()>deadline:raise RuntimeError('No native controller acknowledgement')
            time.sleep(.02)
    finally:pad.event(kind,code,0)
    time.sleep(.25)

def choose(command):
    text=run.log.read_text();state=re.findall(r'SHELL_STATE (\w+)',text)[-1]
    focus=int(re.findall(r'SHELL_FOCUS '+state+r' (\d+)',text)[-1])
    marker='SHELL_RESULT_ACTIONS' if state=='RESULTS' and 'SHELL_RESULT_ACTIONS' in text else 'SHELL_CHAMP_ACTIONS'
    commands=re.findall(marker+r' ([^\r\n]+)',text)[-1].split('|')
    for _ in range((commands.index(command)+1-focus)%len(commands)):press('Right')
    press('Return')

def ledger():
    records=[json.loads(x) for x in re.findall(r'SHOW_DATA ([^\r\n]+)',run.log.read_text())]
    for r in records[1:]:
        for key in ('races','points','titles','completed','table'):
            assert r[key]==records[0][key],('Presentation changed data',key,r,records[0])
    return records

def click_trophy():
    fixture.xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
    fixture.xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
    fixture.xt.XTestFakeMotionEvent(fixture.display,-1,855,500,0)
    fixture.xt.XTestFakeButtonEvent(fixture.display,1,1,0);fixture.x.XFlush(fixture.display)
    time.sleep(.12);fixture.xt.XTestFakeButtonEvent(fixture.display,1,0,0);fixture.x.XFlush(fixture.display)

try:
    run=fixture.Run('show-input-'+mode,'show-review-input-'+mode+'-'+str(os.getpid()),('--config=racing.show_review=ceremony','--config=racing.show_write=1'))
    fixture.run=run
    try:
        run.wait('SHELL_SCENE presentation');press('Escape');run.wait('SHOW_CEREMONY_SKIP')
        choose('champ_classification');run.wait('SHELL_STATE CHAMPIONSHIP_STANDINGS');run.wait('SHELL_CHAMP_ACTIONS')
        choose('champ_ceremony');run.wait('SHELL_STATE CHAMPIONSHIP_CEREMONY');run.wait('SHELL_CHAMP_ACTIONS')
        choose('champ_finish');run.wait('SHELL_STATE CAREER');run.wait('SHELL_CHAMP_ACTIONS')
        choose('career_overview');run.wait('SHELL_CHAMP_ACTIONS')
        if mode=='keyboard':click_trophy()
        else:choose('career_trophy:headliner')
        run.wait('SHELL_CHAMP_ACTIONS');run.wait('SHELL_SCENE presentation')
        choose('career_trophy_back');run.wait('SHELL_CHAMP_ACTIONS')
        choose('career_trophy:warm_up');run.wait('SHELL_CHAMP_ACTIONS')
        press('Escape');run.wait('SHELL_CHAMP_ACTIONS')
        values=ledger();assert any(r['seen'] for r in values) and values[-1]['points']==120
        print('SHOW INPUT PASS',mode,'skip/classification/replay/career/earned+locked trophy/back; immutable 120 points and five races',flush=True)
    finally:run.close()
    run=fixture.Run('show-results-input-'+mode,'show-review-results-'+mode+'-'+str(os.getpid()),('--config=racing.show_review=results','--config=racing.show_write=1'))
    fixture.run=run
    try:
        run.wait('SHELL_RESULT_ACTIONS');run.wait('SHELL_SCENE');press('Page_Down')
        choose('results_next');run.wait('SHELL_RESULT_PAGE performance');time.sleep(.4)
        choose('results_next');run.wait('SHELL_RESULT_PAGE results')
        choose('champ_next');run.wait('SHELL_STATE RACE_LOADING');run.wait('SHELL_RACE_CONTEXT mode=solo championship=true driver=mika_blaze difficulty=headliner')
        values=ledger();assert values[-1]['races']==3 and values[-1]['next_track']=='machine_reign'
        print('SHOW RESULTS INPUT PASS',mode,'skip/details/reopen/immediate locked race four; no repeat points',flush=True)
    finally:run.close()
finally:
    if pad:pad.close()
