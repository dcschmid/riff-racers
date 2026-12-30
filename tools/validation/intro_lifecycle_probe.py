#!/usr/bin/env python3
"""Native focus loss, paused countdown, resume, restart and new-intro cancellation."""
import os,ctypes,time
from menu_probe import Run,x,display
from hud_shots_probe import press,to_race,clean
from pause_probe import focus
run=Run('intro-lifecycle-'+str(os.getpid()),'intro-lifecycle-'+str(os.getpid()),
    ('--config=racing.menu_window=1280x800','--config=racing.boot_mode=track_select','--config=racing.intro_probe=1'))
try:
    to_race(run);run.wait('RACE_INTRO phase=grid')
    x.XDefaultRootWindow.argtypes=[ctypes.c_void_p];x.XDefaultRootWindow.restype=ctypes.c_ulong
    root=x.XDefaultRootWindow(display)
    ulong=ctypes.c_ulong
    x.XQueryTree.argtypes=[ctypes.c_void_p,ulong,ctypes.POINTER(ulong),ctypes.POINTER(ulong),ctypes.POINTER(ctypes.POINTER(ulong)),ctypes.POINTER(ctypes.c_uint)]
    x.XFetchName.argtypes=[ctypes.c_void_p,ulong,ctypes.POINTER(ctypes.c_char_p)]
    x.XFree.argtypes=[ctypes.c_void_p]
    pending=[root];candidates=[]
    while pending:
        current=pending.pop();title=ctypes.c_char_p()
        if x.XFetchName(display,current,ctypes.byref(title)) and title.value:
            if title.value==b'RIFFCHARGED RACING':candidates.append(current)
            x.XFree(title)
        rr,pp,nn=ulong(),ulong(),ctypes.c_uint();children=ctypes.POINTER(ulong)()
        if x.XQueryTree(display,current,ctypes.byref(rr),ctypes.byref(pp),ctypes.byref(children),ctypes.byref(nn)):
            pending.extend(children[i] for i in range(nn.value))
            if children:x.XFree(children)
    assert len(candidates)==1,'Expected one native game window on the isolated display'
    window=candidates[0]
    x.XSetInputFocus.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
    x.XSetInputFocus(display,x.XDefaultRootWindow(display),1,0);x.XFlush(display)
    run.wait('SHELL_STATE PAUSE');time.sleep(.4)
    text=run.log.read_text();assert 'seen=false skipped=true' in text
    x.XSetInputFocus(display,window,1,0);x.XFlush(display)
    press(run,'Escape');run.wait('SHELL_STATE RACE');run.wait('SHELL_RACE_PHASE countdown');run.wait('SHELL_RACE_PHASE racing')
    press(run,'Escape');run.wait('SHELL_STATE PAUSE');focus(run,'retry',lambda name:press(run,name));press(run,'Return')
    run.wait('SHELL_CONFIRM retry');press(run,'Right');press(run,'Return')
    run.wait('SHELL_STATE RACE_INTRO');run.wait('RACE_INTRO phase=fly')
    time.sleep(.5)      # a Confirm within 0.4 s of the one that answered YES is a double tap and does not skip the intro (UI sprint 2, package 02)
    press(run,'Return');run.wait('SHELL_RACE_PHASE countdown');run.wait('SHELL_RACE_PHASE racing')
    text=run.log.read_text();assert text.count('RACE_INTRO phase=racing')==2
    press(run,'Escape');run.wait('SHELL_STATE PAUSE');focus(run,'main_menu',lambda name:press(run,name));press(run,'Return')
    run.wait('SHELL_CONFIRM main_menu');press(run,'Right');press(run,'Return');run.wait('SHELL_STATE MAIN_MENU');run.wait('SHELL_SCENE showcase')
    text=run.log.read_text()
    assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text
    print('INTRO LIFECYCLE PASS: focus loss skips without seen, paused countdown, resume, retry replays intro, new skip, one GO per session and abort to menu',flush=True)
finally:run.close();clean(run)
