#!/usr/bin/env python3
"""Results screenshots and interaction checks: ./tools/defold results-shots [--sizes 1280x720] [--cases gold,fail12,skip,pad,persist,save_failure].

Each case boots straight into RESULTS (racing.boot_mode=results): a synthetic race is committed through the real
complete.commit / campaign rules (racing.menu_results, earlier progress from racing.menu_campaign), so no race is run.
Optional details cycle PODIUM -> RESULTS -> PERFORMANCE -> WHAT'S NEXT -> PODIUM (the podium_* cases open the finale directly); shots cover reveal stages and final presentation.
Interaction cases drive native input: same-track setup directly from page 1, NEXT TRACK to setup, TRACK SELECT to the
track stage, MAIN MENU, gamepad navigation, persistence and a visible save-failure notice.
Output: build/evidence/results/<size>/. Screenshots are inspected by eye;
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
def choose(run,command):
    actions=re.findall(r'SHELL_RESULT_ACTIONS (.+)',run.log.read_text())[-1].split('|')
    focus=int(re.findall(r'SHELL_FOCUS RESULTS (\d+)',run.log.read_text())[-1])-1
    for _ in range((actions.index(command)-focus)%len(actions)):press(run,'Right')

def next_page(run,page):
    choose(run,'results_next');press(run,'Return');run.wait('SHELL_RESULT_PAGE '+page,10)
def reveal_shots(run,out,label):
    run.wait('SHELL_STATE RESULTS');t0=time.monotonic()
    for stage,at in (('t1',.45),('t2',1.0),('t3',1.6)):
        time.sleep(max(0,at-(time.monotonic()-t0)));capture(out,'%s-p1-%s'%(label,stage))
    run.wait('SHELL_REVEAL ready',30);time.sleep(.5);capture(out,label+'-p1-final')
    next_page(run,'performance');time.sleep(.8);capture(out,label+'-p2-t1')
    run.wait('SHELL_REVEAL ready',30);time.sleep(.5);capture(out,label+'-p2-final')
    next_page(run,'next');run.wait('SHELL_REVEAL ready',30);time.sleep(.5);capture(out,label+'-p3-final')
PODIUM_CASES={
    'podium_gold':'track=iron_chorus,pos=1,grid=12,page=podium',
    'podium_bronze':'track=iron_chorus,pos=3,grid=10,page=podium',
    'podium_loss':'track=iron_chorus,pos=7,grid=12,difficulty=legendary_set,page=podium',
    'podium_small':'track=iron_chorus,pos=2,grid=5,difficulty=warm_up,page=podium',
}
def podium_session(size,label,out):
    """Quick Race finale: the podium opens first, shows the real top three, offers every exit and replays on revisit."""
    extra=['--config=racing.menu_window='+size,'--config=racing.boot_mode=results','--config=racing.menu_results='+PODIUM_CASES[label]]
    run=Run('results-%s-%s'%(label,size),'results-shots-%s-%s-%d'%(label,size,os.getpid()),extra);menu_probe.run=run
    try:
        run.wait('SHELL_RESULT_PAGE podium');t0=time.monotonic()
        for stage,at in (('t1',.45),('t2',.95),('t3',1.5)):
            time.sleep(max(0,at-(time.monotonic()-t0)));capture(out,'%s-%s'%(label,stage))
        run.wait('SHELL_REVEAL ready',30);time.sleep(.6);capture(out,label+'-final')
        actions=re.findall(r'SHELL_RESULT_ACTIONS (.+)',run.log.read_text())[-1].split('|')
        assert actions[0]=='retry' and 'results_next' in actions and 'main_menu' in actions,'podium page keeps every exit: '+str(actions)
        next_page(run,'results');run.wait('SHELL_REVEAL ready',30);time.sleep(.4);capture(out,label+'-results')
        for page in ('performance','next','podium'):
            next_page(run,page);run.wait('SHELL_REVEAL ready',30)
        time.sleep(.5);capture(out,label+'-replayed')
        text=run.log.read_text()
        nodes=[int(l.split()[-1]) for l in text.splitlines() if 'SHELL_NODES RESULTS' in l]
        assert nodes and max(nodes)<=1000,'podium view node budget: %s'%nodes
        assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,'engine reported an error'
        print('RESULTS PODIUM',size,label,'max nodes',max(nodes))
    finally:
        run.close()
        for line in run.log.read_text().splitlines():
            if 'SHELL_SAVE_PATH ' in line:
                save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
def interaction(run,out,label,kind):
    if kind=='next_track':
        choose(run,'next_track');press(run,'Return');run.wait('SHELL_STATE DIFFICULTY');run.wait('SHELL_SCENE showcase');capture(out,label+'-next-track-setup')
        assert 'SHELL_STATE RACE_LOADING' not in run.log.read_text(),'NEXT TRACK must stop at race setup'
        press(run,'Escape');run.wait('SHELL_VIEW TRACK_SELECT track');capture(out,label+'-back-in-track-select')
    elif kind=='fail_flow':
        actions=re.findall(r'SHELL_RESULT_ACTIONS (.+)',run.log.read_text())[-1]
        assert 'next_track' not in actions,'a locked next track is never offered'
        choose(run,'results_tracks');press(run,'Return');run.wait('SHELL_VIEW TRACK_SELECT track');capture(out,label+'-track-select-after-fail')
    elif kind=='menu_flow':
        choose(run,'main_menu');press(run,'Return');run.wait('SHELL_STATE MAIN_MENU');capture(out,label+'-main-menu')
    elif kind=='world_flow':
        choose(run,'results_world');press(run,'Return');run.wait('SHELL_VIEW TRACK_SELECT world');capture(out,label+'-continue-world-select')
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
        assert nodes and max(nodes)<=1000,'results view node budget: %s'%nodes
        assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,'engine reported an error'
        if kind:interaction(run,out,label,kind)
        print('RESULTS SHOTS',size,label,'max nodes',max(nodes))
    finally:
        run.close()
        for line in run.log.read_text().splitlines():
            if 'SHELL_SAVE_PATH ' in line:
                save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
def skip_guard(size,out):
    """After the short entry guard, same-track setup is reachable without any detail page."""
    extra=['--config=racing.menu_window='+size,'--config=racing.boot_mode=results','--config=racing.menu_results=track=iron_chorus,pos=1,grid=12']
    run=Run('results-direct-setup-'+size,'results-direct-setup-'+str(os.getpid()),extra);menu_probe.run=run
    try:
        run.wait('SHELL_REVEAL ready');capture(out,'direct-actions')
        press(run,'Right');press(run,'Return');run.wait('SHELL_STATE DIFFICULTY')
        text=run.log.read_text()
        assert 'SHELL_RESULT_PAGE performance' not in text and 'SHELL_RESULT_PAGE next' not in text,'same-track setup must not require detail pages'
        print('RESULTS DIRECT SETUP',size,'ok')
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
    run.wait('SHELL_REVEAL ready',15)
    for _ in range(3):press(3,16,1,'menu_right')
    press(1,304,1,'pad_confirm');run.wait('SHELL_STATE DIFFICULTY');run.wait('SHELL_SCENE showcase')
    assert 'SHELL_STATE RACE_LOADING' not in run.log.read_text(),'NEXT TRACK must stop at setup'
    press(1,305,1,'pad_back');run.wait('SHELL_VIEW TRACK_SELECT track')
def pad_back(run,press,pad,out):
    run.wait('SHELL_REVEAL ready',15)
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
def save_failure(size,out):
    """A protected/unwritable isolated profile must still show its pending-save notice on solo page one."""
    profile='results-save-failure-'+str(os.getpid());runs=[];save=None
    try:
        seed=Run('results-save-path-'+size,profile,['--config=racing.boot_mode=track_select']);runs.append(seed)
        seed.wait('SHELL_SAVE_PATH ');seed.wait('SHELL_STATE TRACK_SELECT')
        save=Path(re.search(r'SHELL_SAVE_PATH (.+)',seed.log.read_text()).group(1));seed.close()
        save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True);save.mkdir()
        run=Run('results-save-failure-'+size,profile,['--config=racing.boot_mode=results','--config=racing.menu_window='+size,
            '--config=racing.menu_results=track=iron_chorus,pos=1,grid=12']);runs.append(run)
        run.wait('SHELL_RESULT_SAVE_PENDING');run.wait('SHELL_REVEAL ready');capture(out,'save-pending')
        assert 'SAVE PROTECTED:' in run.log.read_text(),'fixture did not exercise a protected save'
        print('RESULTS SAVE FAILURE',size,'visible notice',flush=True)
    finally:
        for run in runs:run.close()
        if save:
            if save.is_dir():save.rmdir()
            else:save.unlink(missing_ok=True)
            Path(str(save)+'.backup').unlink(missing_ok=True)
def main():
    size=sys.argv[2] if len(sys.argv)>2 else '1280x720'
    only=sys.argv[3].split(',') if len(sys.argv)>3 else [*CASES,*PODIUM_CASES,'skip','pad','persist','save_failure']
    out=ROOT/'build/evidence/results'/size;out.mkdir(parents=True,exist_ok=True)
    for label in only:
        if label=='save_failure':save_failure(size,out)
        elif label=='skip':skip_guard(size,out)
        elif label=='persist':persistence(size,out)
        elif label=='pad':
            pad_session(size,out,'next-track','track=iron_chorus,pos=1,grid=8',pad_next_track)
            pad_session(size,out,'back','track=iron_chorus,pos=4,grid=8',pad_back)
        elif label in PODIUM_CASES:podium_session(size,label,out)
        else:session(size,label,out)
    print('RESULTS SHOTS',size,'->',out)
if __name__=='__main__':main()
