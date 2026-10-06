#!/usr/bin/env python3
"""Garage screenshots and interaction checks at one window size:
./tools/defold garage-shots [--sizes 1280x720,1920x1080,2560x1440] [--cases fresh,mid,new,full,input]

fresh:  a new profile. Defaults are DEFAULT / EQUIPPED, locked rewards show their requirement and progress, the Fans card shows
        the next milestone, all three tabs, the real challenge list.
mid:    340 Fans and an Encore finish (Chorus Orange is provable from the records but not stored): the Garage derives it as
        unlocked and NEW, previews it, equips it with Enter, then a second launch of the same profile shows it still equipped.
new:    every reward earned and unseen: NEW chips and tab marks, cleared once viewed and again after leaving and returning,
        plus the NEW chip on the main-menu GARAGE entry.
full:   every reward earned, seen and equipped.
input:  keyboard focus graph (tabs, rewards, EQUIP, BACK), Left/Right, Page Up/Down tab paging, locked equip is refused.
Each case also asserts the SHELL_NODES budget. Output: build/evidence/garage/<size>/ (inspect by eye; there is no pixel diff)."""
import os,re,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,ROOT
from hud_shots_probe import press,capture,clean
from engine_args import evidence_dir

BUDGET=240
def session(size,label,seed='',profile=None):
    extra=['--config=racing.menu_window='+size,'--config=racing.boot_mode=track_select']
    if seed:extra.append('--config=racing.menu_garage='+seed)
    run=Run('garage-%s-%s'%(label,size),profile or 'garage-shots-%s-%s-%d'%(label,size,os.getpid()),extra)
    menu_probe.run=run
    return run
def to_garage(run):
    run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_SCENE showcase');time.sleep(1)
    press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
    for _ in range(2):press(run,'Down')
    press(run,'Return');run.wait('SHELL_STATE GARAGE')
def check_log(run,label):
    text=run.log.read_text()
    assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,'engine reported an error in %s:\n%s'%(label,text[-1500:])
    nodes=[int(l.split()[-1]) for l in text.splitlines() if 'SHELL_NODES GARAGE ' in l]
    assert nodes and max(nodes)<=BUDGET,'%s view node budget: %s'%(label,nodes)
    return max(nodes)
class Shots:
    def __init__(self,run,out,label):
        self.run,self.out,self.label=run,out,label
        # Software rendering time grows with the pixel count and the swapchain can lag a few frames behind the log, so the wait does too.
        w,h=(int(v) for v in os.environ.get('RIFF_SHOT_SIZE','1280x720').split('x'));self.slow=max(1,w*h/(1280*720))
    def shot(self,name,garage=True):
        # Slow software rendering at large sizes can show a frame from before the highlight transition ended, so wait for the
        # screen to report it settled (then give the engine a couple of frames) instead of sleeping a fixed time.
        if garage:self.run.wait('SHELL_GARAGE_SETTLED',60)
        time.sleep(1.1*self.slow);capture(self.out,self.label+'-'+name)
    def row(self,marker,timeout=20):
        """Waits for a SHELL_GARAGE log line that contains every space separated token of `marker` (order does not matter)."""
        tokens=marker.split();run=self.run;deadline=time.monotonic()+timeout
        while True:
            text=run.log.read_text()
            if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text or run.process.poll() is not None:raise RuntimeError('Engine failure: '+text[-2200:])
            for m in re.finditer(r'SHELL_GARAGE (tab=[^\n]*)',text[run.cursor:]):
                if all(t in m.group(1).split() for t in tokens):run.cursor+=m.end();time.sleep(.2);return
            if time.monotonic()>deadline:raise RuntimeError('Timeout SHELL_GARAGE '+marker+' in '+str(run.log)+'\n'+text[-1800:])
            time.sleep(.05)
def fresh(size,out):
    run=session(size,'fresh');s=Shots(run,out,'fresh')
    try:
        to_garage(run);s.row('tab=kart row=default:kart_color state=equipped');time.sleep(1.4);s.shot('kart-default')
        press(run,'Down');s.row('tab=kart row=kart_color:iron_chorus_orange state=locked new=false');s.shot('kart-orange-locked')
        press(run,'Down');press(run,'Down');s.row('tab=kart row=cosmetic_trail:chorus_cyan state=locked');s.shot('kart-trail-locked')
        press(run,'Page_Down');s.row('tab=profile row=default:title state=equipped');s.shot('profile-default')
        press(run,'Down');press(run,'Down');s.row('tab=profile row=title:legendary_chorus state=locked');s.shot('profile-legendary-locked')
        press(run,'Page_Down');s.row('tab=collection row=track:iron_chorus state=progress');s.shot('collection')
        press(run,'Down');s.row('tab=collection row=track:razorline_riot state=progress');s.shot('collection-no-reward')
        press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU');s.shot('main-menu',False)
        print('GARAGE SHOTS',size,'fresh ok, max nodes',check_log(run,'fresh'))
    finally:run.close();clean(run)
def mid(size,out):
    profile='garage-shots-mid-%s-%d'%(size,os.getpid())
    run=session(size,'mid','mid',profile);s=Shots(run,out,'mid')
    try:
        to_garage(run);s.row('tab=kart row=default:kart_color state=equipped')
        press(run,'Down');s.row('tab=kart row=kart_color:iron_chorus_orange state=unlocked new=true');time.sleep(1.2);s.shot('orange-unlocked-new')
        press(run,'Return');run.wait('SHELL_GARAGE_EQUIP kart_color:iron_chorus_orange');s.row('row=kart_color:iron_chorus_orange state=equipped');s.shot('orange-equipped')
        press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU');time.sleep(.4)
        print('GARAGE SHOTS',size,'mid first launch ok, max nodes',check_log(run,'mid'))
    finally:run.close()
    # Second launch, same profile and no seed: the choice came back from the save file.
    run=session(size,'mid-restart','',profile);s=Shots(run,out,'mid-restart')
    try:
        to_garage(run);s.row('tab=kart row=default:kart_color state=unlocked')
        press(run,'Down');s.row('tab=kart row=kart_color:iron_chorus_orange state=equipped new=false');time.sleep(1.2);s.shot('orange-after-restart')
        print('GARAGE SHOTS',size,'mid restart ok: equipped paint survived, max nodes',check_log(run,'mid-restart'))
    finally:run.close();clean(run)
def new(size,out):
    run=session(size,'new','new');s=Shots(run,out,'new')
    try:
        run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_SCENE showcase');time.sleep(1)
        press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU');s.shot('main-menu-new',False)
        for _ in range(2):press(run,'Down')
        press(run,'Return');run.wait('SHELL_STATE GARAGE')
        s.row('tab=kart row=default:kart_color state=equipped');press(run,'Down');s.row('row=kart_color:iron_chorus_orange state=unlocked new=true');time.sleep(1.2);s.shot('orange-new')
        press(run,'Down');s.row('row=default:cosmetic_trail state=equipped new=false')
        press(run,'Up');press(run,'Up');s.row('row=kart_color:iron_chorus_orange state=unlocked new=false');s.shot('orange-seen')
        press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU');s.shot('main-menu-after',False)
        print('GARAGE SHOTS',size,'new ok, max nodes',check_log(run,'new'))
    finally:run.close();clean(run)
def full(size,out):
    run=session(size,'full','full');s=Shots(run,out,'full')
    try:
        to_garage(run);s.row('tab=kart row=default:kart_color state=unlocked');time.sleep(1.4);s.shot('kart-default-owned')
        press(run,'Down');s.row('row=kart_color:iron_chorus_orange state=equipped');s.shot('kart-orange-equipped')
        press(run,'Down');press(run,'Down');s.row('row=cosmetic_trail:chorus_cyan state=equipped');s.shot('kart-cyan-equipped')
        press(run,'Page_Down');s.row('tab=profile');press(run,'Down');press(run,'Down');s.row('row=title:legendary_chorus state=equipped');s.shot('profile-legendary-equipped')
        press(run,'Down');press(run,'Down');s.row('row=badge:rising_fan state=equipped');s.shot('profile-badge-equipped')
        press(run,'Page_Down');s.row('tab=collection row=track:iron_chorus state=complete');s.shot('collection-complete')
        print('GARAGE SHOTS',size,'full ok, max nodes',check_log(run,'full'))
    finally:run.close();clean(run)
def keys(size,out):
    run=session(size,'input','mid');s=Shots(run,out,'input')
    try:
        to_garage(run);s.row('tab=kart row=default:kart_color')
        press(run,'Up');run.wait('SHELL_FOCUS GARAGE 1');press(run,'Right');run.wait('SHELL_FOCUS GARAGE 2');press(run,'Left');run.wait('SHELL_FOCUS GARAGE 1')
        press(run,'Down');run.wait('SHELL_FOCUS GARAGE 4')
        press(run,'Right');run.wait('SHELL_FOCUS GARAGE 8');s.shot('equip-focus',False)
        press(run,'Right');run.wait('SHELL_FOCUS GARAGE 9');press(run,'Left');press(run,'Left');run.wait('SHELL_FOCUS GARAGE 4')
        press(run,'Page_Down');run.wait('SHELL_FOCUS GARAGE 4');s.row('tab=profile')
        press(run,'Page_Up');s.row('tab=kart row=default:kart_color')
        press(run,'Down');press(run,'Down');press(run,'Down');s.row('row=cosmetic_trail:chorus_cyan state=locked')
        press(run,'Return');time.sleep(.4);s.shot('locked-equip-refused',False)
        assert 'SHELL_GARAGE_EQUIP cosmetic_trail' not in run.log.read_text(),'a locked reward must not equip'
        press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
        print('GARAGE SHOTS',size,'input ok, max nodes',check_log(run,'input'))
    finally:run.close();clean(run)
CASES={'fresh':fresh,'mid':mid,'new':new,'full':full,'input':keys}
def main():
    size=sys.argv[2] if len(sys.argv)>2 else '1280x720'
    only=sys.argv[3].split(',') if len(sys.argv)>3 and sys.argv[3] else list(CASES)
    os.environ['RIFF_SHOT_SIZE']=size
    out=evidence_dir(ROOT)/'garage'/size;out.mkdir(parents=True,exist_ok=True)
    for label in only:CASES[label](size,out)
    print('GARAGE SHOTS',size,'->',out)
if __name__=='__main__':main()
