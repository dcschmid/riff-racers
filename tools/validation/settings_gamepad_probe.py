#!/usr/bin/env python3
"""Real Linux gamepad hot-plug, remapping, live controls, mixed input and mouse Settings QA.
Run under Xvfb at 1280x720. No preference injection; isolated saves are removed.
"""
import ctypes,os,re,sys,time
from virtual_gamepad import Gamepad
from menu_probe import Run,x,xt,display
from hud_shots_probe import press,clean,capture
from settings_probe import enter,prefs,check,OUT
from credits_probe import mouse

def main():
    pad=Gamepad();run=Run('settings-gamepad','settings-pad-'+str(os.getpid()),
        ('--config=racing.boot_mode=track_select','--config=racing.menu_window=1280x720','--config=racing.settings_probe=1'))
    def event(kind,code,value,binding):
        start=run.log.stat().st_size;pad.event(kind,code,value)
        def ack(prefix):
            deadline=time.monotonic()+8
            while time.monotonic()<deadline:
                if any(prefix in line and '['+binding+']' in line for line in run.log.read_text()[start:].splitlines()):return
                assert run.process.poll() is None;time.sleep(.01)
            raise RuntimeError('Controller acknowledgement missing: '+prefix+' '+binding)
        try:ack('SHELL_INPUT')
        finally:pad.event(kind,code,0)
        ack('SHELL_RELEASE');time.sleep(.25)
    def button(code,binding):event(1,code,1,binding)
    def down():event(3,17,1,'menu_down')
    def right():event(3,16,1,'menu_right')
    def left():event(3,16,-1,'menu_left')
    def shot(name):time.sleep(.4);capture(OUT,'pad-'+name)
    def click(px,py):
        xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
        xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
        xt.XTestFakeMotionEvent(display,-1,px,py,0);x.XFlush(display);time.sleep(.1)
        xt.XTestFakeButtonEvent(display,1,1,0);x.XFlush(display);time.sleep(.12)
        xt.XTestFakeButtonEvent(display,1,0,0);x.XFlush(display);time.sleep(.4)
    try:
        enter(run);left();assert prefs(run)['master']==.95
        button(311,'pad_drift');run.wait('SHELL_SETTINGS controls');right()
        assert prefs(run)['preferences']['controls']['steering_deadzone']==.25
        assert re.search(r'SHELL_SETTINGS_CONTROLLER \d+:true:',run.log.read_text()), 'Live test did not select the mapped controller'
        # Small raw motion stays below menu threshold; trigger travel uses the real driver.
        pad.event(3,0,3500);pad.event(3,5,0);pad.event(3,2,-16000);shot('live-axes')
        pad.event(3,0,0);pad.event(3,5,-32768);pad.event(3,2,-32768)
        event(3,17,-1,'menu_up');right();button(304,'pad_confirm');run.wait('SHELL_SETTINGS controls tab=2')
        button(304,'pad_confirm');shot('binding-capture');button(304,'pad_confirm');shot('binding-conflict')
        assert prefs(run)['preferences']['controls']['bindings']['gamepad']['drift'][0]=='pad_drift'
        # pad_west (X) is PIT's default button, so assigning it to DRIFT opens the explicit swap dialog (NO is focused): Right moves to YES, A confirms.
        button(305,'pad_back');button(304,'pad_confirm');button(307,'pad_west');time.sleep(.6);shot('binding-swap')
        right();button(304,'pad_confirm')
        deadline=time.monotonic()+8
        while prefs(run)['preferences']['controls']['bindings']['gamepad']['drift']!=['pad_west'] and time.monotonic()<deadline:time.sleep(.2)
        gamepad_bindings=prefs(run)['preferences']['controls']['bindings']['gamepad']
        assert gamepad_bindings['drift']==['pad_west'] and gamepad_bindings['pit']==['pad_drift'],'swap result (DRIFT takes X, PIT takes the old DRIFT button): %s'%gamepad_bindings;shot('binding-remapped')
        # Disconnect while capturing clears the modal and input repeat state.
        button(304,'pad_confirm');pad.close();run.wait('SHELL_DISCONNECTED SETTINGS');shot('disconnected')
        snapshot=run.log.stat().st_size;time.sleep(.8)
        assert 'SHELL_FOCUS SETTINGS' not in run.log.read_text()[snapshot:],'Disconnected menu input repeated'
        pad=Gamepad();time.sleep(.8);shot('reconnected')
        # The reset-bindings row is reachable using only D-pad and A.
        # The Gamepad tab lists every binding row and then RESET BINDINGS; focus is back on the first row, so rows-1 Downs reach the reset row.
        rows=int(re.findall(r'SHELL_SETTINGS controls tab=2 rows=(\d+)',run.log.read_text())[-1])
        for _ in range(rows-1):down()
        button(304,'pad_confirm');left();button(304,'pad_confirm')
        # The reset is saved asynchronously (view.send('save_settings')): poll the profile instead of reading it at once.
        deadline=time.monotonic()+8
        while prefs(run)['preferences']['controls']['bindings']['gamepad']['drift'][0]!='pad_drift' and time.monotonic()<deadline:time.sleep(.2)
        assert prefs(run)['preferences']['controls']['bindings']['gamepad']['drift'][0]=='pad_drift','reset bindings did not restore the defaults: %s'%prefs(run)['preferences']['controls']['bindings']['gamepad']
        press(run,'Up');shot('keyboard-footer')
        # Mouse category, slider arrows and modal must share the same focus model.
        click(160,205);run.wait('SHELL_SETTINGS audio');click(575,256)
        assert prefs(run)['master']==.9,'Mouse left arrow did not decrease the slider'
        click(1120,113);shot('mouse-reset-dialog');click(160,205)
        assert prefs(run)['master']==.9,'Click through a modal changed settings'
        click(806,460);assert prefs(run)['master']==1,'Mouse confirmed reset did not apply'
        shot('mouse-reset')
        for _ in range(7):mouse(run,650,400,5)
        shot('mouse-wheel-last-row');mouse(run,450,568)
        assert prefs(run)['preferences']['audio']['mute_unfocused'], 'Mouse wheel did not reach the eighth option'
        print('SETTINGS GAMEPAD PASS: native Xbox mapping, axes, capture/conflict, reset, disconnect/reconnect, device prompts, mouse and wheel; nodes',check(run),flush=True)
    finally:
        pad.close();run.close();clean(run)
if __name__=='__main__':main()
