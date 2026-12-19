"""Native Credits journey: all sections, entries and lazy legal resources; scoped input and Back."""
import ctypes
import re
import time
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"asset_import"))
import credits_parse
from hud_shots_probe import capture
import menu_probe

def press(run,name):
    # A wheel release or a second action bound to a key must not acknowledge a
    # different key. Otherwise consecutive Page Down events can coalesce.
    binding={'Down':'key_down','Up':'key_up','Left':'key_left','Right':'key_right',
             'Return':'start','Escape':'back','Tab':'menu_tab',
             'Next':'page_down','Prior':'page_up',
             'w':'throttle','s':'brake','a':'left','d':'right'}[name]
    start=run.log.stat().st_size
    def acknowledged(prefix):
        deadline=time.monotonic()+30
        while True:
            with run.log.open('rb') as stream:
                stream.seek(start);lines=stream.read().decode().splitlines()
            if any(prefix in line and '[%s]'%binding in line for line in lines):return
            assert run.process.poll() is None,'Engine exited while sending '+name
            assert time.monotonic()<deadline,'No acknowledgement: '+prefix+' '+binding
            time.sleep(.01)
    menu_probe.key(name,1)
    try:acknowledged('SHELL_INPUT')
    finally:menu_probe.key(name,0)
    acknowledged('SHELL_RELEASE');time.sleep(.15)

def mouse(run,x,y,button=1):
    start=run.log.stat().st_size
    xt,d=menu_probe.xt,menu_probe.display
    xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
    xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
    xt.XTestFakeMotionEvent(d,-1,x,y,0);xt.XTestFakeButtonEvent(d,button,1,0);menu_probe.x.XFlush(d)
    deadline=time.monotonic()+20
    while 'SHELL_INPUT' not in run.log.read_text()[start:]:
        assert time.monotonic()<deadline,'Mouse input was not received'
        time.sleep(.02)
    xt.XTestFakeButtonEvent(d,button,0,0);menu_probe.x.XFlush(d);time.sleep(.25)

def journey(run,size,out):
    entries=credits_parse.content(menu_probe.ROOT)["third_party"]
    run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_SCENE showcase');time.sleep(.7)
    press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
    menu_probe.main_focus(run,'credits',lambda name:press(run,name))
    press(run,'Return');run.wait('SHELL_STATE CREDITS');run.wait('SHELL_CREDITS 1/6')
    for i in range(1,7):
        if i>1:press(run,'Right');run.wait('SHELL_CREDITS %d/6'%i)
        time.sleep(.65);capture(out,'credits-%02d'%i)
    press(run,'Right');time.sleep(.2)
    assert re.findall(r'SHELL_CREDITS (\d+)/6',run.log.read_text())[-1]=='6','section end must clamp'
    press(run,'a');run.wait('SHELL_CREDITS 5/6')
    press(run,'w');run.wait('SHELL_CREDITS 4/6');press(run,'s');run.wait('SHELL_CREDITS 5/6')
    press(run,'d');run.wait('SHELL_CREDITS 6/6');press(run,'a');run.wait('SHELL_CREDITS 5/6')
    press(run,'Return');run.wait('SHELL_CREDITS_MODE list')
    time.sleep(.5);capture(out,'credits-third-party-list')
    last=len(entries)          # the engine entry, with the long licence the reader is scrolled through, is always last
    for item in range(1,last+1):
        if item>1:press(run,'Down');run.wait('SHELL_CREDITS_MODE list item=%d '%item)
        press(run,'Return');run.wait('SHELL_CREDITS_MODE detail item=%d '%item)
        if item in (1,3,last):time.sleep(.3);capture(out,'credits-detail-%02d'%item)
        press(run,'Return');run.wait('SHELL_CREDITS_MODE license item=%d file=1 '%item)
        # Each actual file is read from the archive, including all engine notices.
        count=len(entries[item-1]["files"])
        for file in range(1,count+1):
            if file>1:press(run,'Right');run.wait('SHELL_CREDITS_MODE license item=%d file=%d '%(item,file))
            if (item,file) in ((1,1),(last,1)):
                time.sleep(.3);capture(out,'credits-license-%02d-%02d'%(item,file))
                press(run,'Next');run.wait('SHELL_CREDITS_SCROLL 13')
                press(run,'Up');run.wait('SHELL_CREDITS_SCROLL 12')
                if item==1:
                    w,h=map(int,size.split('x'));scale=min(w/1280,h/720)
                    mouse(run,int(w/2+(400-640)*scale),int(h/2+(360-300)*scale),5)
                    run.wait('SHELL_CREDITS_SCROLL 13')
                total=int(re.findall(r'SHELL_CREDITS_MODE license item=%d file=%d lines=(\d+)'%(item,file),run.log.read_text())[-1])
                for _ in range((total+11)//12):press(run,'Next')
                first=int(re.findall(r'SHELL_CREDITS_SCROLL (\d+)',run.log.read_text())[-1])
                press(run,'Next');time.sleep(.1)
                assert int(re.findall(r'SHELL_CREDITS_SCROLL (\d+)',run.log.read_text())[-1])==first,'license end clamps'
                time.sleep(.2);capture(out,'credits-license-end-%02d'%item)
        press(run,'Escape');run.wait('SHELL_CREDITS_MODE detail item=%d '%item)
        press(run,'Escape');run.wait('SHELL_CREDITS_MODE list item=%d '%item)
    press(run,'Escape');run.wait('SHELL_CREDITS_MODE sections')
    # Click a category using actual FIT canvas coordinates; no hover input is generated.
    w,h=map(int,size.split('x'));scale=min(w/1280,h/720)
    mouse(run,int(w/2+(920-640)*scale),int(h/2+(360-510)*scale))
    run.wait('SHELL_CREDITS 1/6')
    press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
    for _ in range(2):
        menu_probe.main_focus(run,'credits',lambda name:press(run,name))
        press(run,'Return');run.wait('SHELL_STATE CREDITS');press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
    # Actual Settings controls, then Credits entered from its Settings parent.
    menu_probe.main_focus(run,'settings',lambda name:press(run,name))
    press(run,'Return');run.wait('SHELL_STATE SETTINGS')
    for category in ('controls','graphics','gameplay','accessibility'):
        press(run,'Tab');run.wait('SHELL_SETTINGS '+category)
    press(run,'Right')
    for _ in range(3):press(run,'Down');press(run,'Return')
    press(run,'Tab');run.wait('SHELL_SETTINGS credits');press(run,'Return');run.wait('SHELL_STATE CREDITS')
    time.sleep(.5);capture(out,'credits-accessibility')
    import json
    saved=json.loads(re.findall(r'SHELL_PREFERENCES (.+)',run.log.read_text())[-1])['preferences']['accessibility']
    assert saved['hud_scale']==110 and saved['high_contrast'] and saved['reduced_flashing'] and saved['reduced_brightness']
    press(run,'Escape');run.wait('SHELL_STATE SETTINGS')
    text=run.log.read_text()
    rows=re.findall(r'SHELL_CREDITS (\d+)/6 \w+ nodes=(\d+) overflow=(\d+)',text)
    assert {int(r[0]) for r in rows}==set(range(1,7))
    assert all(int(r[2])==0 for r in rows),'Reading text overflow: '+repr([r for r in rows if int(r[2])])
    assert max(int(r[1]) for r in rows)<=1000,'Credits node budget'
    assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text
    print('CREDITS PASS',size,'six sections, %d entries, all legal resources, keyboard/mouse, scroll and Back, nodes'%last,max(int(r[1]) for r in rows),flush=True)
