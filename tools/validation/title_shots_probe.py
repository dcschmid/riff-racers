#!/usr/bin/env python3
"""Intro + title screenshots at one window size: ./tools/defold title-shots [--sizes 1280x720,1920x1080].

The Xvfb screen is created at the requested size and the game sizes its window to match through the
developer config racing.menu_window (real window size, so the shell's FIT scaling is exercised;
display.width/height would change the reference size instead). Output: build/evidence/title/<size>/."""
import os,subprocess,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,key,ROOT

def press(run,name):
    # Hold the key until the engine reports it: a tap shorter than a frame can be missed at low fps.
    start=run.log.stat().st_size;key(name,1)
    try:
        deadline=time.monotonic()+10
        while 'SHELL_INPUT' not in run.log.read_text()[start:]:
            if time.monotonic()>deadline:raise RuntimeError('Engine never acknowledged '+name)
            time.sleep(.01)
    finally:key(name,0)
def capture(out,name): subprocess.run(['import','-window','root','-define','png:compression-level=1',str(out/(name+'.png'))],check=True,timeout=30)
def main():
    size=sys.argv[2] if len(sys.argv)>2 else '1280x720'
    out=ROOT/'build/evidence/title'/size;out.mkdir(parents=True,exist_ok=True)
    run=Run('title-'+size,'title-shots-'+size+'-'+str(os.getpid()),('--config=racing.menu_window='+size,))
    menu_probe.run=run
    try:
        run.wait('SHELL_STATE INTRO');t0=time.monotonic()
        # Wall-clock timeline: open, four genre hits, collapse/flash, logo impact, underline, tagline.
        for at,name in ((.5,'intro-1-open'),(1.6,'intro-2-metal'),(2.5,'intro-3-synth'),(3.5,'intro-4-punk'),(4.4,'intro-5-funk'),
                        (5.05,'intro-6-collapse'),(5.5,'intro-7-impact'),(6.5,'intro-8-logo'),(7.3,'intro-9-tagline')):
            late=time.monotonic()-t0-at
            # Large windows rasterize slowly under Xvfb; skip frames whose moment has already passed.
            if late>.8:print('SKIPPED late frame',name,'%.1f s late'%late);continue
            time.sleep(max(0,-late));capture(out,name)
        run.wait('SHELL_STATE TITLE',25);run.wait('SHELL_SCENE showcase',40)
        time.sleep(2.6);capture(out,'title')
        press(run,'Return');time.sleep(.1);capture(out,'title-leaving')
        run.wait('SHELL_STATE MAIN_MENU');time.sleep(.7);capture(out,'main-menu')
        print('TITLE SHOTS',size,'->',out)
    finally:
        run.close()
        for line in run.log.read_text().splitlines():
            if 'SHELL_SAVE_PATH ' in line:
                save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
if __name__=='__main__':main()
