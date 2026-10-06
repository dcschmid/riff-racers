#!/usr/bin/env python3
"""Results flow screenshots and interaction checks: ./tools/defold results-shots [--sizes 1280x720] [--cases gold,fail12,skip,pad,persist].

Each case boots straight into RESULTS (racing.boot_mode=results): a synthetic race is committed through the real
complete.commit / campaign rules (racing.menu_results, earlier progress from racing.menu_campaign), so no race is run.
The flow has three pages (RESULTS -> PERFORMANCE & REWARDS -> WHAT'S NEXT); shots are taken at reveal stages of page 1 and
when every page is ready (<case>-p1-final, -p2-final, -p3-final). Interaction cases drive the real input path:
Confirm skips, a second Confirm inside the guard window is blocked, NEXT TRACK opens race setup, TRACK SELECT opens the
track stage, MAIN MENU leaves to the main menu. Output: build/evidence/results/<size>/. Screenshots are inspected by eye;
there is no pixel diff."""
import os,re,subprocess,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,key,ROOT

ALL_BUT_LAST='iron_chorus:1,razorline_riot:1,cathedral_of_ash:1,machine_reign:1'
SILVER_BUT_LAST='iron_chorus:2,razorline_riot:2,cathedral_of_ash:2,machine_reign:2'
# label -> (menu_results fixture, menu_campaign seed, expected SHELL_CAMPAIGN fields, interaction)
CASES={
    'gold':('track=iron_chorus,pos=1,grid=8,fans=1250,record=1','',{'trophy':'gold','improved':'true','unlocked':'razorline_riot'},'next_track'),
    'silver':('track=iron_chorus,pos=2,grid=8,challenges=2','',{'trophy':'silver','improved':'true','unlocked':'razorline_riot'},None),
    'bronze':('track=iron_chorus,pos=3,grid=10,difficulty=encore,rewards=1','',{'trophy':'bronze','improved':'true','unlocked':'razorline_riot'},None),
    'fail12':('track=iron_chorus,pos=4,grid=12,difficulty=legendary_set,fans=2500','',{'trophy':'nil','improved':'false','unlocked':'nil'},'fail_flow'),
    'last12':('track=iron_chorus,pos=12,grid=12,difficulty=legendary_set,fans=2500','',{'trophy':'nil','improved':'false','unlocked':'nil'},'menu_flow'),
    'grid5':('track=iron_chorus,pos=1,grid=5,difficulty=warm_up,fans=75','',{'trophy':'gold','improved':'true','unlocked':'razorline_riot'},None),
    'upgrade':('track=iron_chorus,pos=2,grid=8','iron_chorus:3',{'trophy':'silver','improved':'true','unlocked':'nil'},None),
    'gold_replay':('track=iron_chorus,pos=1,grid=8','iron_chorus:1,razorline_riot:3',{'trophy':'gold','improved':'false','unlocked':'nil'},None),
    'world':('track=frostfire_run,pos=2,grid=8',SILVER_BUT_LAST,{'trophy':'silver','improved':'true','unlocked':'nil','world_complete':'true','world_perfect':'false'},'world_flow'),
    'perfect':('track=frostfire_run,pos=1,grid=8',ALL_BUT_LAST,{'trophy':'gold','improved':'true','unlocked':'nil','world_complete':'true','world_perfect':'true'},None),
    # Worst case for the PERFORMANCE & REWARDS page: record, 3 challenges, 4 rewards (2 shown + count), 9 bonuses (folded row), unlock.
    'full':('track=iron_chorus,pos=1,grid=12,difficulty=headliner,fans=1250,record=1,challenges=3,rewards=4,bonuses=9','',{'trophy':'gold','improved':'true','unlocked':'razorline_riot'},None),
}
def press(run,name):
    # The engine samples key state once per frame; wait for it to log both edges (see select_shots_probe.py).
    def acknowledged(prefix,start):
        deadline=time.monotonic()+30
        while prefix not in run.log.read_text()[start:]:
            if run.process.poll() is not None:raise RuntimeError('Engine exited (%s) while sending %s'%(run.process.returncode,name))
            if time.monotonic()>deadline:raise RuntimeError('Engine never acknowledged %s (%s)'%(name,prefix))
            time.sleep(.01)
    start=run.log.stat().st_size;key(name,1)
    try:acknowledged('SHELL_INPUT',start)
    finally:key(name,0)
    acknowledged('SHELL_RELEASE',start);time.sleep(.15)
def capture(out,name): subprocess.run(['import','-window','root','-define','png:compression-level=1',str(out/(name+'.png'))],check=True,timeout=30)
def count(run,text): return run.log.read_text().count(text)
def next_page(run,page):
    # Each page is settled and past its input guard when this is called, so one Confirm advances.
    press(run,'Return');run.wait('SHELL_RESULT_PAGE '+page,10)
def reveal_shots(run,out,label):
    run.wait('SHELL_STATE RESULTS');t0=time.monotonic()
    for stage,at in (('t1',.45),('t2',1.0),('t3',1.6)):
        time.sleep(max(0,at-(time.monotonic()-t0)));capture(out,'%s-p1-%s'%(label,stage))
    run.wait('SHELL_REVEAL ready',30);time.sleep(.5);capture(out,label+'-p1-final')
    next_page(run,'performance');time.sleep(.8);capture(out,label+'-p2-t1')
    run.wait('SHELL_REVEAL ready',30);time.sleep(.5);capture(out,label+'-p2-final')
    next_page(run,'next');run.wait('SHELL_REVEAL ready',30);time.sleep(.5);capture(out,label+'-p3-final')
def interaction(run,out,label,kind):
    if kind=='next_track':
        assert 'SHELL_REVEAL ready buttons=4' in run.log.read_text(),'NEXT TRACK, RETRY, TRACK SELECT and MAIN MENU'
        press(run,'Right');capture(out,label+'-focus-retry');press(run,'Left')
        press(run,'Return');run.wait('SHELL_STATE DIFFICULTY');run.wait('SHELL_SCENE showcase');capture(out,label+'-next-track-setup')
        assert 'SHELL_STATE RACE_LOADING' not in run.log.read_text(),'NEXT TRACK must stop at race setup'
        press(run,'Escape');run.wait('SHELL_VIEW TRACK_SELECT track');time.sleep(1.2);capture(out,label+'-back-in-track-select')
    elif kind=='fail_flow':
        text=run.log.read_text();assert 'next_track' not in text
        # Below the podium WHAT'S NEXT has no NEXT TRACK: RETRY, TRACK SELECT, MAIN MENU. Each page revealed once.
        assert 'SHELL_REVEAL ready buttons=3' in text and count(run,'SHELL_REVEAL done')==3,'three buttons, three page reveals'
        press(run,'Down');press(run,'Return');run.wait('SHELL_VIEW TRACK_SELECT track');time.sleep(1.2);capture(out,label+'-track-select-after-fail')
    elif kind=='menu_flow':
        # MAIN MENU is the last button: Up wraps to it from the first.
        press(run,'Up');capture(out,label+'-focus-main-menu');press(run,'Return');run.wait('SHELL_STATE MAIN_MENU');time.sleep(1.2);capture(out,label+'-main-menu')
    elif kind=='world_flow':
        # No next track: CONTINUE leads, and opens the world stage with the world markers.
        text=run.log.read_text();assert 'next_track' not in text
        assert 'SHELL_REVEAL ready buttons=4' in text,'CONTINUE, RETRY, TRACK SELECT, MAIN MENU'
        press(run,'Return');run.wait('SHELL_VIEW TRACK_SELECT world');time.sleep(1.2);capture(out,label+'-continue-world-select')
def session(size,label,out):
    fixture,seed,expect,kind=CASES[label]
    extra=['--config=racing.menu_window='+size,'--config=racing.boot_mode=results','--config=racing.menu_results='+fixture]
    if seed:extra.append('--config=racing.menu_campaign='+seed)
    run=Run('results-%s-%s'%(label,size),'results-shots-%s-%s-%d'%(label,size,os.getpid()),extra)
    menu_probe.run=run
    try:
        reveal_shots(run,out,label)
        text=run.log.read_text()
        found=re.search(r'SHELL_CAMPAIGN track=(\w+) position=(\d+) trophy=(\w+) improved=(\w+) unlocked=(\w+) world_complete=(\w+) world_perfect=(\w+)',text)
        assert found,'campaign line missing: '+text[-1500:]
        got=dict(zip(('track','position','trophy','improved','unlocked','world_complete','world_perfect'),found.groups()))
        for k,v in expect.items():assert got[k]==v,(label,k,got[k],v)
        nodes=[int(l.split()[-1]) for l in text.splitlines() if 'SHELL_NODES RESULTS' in l]
        assert nodes and max(nodes)<=300,'results view node budget: %s'%nodes
        assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,'engine reported an error'
        if kind:interaction(run,out,label,kind)
        print('RESULTS SHOTS',size,label,'max nodes',max(nodes))
    finally:
        run.close()
        for line in run.log.read_text().splitlines():
            if 'SHELL_SAVE_PATH ' in line:
                save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
def skip_guard(size,out):
    """Confirm during the reveal only skips; a second Confirm inside the guard window never reaches a button."""
    extra=['--config=racing.menu_window='+size,'--config=racing.boot_mode=results','--config=racing.menu_results=track=iron_chorus,pos=1,grid=8']
    run=Run('results-skip-%s'%size,'results-skip-%s-%d'%(size,os.getpid()),extra);menu_probe.run=run
    try:
        run.wait('SHELL_STATE RESULTS');time.sleep(.3)
        states=count(run,'SHELL_STATE ')
        press(run,'Return');run.wait('SHELL_REVEAL skip',10)
        # Raw, unacknowledged presses right after the skip: they land inside the 0.3 s guard (the exact gate decision is
        # unit-tested in tests/results_model.lua; this checks the engine path and ordering).
        for name in ('Down','Return'):key(name,1);time.sleep(.03);key(name,0);time.sleep(.03)
        run.wait('SHELL_REVEAL ready',15);time.sleep(.5);capture(out,'skip-final')
        text=run.log.read_text()
        ready=text.index('SHELL_REVEAL ready')
        assert 'SHELL_STATE DIFFICULTY' not in text[:ready] and text[:ready].count('SHELL_STATE ')==states,'a mashed Confirm triggered a menu action before the buttons were ready'
        print('RESULTS SKIP GUARD',size,'blocked inputs:',text[:ready].count('SHELL_REVEAL blocked'))
    finally:
        run.close()
        for line in run.log.read_text().splitlines():
            if 'SHELL_SAVE_PATH ' in line:
                save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
def pad_session(size,out,label,fixture,steps):
    """Real Linux joystick path (uinput Xbox pad): the results reveal uses the same navigation abstraction as every menu."""
    from virtual_gamepad import Gamepad
    pad=Gamepad();run=None
    def press(kind,code,value,binding):
        start=run.log.stat().st_size;pad.event(kind,code,value)
        def ack(prefix):
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if any(prefix in line and '[%s]'%binding in line for line in run.log.read_text()[start:].splitlines()):return
                time.sleep(.01)
            raise RuntimeError('Controller acknowledgement missing: '+prefix+' '+binding)
        try:ack('SHELL_INPUT')
        finally:pad.event(kind,code,0)
        ack('SHELL_RELEASE');time.sleep(.2)
    try:
        extra=['--config=racing.menu_window='+size,'--config=racing.boot_mode=results','--config=racing.menu_results='+fixture]
        run=Run('results-pad-%s-%s'%(label,size),'results-pad-%s-%d'%(label,os.getpid()),extra);menu_probe.run=run
        run.wait('SHELL_STATE RESULTS')
        steps(run,press,pad,out)
        print('RESULTS PAD',size,label,'ok')
    finally:
        pad.close()
        if run:
            run.close()
            for line in run.log.read_text().splitlines():
                if 'SHELL_SAVE_PATH ' in line:
                    save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
def pad_next_track(run,press,pad,out):
    press(1,304,1,'pad_confirm');run.wait('SHELL_REVEAL skip',10)
    # A D-pad press inside the guard is ignored: no focus change before the buttons are ready.
    pad.event(3,16,1);time.sleep(.03);pad.event(3,16,0)
    run.wait('SHELL_REVEAL ready',15)
    text=run.log.read_text();ready=text.index('SHELL_REVEAL ready')
    assert text[:ready].count('SHELL_FOCUS RESULTS')==1,'D-pad moved focus while the reveal blocked input'
    capture(out,'pad-ready')
    # Two more Confirms (each after its page is settled) reach WHAT'S NEXT, where the four buttons live.
    for page in ('performance','next'):
        time.sleep(.4);press(1,304,1,'pad_confirm');run.wait('SHELL_RESULT_PAGE '+page,10);run.wait('SHELL_REVEAL ready',30)
    time.sleep(.4)
    press(3,16,1,'menu_right');run.wait('SHELL_FOCUS RESULTS 2');press(3,17,-1,'menu_up');run.wait('SHELL_FOCUS RESULTS 1')
    press(3,17,-1,'menu_up');run.wait('SHELL_FOCUS RESULTS 4');press(3,16,-1,'menu_left');run.wait('SHELL_FOCUS RESULTS 3')
    press(3,16,1,'menu_right');press(3,17,1,'menu_down');run.wait('SHELL_FOCUS RESULTS 1')
    press(1,304,1,'pad_confirm');run.wait('SHELL_STATE DIFFICULTY');run.wait('SHELL_SCENE showcase')
    assert 'SHELL_STATE RACE_LOADING' not in run.log.read_text(),'NEXT TRACK must stop at race setup'
    press(1,305,1,'pad_back');run.wait('SHELL_VIEW TRACK_SELECT track')
def pad_back(run,press,pad,out):
    press(1,304,1,'pad_confirm');run.wait('SHELL_REVEAL ready',15)
    press(1,305,1,'pad_back');run.wait('SHELL_VIEW TRACK_SELECT track')
def persistence(size,out):
    """Restart persistence in the real engine: commit a result in one process, read the saved profile back in the next."""
    profile='results-persist-%d'%os.getpid();runs=[]
    def boot(label,*extra):
        run=Run('results-persist-%s-%s'%(label,size),profile,['--config=racing.menu_window='+size,*extra]);runs.append(run);menu_probe.run=run;return run
    try:
        # Everything but the finale is already gold; winning Frostfire Run completes and perfects the world.
        first=boot('commit','--config=racing.boot_mode=results','--config=racing.menu_results=track=frostfire_run,pos=1,grid=8','--config=racing.menu_campaign='+ALL_BUT_LAST)
        first.wait('SHELL_STATE RESULTS');first.wait('SHELL_REVEAL ready',30)
        assert 'world_complete=true world_perfect=true' in first.log.read_text(),'the finale must report both world achievements once'
        first.close()
        second=boot('restart','--config=racing.boot_mode=track_select')
        second.wait('SHELL_CAMPAIGN_PROFILE');line=re.search(r'SHELL_CAMPAIGN_PROFILE (.*)',second.log.read_text()).group(1)
        for track in ('iron_chorus','razorline_riot','cathedral_of_ash','machine_reign','frostfire_run'):
            assert '%s=completed:1:gold'%track in line,line
        assert 'world:metal=perfect' in line,line
        second.wait('SHELL_STATE TRACK_SELECT');second.wait('SHELL_SCENE showcase');time.sleep(1.5);capture(out,'persist-world-select-after-restart')
        second.close()
        # A third process replays the gold finale: nothing may be announced again and the save must not change.
        third=boot('replay','--config=racing.boot_mode=results','--config=racing.menu_results=track=frostfire_run,pos=1,grid=8')
        third.wait('SHELL_STATE RESULTS');third.wait('SHELL_REVEAL ready',30)
        text=third.log.read_text()
        assert 'improved=false unlocked=nil world_complete=false world_perfect=false' in text,'a gold replay after a restart must announce nothing: '+text[-600:]
        assert 'world:metal=perfect' in text,'the perfect world stays perfect'
        print('RESULTS PERSIST',size,'ok')
    finally:
        for run in runs:run.close()
        for run in runs:
            for line in run.log.read_text().splitlines():
                if 'SHELL_SAVE_PATH ' in line:
                    save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
def main():
    size=sys.argv[2] if len(sys.argv)>2 else '1280x720'
    only=sys.argv[3].split(',') if len(sys.argv)>3 else [*CASES,'skip','pad','persist']
    out=ROOT/'build/evidence/results'/size;out.mkdir(parents=True,exist_ok=True)
    for label in only:
        if label=='skip':skip_guard(size,out)
        elif label=='persist':persistence(size,out)
        elif label=='pad':
            pad_session(size,out,'next-track','track=iron_chorus,pos=1,grid=8',pad_next_track)
            pad_session(size,out,'back','track=iron_chorus,pos=4,grid=8',pad_back)
        else:session(size,label,out)
    print('RESULTS SHOTS',size,'->',out)
if __name__=='__main__':main()
