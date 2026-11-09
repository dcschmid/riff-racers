#!/usr/bin/env python3
"""World/track select screenshots at one window size: ./tools/defold select-shots [--sizes 1280x720,1920x1080].

Three isolated profiles per size, seeded through racing.menu_campaign (probe-only; it applies synthetic finishes
via the real campaign rules): fresh (first track open, rest locked), mixed (bronze/silver/best-5th/locked) and
perfect (all gold). Also asserts that confirming a locked track never leaves TRACK_SELECT. Output: build/evidence/select/<size>/."""
import os,subprocess,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,key,ROOT

CASES={
    'fresh':('',[('shot','world'),('key','Return'),('wait','track'),('shot','track-1-unlocked'),('key','Right'),('shot','track-2-locked'),
                 ('locked_confirm',),('key','Down'),('shot','track-2-focus-change-world')]),
    'mixed':('iron_chorus:3,razorline_riot:2,cathedral_of_ash:5',[('shot','world'),('key','Return'),('wait','track'),('shot','track-3-best-5th'),
                 ('key','Left'),('shot','track-2-silver'),('key','Left'),('shot','track-1-bronze'),('key','Right'),('key','Right'),('key','Right'),('shot','track-4-locked')]),
    'perfect':('iron_chorus:1,razorline_riot:1,cathedral_of_ash:1,machine_reign:1,frostfire_run:1',[('shot','world-all-gold'),('key','Return'),('wait','track'),('shot','track-5-gold')]),
}
def press(run,name):
    # The engine samples key state once per frame, so a press and release (or two quick presses of the same
    # key) inside one slow software-rendered frame merge. Wait for the engine to log both edges.
    def acknowledged(prefix,start):
        deadline=time.monotonic()+30
        while prefix not in run.log.read_text()[start:]:
            if run.process.poll() is not None:raise RuntimeError('Engine exited (%s) while sending %s'%(run.process.returncode,name))
            if time.monotonic()>deadline:raise RuntimeError('Engine never acknowledged %s (%s)'%(name,prefix))
            time.sleep(.01)
    start=run.log.stat().st_size;key(name,1)
    try:acknowledged('SHELL_INPUT',start)
    finally:key(name,0)
    acknowledged('SHELL_RELEASE',start);time.sleep(.2)
def capture(out,name): subprocess.run(['import','-window','root','-define','png:compression-level=1',str(out/(name+'.png'))],check=True,timeout=30)
def session(size,label,seed,steps,out):
    extra=['--config=racing.menu_window='+size,'--config=racing.boot_mode=track_select']
    if seed:extra.append('--config=racing.menu_campaign='+seed)
    run=Run('select-%s-%s'%(label,size),'select-shots-%s-%s-%d'%(label,size,os.getpid()),extra)
    menu_probe.run=run
    try:
        run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_SCENE showcase');time.sleep(1.5)
        text=run.log.read_text()
        assert 'SHELL_CAMPAIGN_PROFILE' in text,'campaign profile line missing'
        for step in steps:
            if step[0]=='shot':time.sleep(1.1);capture(out,label+'-'+step[1])
            elif step[0]=='key':press(run,step[1])
            elif step[0]=='wait':run.wait('SHELL_VIEW TRACK_SELECT '+step[1]);time.sleep(.3)
            elif step[0]=='locked_confirm':
                before=run.log.read_text().count('SHELL_STATE ');press(run,'Return');run.wait('SHELL_LOCKED razorline_riot');press(run,'Return');time.sleep(.6)
                after=run.log.read_text()
                assert after.count('SHELL_STATE ')==before and 'SHELL_STATE DIFFICULTY' not in after,'a locked track must not start race setup'
                capture(out,label+'-locked-confirm-shake')
        nodes=[int(l.split()[-1]) for l in run.log.read_text().splitlines() if 'SHELL_NODES TRACK_SELECT' in l]
        assert nodes and max(nodes)<=1000,'select view node budget: %s'%nodes
        print('SELECT SHOTS',size,label,'max nodes',max(nodes))
    finally:
        run.close()
        for line in run.log.read_text().splitlines():
            if 'SHELL_SAVE_PATH ' in line:
                save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
def main():
    size=sys.argv[2] if len(sys.argv)>2 else '1280x720'
    only=sys.argv[3].split(',') if len(sys.argv)>3 else list(CASES)
    out=ROOT/'build/evidence/select'/size;out.mkdir(parents=True,exist_ok=True)
    for label in only:
        seed,steps=CASES[label]
        session(size,label,seed,steps,out)
    print('SELECT SHOTS',size,'->',out)
if __name__=='__main__':main()
