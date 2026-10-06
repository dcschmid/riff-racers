#!/usr/bin/env python3
"""Pause / Controls / Settings / Credits screenshots and interaction checks at one window size:
./tools/defold shell-shots [--sizes 1280x720,1920x1080,2560x1440] [--cases pause,settings,credits] [--track <id>]  (--track is the global ./tools/defold option)

pause:    a real race is paused; the menu, the three confirmations (Esc answers NO), Controls (keyboard column leads),
          Settings and Driving Assists opened from Pause. Asserts the race never resumes while nested screens are open,
          no menu music starts, Replay Intro stays unavailable and the views stay inside the node budget.
settings: main-menu Settings: default, minimum (a blocked press), and the focused DRIVING ASSISTS / REPLAY INTRO / BACK rows.
credits:  every page is visited with Right; shots of the first page, the first page of each chapter, a middle page and the
          last page. Asserts every page was shown once, no row overflowed its column (SHELL_CREDITS overflow=0) and the
          page node budget holds.
The controller column of Controls is captured by menu-gamepad-smoke (gamepad-controls.png). Shots go to
build/evidence/[<track>/]shell/<size>/ and are inspected by eye; there is no pixel diff."""
import os,re,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,ROOT
from hud_shots_probe import press,capture,clean,to_race
from engine_args import evidence_dir

BUDGET=240
def session(size,label):
    extra=['--config=racing.menu_window='+size,'--config=racing.boot_mode=track_select']
    run=Run('shell-%s-%s'%(label,size),'shell-shots-%s-%s-%d'%(label,size,os.getpid()),extra)
    menu_probe.run=run
    return run
def check_log(run,label,states):
    text=run.log.read_text()
    assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,'engine reported an error in %s:\n%s'%(label,text[-1500:])
    nodes=[int(l.split()[-1]) for l in text.splitlines() if any('SHELL_NODES %s '%s in l for s in states)]
    assert nodes and max(nodes)<=BUDGET,'%s view node budget: %s'%(label,nodes)
    return max(nodes)
def pause(size,out):
    run=session(size,'pause')
    def shot(name):time.sleep(1.1);capture(out,'pause-'+name)
    try:
        to_race(run);run.wait('SHELL_STATE RACE_INTRO');run.wait('SHELL_RACE_PHASE racing',90);time.sleep(.5)
        press(run,'Escape');run.wait('SHELL_STATE PAUSE');shot('menu')
        start=run.log.stat().st_size
        # Confirmations: RETRY, TRACK SELECT and MAIN MENU; Escape answers NO and returns to the row that opened them.
        press(run,'Down');press(run,'Return');run.wait('SHELL_CONFIRM retry');shot('confirm-retry')
        press(run,'Escape');run.wait('SHELL_CONFIRM none')
        press(run,'Down');press(run,'Return');run.wait('SHELL_CONFIRM track_select');shot('confirm-track-select')
        press(run,'Escape');run.wait('SHELL_CONFIRM none')
        for _ in range(3):press(run,'Down')
        press(run,'Return');run.wait('SHELL_CONFIRM main_menu');shot('confirm-main-menu')
        press(run,'Right');shot('confirm-main-menu-yes-focus')
        press(run,'Escape');run.wait('SHELL_CONFIRM none')
        # Controls (the keyboard column leads), then Settings and Driving Assists from Pause.
        for _ in range(2):press(run,'Up')
        press(run,'Return');run.wait('SHELL_STATE HELP');shot('controls-keyboard')
        press(run,'Escape');run.wait('SHELL_FOCUS PAUSE 4')
        press(run,'Down');press(run,'Return');run.wait('SHELL_PAUSE SETTINGS paused=true return=PAUSE');shot('settings')
        for _ in range(10):press(run,'Left')
        shot('settings-master-min');press(run,'Left');press(run,'Right');time.sleep(.1);capture(out,'pause-settings-master-changing')
        for _ in range(5):press(run,'Down')
        run.wait('SHELL_FOCUS SETTINGS 6');shot('settings-assists-focus')
        press(run,'Return');run.wait('SHELL_PAUSE ASSISTS paused=true');shot('assists')
        press(run,'Escape');run.wait('SHELL_PAUSE SETTINGS paused=true return=PAUSE')
        press(run,'Down');press(run,'Return');time.sleep(.4)
        press(run,'Escape');run.wait('SHELL_PAUSE PAUSE paused=true');shot('menu-after-nested')
        since=run.log.read_bytes()[start:].decode(errors='ignore')
        assert 'SHELL_STATE RACE' not in since and 'SHELL_STATE INTRO' not in since and 'SHELL_MUSIC_HOOK' not in since,'the pause stack must not resume or restart menu music'
        press(run,'Escape');run.wait('SHELL_STATE RACE');time.sleep(.6);capture(out,'pause-resumed')
        nodes=check_log(run,'pause',('PAUSE','HELP','SETTINGS','ASSISTS'))
        print('SHELL SHOTS',size,'pause ok, max nodes',nodes)
    finally:
        run.close();clean(run)
def settings(size,out):
    run=session(size,'settings')
    def shot(name):time.sleep(1.1);capture(out,'settings-'+name)
    try:
        run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_SCENE showcase');time.sleep(1)
        press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
        for _ in range(3):press(run,'Down')
        press(run,'Return');run.wait('SHELL_STATE SETTINGS');shot('default')
        press(run,'Down');shot('music-focus')
        for _ in range(10):press(run,'Left')
        shot('music-min');press(run,'Left');time.sleep(.1);capture(out,'settings-blocked-press')
        for _ in range(5):press(run,'Right')
        press(run,'Down');press(run,'Down');press(run,'Down');press(run,'Down')
        run.wait('SHELL_FOCUS SETTINGS 6');shot('assists-focus')
        press(run,'Down');shot('replay-focus');press(run,'Down');shot('back-focus')
        nodes=check_log(run,'settings',('SETTINGS',))
        print('SHELL SHOTS',size,'settings ok, max nodes',nodes)
    finally:
        run.close();clean(run)
def credits(size,out):
    run=session(size,'credits')
    try:
        run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_SCENE showcase');time.sleep(1)
        press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
        for _ in range(4):press(run,'Down')
        press(run,'Return');run.wait('SHELL_STATE CREDITS');run.wait('SHELL_CREDITS 1/')
        total=int(re.search(r'SHELL_CREDITS 1/(\d+)',run.log.read_text()).group(1))
        seen,chapters=set(),{}
        for page in range(1,total+1):
            if page>1:press(run,'Right');run.wait('SHELL_CREDITS %d/%d'%(page,total))
            chapter=re.findall(r'SHELL_CREDITS %d/%d (\w+)'%(page,total),run.log.read_text())[-1]
            first=chapter not in seen;seen.add(chapter);chapters.setdefault(chapter,page)
            if page in (1,2,total//2,total) or first:
                time.sleep(.5);capture(out,'credits-%02d-%s'%(page,chapter))
        text=run.log.read_text()
        rows=re.findall(r'SHELL_CREDITS (\d+)/%d (\w+) nodes=(\d+) overflow=(\d+)'%total,text)
        assert sorted({int(r[0]) for r in rows})==list(range(1,total+1)),'every page must be shown'
        assert all(int(r[3])==0 for r in rows),'text overflowed its column: %s'%[r for r in rows if int(r[3])]
        assert all(int(r[2])<=60 for r in rows),'page node budget'
        press(run,'Right');time.sleep(.3);capture(out,'credits-last-clamped')
        nodes=check_log(run,'credits',('CREDITS',))
        print('SHELL SHOTS',size,'credits ok:',total,'pages, chapters',chapters,'view nodes',nodes,'widest page',max(int(r[2]) for r in rows))
    finally:
        run.close();clean(run)
CASES={'pause':pause,'settings':settings,'credits':credits}
def main():
    size=sys.argv[2] if len(sys.argv)>2 else '1280x720'
    only=sys.argv[3].split(',') if len(sys.argv)>3 and sys.argv[3] else list(CASES)
    out=evidence_dir(ROOT)/'shell'/size;out.mkdir(parents=True,exist_ok=True)
    for label in only:CASES[label](size,out)
    print('SHELL SHOTS',size,'->',out)
if __name__=='__main__':main()
