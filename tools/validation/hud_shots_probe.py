#!/usr/bin/env python3
"""In-race HUD screenshots and checks per window size: ./tools/defold hud-shots [--sizes 1280x720,1920x1080,2560x1440].

Cases (default: live,preview; ./tools/defold hud-shots --cases live,preview,finish):
  live     real shell route into a race, then drive: covered intro, countdown, GO, racing, pause/resume, retry.
           Asserts the node budget, the retry reset and that the engine reported no script/resource error.
  preview  scripted synthetic sessions (racing.hud_preview): every callout, start sequence, groove states, finish card;
           includes bright (frostfire) and red-accent (razorline) tracks.
  drive    autoplay laps with a shot every ~3 HUD seconds (guidance arrow vs the corner being taken).
  finish   autoplay a full race (minutes): finish card, hand-off to RESULTS exactly once.
  weather  real clear/rain/snow/dark races; capture after GO has cleared, using explicit weather and seed.
Shots go to build/evidence/hud/<size>/ and are inspected by eye; there is no pixel diff. The window is resized with
racing.menu_window, so run under Xvfb sized to at least the requested window (./tools/defold does)."""
import os,subprocess,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,key,ROOT
from pause_probe import focus as pause_focus

def press(run,name):
    # The engine samples key state once per frame; wait for it to log both edges (see results_shots_probe.py).
    def acknowledged(prefix,start):
        deadline=time.monotonic()+30
        while prefix not in run.log.read_text()[start:]:
            if run.process.poll() is not None:raise RuntimeError('Engine exited (%s) while sending %s'%(run.process.returncode,name))
            if time.monotonic()>deadline:raise RuntimeError('Engine never acknowledged %s (%s)'%(name,prefix))
            time.sleep(.01)
    start=len(run.log.read_text());key(name,1)      # characters, not bytes: one "•" in the log and a byte offset would skip the answer
    try:acknowledged('SHELL_INPUT',start)
    finally:key(name,0)
    acknowledged('SHELL_RELEASE',start);time.sleep(.15)
def capture(out,name): subprocess.run(['import','-window','root','-define','png:compression-level=1',str(out/(name+'.png'))],check=True,timeout=30)
def capture_fast(out,name,size):
    """One frame straight from the X display (ffmpeg x11grab): fast enough for a three-second countdown."""
    subprocess.run(['ffmpeg','-v','error','-y','-f','x11grab','-video_size',size,'-i',os.environ['DISPLAY'],'-frames:v','1',str(out/(name+'.png'))],check=True,timeout=30)
def clean(run):
    for line in run.log.read_text().splitlines():
        if 'SHELL_SAVE_PATH ' in line:
            save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
def check_log(run,label):
    text=run.log.read_text()
    assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,'engine reported an error in '+label+':\n'+text[-1500:]
    nodes=[int(l.split()[-1]) for l in text.splitlines() if 'HUD_NODES ' in l]
    assert nodes and max(nodes)<1000,'HUD node budget (%s)'%nodes
    return nodes
def to_race(run):
    """Real shell route: track select -> difficulty -> loading -> intro, so the HUD sees shell_reveal and the intro."""
    run.wait('SHELL_STATE TRACK_SELECT')
    # The world stage departs through a guarded 0.2 s leave: a second press inside it is ignored, so wait for the track stage.
    press(run,'Return');run.wait('SHELL_VIEW TRACK_SELECT track')
    press(run,'Return');run.wait('SHELL_STATE DIFFICULTY');time.sleep(.6)      # a Confirm <0.4 s after the previous one on a fresh screen is a double tap (UI sprint 2, package 02)
    press(run,'Down')
    press(run,'Return');run.wait('SHELL_STATE RACE_LOADING')
def live(size,out):
    run=Run('hud-live-'+size,'hud-shots-%s-%d'%(size,os.getpid()),('--config=racing.menu_window='+size,'--config=racing.boot_mode=track_select'))
    menu_probe.run=run
    try:
        to_race(run)
        run.wait('SHELL_STATE RACE_INTRO');time.sleep(.5);capture(out,'live-intro-covered')
        run.wait('SHELL_RACE_PHASE countdown');time.sleep(.45);capture(out,'live-countdown-a')
        time.sleep(1.0);capture(out,'live-countdown-b')
        run.wait('SHELL_RACE_PHASE racing',15);time.sleep(.3);capture(out,'live-go')
        key('w',1);time.sleep(2.0);capture(out,'live-racing-a');time.sleep(5.0);capture(out,'live-racing-b')
        key('w',0)
        press(run,'Escape');run.wait('SHELL_STATE PAUSE');time.sleep(.3);capture(out,'live-pause')
        press(run,'Escape');run.wait('SHELL_STATE RACE');time.sleep(.12);capture(out,'live-resume');time.sleep(.6);capture(out,'live-resumed')
        # Retry replaces the session: the HUD must start clean and replay its intro.
        press(run,'Escape');run.wait('SHELL_STATE PAUSE');pause_focus(run,'retry',lambda name:press(run,name));press(run,'Return')
        run.wait('SHELL_CONFIRM retry');press(run,'Right');press(run,'Return')
        run.wait('SHELL_STATE RACE');run.wait('SHELL_RACE_PHASE countdown');time.sleep(.3);capture(out,'live-retry-countdown')
        text=run.log.read_text()
        assert text.count('HUD_RESET')>=2,'retry must reset the HUD model (HUD_RESET x%d)'%text.count('HUD_RESET')
        nodes=check_log(run,'live '+size)
        print('HUD SHOTS',size,'live ok, HUD nodes',max(nodes))
    finally:
        key('w',0);run.close();clean(run)
def finish(size,out):
    """Autoplay race to the end: the HUD owns the finish card, then RESULTS takes over without a duplicate."""
    run=Run('hud-finish-'+size,'hud-finish-%s-%d'%(size,os.getpid()),('--config=racing.menu_window='+size,'--config=racing.boot_mode=track_select','--config=racing.autoplay=1'))
    menu_probe.run=run
    try:
        to_race(run)
        run.wait('SHELL_RACE_PHASE racing',60);time.sleep(6);capture(out,'finish-racing')
        run.wait('HUD_FINISH',420);time.sleep(.3);capture(out,'finish-card')
        run.wait('SHELL_STATE RESULTS',10)
        text=run.log.read_text()
        assert text.count('SHELL_STATE RACE_FINISH')==1,'a single RACE_FINISH state'
        assert text.count('HUD_FINISH\n')==1 or text.count('HUD_FINISH')>=1,'the HUD shows its finish card'
        assert text.index('HUD_FINISH')<text.index('SHELL_STATE RESULTS'),'the HUD finish card comes before RESULTS'
        assert text.index('SHELL_STATE RACE_FINISH')<text.index('SHELL_STATE RESULTS'),'RACE_FINISH precedes RESULTS'
        nodes=check_log(run,'finish '+size)
        print('HUD SHOTS',size,'finish ok, HUD nodes',max(nodes))
    finally:
        run.close();clean(run)
def drive(size,out):
    """Autoplay laps with periodic shots: the guidance arrow should lean toward the corner the car is steering into."""
    run=Run('hud-drive-'+size,'hud-drive-%s-%d'%(size,os.getpid()),('--config=racing.menu_window='+size,'--config=racing.boot_mode=track_select','--config=racing.autoplay=1'))
    menu_probe.run=run
    try:
        to_race(run)
        run.wait('SHELL_RACE_PHASE racing',60)
        for i in range(12):
            run.wait('HUD_CLOCK %d'%(4+i*3),120);capture(out,'drive-%02d'%i)
        check_log(run,'drive '+size)
        print('HUD SHOTS',size,'drive ok')
    finally:
        run.close();clean(run)
# Scripted scenarios (game/ui/hud/preview.lua): (scenario, track, [(marker or None, seconds to wait after it, shot or None)]).
# Markers are printed in HUD time (HUD_CLOCK n, HUD_HOLD kind, HUD_DIGIT n, HUD_GO, HUD_FINISH_HOLD): the engine runs
# slowly under Xvfb once screenshots start, so waiting in wall-clock seconds would capture the wrong animation state.
PREVIEWS=[
    ('race','iron_chorus',[('HUD_CLOCK 2',.05,'race-iron-chorus')]),
    ('race','frostfire_run',[('HUD_CLOCK 2',.05,'race-frostfire-bright')]),
    ('race','razorline_riot',[('HUD_CLOCK 2',.05,'race-razorline-red')]),
    ('start','iron_chorus',[('HUD_DIGIT 3',.05,'start-3'),('HUD_DIGIT 2',.05,'start-2'),('HUD_DIGIT 1',.05,'start-1'),('HUD_GO',.05,'start-go')]),
    ('callouts','iron_chorus',[('HUD_HOLD lap',.15,'callout-lap-best'),('HUD_HOLD checkpoint',.15,'callout-checkpoint'),
        ('HUD_HOLD gained',.15,'callout-gained'),('HUD_HOLD lost',.15,'callout-lost'),
        ('HUD_HOLD amplify_ready',.15,'callout-amplify-ready'),('HUD_HOLD section',.15,'callout-section'),
        ('HUD_HOLD final_lap',.15,'callout-final-lap')]),
    ('callouts','frostfire_run',[('HUD_HOLD lap',.15,'callout-lap-bright'),('HUD_HOLD gained',.15,'callout-gained-bright')]),
    ('rivalry','iron_chorus',[('HUD_HOLD rivalry',.0,'callout-rivalry'),('',.9,'callout-rivalry-b'),('',.9,'callout-rivalry-c'),('',.9,'callout-rivalry-d')]),
    ('wrongway','iron_chorus',[('HUD_HOLD wrong_way',.3,'wrong-way')]),
    ('stuck','iron_chorus',[('HUD_HOLD stuck',.3,'stuck-a'),('HUD_CLOCK 4',.05,'stuck-b'),('HUD_HOLD recovered',.1,'recovered')]),
    ('groove','iron_chorus',[('HUD_CLOCK 3',.05,'groove-building'),('HUD_CLOCK 7',.05,'groove-ready'),('HUD_CLOCK 11',.05,'groove-amplify')]),
    ('finish','iron_chorus',[('HUD_FINISH_HOLD',.05,'finish-card')]),
    ('finish','frostfire_run',[('HUD_FINISH_HOLD',.05,'finish-bright')]),
    ('finish_silver','iron_chorus',[('HUD_FINISH_HOLD',.05,'finish-silver')]),
    ('finish_back','iron_chorus',[('HUD_FINISH_HOLD',.05,'finish-fifth')]),
    # Pit assistant and grid tyre choice (UI sprint 2b): the same frames in FULL and COMPACT (RIFF_EXTRA_CONFIG=racing.hud_detail=COMPACT)
    # prove that a recommendation is never hidden. The scenario reloads every 3.5 s, so the message is always on screen.
    ('assist_dry','iron_chorus',[('HUD_CLOCK 2',.3,'pit-assist-dry')]),
    ('assist_rain','iron_chorus',[('HUD_CLOCK 2',.3,'pit-assist-rain')]),
    ('grid_dry','iron_chorus',[('HUD_CLOCK 2',.3,'grid-tyres-dry')]),
]
def preview(size,out):
    """Every callout, the start sequence and the finish card from scripted sessions (no real race needed)."""
    only=set(filter(None,os.environ.get('HUD_SCENARIOS','').split(',')))   # e.g. HUD_SCENARIOS=finish,finish_silver
    for scenario,track,steps in PREVIEWS:
        if only and scenario not in only:continue
        label='%s-%s'%(scenario,track)
        run=Run('hud-preview-%s-%s'%(label,size),'hud-preview-%s-%s-%d'%(label,size,os.getpid()),
            ('--config=racing.menu_window='+size,'--config=racing.boot_mode=race','--config=racing.track='+track,'--config=racing.hud_preview='+scenario))
        menu_probe.run=run
        try:
            run.wait('SHELL_STATE RACE')
            for marker,delay,shot in steps:
                if marker:run.wait(marker,200)   # HUD time runs slowly under software rendering at large sizes
                time.sleep(delay)
                if shot:capture(out,'preview-'+shot)
            check_log(run,label+' '+size)
        finally:
            run.close();clean(run)
    print('HUD SHOTS',size,'preview ok:',len([p for p in PREVIEWS if not only or p[0] in only]),'scenarios')
def weather(size,out):
    """Actual race sessions with explicit weather; no synthetic HUD state."""
    samples=[('day-clear','iron_chorus','clear','CLEAR'),('rain','iron_chorus','heavy_rain','HEAVY RAIN'),
        ('snow','frostfire_run','heavy_snow','HEAVY SNOW'),('dark','cathedral_of_ash','clear','CLEAR'),
        ('thunderforge-rain','machine_reign','heavy_rain','HEAVY RAIN')]
    for label,track,state,expected in samples:
        run=Run('hud-weather-'+label+'-'+size,'hud-weather-'+label+'-'+str(os.getpid()),
            ('--config=racing.menu_window='+size,'--config=racing.boot_mode=race','--config=racing.track='+track,
             '--config=racing.autoplay=1','--config=racing.weather=on','--config=racing.weather_state='+state,
             '--config=racing.weather_seed=731'))
        menu_probe.run=run
        try:
            # Autoplay starts the countdown itself; sending Confirm here could cancel loading or pause the race.
            run.wait('SHELL_RACE_PHASE racing',60)
            # The HUD clock includes READY/countdown. Wait three more seconds after the racing marker
            # rather than matching an earlier "3" and capturing a start overlay over the weather.
            clock=next(int(line.rsplit(' ',1)[1]) for line in reversed(run.log.read_text().splitlines()) if 'HUD_CLOCK ' in line)
            run.wait('HUD_CLOCK '+str(clock+3),60)
            words=next(line.split('HUD_WEATHER ',1)[1] for line in reversed(run.log.read_text().splitlines()) if 'HUD_WEATHER ' in line)
            assert words.split('|',1)[0]==expected,(label,words)
            capture(out,'weather-'+label)
            check_log(run,'weather '+label)
            print('HUD WEATHER',size,label,expected,flush=True)
        finally:
            run.close();clean(run)
def tactics(size,out):
    """The tyre choice panel on a frozen grid (scripted preview sessions grid_rain / grid_dry / grid_snow: the race never leaves
    "ready", so the shot is deterministic). The real-race path is covered by the assist case and by tests/tyre_choice.lua."""
    for label,track in (('rain-grid','iron_chorus'),('dry-grid','razorline_riot'),('snow-grid','frostfire_run')):
        scenario='grid_'+label.split('-')[0]
        run=Run('hud-tactics-'+label+'-'+size,'hud-tactics-'+label+'-'+str(os.getpid()),
            ('--config=racing.menu_window='+size,'--config=racing.boot_mode=race','--config=racing.track='+track,'--config=racing.hud_preview='+scenario))
        menu_probe.run=run
        try:
            run.wait('SHELL_STATE RACE',120)
            run.wait('HUD_NODES ',120)       # SHELL_STATE RACE_LOADING also matches the marker above; the HUD reports once it really runs
            time.sleep(4)
            capture(out,'tyres-'+label)
            check_log(run,'tactics '+label)
            print('HUD TACTICS',size,label,flush=True)
        finally:
            run.close();clean(run)
def assist(size,out):
    """The pit assistant and the rubber line from scripted racing sessions (assist_dry / assist_rain / assist_snow: nearly spent SPEED
    rubber on a dry, wet and snowy road). The scenario reloads every 3.5 s, so the 5 s message is always up. The real-race path is
    checked by the HUD_PIT log markers (racing.menu_probe) and tests/hud_model.lua."""
    for label,track in (('dry','iron_chorus'),('rain','iron_chorus'),('snow','frostfire_run')):
        run=Run('hud-assist-'+label+'-'+size,'hud-assist-'+label+'-'+str(os.getpid()),
            ('--config=racing.menu_window='+size,'--config=racing.boot_mode=race','--config=racing.track='+track,'--config=racing.hud_preview=assist_'+label))
        menu_probe.run=run
        try:
            run.wait('SHELL_STATE RACE',120)
            run.wait('HUD_PIT',60);time.sleep(1.2)
            capture(out,'assist-'+label+'-a')
            check_log(run,'assist '+label)
            print('HUD ASSIST',size,label,flush=True)
        finally:
            run.close();clean(run)
def tactical(size,out):
    """The tactical states of UI sprint 2, package 10 from scripted racing sessions (see game/ui/hud/preview.lua): a stop asked for with the lane mouth ahead, the next set on the lane, the tyre
    damage callout beside the corner's advice, the last-lap advice, and the controller word for the same recommendation (racing.hud_input=gamepad). HUD_TACTIC_SCENARIOS=a,b limits the run."""
    only=set(filter(None,os.environ.get('HUD_TACTIC_SCENARIOS','').split(',')))
    steps=[('assist_requested','iron_chorus',[],'requested','HUD_PIT PIT ENTRY'),('assist_pick','iron_chorus',[],'pick','HUD_PIT BOX 01'),
        ('assist_final','iron_chorus',[],'final','HUD_PIT STAY OUT'),('assist_damage','iron_chorus',[],'damage','HUD_HOLD tyre_damage'),
        ('assist_dry','iron_chorus',['--config=racing.hud_input=gamepad'],'gamepad','HUD_PIT PIT RECOMMENDED'),('assist_snow','frostfire_run',[],'frost','HUD_PIT FROST'),
        ('assist_steady','iron_chorus',[],'steady','HUD_PIT SPEED 84%'),('assist_steady_wide','iron_chorus',[],'steady-wide','HUD_PIT SPEED 100% / DAMAGED')]
    for scenario,track,extra,label,marker in steps:
        if only and label not in only:continue
        run=Run('hud-tactic-%s-%s'%(label,size),'hud-tactic-%s-%d'%(label,os.getpid()),
            ('--config=racing.menu_window='+size,'--config=racing.boot_mode=race','--config=racing.track='+track,'--config=racing.hud_preview='+scenario,*extra))
        menu_probe.run=run
        try:
            run.wait('SHELL_STATE RACE',120)
            # the scenarios reload on a timer and a reload replays the HUD's intro fade: wait for a full HUD second after the state appeared (HUD time, not wall time), and take the
            # damage shot with the fast grab (the callout is up for 2 s; the slow grab of the other shots came too late)
            run.wait(marker,60)
            if label!='damage':run.wait('HUD_CLOCK 1',30)
            capture_fast(out,'tactic-'+label,size)
            check_log(run,'tactical '+label)
            print('HUD TACTICAL',size,label,flush=True)
        finally:
            run.close();clean(run)
CASES={'live':live,'preview':preview,'drive':drive,'finish':finish,'weather':weather,'tactics':tactics,'assist':assist,'tactical':tactical}
def main():
    engine,size=sys.argv[1],sys.argv[2]
    names=sys.argv[3:] or ['live','preview']
    out=ROOT/'build/evidence/hud'/size;out.mkdir(parents=True,exist_ok=True)
    for name in names:CASES[name](size,out)
if __name__=='__main__':main()
