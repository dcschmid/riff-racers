#!/usr/bin/env python3
"""Responsive-layout audit (UI sprint 2, package 03): real text rectangles, rendered glyph heights and screenshots at one window size.

./tools/defold layout-shots [--sizes 1280x800,1280x720,1920x1080] [--cases main_menu,difficulty,...]   (--label before|after)

Every case boots one shell screen (racing.boot_mode=screen, racing.boot_screen=<STATE>) with racing.layout_audit=1. After the entrance has
settled the engine prints one LAYOUT_ITEM line per visible text node (window pixels, from gui.get_screen_position and the node scales,
see game/ui/common/layout_audit.lua) and the findings of game/ui/common/layout.lua: text that leaves the window (CLIP), text closer than 3 % of the canvas height to the window edge (EDGE, a finding), text inside the tier
margin of its screen (MARGIN, informational), text whose capitals are under 9 px (SMALL) and text rectangles that overlap (OVERLAP). This probe saves the
screenshot, the items and the findings as <screen>.png / <screen>.json under build/evidence/layout/<label>/<size>/, prints one summary
line per case and, with --strict, fails on any CLIP, EDGE, SMALL or OVERLAP (MARGIN stays informational: backgrounds may bleed and a tier margin is a design value).
Case `race` (the HUD) reaches a real race through track select and difficulty. Case `type` is the QA type specimen sheet, whose
glyph heights are measured on the screenshot itself (pixel rows of the capital H) and compared with the engine's number.
Judge screenshots by eye as well: the audit sees text, not shapes."""
import hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,ROOT
from hud_shots_probe import capture,clean
from layout_pixels import cap_in_pixels,summarize_contrast

SCREENS={   # case -> shell state booted directly (the QA sheet pages 'dialog' and 'type' are cases of their own)
    'title':'TITLE','main_menu':'MAIN_MENU','track_select':'TRACK_SELECT','difficulty':'DIFFICULTY','assists':'ASSISTS',
    'settings':'SETTINGS','credits':'CREDITS','help':'HELP',
}
DEFAULT=['main_menu','track_select','difficulty','assists','settings_all','credits','help','type','dialog','results','tracks','hud_race','hud_start','hud_callouts','hud_rivalry','hud_wrongway','hud_finish','hud_pit','hud_grid','hud_core_long','hud_core_final','hud_core_first']


def parse(text,ctx):
    """Items and findings of the last LAYOUT_BEGIN <ctx> block of a log."""
    begin=text.rfind('LAYOUT_BEGIN '+ctx+'\n')
    if begin<0:raise RuntimeError('no layout block for '+ctx)
    items,findings,summary=[],[],None
    for line in (re.sub(r'^DEBUG:SCRIPT: ','',l) for l in text[begin:].splitlines()[1:]):
        if line.startswith('LAYOUT_ITEM\t'):
            f=line.split('\t')   # LAYOUT_ITEM ctx kind font cap x0 y0 x1 y1 r g b alpha text
            items.append({'kind':f[2],'font':f[3],'cap':float(f[4]),'rect':[float(v) for v in f[5:9]],'color':[float(v) for v in f[9:12]],'alpha':float(f[12]),'text':f[13] if len(f)>13 else ''})
        elif line.startswith(('LAYOUT_CLIP','LAYOUT_EDGE','LAYOUT_MARGIN','LAYOUT_SMALL','LAYOUT_OVERLAP','LAYOUT_SPILL')):
            findings.append(line)
        elif line.startswith('LAYOUT_AUDIT '+ctx+' '):
            summary=dict(re.findall(r'(\w+)=(\S+)',line));break
    if summary is None:raise RuntimeError('layout block for %s is incomplete'%ctx)
    return items,findings,summary


def capture_fresh(out,name,avoid,tries=14):
    """A screenshot that is not one of the images already taken in this case (`avoid`: set of md5 digests, extended here). The nested X display often keeps
    showing the previous frame for a while (package 00 found 37 groups of byte-identical captures), which would pair the audited state with the picture
    of another one; the capture is repeated every 0.5 s until it differs. Returns True when it never did: the picture is then NOT the audited state."""
    for _ in range(tries):
        capture(out,name)
        digest=hashlib.md5((out/(name+'.png')).read_bytes()).hexdigest()
        if digest not in avoid:
            avoid.add(digest);return False
        time.sleep(.5)
    return True


def session(size,label,extra=()):
    config=['--config=racing.menu_window='+size,'--config=racing.layout_audit=1',*extra]
    side=os.environ.get('RIFF_LAYOUT_LABEL','run')      # engine logs of a before and an after run never share a file
    run=Run('layout-%s-%s-%s'%(side,label,size),'layout-%s-%s-%s-%d'%(side,label,size,os.getpid()),config)
    menu_probe.run=run
    return run


def finish(case,size,out,run,ctx,stale=False):
    text=run.log.read_text()
    assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,'engine reported an error in %s:\n%s'%(case,text[-1500:])
    items,findings,summary=parse(text,ctx)
    height=int(size.split('x')[1])
    summary['stale']='1' if stale else '0'
    summarize_contrast(out/(case+'.png'),items,findings,summary,ctx,height,stale)
    (out/(case+'.json')).write_text(json.dumps({'case':case,'size':size,'summary':summary,'findings':findings,'items':items},indent=1))
    print('LAYOUT %-22s %-9s items=%-3s min_cap=%5.2fpx clipped=%s edge=%s margin=%s small=%s tight=%s overlaps=%s spill=%s contrast_min=%s low=%s unlocated=%s faded=%s stale=%s'%(
        case,size,summary['items'],float(summary['min_cap']),summary['clipped'],summary['edge'],summary['margin'],summary['small'],summary['tight'],summary['overlaps'],summary['spill'],
        summary['min_contrast'],summary['low_contrast'],summary['unlocated'],summary.get('faded','0'),summary['stale']),flush=True)
    for line in findings:print('   '+line,flush=True)
    return summary,findings


HUD={   # case -> (hud_preview scenario, track, contexts to audit in order); contexts are the markers of game/ui/hud/hud.lua
    'hud_race':('race','iron_chorus',['clock2','racing']),
    'hud_start':('start','iron_chorus',['digit3','digit1','go']),
    'hud_callouts':('callouts','iron_chorus',['lap','checkpoint','gained','lost','amplify_ready','section','final_lap']),
    'hud_rivalry':('rivalry','iron_chorus',['rivalry']),
    'hud_wrongway':('wrongway','iron_chorus',['wrong_way']),
    'hud_finish':('finish','iron_chorus',['finish']),
    'hud_pit':('assist_rain','iron_chorus',['clock2']),
    'hud_grid':('grid_dry','iron_chorus',['clock2']),
    # HUD SCALE 90 / 110 / 120 % (racing.hud_scale overrides the saved preference): the steady race and, at the largest scale, the widest clusters
    'hud_s90':('race','iron_chorus',['racing'],['--config=racing.hud_scale=90']),
    'hud_s110':('race','iron_chorus',['racing'],['--config=racing.hud_scale=110']),
    'hud_s120':('race','iron_chorus',['racing'],['--config=racing.hud_scale=120']),
    'hud_s120_pit':('assist_rain','iron_chorus',['clock2'],['--config=racing.hud_scale=120']),
    'hud_s120_finish':('finish','iron_chorus',['finish'],['--config=racing.hud_scale=120']),
    'hud_s120_callouts':('callouts','iron_chorus',['lap','gained','final_lap'],['--config=racing.hud_scale=120']),
    # UI sprint 2, package 09: the core values at their widest (hud/preview.lua CORE): 12th of 12 on lap 10 of 11 at 10:47 boosting, 10th on the final lap of 11 off the road, 1st of 12
    'hud_core_long':('core_long','iron_chorus',['racing']),
    'hud_core_final':('core_final','iron_chorus',['racing']),
    'hud_core_first':('core_first','iron_chorus',['racing']),
    'hud_core_long_s120':('core_long','iron_chorus',['racing'],['--config=racing.hud_scale=120']),
    # UI sprint 2, package 10: the tactical states of the pit corner (hud/preview.lua assist_requested / assist_pick / assist_final / assist_damage): text rectangles, overlaps, margins in the engine
    'hud_pit_requested':('assist_requested','iron_chorus',['clock2']),
    'hud_pit_pick':('assist_pick','iron_chorus',['clock2']),
    'hud_pit_final':('assist_final','iron_chorus',['clock2']),
    'hud_pit_damage':('assist_damage','iron_chorus',['tyre_damage']),
    'hud_pit_steady':('assist_steady','iron_chorus',['clock2']),
    'hud_pit_steady_wide':('assist_steady_wide','iron_chorus',['clock2']),
    'hud_pit_gamepad':('assist_dry','iron_chorus',['clock2'],['--config=racing.hud_input=gamepad']),
    'hud_s120_requested':('assist_requested','iron_chorus',['clock2'],['--config=racing.hud_scale=120']),
    'hud_s120_dry':('assist_dry','iron_chorus',['clock2'],['--config=racing.hud_scale=120']),
    # the mini-map on the grid: above the tyre panel at HUD SCALE 90 and 100 % (hud_grid), hidden at 110 and 120 %
    'hud_grid_s90':('grid_dry','iron_chorus',['clock2'],['--config=racing.hud_scale=90']),
    'hud_grid_s110':('grid_dry','iron_chorus',['clock2'],['--config=racing.hud_scale=110']),
    'hud_grid_s120':('grid_dry','iron_chorus',['clock2'],['--config=racing.hud_scale=120']),
}


def case_hud(case,size,out):
    scenario,track,contexts,*extra=HUD[case]
    extra=extra[0] if extra else []
    run=session(size,case,['--config=racing.boot_mode=race','--config=racing.track='+track,'--config=racing.hud_preview='+scenario,*extra,
        *os.environ.get('RIFF_EXTRA_CONFIG','').split()])
    results=[];seen=set()
    try:
        run.wait('SHELL_STATE RACE')
        for ctx in contexts:
            run.wait('LAYOUT_AUDIT HUD:%s '%ctx,240);stale=capture_fresh(out,'%s-%s'%(case,ctx),seen)
            results.append(finish('%s-%s'%(case,ctx),size,out,run,'HUD:'+ctx,stale))
        return results
    finally:clean(run);run.close()


SETTINGS_CATEGORIES=['audio','controls','graphics','gameplay','accessibility','credits']


def case_settings(case,size,out):
    """Every Settings category (Tab moves on): each one is its own build, so each one is audited and photographed."""
    from hud_shots_probe import press
    run=session(size,case,['--config=racing.boot_mode=screen','--config=racing.boot_screen=SETTINGS'])
    results=[];seen=set()
    try:
        run.wait('SHELL_STATE SETTINGS')
        for index,name in enumerate(SETTINGS_CATEGORIES):
            if index:
                press(run,'Tab');run.wait('SHELL_SETTINGS '+name)
            run.wait('LAYOUT_AUDIT SETTINGS ',60);time.sleep(.2);stale=capture_fresh(out,'settings-'+name,seen)
            results.append(finish('settings-'+name,size,out,run,'SETTINGS',stale))
        return results
    finally:clean(run);run.close()


def case_type(case,size,out):
    run=session(size,case,['--config=racing.boot_mode=ui_kit','--config=racing.ui_kit_page=type'])
    try:
        run.wait('SHELL_STATE UI_KIT');run.wait('LAYOUT_AUDIT UI_KIT ',60);time.sleep(.3);capture(out,case)
        summary,findings=finish(case,size,out,run,'UI_KIT')
    finally:clean(run);run.close()
    data=json.loads((out/(case+'.json')).read_text());height=int(size.split('x')[1]);rows=[]
    for item in data['items']:
        if item['text'].startswith('HHHH'):
            measured=cap_in_pixels(out/(case+'.png'),item['rect'],height)
            rows.append({'font':item['font'],'engine_cap_px':item['cap'],'pixel_cap_px':measured,'width_px':round(item['rect'][2]-item['rect'][0],1)})
            print('   TYPE %-8s engine %6.2f px  screenshot %3d px  (%+.2f)'%(item['font'],item['cap'],measured,measured-item['cap']),flush=True)
    data['specimen']=rows;(out/(case+'.json')).write_text(json.dumps(data,indent=1))
    bad=[r for r in rows if abs(r['pixel_cap_px']-r['engine_cap_px'])>1.5]
    assert len(rows)==5 and not bad,'glyph heights on the screenshot disagree with the engine numbers: %s'%bad
    return summary,findings


def case_results(case,size,out):
    """The three solo detail pages of the results (RESULTS -> PERFORMANCE -> WHAT'S NEXT) for the worst case of results-shots (record, three challenges, four rewards,
    nine bonuses, an unlock): each page is its own build and is audited and photographed."""
    from results_shots_probe import CASES,choose,next_page
    run=session(size,case,['--config=racing.boot_mode=results','--config=racing.menu_results='+CASES['full'][0]])
    results=[];seen=set()
    try:
        run.wait('SHELL_STATE RESULTS')
        for name in ('results','performance','next'):
            if name!='results':next_page(run,name)
            run.wait('SHELL_REVEAL ready',60);run.wait('LAYOUT_AUDIT RESULTS ',60);time.sleep(.2)
            stale=capture_fresh(out,'results-'+name,seen)
            results.append(finish('results-'+name,size,out,run,'RESULTS',stale))
        return results
    finally:clean(run);run.close()


def case_tracks(case,size,out):
    """The track stage of World/Track Select on a fresh profile (first track open, the other four locked): each track is its own build, so the description
    wrap, the status panel and the locked reason ("Finish <track> in the top 3 to unlock") of every track are audited and photographed."""
    from hud_shots_probe import press
    run=session(size,case,['--config=racing.boot_mode=screen','--config=racing.boot_screen=TRACK_SELECT'])
    results=[];seen=set()
    try:
        run.wait('SHELL_STATE TRACK_SELECT');run.wait('LAYOUT_AUDIT TRACK_SELECT ',60)
        press(run,'Return');run.wait('SHELL_VIEW TRACK_SELECT track')
        for index in range(5):
            if index:press(run,'Right')
            run.wait('LAYOUT_AUDIT TRACK_SELECT ',60);time.sleep(.2)
            stale=capture_fresh(out,'tracks-%d'%(index+1),seen)
            results.append(finish('tracks-%d'%(index+1),size,out,run,'TRACK_SELECT',stale))
        return results
    finally:clean(run);run.close()


def case_dialog(case,size,out):
    """The confirmation card of the QA sheet (the card Pause uses): its text and its NO/YES buttons."""
    run=session(size,case,['--config=racing.boot_mode=ui_kit','--config=racing.ui_kit_page=dialog'])
    try:
        run.wait('SHELL_STATE UI_KIT');run.wait('LAYOUT_AUDIT UI_KIT ',60);seen=set();stale=capture_fresh(out,case,seen)
        return finish(case,size,out,run,'UI_KIT',stale)
    finally:clean(run);run.close()


def case_screen(case,size,out):
    state=SCREENS[case]
    run=session(size,case,['--config=racing.boot_mode=screen','--config=racing.boot_screen='+state])
    try:
        run.wait('SHELL_STATE '+state);run.wait('LAYOUT_AUDIT '+state+' ',60);time.sleep(.3)
        capture(out,case)
        return finish(case,size,out,run,state)
    finally:clean(run);run.close()


def main():
    size=sys.argv[2] if len(sys.argv)>2 else '1280x800'
    args=sys.argv[3:]
    strict='--strict' in args
    cases=[a for a in args if not a.startswith('--')] or DEFAULT
    out=ROOT/'build/evidence/layout'/os.environ.get('RIFF_LAYOUT_LABEL','run')/size;out.mkdir(parents=True,exist_ok=True)
    bad=[]
    for case in cases:
        if case in SCREENS:results=[case_screen(case,size,out)]
        elif case in HUD:results=case_hud(case,size,out)
        elif case=='settings_all':results=case_settings(case,size,out)
        elif case=='type':results=[case_type(case,size,out)]
        elif case=='dialog':results=[case_dialog(case,size,out)]
        elif case=='results':results=case_results(case,size,out)
        elif case=='tracks':results=case_tracks(case,size,out)
        else:raise SystemExit('unknown case '+case)
        if strict and any(int(r[0][k]) for r in results for k in ('clipped','edge','small','overlaps','spill')):bad.append(case)
    if bad:raise SystemExit('LAYOUT FAIL %s: %s'%(size,', '.join(bad)))
    print('LAYOUT SHOTS PASS',size,','.join(cases))


if __name__=='__main__':main()
