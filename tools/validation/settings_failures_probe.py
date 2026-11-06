#!/usr/bin/env python3
"""Real Settings save failures, protected profiles and modal safety; isolated files, no preference injection.
Run after ./tools/defold build under Xvfb at 1280x720: python3 this_file.py <engine> 1280x720.
"""
import ctypes,os,re,time,sys,subprocess,struct
from pathlib import Path
from menu_probe import Run,key,main_focus
from settings_probe import enter,prefs,change,switch,check,OUT
from hud_shots_probe import press,capture,clean
from credits_probe import mouse
import menu_probe

def shot(name):
    time.sleep(.4);capture(OUT,name)

def resize_modal(run):
    # Xvfb has no window manager. Verify the focused X11 window's exact engine PID through Xlib.
    x,d=menu_probe.x,menu_probe.display
    window=ctypes.c_ulong();revert=ctypes.c_int()
    x.XGetInputFocus.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong),ctypes.POINTER(ctypes.c_int)]
    x.XGetInputFocus(d,ctypes.byref(window),ctypes.byref(revert))
    x.XInternAtom.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_int];x.XInternAtom.restype=ctypes.c_ulong
    atom=x.XInternAtom(d,b'_NET_WM_PID',0)
    actual=ctypes.c_ulong();fmt=ctypes.c_int();count=ctypes.c_ulong();after=ctypes.c_ulong();data=ctypes.POINTER(ctypes.c_ubyte)()
    x.XGetWindowProperty.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_long,ctypes.c_long,ctypes.c_int,ctypes.c_ulong,
        ctypes.POINTER(ctypes.c_ulong),ctypes.POINTER(ctypes.c_int),ctypes.POINTER(ctypes.c_ulong),ctypes.POINTER(ctypes.c_ulong),ctypes.POINTER(ctypes.POINTER(ctypes.c_ubyte))]
    result=x.XGetWindowProperty(d,window.value,atom,0,1,0,6,ctypes.byref(actual),ctypes.byref(fmt),ctypes.byref(count),ctypes.byref(after),ctypes.byref(data))
    try:
        assert result==0 and count.value==1 and fmt.value==32,'Focused window has no PID property'
        assert ctypes.cast(data,ctypes.POINTER(ctypes.c_ulong))[0]==run.process.pid,'Focused window is not the QA engine'
    finally:
        if data:x.XFree.argtypes=[ctypes.c_void_p];x.XFree(data)
    x.XResizeWindow.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_uint,ctypes.c_uint]
    x.XResizeWindow(d,window.value,980,650);x.XFlush(d);time.sleep(.8)
    path=OUT/'display-dialog-resized.png'
    subprocess.run(['import','-window',hex(window.value),str(path)],check=True,timeout=30)
    assert struct.unpack('>II',path.read_bytes()[16:24])==(980,650),'Native window did not resize'

def recoverable():
    profile='settings-save-retry-'+str(os.getpid());runs=[];save=None
    extra=('--config=racing.boot_mode=track_select','--config=racing.menu_window=1280x720','--config=racing.settings_probe=1')
    run=Run('settings-save-retry',profile,extra);runs.append(run)
    try:
        enter(run);change(run,'Left');assert prefs(run)['master']==.95
        save=Path(re.search(r'SHELL_SAVE_PATH (.+)',run.log.read_text()).group(1))
        assert save.name==profile and save.is_file(),save
        # Replace only this QA profile with an empty directory: the existing storage rename must fail.
        save.unlink();save.mkdir()
        change(run,'Left');run.wait('SHELL_SETTINGS_SAVE_STATE NOT_SAVED');shot('save-write-failed')
        assert prefs(run)['master']==.9
        press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
        main_focus(run,'settings',lambda name:press(run,name));press(run,'Return');run.wait('SHELL_STATE SETTINGS')
        run.wait('SHELL_SETTINGS_SAVE_STATE NOT_SAVED');shot('save-failure-after-reentry')
        save.rmdir();mouse(run,740,70)
        run.wait('SHELL_SETTINGS_SAVE_STATE SAVED');assert prefs(run)['master']==.9
        shot('save-retry-success');snapshot=prefs(run);press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU');run.close()
        run=Run('settings-save-retry-reload',profile,extra);runs.append(run);enter(run)
        assert prefs(run)==snapshot,'Retry did not persist the actual profile'
        print('SETTINGS SAVE RETRY PASS: failed write, reentry warning, explicit retry and restarted profile',flush=True)
    finally:
        for item in runs:
            if item.process.poll() is None:item.close()
        if save and save.is_dir():save.rmdir()
        for item in runs:clean(item)

def protected():
    profile='settings-protected-'+str(os.getpid());runs=[];save=None
    extra=('--config=racing.boot_mode=track_select','--config=racing.menu_window=1280x720','--config=racing.settings_probe=1')
    seed=Run('settings-protected-path',profile,extra);runs.append(seed)
    try:
        seed.wait('SHELL_SAVE_PATH ')
        save=Path(re.search(r'SHELL_SAVE_PATH (.+)',seed.log.read_text()).group(1));seed.close()
        assert save.name==profile
        save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True);save.mkdir()
        run=Run('settings-protected',profile,extra);runs.append(run);enter(run)
        run.wait('SHELL_SETTINGS_SAVE_STATE PROFILE_PROTECTED');before=prefs(run)
        change(run,'Left');assert prefs(run)['master']==.95
        assert save.is_dir() and 'SAVE PROTECTED:' in run.log.read_text()
        shot('profile-protected')
        assert prefs(run)['progress']==before['progress']
        print('SETTINGS PROTECTED PASS: existing unreadable profile retained, session values work, accurate persistent status',flush=True)
    finally:
        for item in runs:
            if item.process.poll() is None:item.close()
        if save and save.is_dir():save.rmdir()
        for item in runs:clean(item)

def display_later():
    profile='settings-display-dialog-'+str(os.getpid())
    run=Run('settings-display-dialog',profile,('--config=racing.boot_mode=track_select','--config=racing.menu_window=1280x720','--config=racing.settings_probe=1'))
    try:
        enter(run);switch(run,'controls');switch(run,'graphics')
        press(run,'Down');change(run,'Right') # Windowed equals the native QA process.
        change(run,'Right');run.wait('SHELL_SETTINGS_DIALOG display default=dialog_no');shot('display-restart-later')
        mode=prefs(run)['preferences']['graphics']['display_mode'];resize_modal(run);press(run,'Return')
        assert run.process.poll() is None and prefs(run)['preferences']['graphics']['display_mode']==mode
        change(run,'Right');assert prefs(run)['preferences']['graphics']['display_mode']=='WINDOWED'
        check(run)
        print('SETTINGS DISPLAY LATER PASS: explicit restart copy, safe default after native resize and unchanged saved mode',flush=True)
    finally:run.close();clean(run)

def display_restart():
    profile='settings-restart-'+str(os.getpid());runs=[]
    extra=('--config=racing.menu_window=1280x720','--config=racing.settings_probe=1',
        '--config=racing.project_arg=build/default/game.projectc')
    run=Run('settings-real-restart',profile,extra);runs.append(run)
    try:
        # Use the normal intro/title route so its history is already saved before the restart.
        run.wait('SHELL_STATE INTRO');press(run,'space');run.wait('SHELL_STATE TITLE');press(run,'Return')
        run.wait('SHELL_STATE MAIN_MENU');main_focus(run,'settings',lambda name:press(run,name));press(run,'Return');run.wait('SHELL_STATE SETTINGS')
        switch(run,'controls');switch(run,'graphics');press(run,'Down');change(run,'Right');change(run,'Right')
        run.wait('SHELL_SETTINGS_DIALOG display default=dialog_no');snapshot=prefs(run)
        press(run,'Right')
        # Reboot removes probe flags. Acknowledge only the press, then release without waiting for old-engine logs.
        before=run.log.stat().st_size;key('Return',1)
        try:
            deadline=time.monotonic()+10
            while 'SHELL_INPUT SETTINGS' not in run.log.read_text()[before:]:
                assert time.monotonic()<deadline,'Restart confirm was not received';time.sleep(.02)
        finally:key('Return',0)
        run.wait('RIFF_DISPLAY running_fullscreen=true wanted=true applied=1',45)
        time.sleep(1)
        assert run.log.read_text().count('RIFF_BUILD version=')==2,'Engine reboot count was not exactly one'
        run.close()
        run=Run('settings-after-real-restart',profile,('--config=racing.boot_mode=track_select',*extra));runs.append(run);enter(run)
        assert prefs(run)==snapshot,'Explicit display restart changed persisted preferences/progress'
        print('SETTINGS RESTART PASS: real engine reboot to fullscreen once, original profile and preferences preserved',flush=True)
    finally:
        for item in runs:
            if item.process.poll() is None:item.close()
            clean(item)

if __name__=='__main__':
    cases={'retry':recoverable,'protected':protected,'display':display_later,'restart':display_restart}
    for case in sys.argv[3:] or cases:cases[case]()
