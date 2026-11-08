#!/usr/bin/env python3
"""In-race pit stop screenshots: ./tools/defold pit-shots (built by the harness below).

A real autoplay race (Headliner, 7 laps - pit strategy lives) on Iron Chorus; the window engine logs every
RIFF_PIT transition, so shots land exactly on the machine's states: the player's request line on the HUD,
the field driving the lane, a kart held at its bay during service, and the release. Shots land in
build/evidence/pit/ and are inspected by eye; there is no pixel diff.
"""
import os,subprocess,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,key,ROOT

OUT=ROOT/'build/evidence/pit'
def capture(out,name):
    subprocess.run(['import','-window','root','-define','png:compression-level=1',str(out/(name+'.png'))],check=True,timeout=30)
def clean(run):
    for line in run.log.read_text().splitlines():
        if 'SHELL_SAVE_PATH ' in line:
            save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
def wait_state(run,name,timeout=600):
    deadline=time.monotonic()+timeout
    text=run.log.read_text()
    while True:
        index=text.find(name)
        if index>=0:return True
        if run.process.poll() is not None or time.monotonic()>deadline:return False
        time.sleep(.2);text=run.log.read_text()
def to_race(run):
    """Real shell route, the hud_shots_probe press verbatim: the engine samples keys once per frame, so
    it must log the press (SHELL_INPUT) before the key-up, which then logs SHELL_RELEASE."""
    def press():
        def acknowledged(prefix,start):
            deadline=time.monotonic()+30
            while prefix not in run.log.read_text()[start:]:
                if run.process.poll() is not None:raise RuntimeError('Engine exited (%s) sending start'%run.process.returncode)
                if time.monotonic()>deadline:raise RuntimeError('never acknowledged start (%s)'%prefix)
                time.sleep(.01)
        start=run.log.stat().st_size;key('Return',True)
        try:acknowledged('SHELL_INPUT',start)
        finally:key('Return',False)
        acknowledged('SHELL_RELEASE',start);time.sleep(.15)
    run.wait('SHELL_STATE TRACK_SELECT')
    press();run.wait('SHELL_VIEW TRACK_SELECT track',60)
    press();run.wait('SHELL_STATE DIFFICULTY',60)
    press();run.wait('SHELL_STATE RACE_LOADING',120)
def main():
    engine,size=sys.argv[1],sys.argv[2]
    OUT.mkdir(parents=True,exist_ok=True)
    run=Run('pit-shots','pit-shots-%d'%os.getpid(),
        ('--config=racing.menu_window='+size,'--config=racing.boot_mode=track_select','--config=racing.autoplay=1'))
    menu_probe.run=run
    try:
        to_race(run)
        run.wait('SHELL_RACE_PHASE racing',120)
        time.sleep(2);capture(OUT,'01-racing')
        # the autoplay field needs a moment before the first strategy decision comes up
        requested=wait_state(run,'RIFF_PIT state=PIT_REQUESTED',420)
        time.sleep(.6);capture(OUT,'02-requested')
        entry=wait_state(run,'RIFF_PIT state=PIT_ENTRY',120)
        time.sleep(.4);capture(OUT,'03-entry')
        wait_state(run,'RIFF_PIT state=PIT_SPEED_LIMITED',120)
        time.sleep(.8);capture(OUT,'04-speed-zone')
        wait_state(run,'RIFF_PIT state=PIT_SERVICING',180)
        time.sleep(.5);capture(OUT,'05-service')
        wait_state(run,'RIFF_PIT state=PIT_RELEASE',120)
        time.sleep(.4);capture(OUT,'06-release')
        released=wait_state(run,'RIFF_PIT state=RACING released',120)
        time.sleep(.5);capture(OUT,'07-released')
        text=run.log.read_text()
        assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,'engine error during pit race'
        states={s for s in ('PIT_REQUESTED','PIT_ENTRY','PIT_SPEED_LIMITED','PIT_APPROACH','PIT_STOPPED',
            'PIT_SERVICING','PIT_RELEASE','PIT_EXIT','PIT_MERGE') if ('state='+s) in text}
        print('PIT SHOTS',size,'ok: request=%s entry=%s released=%s states=%d/9 shots=%d'%(requested,entry,released,
            len(states),len(list(OUT.glob('*.png')))),
            'lanes driven=%d'%text.count('RIFF_PIT state=PIT_ENTRY'),flush=True)
    finally:
        run.close();clean(run)
if __name__=='__main__':main()
