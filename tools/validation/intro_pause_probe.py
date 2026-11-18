#!/usr/bin/env python3
"""Race opening, start countdown and Pause: state-transition matrix on the real engine (UI sprint 2, package 11).

Usage (nested X server, see docs/engineering/ui-ux-sprint-2/07-menu-improvements.md Teil G):
    xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/validation/intro_pause_probe.py <engine> <WxH> <keyboard|pad> [case,case,...|all]

One engine runs every case in turn. A case starts at a fresh opening (the first one through the real track select -> difficulty -> loading route,
every later one through Pause -> RETRY -> YES, which is itself a path under test) and ends wherever it ends; `fresh()` brings the race back to an
opening from any state. A case prints `CASE <id> PASS|FAIL <facts>`; the engine log (`racing.menu_probe`, `racing.intro_probe`) is the only evidence,
nothing is mocked. `keyboard` sends XTest keys, `pad` a Linux uinput Xbox pad (the device that starts the race owns the driver slot).
Results go to build/evidence/intro-pause/<RIFF_LABEL>/<size>-<device>/results.json.
"""
import ctypes,json,os,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE,SIZE,DEVICE=sys.argv[1],sys.argv[2],sys.argv[3]
WANT=sys.argv[4].split(',') if len(sys.argv)>4 else ['all']
LABEL=os.environ.get('RIFF_LABEL','run')
OUT=ROOT/'build/evidence/intro-pause'/LABEL/(SIZE+'-'+DEVICE);OUT.mkdir(parents=True,exist_ok=True)
os.environ['RIFF_SHELL_EVIDENCE']=str(OUT)
import menu_probe
from menu_probe import Run
from hud_shots_probe import clean,capture_fast
from pause_probe import focus as pause_focus
pad=__import__('virtual_gamepad').Gamepad() if DEVICE=='pad' else None
# role -> (keyboard key, pad (type,code,binding,value)); the binding word is what the engine log prints in brackets.
KEYS={'confirm':('Return','start'),'start':('Return','start'),'back':('Escape','back'),'down':('Down','brake'),'up':('Up','throttle'),'left':('Left','left'),'right':('Right','right')}
PADS={'confirm':(1,304,'pad_confirm',1),'start':(1,315,'pad_start',1),'back':(1,305,'pad_back',1),'down':(3,17,'menu_down',1),'up':(3,17,'menu_up',-1),'left':(3,16,'menu_left',-1),'right':(3,16,'menu_right',1)}
run=None;results=[];shots=os.environ.get('RIFF_SHOTS')=='1'
def display_ok():
    """A locked or switched-off laptop screen throttles the nested game window to about 1 fps (KWin stops its frame callbacks): every timed
    measurement taken then is invalid. The lock screen is the process `kscreenlocker_g` (comm is cut at 15 characters)."""
    try:on=Path('/sys/class/drm/card1-eDP-1/dpms').read_text().strip()=='On'
    except OSError:on=True
    return on and subprocess.run(['pgrep','-x','kscreenlocker_g'],capture_output=True).returncode!=0
def wait_display(quiet=10):
    """Blocks until the display has been fine for `quiet` seconds (the owner unlocks it; the lock is never suppressed)."""
    good=None
    while True:
        if display_ok():
            good=good or time.monotonic()
            if time.monotonic()-good>=quiet:return
        else:good=None
        time.sleep(2)
def text(since=0):
    with open(run.log,'rb') as handle:
        handle.seek(max(0,since));return handle.read().decode(errors='ignore')
def mark():return run.log.stat().st_size
def send(role,down):
    if pad:
        kind,code,_,value=PADS[role];pad.event(kind,code,value if down else 0)
    else:menu_probe.key(KEYS[role][0],1 if down else 0)
def binding(role):return PADS[role][2] if pad else KEYS[role][1]
def tap(role,hold=0):
    """One acknowledged press: the engine samples input once per frame, so both edges are awaited (a 40 ms press is lost on a slow software frame)."""
    start=mark();b='[%s]'%binding(role)
    def ack(prefix,limit=8):
        deadline=time.monotonic()+limit
        while time.monotonic()<deadline:
            if any(prefix in l and b in l for l in text(start).splitlines()):return time.monotonic()
            if run.process.poll() is not None:raise RuntimeError('engine exited during '+role)
            time.sleep(.005)
        return None
    send(role,1)
    try:seen=ack('SHELL_INPUT')
    finally:
        if hold:time.sleep(hold)
        send(role,0)
    ack('SHELL_RELEASE');time.sleep(.2)
    return seen
def click_at(cx,cy,limit=4):
    """A real pointer click at canvas coordinates (1280 x 720, y up): XTest motion + button in the nested display; returns once the engine reported it."""
    w,h=(int(v) for v in SIZE.split('x'));u=min(w/1280,h/720)
    px,py=int(round(w/2+(cx-640)*u)),int(round(h/2-(cy-360)*u))
    xt,xl,xd=menu_probe.xt,menu_probe.x,menu_probe.display
    xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
    xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
    for _ in range(2):
        xt.XTestFakeMotionEvent(xd,-1,px-12,py+12,0,0);xl.XFlush(xd);time.sleep(.05)
        xt.XTestFakeMotionEvent(xd,-1,px,py,0,0);xl.XFlush(xd);time.sleep(.15)
        start=mark();xt.XTestFakeButtonEvent(xd,1,1,0);xl.XFlush(xd)
        try:seen=wait(r'SHELL_INPUT \w+ hash: \[click\]',start,limit)
        finally:xt.XTestFakeButtonEvent(xd,1,0,0);xl.XFlush(xd)
        if seen:break
    time.sleep(.25);xt.XTestFakeMotionEvent(xd,-1,w-3,h-3,0,0);xl.XFlush(xd)
    return bool(seen)
def burst(role,count,hold=.07,gap=.04):
    """Presses with no acknowledgement (a double-tapping or key-mashing player); some may be lost on a slow frame, the log says how many arrived."""
    for _ in range(count):
        send(role,1);time.sleep(hold);send(role,0);time.sleep(gap)
def states(since):return re.findall(r'SHELL_STATE (\w+)\s',text(since))
def collapse(seq):
    out=[]
    for item in seq:
        if not out or out[-1]!=item:out.append(item)
    return '>'.join(out)
def count(pattern,since):return len(re.findall(pattern,text(since)))
def wait(pattern,since,limit=40):
    deadline=time.monotonic()+limit
    while time.monotonic()<deadline:
        body=text(since)
        if 'ERROR:SCRIPT:' in body or 'ERROR:RESOURCE:' in body or run.process.poll() is not None:raise RuntimeError('engine failure: '+body[-1800:])
        if re.search(pattern,body):return time.monotonic()
        time.sleep(.01)
    return None
def current():
    found=re.findall(r'SHELL_STATE (\w+)\s',text());return found[-1] if found else None
def phase():
    found=re.findall(r'RACE_INTRO phase=(\w+)',text());return found[-1] if found else None
def case(name,passed,**facts):
    row={'case':name,'device':DEVICE,'size':SIZE,'result':'PASS' if passed else 'FAIL','facts':facts};results.append(row)
    print('CASE %s [%s %s] %s %s'%(name,DEVICE,SIZE,row['result'],json.dumps(facts,sort_keys=True)),flush=True)
def route():
    """Real shell route: track select -> RACE SETUP -> difficulty -> loading -> opening (unlock_all keeps the first world open)."""
    run.wait('SHELL_STATE TRACK_SELECT');s=mark()
    tap('confirm');run.wait('SHELL_VIEW TRACK_SELECT track');tap('confirm');run.wait('SHELL_STATE DIFFICULTY');time.sleep(.7)
    tap('down');tap('confirm');run.wait('SHELL_STATE RACE_LOADING');run.wait('RACE_INTRO phase=fly');run.wait('SHELL_STATE RACE_INTRO')
def fresh():
    """Back to a new opening from wherever the last case stopped: wait until the race is live, pause, RETRY, YES."""
    if current()=='RACE_INTRO' and phase() in (None,'fly','grid','rev'):
        pass
    else:
        if current()=='RACE' or phase() in ('countdown','racing'):
            wait('RACE_INTRO phase=racing',0,15);time.sleep(.6)
        if current()!='PAUSE':
            tap('start' if pad else 'back')
            deadline=time.monotonic()+6
            while current()!='PAUSE' and time.monotonic()<deadline:time.sleep(.05)
        assert current()=='PAUSE','Pause did not open for the reset (state %s)'%current()
        pause_focus(run,'retry',lambda name:tap(name.lower()))
        tap('confirm');run.wait('SHELL_CONFIRM retry');time.sleep(.4);tap('right');s=mark();tap('confirm')
        assert wait('RACE_INTRO phase=fly',s,30),'Retry did not open a new opening'
    time.sleep(.6)   # the Confirm that answered YES must not count as a double tap for the skip under test (package 02 guard)
    return mark()
def start_run():
    global run
    extra=('--config=racing.menu_window='+SIZE,'--config=racing.boot_mode=track_select','--config=racing.intro_probe=1','--config=racing.unlock_all=1','--config=racing.input_debug=1')
    run=Run('ip-%s-%s-%d'%(DEVICE,SIZE,os.getpid()),'ip-%s-%d'%(DEVICE,os.getpid()),extra)
    menu_probe.run=run
def go_facts(since):
    return {'countdown':count(r'RACE_INTRO phase=countdown',since),'racing':count(r'RACE_INTRO phase=racing',since),'pause':count(r'SHELL_STATE PAUSE\s',since),
        'states':collapse(states(since))}
# ---------------------------------------------------------------- opening ----
def skip_with(role,wait_phase=None,gap=None):
    def go():
        s=fresh()
        if wait_phase:wait('RACE_INTRO phase='+wait_phase,s,20);time.sleep(.2)
        if gap:time.sleep(gap)
        t0=time.monotonic();tap(role)
        t1=wait(r'RACE_INTRO phase=countdown',s,6);t2=wait(r'RACE_INTRO phase=racing',s,12);time.sleep(1.2)
        f=go_facts(s);f.update(to_countdown=None if not t1 else round(t1-t0,2),to_racing=None if not t2 else round(t2-t0,2),inputs=count(r'SHELL_INPUT',s))
        return f,f['countdown']==1 and f['racing']==1 and f['pause']==0 and f['states'].endswith('RACE')
    return go
def spam_skip(role='confirm'):
    s=fresh();burst(role,8)
    wait(r'RACE_INTRO phase=racing',s,14);time.sleep(1.5)
    f=go_facts(s);f['inputs']=count(r'SHELL_INPUT',s)
    return f,f['countdown']==1 and f['racing']==1 and f['pause']==0 and f['states'].endswith('RACE')
def skip_click():
    s=fresh();t0=time.monotonic();ok=click_at(640,360)
    t1=wait(r'RACE_INTRO phase=countdown',s,4);t2=wait(r'RACE_INTRO phase=racing',s,10);time.sleep(1.0)
    f=go_facts(s);f.update(clicked=ok,to_countdown=None if not t1 else round(t1-t0,2))
    return f,bool(t1) and f['countdown']==1 and f['racing']==1 and f['pause']==0
def held_throttle():
    """Throttle held through the skip and the countdown: it is blocked until released (nothing a player holds is queued up for GO); released and pressed again it drives."""
    if pad:return {'note':'keyboard only (a pad trigger is an axis; the blocking is the input layer\'s, identical)'},True
    s=fresh();send('up',1);time.sleep(.3);tap('confirm')
    wait(r'RACE_INTRO phase=racing',s,10);time.sleep(2.6)
    held=re.findall(r'COOP_TRACE .*? time=([\d.]+) paused=\w+ .*? throttle1=([-\d.]+) .*? speed1=([-\d.]+)',text(s))
    after=[(float(t),float(th),float(sp)) for t,th,sp in held if float(t)>0.4]
    send('up',0);time.sleep(.4);m=mark();send('up',1);time.sleep(2.4)
    again=re.findall(r'COOP_TRACE .*? throttle1=([-\d.]+) .*? speed1=([-\d.]+)',text(m));send('up',0)
    f={'samples_held':len(after),'max_throttle_held':max([a[1] for a in after] or [None]) if after else None,'max_speed_held':max([a[2] for a in after]) if after else None,
        'max_speed_after_press':max([float(a[1]) for a in again] or [0]),'max_throttle_after_press':max([float(a[0]) for a in again] or [0])}
    ok=bool(after) and f['max_throttle_held']==0 and f['max_speed_held']<0.5 and f['max_throttle_after_press']>0.5 and f['max_speed_after_press']>2
    return f,ok
def natural():
    s=fresh();t0=time.monotonic();t1=wait(r'RACE_INTRO phase=countdown',s,25);t2=wait(r'RACE_INTRO phase=racing',s,12);time.sleep(.8)
    f=go_facts(s);f.update(to_countdown=None if not t1 else round(t1-t0,2),seen=count(r'seen=true',s)>0)
    return f,f['countdown']==1 and f['racing']==1 and f['pause']==0
# -------------------------------------------------------------- countdown ----
def skip_to_countdown():
    s=fresh();tap('confirm');t=wait(r'RACE_INTRO phase=countdown',s,6);assert t,'skip did not reach the countdown';return s,t
def countdown_pause(role,resume_role):
    s,t=skip_to_countdown();time.sleep(.5);p0=mark();tp=time.monotonic();tap(role)
    opened=wait(r'SHELL_STATE PAUSE\s',p0,2)
    f={'opened':bool(opened),'after_countdown_start':round(tp-t,2)}
    if not opened:
        wait(r'RACE_INTRO phase=racing',s,8);f.update(go_facts(s));return f,False
    time.sleep(2.0);r0=mark();tr=time.monotonic();tap(resume_role)
    back=wait(r'SHELL_STATE RACE\s',r0,5);go=wait(r'RACE_INTRO phase=racing',s,10);time.sleep(1)
    f.update(go_facts(s));f.update(resume_s=None if not back else round(back-tr,2),active_countdown=None if not go else round((go-t)-2.0-(back-tr if back else 0),2))
    return f,bool(back and go) and f['racing']==1 and f['countdown']==1 and f['states'].endswith('RACE')
def countdown_pause_burst():
    s,t=skip_to_countdown();time.sleep(.3);p0=mark()
    for _ in range(6):tap('start' if pad else 'back',hold=.03)
    wait(r'RACE_INTRO phase=racing',s,15);time.sleep(1.5)
    f=go_facts(s);f['inputs']=count(r'SHELL_INPUT',p0);end=current()
    # an even number of pause toggles ends running; whatever happened, the game must not be stuck in Pause with a live race behind it
    f['end']=end
    return f,f['racing']==1 and f['countdown']==1 and end in ('RACE','PAUSE')
def pause_around_go():
    """Pause and resume as fast as the keys allow while the last second of the countdown runs into GO: one GO, no stuck Pause."""
    s,t=skip_to_countdown();wait(r'HUD_DIGIT 1',s,6);key='start' if pad else 'back'
    burst(key,16,hold=.05,gap=.09);time.sleep(.8)
    for _ in range(3):
        if current()=='PAUSE':tap(key);time.sleep(.7)
    live_at=wait(r'RACE_INTRO phase=racing',s,14);time.sleep(1.2)
    f=go_facts(s);f.update(end=current(),live=bool(live_at),toggles=count(r'SHELL_STATE PAUSE\s',s))
    return f,bool(live_at) and f['racing']==1 and f['countdown']==1 and f['end']=='RACE'
def reconnect_in_countdown():
    """The controller that started the race is unplugged in the countdown and plugged back in: RECONNECT, A claims the slot, the countdown goes on once."""
    global pad
    if not pad:return {'note':'pad only'},True
    s,t=skip_to_countdown();time.sleep(.4);p0=mark()
    pad.close();gone=wait(r'SHELL_STATE RECONNECT',p0,6)
    f={'reconnect_screen':bool(gone)}
    if not gone:return f,False
    time.sleep(.6);pad=__import__('virtual_gamepad').Gamepad();time.sleep(1.0)
    r0=mark();tap('confirm');claimed=wait(r'SHELL_STATE RACE\s',r0,3)
    # the RECONNECT screen asks twice: the first press claims the slot for the new controller, the second one continues (input_router.lua)
    if not claimed:tap('confirm')
    back=wait(r'SHELL_STATE RACE\s',r0,6);live_at=wait(r'RACE_INTRO phase=racing',s,12);time.sleep(1.0)
    f.update(go_facts(s));f.update(returned=bool(back),live=bool(live_at),end=current(),presses=count(r'SHELL_INPUT RECONNECT hash: \[pad_confirm\]',r0))
    return f,bool(back and live_at) and f['racing']==1 and f['countdown']==1 and f['end']=='RACE'
def countdown_inputs_ignored():
    """Confirm taps during the countdown: no pause, no second start, GO once."""
    s,t=skip_to_countdown();burst('confirm',6,gap=.15)
    if not pad:burst('start',2,gap=.15)        # on a pad Start is the pause key of the countdown (C2); on the keyboard Start is Enter, the same Confirm
    wait(r'RACE_INTRO phase=racing',s,10);time.sleep(1.2)
    f=go_facts(s);return f,f['racing']==1 and f['pause']==0 and f['states'].endswith('RACE')
# ----------------------------------------------------------------- pause ----
def live():
    s,t=skip_to_countdown();wait(r'RACE_INTRO phase=racing',s,10);time.sleep(.8);return s
def pause_resume(open_role,resume_how):
    live();p0=mark();to=time.monotonic();tap(open_role);opened=wait(r'SHELL_STATE PAUSE\s',p0,4)
    f={'opened':bool(opened),'open_s':None if not opened else round(opened-to,2)}
    if not opened:return f,False
    wait(r'SHELL_FOCUS PAUSE \d',p0,3);first=re.findall(r'SHELL_FOCUS PAUSE (\d+)',text(p0));f['first_focus']=first[0] if first else None
    r0=mark();tr=time.monotonic()
    if resume_how=='primary':tap('confirm')        # the first row is RESUME
    else:tap(resume_how)
    back=wait(r'SHELL_STATE RACE\s',r0,5);time.sleep(.4)
    f.update(resume_s=None if not back else round(back-tr,2),inputs=count(r'SHELL_INPUT',r0),states=collapse(states(p0)))
    return f,bool(back) and f['first_focus']=='1' and states(p0)[-1]=='RACE'
def pause_toggle_burst():
    live();p0=mark();n=0
    for _ in range(10):
        tap('start' if pad else 'back',hold=.02);n+=1
    time.sleep(1.2);seq=states(p0);end=seq[-1] if seq else 'RACE'
    alternating=all(a!=b for a,b in zip(seq,seq[1:]))
    return {'toggles':n,'states':'>'.join(seq),'end':end,'alternates':alternating,'pause_ui_ok':end in ('RACE','PAUSE')},alternating and end in ('RACE','PAUSE')
def dialog_cancel(command,how):
    live();p0=mark();tap('start' if pad else 'back');wait(r'SHELL_STATE PAUSE\s',p0,4);time.sleep(.5)
    pause_focus(run,command,lambda name:tap(name.lower()))
    tap('confirm');opened=wait(r'SHELL_CONFIRM '+command,p0,4);d0=mark()
    f={'dialog':bool(opened),'default_focus':(re.findall(r'SHELL_FOCUS PAUSE (\d+)',text(d0)) or ['?'])[0]}
    if how=='no':tap('confirm')
    else:tap(how)
    closed=wait(r'SHELL_CONFIRM none',d0,4);time.sleep(.5)
    row=re.findall(r'SHELL_FOCUS PAUSE (\d+)',text(d0));f.update(closed=bool(closed),focus_after=row[-1] if row else None,paused=current()=='PAUSE')
    # not stuck: one more cancel/resume gesture returns to the race
    r0=mark();tap('start' if pad else 'back');back=wait(r'SHELL_STATE RACE\s',r0,5);f['resumes']=bool(back)
    return f,bool(opened and closed and back and f['paused'])
def retry_yes_double():
    """RETRY -> YES, then a second Confirm 0.12 s later: the new opening must not be skipped by it."""
    live();p0=mark();tap('start' if pad else 'back');wait(r'SHELL_STATE PAUSE\s',p0,4);time.sleep(.5)
    pause_focus(run,'retry',lambda name:tap(name.lower()));tap('confirm');wait(r'SHELL_CONFIRM retry',p0,4);tap('right')
    s=mark();send('confirm',1);time.sleep(.05);send('confirm',0);time.sleep(.12);send('confirm',1);time.sleep(.05);send('confirm',0)
    intro=wait(r'RACE_INTRO phase=fly',s,30);time.sleep(1.5)
    f=go_facts(s);f['intro_survived']=count(r'RACE_INTRO phase=countdown',s)==0;f['state']=current()
    return f,bool(intro) and f['intro_survived'] and f['state']=='RACE_INTRO'
def pause_click_resume():
    live();p0=mark();tap('start' if pad else 'back');wait(r'SHELL_STATE PAUSE\s',p0,4);time.sleep(.7)
    r0=mark();t=time.monotonic();clicked=click_at(70+220,488);back=wait(r'SHELL_STATE RACE\s',r0,5)
    return {'clicked':clicked,'resume_s':None if not back else round(back-t,2),'states':collapse(states(p0))},bool(back)
def exit_yes():
    live();p0=mark();tap('start' if pad else 'back');wait(r'SHELL_STATE PAUSE\s',p0,4);time.sleep(.5)
    pause_focus(run,'main_menu',lambda name:tap(name.lower()));tap('confirm');wait(r'SHELL_CONFIRM main_menu',p0,4);tap('right');tap('confirm')
    ok=wait(r'SHELL_STATE MAIN_MENU',p0,10);time.sleep(.8);t=text(p0)
    return {'main_menu':bool(ok),'errors':'ERROR:' in t},bool(ok) and 'ERROR:SCRIPT:' not in t
CASES=[
    ('I1-skip-confirm',skip_with('confirm')),
    ('I2-skip-back',skip_with('back')),
    ('I3-skip-start',skip_with('start')),
    ('I4-skip-at-grid',skip_with('confirm','grid')),
    ('I5-skip-at-rev',skip_with('back','rev')),
    ('I6-skip-spam-confirm',spam_skip),
    ('I6b-skip-spam-back',lambda:spam_skip('back')),
    ('I7-natural-end',natural),
    ('I8-held-throttle',held_throttle),
    ('I9-skip-click',skip_click),
    ('C1-pause-in-countdown-back',lambda:countdown_pause('back','back') if not pad else ({'note':'pad: B is not a pause key in the race (Start is, C2)'},True)),
    ('C2-pause-in-countdown-start',lambda:countdown_pause('start','start') if pad else ({'note':'keyboard: Enter is Confirm, swallowed in the countdown (C4); the keyboard pauses with Esc (C1)'},True)),
    ('C3-pause-burst-countdown',countdown_pause_burst),
    ('C4-confirm-ignored-in-countdown',countdown_inputs_ignored),
    ('C5-pause-around-go',pause_around_go),
    ('C6-pad-reconnect-in-countdown',reconnect_in_countdown),
    ('P1-pause-start-resume-primary',lambda:pause_resume('start' if pad else 'back','primary')),
    ('P2-pause-resume-back',lambda:pause_resume('start' if pad else 'back','back')),
    ('P2b-pause-resume-start',lambda:pause_resume('start' if pad else 'back','start')),
    ('P2c-pause-click-resume',lambda:pause_click_resume() if not pad else ({'note':'pad: the pause belongs to the controller that opened it, a pointer cannot act in it (input_router pause owner)'},True)),
    ('P3-toggle-burst',pause_toggle_burst),
    ('P4-retry-cancel-back',lambda:dialog_cancel('retry','back')),
    ('P5-retry-cancel-no',lambda:dialog_cancel('retry','no')),
    ('P6-exit-cancel-back',lambda:dialog_cancel('main_menu','back')),
    ('P7-retry-double-confirm',retry_yes_double),
    ('P8-exit-yes',exit_yes),
]
def main():
    try:
        start_run();route()
        for name,fn in CASES:
            if WANT!=['all'] and not any(name.startswith(w) for w in WANT):continue
            for attempt in range(3):
                wait_display()
                try:
                    facts,ok=fn();error=None
                except Exception as exc:
                    facts,ok,error={},False,str(exc)[:300]
                    if run.process.poll() is not None:break
                if display_ok():break
                print('NOTE %s: the screen locked during the case, its timings are invalid; repeating (%d)'%(name,attempt+1),flush=True)
            if error:facts=dict(facts,error=error)
            case(name,ok,**facts)
            if run.process.poll() is not None:break
        (OUT/'results.json').write_text(json.dumps(results,indent=2)+'\n')
        body=run.log.read_text();print('ENGINE ERRORS',body.count('ERROR:SCRIPT:'),body.count('ERROR:RESOURCE:'),flush=True)
        bad=[r['case'] for r in results if r['result']!='PASS']
        if body.count('ERROR:SCRIPT:') or body.count('ERROR:RESOURCE:'):bad.append('engine errors')
    finally:
        if run:
            run.close();clean(run)
        if pad:pad.close()
    print('INTRO PAUSE %s [%s %s]: %d cases%s'%('PASS' if not bad else 'FAIL',DEVICE,SIZE,len(results),'' if not bad else ', failing: '+', '.join(bad)),flush=True)
    sys.exit(0 if not bad else 1)

if __name__=='__main__':main()
