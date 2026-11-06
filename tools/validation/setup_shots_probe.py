#!/usr/bin/env python3
"""Race Setup screenshots and interaction checks at one window size:
./tools/defold setup-shots [--sizes 1280x720,1920x1080,2560x1440] [--cases difficulty,assists,settings,rebuild]

difficulty: all five tiers select immediately, Start is one Down away, and selection/focus survive Driving Assists.
assists:    both toggles flip ON/OFF visually and in the profile, Left/Right on BACK never leaves the screen, Back returns.
settings:   Driving Assists opened from Settings keeps its own kicker/colour and returns to Settings.
Each case also asserts the SHELL_NODES budget. Output: build/evidence/setup/<size>/."""
import os,subprocess,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,ROOT
from select_shots_probe import press,capture

BUDGET=240
def session(size,label,steps,out):
    extra=['--config=racing.menu_window='+size,'--config=racing.boot_mode=track_select']
    run=Run('setup-%s-%s'%(label,size),'setup-shots-%s-%s-%d'%(label,size,os.getpid()),extra)
    menu_probe.run=run
    def wait(marker,timeout=50):run.wait(marker,timeout);time.sleep(.3)
    def shot(name):time.sleep(1.1);capture(out,label+'-'+name)
    def key(name):press(run,name)
    try:
        wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_SCENE showcase');time.sleep(1.2)
        steps(run,wait,shot,key)
        nodes=[int(l.split()[-1]) for l in run.log.read_text().splitlines() if 'SHELL_NODES DIFFICULTY' in l or 'SHELL_NODES ASSISTS' in l]
        assert nodes and max(nodes)<=BUDGET,'setup view node budget: %s'%nodes
        print('SETUP SHOTS',size,label,'max nodes',max(nodes))
    finally:
        run.close()
        for line in run.log.read_text().splitlines():
            if 'SHELL_SAVE_PATH ' in line:
                save=Path(line.split('SHELL_SAVE_PATH ',1)[1])
                if save.is_dir():save.rmdir()
                else:save.unlink(missing_ok=True)
                Path(str(save)+'.backup').unlink(missing_ok=True)

def to_difficulty(wait,key):
    key('Return');key('Return');wait('SHELL_STATE DIFFICULTY')

def difficulty(run,wait,shot,key):
    to_difficulty(wait,key)
    shot('default')
    key('Left');wait('SHELL_DIFFICULTY opening_act');shot('selected-opening-act')
    key('Left');wait('SHELL_DIFFICULTY warm_up');shot('selected-warm-up')
    for tier in ('opening_act','headliner','encore','legendary_set'):
        key('Right');wait('SHELL_DIFFICULTY '+tier)
    shot('selected-legendary-set')
    key('Down');wait('SHELL_FOCUS DIFFICULTY 6');shot('focus-start-race')
    key('Left');wait('SHELL_FOCUS DIFFICULTY 7');shot('focus-driving-assists')
    key('Left');wait('SHELL_FOCUS DIFFICULTY 8');key('Left');shot('focus-back')
    key('Right');wait('SHELL_FOCUS DIFFICULTY 7')
    key('Return');wait('SHELL_STATE ASSISTS');shot('assists-from-setup')
    key('Escape');wait('SHELL_STATE DIFFICULTY');wait('SHELL_FOCUS DIFFICULTY 7');shot('after-assists')
    assert 'SHELL_STATE RACE_LOADING' not in run.log.read_text(),'selection and assists must not start a race'

def assists(run,wait,shot,key):
    to_difficulty(wait,key)
    key('Down');key('Left')
    wait('SHELL_FOCUS DIFFICULTY 7');key('Return');wait('SHELL_STATE ASSISTS');shot('default')
    key('Return');wait('SHELL_ASSIST auto_recovery=false');shot('recovery-off')
    key('Down');wait('SHELL_FOCUS ASSISTS 2');key('Right');wait('SHELL_ASSIST track_guidance=false');shot('both-off')
    key('Left');wait('SHELL_ASSIST track_guidance=true')
    key('Down');wait('SHELL_FOCUS ASSISTS 3');shot('focus-back')
    before=run.log.read_text().count('SHELL_STATE ')
    key('Left');key('Right');time.sleep(.4)
    assert run.log.read_text().count('SHELL_STATE ')==before,'left/right on BACK must not leave Driving Assists'
    key('Escape');wait('SHELL_STATE DIFFICULTY')

def settings(run,wait,shot,key):
    key('Escape');wait('SHELL_STATE MAIN_MENU')      # the boot stage is the world card: Escape leaves for the main menu
    menu_probe.main_focus(run,'settings',key)
    key('Return');wait('SHELL_STATE SETTINGS')
    for category in ('controls','graphics','gameplay'):
        key('Tab');wait('SHELL_SETTINGS '+category);time.sleep(.3)
    key('Return');wait('SHELL_STATE ASSISTS');shot('from-settings')
    key('Escape');wait('SHELL_STATE SETTINGS')

def rebuild(run,wait,shot,key):
    """A failed save flips state.error, which rebuilds the screen: focus must survive and the error must show."""
    to_difficulty(wait,key)
    key('Down');key('Left')
    wait('SHELL_FOCUS DIFFICULTY 7');key('Return');wait('SHELL_STATE ASSISTS')
    save=Path(next(l for l in run.log.read_text().splitlines() if 'SHELL_SAVE_PATH ' in l).split('SHELL_SAVE_PATH ',1)[1])
    for victim in (save,Path(str(save)+'.backup')):victim.unlink(missing_ok=True)
    save.mkdir(parents=True)                      # a directory where the profile file belongs makes saving fail
    key('Down');wait('SHELL_FOCUS ASSISTS 2')
    views=run.log.read_text().count('SHELL_VIEW ASSISTS')
    key('Return');wait('SHELL_ASSIST track_guidance=false');time.sleep(1.2)
    text=run.log.read_text()
    assert text.count('SHELL_VIEW ASSISTS')>views,'a failed save must rebuild the screen so the error shows'
    focus=[l for l in text.splitlines() if 'SHELL_FOCUS ASSISTS' in l][-1]
    assert focus.split()[-1]=='2','focus must survive the rebuild: '+focus
    shot('save-failed')

CASES={'difficulty':difficulty,'assists':assists,'settings':settings,'rebuild':rebuild}
def main():
    size=sys.argv[2] if len(sys.argv)>2 else '1280x720'
    only=sys.argv[3].split(',') if len(sys.argv)>3 else list(CASES)
    out=ROOT/'build/evidence/setup'/size;out.mkdir(parents=True,exist_ok=True)
    for label in only:session(size,label,CASES[label],out)
    print('SETUP SHOTS',size,'->',out)
if __name__=='__main__':main()
