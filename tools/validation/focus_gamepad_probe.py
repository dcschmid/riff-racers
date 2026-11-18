#!/usr/bin/env python3
"""Controller-first focus probe (UI sprint 2, package 02): the pilot main menu and the pilot Pause dialog, driven only by a virtual Linux
Xbox pad (real joystick driver, no game mocks) plus a few keyboard keys for the device-switch case.

    ./tools/defold focus-gamepad-smoke            exit code 1 when any case fails
    RIFF_FOCUS_STRICT=0 ...                       record every case, never fail (used to measure a build before the change)
    RIFF_FOCUS_SIZE=1280x800 ...                  window size (default: the project's own); the Xvfb screen must be at least this large

Every case prints PASS/FAIL with the observed values and the table is written to build/evidence/focus/focus-gamepad-results.json.
The main-menu cases come first (fast), then one Quick Race is started to reach the Pause dialog.
"""
import json,os,re,sys,time
from pathlib import Path
from virtual_gamepad import Gamepad
import menu_probe
from menu_probe import Run,shot,key as xkey,x as xlib,xt,display as xdisplay
import ctypes

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(os.environ.get('RIFF_FOCUS_EVIDENCE',str(ROOT/'build/evidence/focus')));OUT.mkdir(parents=True,exist_ok=True)
STRICT=os.environ.get('RIFF_FOCUS_STRICT','1')!='0'
pad=None;run=None;results=[]

def check(case,description,ok,detail=''):
    """ok=None records the case as N/A (the build under test does not print the diagnostic the case needs)."""
    status='N/A' if ok is None else 'PASS' if ok else 'FAIL'
    results.append({'case':case,'description':description,'status':status,'detail':detail})
    print('%-5s %-4s %s %s'%(status,case,description,('['+str(detail)+']') if detail!='' else ''),flush=True)
    return ok

# --- input helpers --------------------------------------------------------------------------------------------------------------------------
def acked(prefix,binding,start,timeout=8):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if any(prefix in line and '[%s]'%binding in line for line in run.log.read_text()[start:].splitlines()):return True
        time.sleep(.01)
    raise RuntimeError('Controller acknowledgement missing: '+prefix+' '+binding)
def press(kind,code,value,binding):
    start=run.log.stat().st_size;pad.event(kind,code,value)
    try:acked('SHELL_INPUT',binding,start)
    finally:pad.event(kind,code,0)
    acked('SHELL_RELEASE',binding,start);time.sleep(.25)
def button(code,binding):press(1,code,1,binding)
A,B,START=(304,'pad_confirm'),(305,'pad_back'),(315,'pad_start')
def pad_down():press(3,17,1,'menu_down')
def pad_up():press(3,17,-1,'menu_up')
def pad_right():press(3,16,1,'menu_right')
def taps(code,binding,gaps):
    """Rapid taps as the engine sees them: every press is held until the engine reports it (a press shorter than one frame can be missed
    by the software rasteriser's slow frames, which would make the case meaningless) and its release is awaited too; then gaps[i] seconds
    pass before the next press starts."""
    for i in range(len(gaps)+1):
        start=run.log.stat().st_size;pad.event(1,code,1)
        try:acked('SHELL_INPUT',binding,start,timeout=5)
        finally:pad.event(1,code,0)
        # The engine reads the joystick state once per frame: a release and the next press inside one slow frame would merge into one long press
        # and the second tap would never arrive. So the release is awaited as well; the gap then starts from the engine-seen release.
        acked('SHELL_RELEASE',binding,start,timeout=5)
        if i<len(gaps):time.sleep(gaps[i])
xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
def double_click(px,py,gap=.08):
    """Two left clicks at a window pixel (Xvfb: the game window sits at 0,0). Like taps(): each press is held until the engine reports it and its
    release is awaited, because the engine reads the mouse button state once per frame; `gap` seconds pass between the two clicks."""
    xt.XTestFakeMotionEvent(xdisplay,0,px,py,0);xlib.XFlush(xdisplay);time.sleep(.3)
    for i in range(2):
        start=run.log.stat().st_size
        xt.XTestFakeButtonEvent(xdisplay,1,1,0);xlib.XFlush(xdisplay)
        try:acked('SHELL_INPUT','click',start,timeout=5)
        finally:xt.XTestFakeButtonEvent(xdisplay,1,0,0);xlib.XFlush(xdisplay)
        acked('SHELL_RELEASE','click',start,timeout=5)
        if i==0:time.sleep(gap)
def kbd(name,binding):
    start=run.log.stat().st_size;xkey(name,1)
    try:acked('SHELL_INPUT',binding,start)
    finally:xkey(name,0)
    acked('SHELL_RELEASE',binding,start);time.sleep(.25)

# --- log helpers ----------------------------------------------------------------------------------------------------------------------------
def text():return run.log.read_text()
def since_state(screen):
    t=text();i=t.rfind('SHELL_STATE '+screen+'\n')
    return t[i:] if i>=0 else ''
def focus_now(screen):
    found=re.findall(r'SHELL_FOCUS %s (\d+)'%screen,since_state(screen))
    return int(found[-1]) if found else None
def focus_events(screen,start):
    return [int(v) for v in re.findall(r'SHELL_FOCUS %s (\d+)'%screen,text()[start:])]
def count(marker,start=0):return text()[start:].count(marker)
def main_actions():
    found=re.findall(r'SHELL_MAIN_ACTIONS ([^\r\n]+)',since_state('MAIN_MENU'))
    return found[-1].split('|') if found else []
def wait_main_menu(new=True):
    """new=True waits for the next main-menu visit; new=False only for the current visit's action list and focus."""
    if new:run.wait('SHELL_STATE MAIN_MENU')
    deadline=time.monotonic()+10
    while time.monotonic()<deadline:
        if main_actions() and focus_now('MAIN_MENU'):return
        time.sleep(.02)
    raise RuntimeError('Main menu did not report its actions and focus')
def go_to_row(command,mover=None):
    """Focus a main-menu row by D-pad only (the shortest way down, wrapping); mover: another way to step down (the keyboard)."""
    mover=mover or pad_down
    wait_main_menu(False);actions=main_actions();target=actions.index(command)+1
    for _ in range(len(actions)+1):
        current=focus_now('MAIN_MENU')
        if current==target:return
        mover()
    raise RuntimeError('Row not reached: '+command)
def pause_actions():
    found=re.findall(r'SHELL_PAUSE_ACTIONS ([^\r\n]+)',since_state('PAUSE'))
    return found[-1].split('|') if found else []
def go_to_pause_row(command):
    deadline=time.monotonic()+25
    while time.monotonic()<deadline:
        if pause_actions() and focus_now('PAUSE'):break
        time.sleep(.02)
    target=pause_actions().index(command)+1
    while focus_now('PAUSE')!=target:
        (pad_down if focus_now('PAUSE')<target else pad_up)()

def seen_gap(t):
    """The interval the engine measured between the last two Confirms in log text `t` (SHELL_CONFIRM_GAP, probe builds only); None without the line."""
    gaps=[float(g) for g in re.findall(r'SHELL_CONFIRM_GAP (-?[\d.]+) ',t)]
    return gaps[-1] if gaps else None
def applies(gap):
    """A double-tap case applies when the engine saw the two taps closer than the 0.4 s window; on a slow software-rendered window the frames
    inflate the gap past it, and a tap that late is a deliberate one by definition. A build without the line is always judged."""
    return gap is None or gap<.4
def last_state():
    found=re.findall(r'SHELL_STATE (\w+)',text())
    return found[-1] if found else None
def recover_to_main():
    """Back out of whatever a stray tap started until the main menu is the current screen again: B on menus and the race loading screen,
    B skips a race intro, a live race is paused and left through MAIN MENU / YES."""
    for _ in range(14):
        st=last_state()
        if st=='MAIN_MENU':break
        if st=='RACE_INTRO':button(*B);time.sleep(1.0)
        elif st=='RACE':
            time.sleep(7.0)                                   # the countdown must be over before Start pauses
            button(*START);time.sleep(1.5)
        elif st=='PAUSE':
            go_to_pause_row('main_menu');button(*A);time.sleep(.6);pad_right();button(*A);time.sleep(2.5)
        else:button(*B);time.sleep(1.5)
    deadline=time.monotonic()+15
    while last_state()!='MAIN_MENU' and time.monotonic()<deadline:time.sleep(.1)
    time.sleep(1.0);wait_main_menu(False)
def reach_pause(by_keyboard=False):
    """Main menu -> Quick Race -> live race -> Pause (the proven chain of menu-gamepad-smoke). The device that starts the race owns the driver slot
    and the device that pauses drives the Pause screens (input_router.lua), so by_keyboard=True runs the whole chain on the keyboard: then the
    keyboard and the mouse are in charge of Pause."""
    confirm=(lambda:kbd('Return','start')) if by_keyboard else (lambda:button(*A))
    down=(lambda:kbd('Down','brake')) if by_keyboard else pad_down
    go_to_row('play',down);confirm();run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_VIEW TRACK_SELECT track')
    down();confirm();run.wait('SHELL_VIEW TRACK_SELECT world');time.sleep(.6)      # three quick Confirms within 0.6 s of the screen's entry would be a double tap
    confirm();run.wait('SHELL_VIEW TRACK_SELECT track');time.sleep(.6)      # the world stage leaves through a short guarded animation: wait for the track stage
    confirm();run.wait('SHELL_STATE DIFFICULTY');time.sleep(.6)      # the difficulty screen drops a Confirm that is a double tap within 0.6 s of its entry
    confirm();run.wait('SHELL_STATE RACE_INTRO');confirm();run.wait('SHELL_STATE RACE')
    run.wait('SHELL_RACE_PHASE racing',30)
    if by_keyboard:kbd('Escape','back')
    else:button(*START)
    run.wait('SHELL_STATE PAUSE');time.sleep(.6)

def main():
    global pad,run
    profile='focus-probe-'+str(os.getpid());pad=Gamepad()
    try:
        size=os.environ.get('RIFF_FOCUS_SIZE')     # WxH: the game window (the Xvfb screen is started with the same size by the caller)
        run=Run('focus-gamepad',profile,('--config=racing.menu_window='+size,) if size else ())
        # ---- M1 reach the pilot menu with the controller alone: B skips the intro, any controller button leaves the title
        run.wait('SHELL_STATE INTRO');button(*B);run.wait('SHELL_STATE TITLE');button(*A);wait_main_menu()
        actions=main_actions()
        check('M1','main menu reached with the controller alone',len(actions)>=7 and actions[-1]=='quit',actions)
        check('M2','a fresh visit focuses the first row',focus_now('MAIN_MENU')==1,focus_now('MAIN_MENU'))

        # ---- M3 focus returns to the row that was left, not the first row (the audit's "focus jumps back to the first entry")
        go_to_row('settings');want=focus_now('MAIN_MENU')
        button(*A);run.wait('SHELL_STATE SETTINGS');time.sleep(.5)
        button(*B);wait_main_menu()
        time.sleep(.8);shot('main-menu-after-settings')
        check('M3','B out of Settings returns focus to the SETTINGS row',focus_now('MAIN_MENU')==want,'wanted %s, got %s'%(want,focus_now('MAIN_MENU')))

        # ---- M4 leaving to the title by B and coming back is a fresh visit: first row again (the stored row must not leak)
        button(*B);run.wait('SHELL_STATE TITLE');time.sleep(2.0);button(*A);wait_main_menu()
        check('M4','a visit through the title starts on the first row again',focus_now('MAIN_MENU')==1,focus_now('MAIN_MENU'))

        # ---- M5 a double tap on a row opens its screen once (60 ms between the taps)
        go_to_row('credits');want=focus_now('MAIN_MENU');mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.06]);time.sleep(2.5)
        t=text()[mark:]
        check('M5','double tap (60 ms) on CREDITS opens it exactly once',t.count('SHELL_STATE CREDITS')==1 and t.count('SHELL_STATE ')==1,
              re.findall(r'SHELL_STATE \w+',t))
        button(*B);wait_main_menu()
        check('M5b','back from Credits returns to the CREDITS row',focus_now('MAIN_MENU')==want,'wanted %s, got %s'%(want,focus_now('MAIN_MENU')))

        # ---- M10 a double tap that crosses a screen change: A on the title, A again 300 ms later, when the main menu has just appeared.
        # The second tap must not choose the first row of a menu the player has not seen yet.
        button(*B);run.wait('SHELL_STATE TITLE');time.sleep(2.2)
        mark=run.log.stat().st_size;first=time.monotonic()
        taps(304,'pad_confirm',[.3])
        run.wait('SHELL_STATE MAIN_MENU');entered=time.monotonic()-first;time.sleep(2.5)
        t=text()[mark:];states=re.findall(r'SHELL_STATE (\w+)',t)
        # The engine prints the interval between the two Confirms it saw (SHELL_CONFIRM_GAP, probe builds only). On a slow software-rendered
        # window the frames inflate the 300 ms gap past the 0.4 s double-tap window; then the second tap is a deliberate one by definition and the
        # case does not apply. A build without the line (the unchanged baseline) is judged by the states alone.
        gap=seen_gap(t)
        check('M10','double tap (300 ms) across title -> main menu: the second tap chooses nothing',(states==['MAIN_MENU']) if applies(gap) else None,
              {'states':states,'main_menu_after_first_tap_s':round(entered,2),'seen_gap_s':gap,'applies':applies(gap)})
        if states!=['MAIN_MENU']:          # the unwanted choice opened another screen: come back (B) so the later cases run on the menu
            for _ in states[1:]:button(*B);time.sleep(1.2)      # one B per screen the stray tap opened
            run.wait('SHELL_STATE MAIN_MENU')

        # ---- M6 a held direction repeats at the set rate and stops with the release
        wait_main_menu(False);time.sleep(.6);n=len(main_actions());mark=run.log.stat().st_size
        pad.event(3,17,1);time.sleep(1.0);pad.event(3,17,0);time.sleep(.6)
        events=focus_events('MAIN_MENU',mark)
        check('M6','D-pad held 1.0 s: first step at once, repeats after 0.32 s then every 0.1 s, none after the release',4<=len(events)<=9,
              {'steps':len(events)})
        time.sleep(.3);after=focus_events('MAIN_MENU',mark)
        check('M6b','no step after the release',len(after)==len(events),{'before':len(events),'after':len(after)})

        # ---- M7 rollover: D-pad down held, stick pushed up on top (two directions at once). Only the newest repeats.
        wait_main_menu(False);time.sleep(.4);mark=run.log.stat().st_size
        pad.event(3,17,1);time.sleep(.15);pad.event(3,1,-32768);time.sleep(1.1)
        pad.event(3,1,0);pad.event(3,17,0);time.sleep(.5)
        events=focus_events('MAIN_MENU',mark)
        steps=[(b-a)%n for a,b in zip(events,events[1:])]      # 1 = down, n-1 = up; events[0] is the D-pad's step down
        # The stick press steps up at once and takes over the repeat: every later step is "up", never a down in between.
        check('M7','D-pad down + stick up held together: after the stick press only the newest direction repeats',
              len(steps)>=4 and all(s==n-1 for s in steps),{'steps':steps,'rows':n})

        # ---- M8 controller connection change: unplug, replug, navigation still works and keeps its focus
        wait_main_menu(False);before=focus_now('MAIN_MENU')
        pad.close();time.sleep(1.0);alive=run.process.poll() is None
        check('M8','unplugging the controller in the menu does not end the game',alive)
        pad=Gamepad();time.sleep(1.0)
        mark=run.log.stat().st_size;pad_down()
        events=focus_events('MAIN_MENU',mark)
        check('M8b','after replugging, the first D-pad press moves focus by one row',len(events)==1 and events[0]==before%n+1,
              {'before':before,'events':events})

        # ---- M9 switching between keyboard and controller in the same menu: each device moves focus, nothing doubles
        mark=run.log.stat().st_size;start_focus=focus_now('MAIN_MENU')
        kbd('Down','brake');time.sleep(.6);shot('hints-after-keyboard');pad_down();time.sleep(.6);shot('hints-after-controller');kbd('Up','throttle');pad_up()
        events=focus_events('MAIN_MENU',mark)
        check('M9','keyboard down, pad down, keyboard up, pad up: four single steps, back where it started',
              len(events)==4 and events[-1]==start_focus,{'start':start_focus,'events':events})

        # ---- T1 a double tap on QUICK RACE: the second tap lands on the track screen that has just appeared (its first row is RACE SETUP)
        go_to_row('play');mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.3]);time.sleep(3.5)
        t=text()[mark:];states=re.findall(r'SHELL_STATE (\w+)',t);gap=seen_gap(t)
        check('T1','double tap (300 ms) on QUICK RACE: the second tap does not choose RACE SETUP on the track screen',(states==['TRACK_SELECT']) if applies(gap) else None,
              {'states':states,'seen_gap_s':gap})
        recover_to_main()
        # ---- T2 a double tap on RACE SETUP: the second tap lands on the difficulty screen (a tier is pre-focused, Confirm there starts the race)
        go_to_row('play');button(*A);run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_VIEW TRACK_SELECT track');time.sleep(1.2);mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.3]);time.sleep(3.5)
        t=text()[mark:];states=re.findall(r'SHELL_STATE (\w+)',t);gap=seen_gap(t)
        check('T2','double tap (300 ms) on RACE SETUP: the second tap does not start the race from the difficulty screen',(states==['DIFFICULTY']) if applies(gap) else None,
              {'states':states,'seen_gap_s':gap})
        recover_to_main()

        # ---- C1/C2 a double tap on WORLD CHAMPIONSHIP / MY RACING CAREER: the second tap lands on the screen that has just appeared (the hub's main action
        # starts the series; the career screen's first button acts). Judged by what the screens sent (SHELL_SEND): only the main menu's own command may appear.
        for case,row,label in (('C1','championship','WORLD CHAMPIONSHIP'),('C2','career','MY RACING CAREER')):
            go_to_row(row);mark=run.log.stat().st_size
            taps(304,'pad_confirm',[.3]);time.sleep(3.0)
            t=text()[mark:];sends=re.findall(r'SHELL_SEND (\S+)',t);gap=seen_gap(t)
            check(case,'double tap (300 ms) on %s: the second tap chooses nothing on the screen that appeared'%label,(sends==[row]) if applies(gap) else None,
                  {'sends':sends,'states':re.findall(r'SHELL_STATE (\w+)',t),'seen_gap_s':gap})
            recover_to_main()
        # ---- C3 a double tap on CO-OP: the second tap would join a racer in the lobby that has just appeared
        go_to_row('coop_lobby');mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.3]);time.sleep(2.5)
        t=text()[mark:];lobby_lines=re.findall(r'SHELL_LOBBY (p1=.*? p2=.*?) level=',t);gap=seen_gap(t)
        joined=[l for l in lobby_lines if 'joined' in l or 'ready' in l]
        check('C3','double tap (300 ms) on CO-OP: the second tap joins nobody in the lobby that appeared',(not joined) if applies(gap) else None,
              {'last_lobby':lobby_lines[-1:],'states':re.findall(r'SHELL_STATE (\w+)',t),'seen_gap_s':gap})
        # ---- C4 a double tap on CONTINUE in the lobby (keyboard and pad both ready): the second tap would choose a mode on the select screen.
        # Starts from a fresh lobby (C3 may have joined the pad), entered by one single tap.
        recover_to_main();go_to_row('coop_lobby');button(*A);run.wait('SHELL_STATE COOP_LOBBY');time.sleep(1.0)
        kbd('Return','start');kbd('Return','start');button(*A);button(*A);time.sleep(1.0)
        mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.3]);time.sleep(3.0)
        t=text()[mark:];states=re.findall(r'SHELL_STATE (\w+)',t);gap=seen_gap(t)
        check('C4','double tap (300 ms) on CONTINUE in the lobby: the second tap does not choose a mode on the select screen',(states==['COOP_SELECT']) if applies(gap) else None,
              {'states':states,'sends':re.findall(r'SHELL_SEND (\S+)',t),'seen_gap_s':gap})
        recover_to_main()

        # ---- C5 a double tap on SETTINGS: the second tap lands on the settings screen that has just appeared (rebuilds are logged as SHELL_SETTINGS <category>)
        go_to_row('settings');mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.3]);time.sleep(2.5)
        t=text()[mark:];sends=re.findall(r'SHELL_SEND (\S+)',t);gap=seen_gap(t)
        rebuilds=len(re.findall(r'SHELL_SETTINGS \w+ tab=',t));focus_events_n=len(re.findall(r'SHELL_FOCUS SETTINGS ',t));acted=bool(re.search(r'SHELL_SETTINGS_DIALOG|SHELL_VOLUME',t))
        # The build itself logs one SHELL_SETTINGS and one SHELL_FOCUS; a second tap on the category rail would jump focus into the options (a second SHELL_FOCUS).
        check('C5','double tap (300 ms) on SETTINGS: the second tap changes nothing on the settings screen',(sends==['settings'] and rebuilds==1 and focus_events_n==1 and not acted) if applies(gap) else None,
              {'sends':sends,'rebuilds':rebuilds,'focus_events':focus_events_n,'acted':acted,'seen_gap_s':gap})
        recover_to_main()
        # ---- C6 a double tap on CREDITS: the second tap lands on the section rail that has just appeared (every credits rebuild logs SHELL_CREDITS_MODE)
        go_to_row('credits');mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.3]);time.sleep(2.5)
        t=text()[mark:];sends=re.findall(r'SHELL_SEND (\S+)',t);gap=seen_gap(t)
        rebuilds=len(re.findall(r'SHELL_CREDITS_MODE ',t))
        check('C6','double tap (300 ms) on CREDITS: the second tap does not act on the credits screen',(sends==['credits'] and rebuilds==1) if applies(gap) else None,
              {'sends':sends,'rebuilds':rebuilds,'seen_gap_s':gap})
        recover_to_main()
        # ---- C7 a double tap on SAVED HIGHLIGHTS (track screen): the second tap lands on the Riff Rewind library that has just appeared
        go_to_row('play');button(*A);run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_VIEW TRACK_SELECT track');time.sleep(1.0)
        pad_down();pad_down();mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.3]);time.sleep(2.5)
        t=text()[mark:];sends=re.findall(r'SHELL_SEND (\S+)',t);gap=seen_gap(t)
        check('C7','double tap (300 ms) on SAVED HIGHLIGHTS: the second tap does not act in the highlights library',(sends==['rewind_library']) if applies(gap) else None,
              {'sends':sends,'states':re.findall(r'SHELL_STATE (\w+)',t),'seen_gap_s':gap})
        recover_to_main()

        # ---- C8 a double tap on DRIVING ASSISTS (difficulty screen): the second tap would toggle the first assist on the screen that has just appeared
        # (every rebuild of the assists screen logs one SHELL_NODES ASSISTS; the build itself logs the first).
        go_to_row('play');button(*A);run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_VIEW TRACK_SELECT track');time.sleep(1.0)
        button(*A);run.wait('SHELL_STATE DIFFICULTY');time.sleep(.8)
        pad_down();press(3,16,-1,'menu_left')      # tier row -> START RACE (down) -> DRIVING ASSISTS (left, index 7; difficulty/model.lua move())
        assists_focus=focus_now('DIFFICULTY');mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.3]);time.sleep(2.5)
        t=text()[mark:];states=re.findall(r'SHELL_STATE (\w+)',t);gap=seen_gap(t);builds=len(re.findall(r'SHELL_NODES ASSISTS ',t))
        check('C8','double tap (300 ms) on DRIVING ASSISTS: the second tap toggles no assist',(states==['ASSISTS'] and builds==1) if applies(gap) else None,
              {'states':states,'assist_builds':builds,'focus_before':assists_focus,'seen_gap_s':gap})
        recover_to_main()

        # ---- P: one Quick Race to reach Pause, then the dialog cases
        reach_pause()
        check('P1','Pause opens with Start and the menu focuses RESUME',focus_now('PAUSE')==1,focus_now('PAUSE'))

        # RETRY asks first: the dialog opens on NO, B cancels and the opener row is focused again
        go_to_pause_row('retry');opener=focus_now('PAUSE')
        button(*A);run.wait('SHELL_CONFIRM retry');time.sleep(.3)
        shot('pause-dialog-open')
        check('P2','the dialog opens on NO (its first button)',focus_now('PAUSE')==1,focus_now('PAUSE'))
        depth=re.findall(r'SHELL_CONFIRM retry depth=(\d+)',text())[-1:]
        check('P2b','the dialog is one level deep',None if not depth else depth==['1'],depth)
        button(*B);run.wait('SHELL_CONFIRM none');time.sleep(.3)
        shot('pause-dialog-cancelled')
        check('P3','B cancels the dialog and focus returns to the RETRY row',focus_now('PAUSE')==opener,'wanted %s, got %s'%(opener,focus_now('PAUSE')))
        depth=re.findall(r'SHELL_CONFIRM none depth=(\d+)',text())[-1:]
        check('P3b','the dialog stack is empty again',None if not depth else depth==['0'],depth)
        # NO (A on the default) also cancels, back on the opener row
        button(*A);run.wait('SHELL_CONFIRM retry');time.sleep(.3);button(*A);run.wait('SHELL_CONFIRM none');time.sleep(.3)
        check('P4','A on the default NO cancels and returns to the RETRY row',focus_now('PAUSE')==opener,focus_now('PAUSE'))
        # a rapid triple tap on a row never confirms the dialog it opens: A,A,A at 60 ms = open, NO, open (no command can be sent)
        mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.06,.06]);time.sleep(1.5)
        t=text()[mark:]
        check('P5','three rapid taps on RETRY never send the restart (the dialog defaults to NO)',t.count('SHELL_STATE RACE')==0 and run.process.poll() is None,
              re.findall(r'SHELL_STATE \w+',t))
        if re.findall(r'SHELL_CONFIRM (\w+)',text())[-1]!='none':       # an odd number of taps left the dialog open: close it again
            seen=text().count('SHELL_CONFIRM none');button(*B)
            deadline=time.monotonic()+5
            while text().count('SHELL_CONFIRM none')==seen and time.monotonic()<deadline:time.sleep(.05)
            time.sleep(.3)

        # a double tap on YES, RETRY: the restart goes straight into the 7.8 s race intro and the second tap lands on it
        go_to_pause_row('retry');button(*A);run.wait('SHELL_CONFIRM retry');time.sleep(.3);pad_right()
        mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.06])
        run.wait('SHELL_STATE RACE_INTRO');time.sleep(2.0)
        t=text()[mark:];skipped='SHELL_STATE RACE\n' in t
        check('P9','double tap (60 ms) on YES, RETRY: the second tap does not skip the race intro',not skipped,re.findall(r'SHELL_STATE \w+',t))
        if not skipped:button(*A)          # skip it deliberately (a fresh Confirm, well after the double-tap window)
        run.wait('SHELL_STATE RACE\n');run.wait('SHELL_RACE_PHASE racing',30);time.sleep(.5)
        button(*START);run.wait('SHELL_STATE PAUSE');time.sleep(.6)

        # T3 a double tap on YES, TRACK SELECT: the second tap lands on the track screen that has just appeared
        go_to_pause_row('track_select');button(*A);run.wait('SHELL_CONFIRM track_select');time.sleep(.3);pad_right()
        mark=run.log.stat().st_size
        taps(304,'pad_confirm',[.06]);time.sleep(4.0)
        t=text()[mark:];states=re.findall(r'SHELL_STATE (\w+)',t);gap=seen_gap(t)
        check('T3','double tap (60 ms) on YES, TRACK SELECT: the second tap does not choose RACE SETUP',(states==['TRACK_SELECT']) if applies(gap) else None,
              {'states':states,'seen_gap_s':gap})
        recover_to_main();reach_pause()

        # a double tap on YES sends the command once
        go_to_pause_row('main_menu');button(*A);run.wait('SHELL_CONFIRM main_menu');time.sleep(.3);pad_right()
        check('P6','D-pad right moves to YES',focus_now('PAUSE')==2,focus_now('PAUSE'))
        mark=run.log.stat().st_size;sent=time.monotonic()
        taps(304,'pad_confirm',[.06])
        run.wait('SHELL_STATE MAIN_MENU');switched=time.monotonic()-sent;time.sleep(3.0)
        t=text()[mark:]
        check('P7','double tap (60 ms) on YES, MAIN MENU: the command is sent once',t.count('SHELL_STATE MAIN_MENU')==1 and t.count('SHELL_SCENE showcase')==1,
              {'main_menu_states':t.count('SHELL_STATE MAIN_MENU'),'showcase':t.count('SHELL_SCENE showcase'),'switch_s':round(switched,2)})
        check('P8','the second tap did not act on the main menu behind it',t.count('SHELL_STATE ')==t.count('SHELL_STATE MAIN_MENU'),re.findall(r'SHELL_STATE \w+',t))
        print('INFO  YES to MAIN_MENU took %.2f s'%switched,flush=True)

        # P10 a double CLICK on YES (mouse, 80 ms apart): the first click sends MAIN MENU, the second one lands on the main menu behind it, on whatever row
        # is under the cursor (CO-OP at this position). Counted by the SHELL_SEND diagnostic. Default 1280x720 window only (the pixel position is fixed).
        if os.environ.get('RIFF_FOCUS_SIZE') in (None,'1280x720'):
            recover_to_main();reach_pause(by_keyboard=True)
            for _ in range(len(pause_actions())-1):kbd('Down','brake')      # RESUME ... MAIN MENU (last row)
            kbd('Return','start');run.wait('SHELL_CONFIRM main_menu');time.sleep(.5)
            mark=run.log.stat().st_size
            double_click(415,430)
            time.sleep(4.0);t=text()[mark:]
            sends=re.findall(r'SHELL_SEND (\w+)',t)
            clicks=len(re.findall(r'SHELL_INPUT \w+ hash: \[click\]',t))
            check('P10','double click (80 ms) on YES, MAIN MENU: the second click chooses nothing on the main menu behind it',None if not clicks==2 else sends==['main_menu'],
                  {'clicks_seen':clicks,'sends':sends,'states':re.findall(r'SHELL_STATE \w+',t)})
        else:check('P10','double click on YES (pixel position fixed for 1280x720)',None,'window size')

        # ---- K the dev QA sheet's focus page [NORMAL, EXPLAINS (disabled, focusable), SKIPPED (disabled, unfocusable), HIDDEN, LAST]: the game itself has
        # no screen with a skipped or hidden button, so this proves on the real engine that the D-pad walk never rests on them.
        run.close()
        size=os.environ.get('RIFF_FOCUS_SIZE')
        run=Run('focus-kit',profile+'-kit',('--config=racing.boot_mode=ui_kit','--config=racing.ui_kit_page=focus')+(('--config=racing.menu_window='+size,) if size else ()))
        run.wait('SHELL_STATE UI_KIT');time.sleep(1.5)
        start=focus_events('UI_KIT',0)
        mark=run.log.stat().st_size
        for _ in range(5):pad_down()
        down=focus_events('UI_KIT',mark)
        mark=run.log.stat().st_size
        for _ in range(3):pad_up()
        up=focus_events('UI_KIT',mark)
        check('K1','focus page: the first focus is NORMAL',start[:1]==[1],start)
        check('K2','focus page, D-pad down x5: 2 (EXPLAINS, readable), then 5, 1, 2, 5: never the SKIPPED (3) or HIDDEN (4) button',down==[2,5,1,2,5],down)
        check('K3','focus page, D-pad up x3: 2, 1, 5',up==[2,1,5],up)
    finally:
        out=OUT/'focus-gamepad-results.json'
        out.write_text(json.dumps({'strict':STRICT,'engine':sys.argv[1],'results':results},indent=1))
        if run:run.close()
        if pad:pad.close()
    failed=[r for r in results if r['status']=='FAIL']
    print('FOCUS GAMEPAD: %d cases, %d failed%s'%(len(results),len(failed),'' if STRICT else ' (not strict)'),flush=True)
    return 1 if failed and STRICT else 0

if __name__=='__main__':sys.exit(main())
