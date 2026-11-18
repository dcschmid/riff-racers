#!/usr/bin/env python3
"""Actual-engine first-player shell journey under Xvfb; isolated save profile."""
import threading
import ctypes,ctypes.util,os,re,socket,subprocess,sys,time
from pathlib import Path
from pause_probe import focus as pause_focus
ROOT=Path(__file__).resolve().parents[2];os.chdir(ROOT)
OUT=Path(os.environ.get('RIFF_SHELL_EVIDENCE',str(ROOT/'build/evidence/shell')));OUT.mkdir(parents=True,exist_ok=True)
x=ctypes.CDLL(ctypes.util.find_library('X11'));xt=ctypes.CDLL(ctypes.util.find_library('Xtst'))
x.XOpenDisplay.argtypes=[ctypes.c_char_p];x.XOpenDisplay.restype=ctypes.c_void_p
x.XStringToKeysym.argtypes=[ctypes.c_char_p];x.XStringToKeysym.restype=ctypes.c_ulong
x.XKeysymToKeycode.argtypes=[ctypes.c_void_p,ctypes.c_ulong];x.XKeysymToKeycode.restype=ctypes.c_uint
x.XFlush.argtypes=[ctypes.c_void_p];xt.XTestFakeKeyEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
display=x.XOpenDisplay(None)
if not display: raise RuntimeError('Use xvfb-run')
def key(name,down):
    xt.XTestFakeKeyEvent(display,x.XKeysymToKeycode(display,x.XStringToKeysym(name.encode())),down,0);x.XFlush(display)
def tap(name):
    if os.environ.get('RIFF_FOCUS_INPUT')=='1':run.focus()
    binding={'Down':'brake','Up':'throttle','Left':'left','Right':'right','Return':'start','Escape':'back','space':'drift','Page_Up':'page_up','Page_Down':'page_down','Tab':'menu_tab'}[name]
    def acknowledged(prefix,start):
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            lines=run.log.read_text()[start:].splitlines()
            if any(prefix in line and '[%s]'%binding in line for line in lines):return
            if prefix=='SHELL_RELEASE' and run.process.poll() is not None:return
            time.sleep(.01)
        raise RuntimeError('No engine acknowledgement: '+prefix+' '+binding)
    start=run.log.stat().st_size;key(name,1)
    try:acknowledged('SHELL_INPUT',start)
    finally:key(name,0)
    if run.process.poll() is None:acknowledged('SHELL_RELEASE',start)
    time.sleep(.25)
def shot(name): subprocess.run(['import','-window','root',str(OUT/(name+'.png'))],check=True,timeout=15)
def settings_categories(*names):
    for name in names:
        tap('Tab');run.wait('SHELL_SETTINGS '+name);time.sleep(.3)
def continue_result(page):
    tap('Return')
    marker='SHELL_RESULT_PAGE '+page
    try:run.wait(marker,4)
    except RuntimeError as error:
        if not str(error).startswith('Timeout '+marker):raise
        # A first confirm may fast-forward the existing reward/performance reveal.
        tap('Return');run.wait(marker)
def main_focus(run,command,move):
    """Focus the real command list, including an optional saved championship, without confirming."""
    deadline=time.monotonic()+10
    while True:
        text=run.log.read_text();start=text.rfind('SHELL_STATE MAIN_MENU')
        current=text[start:] if start>=0 else ''
        actions=re.findall(r'SHELL_MAIN_ACTIONS ([^\r\n]+)',current)
        focus=re.findall(r'SHELL_FOCUS MAIN_MENU (\d+)',current)
        if actions and focus:break
        if run.process.poll() is not None or time.monotonic()>deadline:raise RuntimeError('Main-menu action list unavailable')
        time.sleep(.02)
    commands=actions[-1].split('|');target=commands.index(command)+1
    for _ in range((target-int(focus[-1]))%len(commands)):move('Down')

class Run:
    def __init__(self,label,profile,extra=()):
        self.log=OUT/(label+'.log');self.stream=self.log.open('w');self.cursor=0
        with socket.socket() as free_port:
            free_port.bind(("127.0.0.1",0));port=free_port.getsockname()[1]
        self.process=subprocess.Popen([sys.argv[1],'--config=racing.menu_probe=1','--config=racing.preferences='+profile,
            '--config=sound.device=null','--config=engine.max_time_step=0.2','--config=physics.max_fixed_timesteps=8','--config=engine.webserver_port='+str(port),*([] if any(a.startswith('--config=racing.grid_hold=') for a in extra) else ['--config=racing.grid_hold=0']),*extra,*__import__('engine_args').track_config(),__import__('engine_args').project_file()],
            stdout=self.stream,stderr=subprocess.STDOUT,env={**os.environ,'LP_NUM_THREADS':'2'})
    def focus(self):
        # Explicit opt-in for real-desktop QA: XTest sends keys to the focused window.
        from graphics_window import find_window
        window=find_window(os.getpgid(self.process.pid))
        if not window:raise RuntimeError('Owned game window unavailable for input')
        x.XGetInputFocus.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong),ctypes.POINTER(ctypes.c_int)]
        previous=ctypes.c_ulong();revert=ctypes.c_int()
        x.XGetInputFocus(display,ctypes.byref(previous),ctypes.byref(revert))
        subprocess.run(['wmctrl','-ia',window],check=True,timeout=3)
        x.XSetInputFocus.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
        x.XSetInputFocus(display,int(window,16),1,0);x.XFlush(display)
        if previous.value!=int(window,16):
            print('QA input focus restored:',hex(previous.value),'->',window,flush=True)
    def wait(self,marker,timeout=50):
        deadline=time.monotonic()+timeout
        while True:
            text=self.log.read_text()
            if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text or self.process.poll() is not None: raise RuntimeError('Engine failure: '+text[-2200:])
            index=text.find(marker,self.cursor)
            if index>=0:self.cursor=index+len(marker);return
            if time.monotonic()>deadline:raise RuntimeError('Timeout '+marker+' in '+str(self.log)+'\n'+text[-1800:])
            time.sleep(.05)
    def close(self):
        self.process.terminate()
        try:self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
        self.stream.close()
def reach_live_race(run,timeout=90):
    """After a start or a retry: skip the race intro when it plays, then wait for the live race. `SHELL_STATE RACE` is also the prefix of
    `SHELL_STATE RACE_INTRO` and `RACE_LOADING`, so the exact line (with its newline) is waited for, then the racing phase (pad Start and the
    pause key are only honoured once the countdown is over)."""
    deadline=time.monotonic()+timeout;skipped=False
    while time.monotonic()<deadline:
        text=run.log.read_text()
        if text.find('SHELL_STATE RACE\n',run.cursor)>=0:break
        if not skipped and text.find('SHELL_STATE RACE_INTRO',run.cursor)>=0:
            time.sleep(.6);tap('Escape');skipped=True
        time.sleep(.1)
    run.wait('SHELL_STATE RACE\n');run.wait('SHELL_RACE_PHASE racing',60);time.sleep(.5)
def main():
    global run
    profile='shell-probe-'+str(os.getpid());runs=[];save=None
    try:
        # Let the complete ~8 s intro finish (wall-clock timeline), checking its length, then skip with a fresh profile.
        # The intro length is the time until the engine prints SHELL_STATE TITLE. It is watched on its own thread: the three screenshots below
        # take several seconds each in a nested X server and must not count as intro time. On a machine whose laptop keyboard module registers as a
        # joystick any stray event skips the intro (TITLE within about a second of INTRO); that attempt is discarded and repeated with a new profile.
        for attempt in range(3):
            run=Run('full-intro' if attempt==0 else 'full-intro-%d'%attempt,profile+'full%d'%attempt);runs.append(run)
            run.wait('SHELL_STATE INTRO');started=time.monotonic()
            seen={}
            def watch_title(run=run,seen=seen):
                while 'title' not in seen and run.process.poll() is None:
                    if 'SHELL_STATE TITLE' in run.log.read_text():seen['title']=time.monotonic();return
                    time.sleep(.05)
            watcher=threading.Thread(target=watch_title,daemon=True);watcher.start()
            time.sleep(1.5);shot('intro-metal');time.sleep(1.9);shot('intro-worlds');time.sleep(3.2);shot('intro-logo')
            run.wait('SHELL_STATE TITLE',25);watcher.join(5);intro_seconds=seen.get('title',time.monotonic())-started
            if intro_seconds>=2 or attempt==2:break
            print('QA note: the intro was skipped after %.1f s by a stray input event; repeating the intro check'%intro_seconds,flush=True);run.close()
        assert 7<=intro_seconds<=11,'Intro should last about 8 s, took %.1f s'%intro_seconds
        time.sleep(2.2);shot('title');run.close()
        # ESC skips the intro; the title leaves into the menu with a short transition, exactly once.
        run=Run('esc-skip',profile+'esc');runs.append(run)
        run.wait('SHELL_STATE INTRO');time.sleep(.5);tap('Escape');run.wait('SHELL_STATE TITLE');time.sleep(2.2)
        before=time.monotonic();tap('Return');run.wait('SHELL_STATE MAIN_MENU');leave=time.monotonic()-before
        # The title uses a 0.28 s leave; allow one frame of polling/input timing tolerance.
        assert .23<=leave<=4,'Title leave took %.2f s'%leave
        time.sleep(.5);text=run.log.read_text()
        assert text.count('SHELL_STATE INTRO')==1 and text.count('SHELL_STATE TITLE')==1 and text.count('SHELL_STATE MAIN_MENU')==1,'Duplicate state transitions'
        assert all(int(line.split()[-1])<400 for line in text.splitlines() if line.startswith('SHELL_NODES')),'Node budget exceeded'
        # MAIN_MENU -> ESC -> TITLE must show the title again (leave flag reset) and leave again.
        tap('Escape');run.wait('SHELL_STATE TITLE');time.sleep(1.8);tap('Return');run.wait('SHELL_STATE MAIN_MENU');run.close()
        # engine.max_time_step 0.05 (default for probes: 0.2): a key held while two slow frames pass reaches the menu's .32 s repeat delay in engine
        # time and steps the focus twice; with the smaller cap a tap acknowledged a few frames late stays a single step.
        run=Run('journey',profile,('--config=engine.max_time_step=0.05',));runs.append(run)
        run.wait('SHELL_STATE INTRO');time.sleep(.5);tap('space');run.wait('SHELL_STATE TITLE')
        save=Path(next(line.split('SHELL_SAVE_PATH ',1)[1] for line in run.log.read_text().splitlines() if 'SHELL_SAVE_PATH ' in line))
        tap('Return');run.wait('SHELL_STATE MAIN_MENU');time.sleep(.3);shot('main-menu')
        tap('Return');run.wait('SHELL_VIEW TRACK_SELECT track');time.sleep(.3);shot('track-select')
        tap('Return');run.wait('SHELL_STATE DIFFICULTY');shot('difficulty');tap('Return');run.wait('SHELL_STATE RACE_LOADING');shot('loading')
        run.wait('SHELL_STATE RACE_INTRO');time.sleep(.35);shot('race-intro')
        run.wait('SHELL_RACE_PHASE countdown');shot('countdown')
        run.wait('SHELL_RACE_PHASE racing',30);time.sleep(.8);shot('race-hud')
        key('w',1);time.sleep(1);tap('Escape');key('w',0);run.wait('SHELL_STATE PAUSE');time.sleep(.5);shot('pause')
        # Pause order: RESUME SETTINGS RETRY TRACK SELECT CONTROLS MAIN MENU. Controls -> back keeps the Pause row; Esc resumes.
        pause_focus(run,'help',tap)
        tap('Return');run.wait('SHELL_STATE HELP');time.sleep(.5);shot('help');tap('Escape');run.wait('SHELL_STATE PAUSE')
        tap('Escape');run.wait('SHELL_STATE RACE');tap('Escape');run.wait('SHELL_STATE PAUSE')
        # Pause -> Settings -> Assists -> back -> back stays paused: no resume, no menu music, Replay Intro unavailable.
        start=run.log.stat().st_size
        pause_focus(run,'pause_settings',tap)
        tap('Return');run.wait('SHELL_PAUSE SETTINGS paused=true return=PAUSE');time.sleep(.4);shot('settings-paused')
        tap('Left');run.wait('SHELL_VOLUME master 0.95');tap('Right');run.wait('SHELL_VOLUME master 1.00')
        settings_categories('controls','graphics','gameplay')
        tap('Return');run.wait('SHELL_PAUSE ASSISTS paused=true');time.sleep(.4);shot('assists-paused');tap('Escape');run.wait('SHELL_PAUSE SETTINGS paused=true return=PAUSE')
        tap('Down');tap('Down')
        tap('Return');time.sleep(.5)
        tap('Escape');run.wait('SHELL_PAUSE PAUSE paused=true');time.sleep(.3)
        since=run.log.read_bytes()[start:].decode(errors='ignore')
        assert 'SHELL_STATE RACE' not in since and 'SHELL_STATE INTRO' not in since and 'SHELL_MUSIC_HOOK' not in since,'Pause stack leaked: '+since
        tap('Escape');run.wait('SHELL_STATE RACE');tap('Escape');run.wait('SHELL_STATE PAUSE')
        # Retry asks first: NO (the default) returns to the list, YES restarts.
        pause_focus(run,'retry',tap);tap('Return');run.wait('SHELL_CONFIRM retry');shot('pause-confirm')
        tap('Return');run.wait('SHELL_CONFIRM none');tap('Return');run.wait('SHELL_CONFIRM retry')
        tap('Right');tap('Return');reach_live_race(run)
        tap('Escape');run.wait('SHELL_STATE PAUSE');pause_focus(run,'track_select',tap);tap('Return');run.wait('SHELL_CONFIRM track_select')
        tap('Right');tap('Return');run.wait('SHELL_STATE TRACK_SELECT')
        run.wait('SHELL_SCENE showcase');tap('Escape');run.wait('SHELL_STATE MAIN_MENU')
        # Settings save, replay intro returns to Settings, credits are navigable.
        main_focus(run,'settings',tap);tap('Return');run.wait('SHELL_STATE SETTINGS')
        settings_categories('accessibility','credits','audio');tap('Left');shot('settings')
        # Gameplay rows: DRIVING ASSISTS, RACE INTRO, SPEED CAMERA, DRIVER REACTIONS, REPLAY INTRO (four Downs from the first row).
        settings_categories('controls','graphics','gameplay');tap('Down');tap('Down');tap('Down');tap('Down')
        tap('Return');run.wait('SHELL_STATE INTRO');tap('Return');run.wait('SHELL_STATE SETTINGS')
        time.sleep(.5);assert 'SHELL_STATE TITLE' not in run.log.read_text()[run.cursor:],'Replay skip fired intro_done twice'
        tap('Escape');run.wait('SHELL_STATE MAIN_MENU')
        main_focus(run,'credits',tap)
        tap('Return');run.wait('SHELL_STATE CREDITS');run.wait('SHELL_CREDITS 1/');shot('credits')
        total=int(re.search(r'SHELL_CREDITS 1/(\d+)',run.log.read_text()).group(1))
        tap('Right');shot('credits-art')
        for _ in range(total-2):tap('Right')
        run.wait('SHELL_CREDITS %d/%d'%(total,total));shot('credits-final');tap('Right');tap('Left')
        sections=re.findall(r'SHELL_CREDITS (\d+)/%d \w+ nodes=(\d+) overflow=(\d+)'%total,run.log.read_text())
        assert sorted({int(p[0]) for p in sections})==list(range(1,total+1)),'Every credits section must be shown once: %s'%sections
        assert all(int(p[2])==0 for p in sections),'Credits text overflowed its column: %s'%[p for p in sections if int(p[2])]
        assert all(int(p[1])<=1000 for p in sections),'Credits node budget'
        tap('Escape');run.wait('SHELL_STATE MAIN_MENU')
        # Second race load and return: detect stale callbacks/resources/input. The menu focuses the row the player came back from (CREDITS), so QUICK RACE is focused first.
        main_focus(run,'play',tap);tap('Return');run.wait('SHELL_VIEW TRACK_SELECT track');time.sleep(.6);tap('Return');run.wait('SHELL_STATE DIFFICULTY');time.sleep(.6)
        # (a Confirm within 0.4 s of the previous one, on a screen entered less than 0.6 s ago, is a double tap and is dropped: UI sprint 2, package 02)
        tap('Return');run.wait('SHELL_STATE RACE_INTRO');tap('Return');run.wait('SHELL_STATE RACE')
        time.sleep(.4);tap('Escape');run.wait('SHELL_STATE PAUSE');start=run.log.stat().st_size
        pause_focus(run,'main_menu',tap)
        tap('Return');run.wait('SHELL_CONFIRM main_menu');tap('Right');tap('Return');run.wait('SHELL_STATE MAIN_MENU');run.wait('SHELL_SCENE showcase')
        time.sleep(.4);assert run.log.read_bytes()[start:].decode(errors='ignore').count('SHELL_MUSIC_HOOK menu MAIN_MENU')==1,'Leaving Pause for the main menu starts menu music exactly once';run.close()
        run=Run('persistent-settings',profile);runs.append(run)
        run.wait('SHELL_SETTINGS 0.95 true');run.wait('SHELL_STATE TITLE');tap('Return');run.wait('SHELL_STATE MAIN_MENU')
        main_focus(run,'quit',tap)
        # QUIT asks first (UI sprint 2, package 04): Enter opens the question with STAY focused and the game keeps running; only YES (Right, Enter) quits.
        tap('Return');run.wait('SHELL_MAIN_DIALOG quit');time.sleep(.5);assert run.process.poll() is None,'Enter on QUIT must ask, not exit'
        tap('Right');tap('Return');run.process.wait(timeout=15)
        assert run.process.returncode==0;run.stream.close()
        run=Run('direct-track-select',profile,('--config=racing.boot_mode=track_select',));runs.append(run)
        run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_SCENE showcase');run.close()
        run=Run('direct-race',profile,('--config=racing.boot_mode=race',));runs.append(run)
        run.wait('SHELL_STATE RACE');run.wait('SHELL_RACE_PHASE ready');tap('Return');run.wait('SHELL_RACE_PHASE countdown');run.close()
        print('MENU PASS: complete/skipped intro, title, world/track selection, automatic race/countdown, pause/confirm/controls/settings stack, repeated unload/load, settings persistence/replay, every credits section, quit and both dev boot modes')
    finally:
        for run in runs:
            if run.process.poll() is None:run.close()
            for line in run.log.read_text().splitlines():
                if 'SHELL_SAVE_PATH ' in line:
                    save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)

if __name__=="__main__":main()
