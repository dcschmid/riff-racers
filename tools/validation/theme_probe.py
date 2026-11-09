#!/usr/bin/env python3
"""Native decorative themes: identical actions, bounds, focus and real race launch across data-only palettes.

Run after ./tools/defold build with xvfb-run, engine path and optional window size.
All fixtures are debug-only; each process uses and removes its own profile.
"""
import json,os,re,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,ROOT
from select_shots_probe import press,capture

def reports(run):
    return [json.loads(line.split('UI_THEME ',1)[1]) for line in run.log.read_text().splitlines() if 'UI_THEME {' in line]

def latest(run,screen):
    return next(row for row in reversed(reports(run)) if row['screen']==screen)

def contract(row):
    return {k:row[k] for k in ('buttons','focus','primary','warning','focus_color')}

def clean(run):
    run.close()
    for line in run.log.read_text().splitlines():
        if 'SHELL_SAVE_PATH ' in line:
            save=Path(line.split('SHELL_SAVE_PATH ',1)[1])
            save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)

def journey(mode,size,out):
    extra=['--config=racing.menu_window='+size,'--config=racing.boot_mode=track_select',
        '--config=racing.ui_theme_probe='+mode]
    run=Run('theme-'+mode+'-'+size,'theme-%s-%s-%s'%(mode,size,os.getpid()),extra)
    menu_probe.run=run
    found={}
    def wait(marker):run.wait(marker);time.sleep(.45)
    def collect(screen,label=None):
        row=latest(run,screen);found[label or screen]=row
        time.sleep(.6);capture(out,mode+'-'+(label or screen).lower())
        return row
    try:
        wait('SHELL_VIEW TRACK_SELECT world');run.wait('SHELL_SCENE showcase');collect('TRACK_SELECT','world')
        press(run,'Return');wait('SHELL_VIEW TRACK_SELECT track');collect('TRACK_SELECT','track')
        press(run,'Return');wait('SHELL_STATE DIFFICULTY');collect('DIFFICULTY')
        # Fresh menu profiles intentionally start at Headliner. Select through the real menu API.
        press(run,'Left');wait('SHELL_DIFFICULTY opening_act')
        press(run,'Left');wait('SHELL_DIFFICULTY warm_up')
        press(run,'Right');wait('SHELL_DIFFICULTY opening_act')
        press(run,'Left');wait('SHELL_DIFFICULTY warm_up')
        press(run,'Return');wait('SHELL_RACE_PHASE racing');collect('HUD')
        press(run,'Escape');wait('SHELL_STATE PAUSE');collect('PAUSE')
        menu_probe.pause_focus(run,'help',lambda name:press(run,name))
        press(run,'Return');wait('SHELL_STATE HELP');collect('HELP')
        press(run,'Escape');wait('SHELL_STATE PAUSE')
        # Resume is first, Settings second. Settings always uses Default even with a world-theme fixture.
        menu_probe.pause_focus(run,'pause_settings',lambda name:press(run,name))
        press(run,'Return');wait('SHELL_STATE SETTINGS');collect('SETTINGS')
        press(run,'Escape');wait('SHELL_STATE PAUSE')
        press(run,'Escape');wait('SHELL_STATE RACE')
        text=run.log.read_text()
        assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text
        nodes=[int(m) for m in re.findall(r'HUD_NODES (\d+)',text)]
        assert nodes and max(nodes)<1000,'Solo HUD node budget (the GUI limit in hud.gui is 1024): %s'%nodes
        assert found['HUD']['race']=={'racers':12,'laps':3,'difficulty':'warm_up'},'race rules changed'
        assert len(re.findall(r'SHELL_STATE RACE_LOADING',text))==1,'exactly one launch'
        print('THEME JOURNEY',mode,size,'PASS',flush=True)
        return found
    finally:clean(run)

def result(mode,size,out):
    extra=['--config=racing.menu_window='+size,'--config=racing.boot_mode=results',
        '--config=racing.ui_theme_probe='+mode,'--config=racing.menu_results=track=iron_chorus,pos=1,grid=12,difficulty=warm_up']
    run=Run('theme-result-'+mode+'-'+size,'theme-result-%s-%s-%s'%(mode,size,os.getpid()),extra)
    menu_probe.run=run
    try:
        run.wait('SHELL_REVEAL ready');run.wait('SHELL_REVEAL done',30);time.sleep(.5)
        row=latest(run,'RESULTS');capture(out,mode+'-results')
        from results_shots_probe import choose
        choose(run,'main_menu');press(run,'Return');run.wait('SHELL_STATE MAIN_MENU');time.sleep(.6)
        main=latest(run,'MAIN_MENU');capture(out,mode+'-main-menu')
        return {'RESULTS':row,'MAIN_MENU':main}
    finally:clean(run)

def main():
    size=sys.argv[2] if len(sys.argv)>2 else '1280x720'
    out=ROOT/'build/evidence/themes'/size;out.mkdir(parents=True,exist_ok=True)
    baseline=None;summary={}
    for mode in ('default','metal','alternate','invalid'):
        rows=journey(mode,size,out);rows.update(result(mode,size,out))
        expected={'default':'default','metal':'metal','alternate':'qa','invalid':'default'}[mode]
        for screen,row in rows.items():
            assert row['id']==('default' if screen in ('SETTINGS','MAIN_MENU') else expected),(mode,screen,row['id'])
            if baseline:assert contract(row)==contract(baseline[screen]),(mode,screen,'Core contract changed')
        if baseline is None:baseline=rows
        if mode=='invalid':
            for screen,row in rows.items():
                assert row['accent']==baseline[screen]['accent'] and row['background']==baseline[screen]['background'],'invalid fallback mismatch'
        summary[mode]=rows
    (out/'contracts.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('THEME CONTRACTS',size,'PASS: actions, bounds, focus, Core roles and fallback; ->',out,flush=True)

if __name__=='__main__':main()
