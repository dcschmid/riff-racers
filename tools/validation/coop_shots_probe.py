#!/usr/bin/env python3
"""Local co-op lobby and Co-op Mode Select screenshots and input checks at one window size:
./tools/defold coop-shots [--sizes 1280x720,1920x1080,2560x1440] [--cases lobby,select,controllers]

lobby:  the real shell route (Main Menu -> CO-OP) with the keyboard and a uinput controller: empty, keyboard joined and
        ready, controller connected / joined / ready, BAND READY, controller unplugged (DISCONNECTED), replugged and
        reclaimed, continue, Back to Lobby (the band must survive) and an unplug while Co-op Select is open.
        Asserts every state through the SHELL_LOBBY log line, the node budget and that the engine reported no error.
select: a seeded saved tour (racing.menu_coop_tour) so all three mode cards and the tour path show, focus on each.
controllers: one pad claiming P1, then two pads joining in reverse connection order, independent readiness and loss.
Shots go to build/evidence/coop/<size>/ and are inspected by eye; there is no pixel diff. The window is resized with
racing.menu_window, so run under Xvfb sized to at least the requested window (./tools/defold does).
Set COOP_SHOTS_DIR to capture outside the repository. Fixture saves and pads are always removed."""
import os,re,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,ROOT,key
from hud_shots_probe import press,capture,clean
from virtual_gamepad import Gamepad
from engine_args import evidence_dir

BUDGET=1000
# The lobby labels a controller "CONTROLLER <engine gamepad index + 1>" (game/core/input/devices.lua). The fixture's uinput pads are not
# CONTROLLER 1 and 2 when the host already has a gamepad: this laptop's keyboard module registers one (Gamepad 0), so the first fixture pad
# is Gamepad 1 = CONTROLLER 2. PAD[n] is the label of the n-th fixture pad; set_pads() derives it from the engine's own device log.
PAD={1:'CONTROLLER 1',2:'CONTROLLER 2'}
def set_pads(run):
    host={int(i) for i in re.findall(r"INFO:INPUT: Gamepad (\d+) '(?!Microsoft X-Box 360 pad)",run.log.read_text())}
    PAD[1]='CONTROLLER %d'%(len(host)+1);PAD[2]='CONTROLLER %d'%(len(host)+2)
    if host:print('COOP SHOTS: %d host gamepad(s) present before the fixture pads, fixture pads are %s and %s'%(len(host),PAD[1],PAD[2]),flush=True)
def session(size,label,extra=()):
    args=['--config=racing.menu_window='+size,'--config=racing.boot_mode=track_select',*extra]
    run=Run('coop-%s-%s'%(label,size),'coop-shots-%s-%s-%d'%(label,size,os.getpid()),args)
    menu_probe.run=run
    return run
def button(run,pad,code=304,binding='pad_confirm'):
    # Same acknowledgement dance as coop_probe.py: the engine samples pads once per frame.
    start=run.log.stat().st_size
    pad.event(1,code,1)
    deadline=time.monotonic()+10
    while not any('SHELL_INPUT' in l and '['+binding+']' in l for l in run.log.read_text()[start:].splitlines()):
        assert time.monotonic()<deadline,'No controller acknowledgement '+binding
        time.sleep(.02)
    pad.event(1,code,0)
    while not any('SHELL_RELEASE' in l and '['+binding+']' in l for l in run.log.read_text()[start:].splitlines()):
        assert time.monotonic()<deadline+10,'No controller release acknowledgement '+binding
        time.sleep(.02)
    time.sleep(.3)
def check_log(run,label,states):
    text=run.log.read_text()
    assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,'engine reported an error in %s:\n%s'%(label,text[-1500:])
    nodes=[int(l.split()[-1]) for l in text.splitlines() if any('SHELL_NODES %s '%s in l for s in states)]
    assert nodes and max(nodes)<=BUDGET,'%s view node budget: %s'%(label,nodes)
    return max(nodes)
def to_lobby(run):
    run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_SCENE showcase');time.sleep(1)
    press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
    menu_probe.main_focus(run,'coop_lobby',lambda name:press(run,name));press(run,'Return');run.wait('SHELL_STATE COOP_LOBBY')
    time.sleep(.6)      # package 02: a Confirm <0.4 s after the one that entered the lobby is a double tap and joins nobody
    set_pads(run)
def latest_lobby(run):
    return [line for line in run.log.read_text().splitlines() if 'SHELL_LOBBY ' in line][-1]
def held_join(run):
    start=run.log.stat().st_size;key('Return',1)
    try:
        run.wait('SHELL_LOBBY p1=joined:KEYBOARD p2=empty:- level=waiting')
        time.sleep(.6)
        assert 'p1=joined:KEYBOARD' in latest_lobby(run),'held Enter must join without readying'
    finally:key('Return',0)
    deadline=time.monotonic()+30
    while 'SHELL_RELEASE' not in run.log.read_text()[start:]:
        assert time.monotonic()<deadline,'held Enter release not acknowledged'
        time.sleep(.02)
def lobby(size,out):
    run=session(size,'lobby');pads=[]
    def shot(name,wait=.9):time.sleep(wait);capture(out,'lobby-'+name)
    try:
        to_lobby(run)
        run.wait('SHELL_LOBBY p1=empty:- p2=empty:- level=waiting');shot('empty',1.2)
        held_join(run);shot('p1-joined')
        press(run,'Return');run.wait('SHELL_LOBBY p1=ready:KEYBOARD p2=empty:- level=waiting');shot('p1-ready')
        press(run,'Escape');assert 'p1=joined:KEYBOARD' in latest_lobby(run),'Back must unready P1';shot('p1-unready')
        press(run,'Escape');assert 'p1=empty:-' in latest_lobby(run),'Back again must leave P1';shot('p1-left')
        press(run,'Return');press(run,'Return')
        pad=Gamepad();pads.append(pad);time.sleep(1.2);shot('controller-connected',.3)
        button(run,pad);run.wait('p2=joined:'+PAD[1]);shot('p2-joined')
        button(run,pad);run.wait('level=band');shot('band-ready',1.0)
        # Unplug: the card says DISCONNECTED, Continue is withdrawn and nobody else's slot moves.
        pad.close();run.wait('SHELL_DISCONNECTED COOP_LOBBY');run.wait('p2=lost:'+PAD[1]+' level=lost');shot('disconnected')
        pad=Gamepad();pads.append(pad);time.sleep(1.2);shot('replugged-available',.3)
        button(run,pad);run.wait('p2=ready:'+PAD[1]+' level=band');shot('reclaimed')
        press(run,'Return');run.wait('SHELL_STATE COOP_SELECT');time.sleep(.8);capture(out,'select-single')
        press(run,'Down');time.sleep(.6);capture(out,'select-tour')
        press(run,'Escape');run.wait('SHELL_STATE COOP_LOBBY')
        run.wait('SHELL_LOBBY p1=ready:KEYBOARD p2=ready:'+PAD[1]+' level=band');shot('back-keeps-band')
        # Unplug while Co-op Select is open: the modes are blocked and focus moves to BACK TO LOBBY.
        press(run,'Return');run.wait('SHELL_STATE COOP_SELECT');time.sleep(.6)
        pad.close();run.wait('SHELL_DISCONNECTED COOP_SELECT');run.wait('SHELL_FOCUS COOP_SELECT 3');shot('select-disconnected')
        press(run,'Escape');run.wait('SHELL_STATE COOP_LOBBY');run.wait('p2=lost:'+PAD[1]+' level=lost')
        # Leaving and reopening from Main Menu discards the old band, retaining real device detection.
        for _ in range(4):press(run,'Escape')
        run.wait('SHELL_STATE MAIN_MENU');menu_probe.main_focus(run,'coop_lobby',lambda name:press(run,name));press(run,'Return');run.wait('SHELL_STATE COOP_LOBBY')
        assert 'p1=empty:- p2=empty:- level=waiting' in latest_lobby(run),'fresh lobby must have no ghost slots'
        shot('reopened-empty')
        nodes=check_log(run,'lobby',('COOP_LOBBY','COOP_SELECT'))
        print('COOP SHOTS',size,'lobby ok, max nodes',nodes)
    finally:
        for pad in pads:pad.close()
        run.close();clean(run)
def controllers(size,out):
    """Two native uinput controllers: first connected is not necessarily Player 1."""
    run=session(size,'controllers');pads=[]
    try:
        to_lobby(run)
        pads.append(Gamepad());time.sleep(1.2)
        button(run,pads[0]);assert 'p1=joined:'+PAD[1]+' p2=empty:-' in latest_lobby(run),'one controller can join P1 without keyboard'
        button(run,pads[0]);assert 'p1=ready:'+PAD[1]+' p2=empty:-' in latest_lobby(run),'one controller can ready P1'
        button(run,pads[0],305,'pad_back');assert 'p1=joined:'+PAD[1]+' p2=empty:-' in latest_lobby(run),'one controller can unready P1'
        button(run,pads[0],305,'pad_back');assert 'p1=empty:- p2=empty:-' in latest_lobby(run),'one controller can leave P1'
        pads.append(Gamepad());time.sleep(1.2)
        button(run,pads[1]);assert 'p1=joined:'+PAD[2]+' p2=empty:-' in latest_lobby(run),'second controller can join P1 first'
        button(run,pads[0]);assert 'p2=joined:'+PAD[1] in latest_lobby(run),'first controller then owns P2'
        button(run,pads[1]);assert 'p1=ready:'+PAD[2]+' p2=joined:'+PAD[1] in latest_lobby(run),'P1 input cannot ready P2'
        button(run,pads[0]);assert 'level=band' in latest_lobby(run),'both controllers ready'
        time.sleep(1);capture(out,'lobby-two-controllers-ready')
        button(run,pads[1],305,'pad_back');assert 'p1=joined:'+PAD[2]+' p2=ready:'+PAD[1] in latest_lobby(run),'controller Back only unreadies owner'
        button(run,pads[1],305,'pad_back');assert 'p1=empty:- p2=ready:'+PAD[1] in latest_lobby(run),'controller Back leaves owner'
        button(run,pads[1]);button(run,pads[1]);assert 'level=band' in latest_lobby(run),'controller can rejoin and ready'
        pads[0].close();run.wait('p2=lost:'+PAD[1]+' level=lost')
        time.sleep(.8);capture(out,'lobby-two-controllers-disconnected')
        print('COOP SHOTS',size,'controllers ok, max nodes',check_log(run,'controllers',('COOP_LOBBY',)))
    finally:
        for pad in pads:pad.close()
        run.close();clean(run)
def select(size,out):
    run=session(size,'select',('--config=racing.menu_coop_tour=2:47',));pads=[]
    def shot(name):time.sleep(.8);capture(out,'select-'+name)
    try:
        to_lobby(run)
        press(run,'Return');pad=Gamepad();pads.append(pad);time.sleep(1.2)
        button(run,pad);press(run,'Return');button(run,pad);press(run,'Return');run.wait('SHELL_STATE COOP_SELECT');shot('tour-saved-single')
        press(run,'Down');shot('tour-saved-tour')
        press(run,'Down');shot('tour-saved-resume')
        press(run,'Down');shot('tour-saved-back')
        nodes=check_log(run,'select',('COOP_LOBBY','COOP_SELECT'))
        print('COOP SHOTS',size,'select ok, max nodes',nodes)
    finally:
        for pad in pads:pad.close()
        run.close();clean(run)
CASES={'lobby':lobby,'select':select,'controllers':controllers}
def main():
    size=sys.argv[2] if len(sys.argv)>2 else '1280x720'
    only=sys.argv[3].split(',') if len(sys.argv)>3 and sys.argv[3] else list(CASES)
    out=Path(os.environ['COOP_SHOTS_DIR'])/size if os.environ.get('COOP_SHOTS_DIR') else evidence_dir(ROOT)/'coop'/size
    out.mkdir(parents=True,exist_ok=True)
    for label in only:CASES[label](size,out)
    print('COOP SHOTS',size,'->',out)
if __name__=='__main__':main()
