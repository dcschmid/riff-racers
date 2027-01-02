#!/usr/bin/env python3
"""Design-system pilot (UI sprint 2, package 01): the Controls screen and the QA sheet, in the real engine at one window size.

./tools/defold ui-kit-shots [--sizes 1280x800,1280x720,1920x1080] [--cases help,warning,sheet,dialog,leak,theme,curve]

help     Controls ("HELP") booted directly (racing.boot_mode=help): BACK focused, node count, Lua update cost.
warning  Controls with an unmapped controller: the status line is the shared status banner.
sheet    the QA sheet (racing.boot_mode=ui_kit): primary / secondary / selected / danger / disabled buttons, four banners; focus walks
         through every button, the disabled one included.
dialog   the sheet's page with the confirmation card (NO default, then YES focused).
leak     the sheet is rebuilt 60 times with a held view budget: the node count of every rebuild must be identical and the engine must
         report no error (a leak of even a few nodes per rebuild would run into the 1024-node limit of shell.gui).
theme    the sheet under the data-only QA world theme (racing.ui_theme_probe=alternate): decoration changes, roles do not.
curve    the sheet's page with text on a bow, in a bowl, on a Bezier path and as a ring (common/curved_text.lua, Sprint 6.5 package 6.5.17): every text of
         the page, curves switched off and on again. Which line is curved and which falls back to straight text is pinned, nothing may be clipped or
         overlap, and the letters on the screenshot stand where the layout audit calculates them. RIFF_KIT_ENGINE=1.14.1 expects straight text only.
Shots go to build/evidence/ui-kit/<RIFF_KIT_LABEL or run>/<size>/ and are judged by eye; there is no pixel diff. Every case runs in its own isolated profile."""
import os,re,subprocess,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,ROOT
from hud_shots_probe import press,capture,clean

BUDGET=240       # docs/ui-design-system.md: a view stays under about 240 nodes
FRAMES=int(os.environ.get('RIFF_KIT_FRAMES','2'))   # UI_KIT_FRAME windows (240 frames each) to wait for


def session(size,label,boot,extra=()):
    config=['--config=racing.menu_window='+size,'--config=racing.boot_mode='+boot,*extra]
    run=Run('uikit-%s-%s'%(label,size),'ui-kit-%s-%s-%d'%(label,size,os.getpid()),config)
    menu_probe.run=run
    return run


def check_log(run,label,state):
    text=run.log.read_text()
    assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,'engine reported an error in %s:\n%s'%(label,text[-1500:])
    nodes=[int(l.split()[-1]) for l in text.splitlines() if 'SHELL_NODES %s '%state in l]
    assert nodes,'%s: no node count logged'%label
    return nodes


def frames(run,state):
    """Wait for FRAMES windows of 240 update() calls and return [(avg_us,max_us)]."""
    deadline=time.monotonic()+90
    while True:
        rows=re.findall(r'UI_KIT_FRAME %s frames=240 avg_us=([\d.]+) max_us=([\d.]+)'%state,run.log.read_text())
        if len(rows)>=FRAMES:return [(float(a),float(b)) for a,b in rows[:FRAMES]]
        if run.process.poll() is not None or time.monotonic()>deadline:raise RuntimeError('no UI_KIT_FRAME windows for '+state)
        time.sleep(.5)


def report(label,size,nodes,rows):
    """Node counts and the Lua cost of update(): the median of the 240-frame window averages (the first window carries the warm-up), the
    window values themselves and the worst single call. Lua time only: draw cost is not measured here."""
    avgs=sorted(a for a,_ in rows);median=avgs[len(avgs)//2];worst=max(b for _,b in rows)
    print('UI KIT %-8s %s nodes max %d (min %d)  update median %.1f us [windows %s], worst %.1f us, %d frames'%(
        label,size,max(nodes),min(nodes),median,' '.join('%.1f'%a for a,_ in rows),worst,240*len(rows)),flush=True)


def shot(out,name,wait=1.1):
    time.sleep(wait);capture(out,name)


def case_help(size,out,warning=False):
    label='warning' if warning else 'help'
    run=session(size,label,'help_warning' if warning else 'help')
    try:
        run.wait('SHELL_STATE HELP');run.wait('SHELL_NODES HELP')
        if warning:run.wait('UI_KIT_WARNING applied');run.wait('SHELL_NODES HELP')   # the fixture raises the status, the screen is rebuilt with it
        time.sleep(.8)
        shot(out,label+'-focus')
        rows=frames(run,'HELP');nodes=check_log(run,label,'HELP')
        if warning:assert nodes[-1]>nodes[0],'the rebuilt Controls view must carry the status (node count %s)'%nodes
        assert max(nodes)<=BUDGET,'Controls node budget: %s'%nodes
        report(label,size,nodes[1:] if warning else nodes,rows)
        return max(nodes),rows
    finally:clean(run);run.close()


def case_sheet(size,out,theme=None):
    label='theme' if theme else 'sheet'
    extra=['--config=racing.ui_theme_probe='+theme] if theme else []
    run=session(size,label,'ui_kit',extra)
    try:
        run.wait('SHELL_STATE UI_KIT');run.wait('SHELL_NODES UI_KIT');time.sleep(.8)
        shot(out,label+'-focus-primary')
        # The engine logs every focus change; a capture is taken only after the expected index was reported (no reliance on key timing).
        for index,name in enumerate(('secondary','selected','danger','disabled'),start=2):
            press(run,'Down');run.wait('SHELL_FOCUS UI_KIT %d'%index);shot(out,label+'-focus-'+name,.5)
        rows=frames(run,'UI_KIT');nodes=check_log(run,label,'UI_KIT')
        assert max(nodes)<=BUDGET,'sheet node budget: %s'%nodes
        report(label,size,nodes,rows)
        return max(nodes),rows
    finally:clean(run);run.close()


def case_dialog(size,out):
    run=session(size,'dialog','ui_kit',['--config=racing.ui_kit_page=dialog'])
    try:
        run.wait('SHELL_STATE UI_KIT');run.wait('SHELL_NODES UI_KIT');time.sleep(.8)
        shot(out,'dialog-no-focus')
        press(run,'Right');run.wait('SHELL_FOCUS UI_KIT 2');shot(out,'dialog-yes-focus',.5)
        nodes=check_log(run,'dialog','UI_KIT');assert max(nodes)<=BUDGET,'dialog node budget: %s'%nodes
        print('UI KIT dialog   %s nodes max %d'%(size,max(nodes)),flush=True)
    finally:clean(run);run.close()


def case_leak(size,out):
    run=session(size,'leak','ui_kit')
    try:
        run.wait('SHELL_STATE UI_KIT');run.wait('SHELL_NODES UI_KIT');time.sleep(.8)
        first=len(check_log(run,'leak','UI_KIT'))
        # Focus is on the primary button; Return rebuilds the sheet (state.revision) without leaving it.
        for _ in range(60):press(run,'Return')
        nodes=check_log(run,'leak','UI_KIT')
        assert len(nodes)>=first+60,'expected 60 rebuilds, saw %d'%(len(nodes)-first)
        assert len(set(nodes))==1,'rebuilds differ in node count (leak or drift): %s'%sorted(set(nodes))
        text=run.log.read_text()
        assert 'out of nodes' not in text.lower() and 'max nodes' not in text.lower() and 'Maximum number of nodes' not in text,'engine ran out of GUI nodes'
        shot(out,'leak-after-60-rebuilds',.8)
        print('UI KIT leak     %s %d rebuilds, node count constant at %d, no engine error'%(size,len(nodes)-first,nodes[0]),flush=True)
    finally:clean(run);run.close()


CURVE_LINES=('BOW','BOWL','PATH')
CURVE_TEXTS=8
CURVE_LONG=6        # the name that is too long for every curve


def ink(png,rect,colors,height,grow=16):
    """Bounding box (window pixels, y up) of the pixels of one of the `colors` in and around `rect`."""
    from PIL import Image
    import numpy as np
    image=np.asarray(Image.open(png).convert('RGB')).astype(int)
    x0,y0,x1,y1=(int(rect[0])-grow,int(height-rect[3])-grow,int(rect[2])+grow,int(height-rect[1])+grow)
    x0,y0=max(0,x0),max(0,y0)
    hit=np.any([np.abs(image[y0:y1,x0:x1]-np.array([round(c*255) for c in color])).sum(axis=2)<90 for color in colors],axis=0)
    ys,xs=np.nonzero(hit);assert len(xs),'no letters of that colour in '+str(png)
    return [x0+xs.min(),height-(y0+ys.max()+1),x0+xs.max()+1,height-(y0+ys.min())]


def case_curve(size,out):
    from layout_probe import parse
    height=int(size.split('x')[1]);old=os.environ.get('RIFF_KIT_ENGINE')=='1.14.1'
    run=session(size,'curve','ui_kit',['--config=racing.ui_kit_page=curve','--config=racing.layout_audit=1'])
    def page(index,on,ctx):
        text=run.log.read_text()
        plans={m[0]:m[1:] for m in re.findall(r'UI_CURVE (\w+) mode=(\w+) k=([\d.]+) reason=(\S+)',text)}
        for name in (*CURVE_LINES,'RING'):
            mode,k,reason=plans[name]
            want='straight' if old or not on or (index==CURVE_LONG and name!='RING') else 'path' if name=='PATH' else 'arc'
            assert mode==want,'%s text %d curves %s: %s (%s), expected %s'%(name,index,on,mode,reason,want)
            assert want!='straight' or reason==('off' if not on else 'engine' if old else 'long'),'%s: reason %s'%(name,reason)
        items,findings,summary=parse(text,ctx)
        for key in ('clipped','edge','small','overlaps','spill'):assert summary[key]=='0','%s %s: %s'%(ctx,key,findings)
        name='curve-%d-%s'%(index,'on' if on else 'off');shot(out,name,1.1)
        letters=[i for i in items if i['kind']=='text' and i['rect'][0]>int(size.split('x')[0])*.33 and i['rect'][1]>height*.15 and ': ' not in i['text']]
        assert len(letters)==3,'three lines expected: %s'%[i['text'] for i in letters]
        # the topmost line has a colour of its own on this side of the page: its letters are measured
        line=max(letters,key=lambda i:i['rect'][3]);
        colors=[line['color']]+[[int(tag[i:i+2],16)/255 for i in (0,2,4)] for tag in re.findall(r'<color=#(\w{6})>',line['text'])]
        seen=ink(out/(name+'.png'),line['rect'],colors,height)
        off=[a-b for a,b in zip(seen,line['rect'])]
        print('   %-8s k %s  letters minus calculation l/b/r/t %s px  %r'%(name,'/'.join(plans[n][1] for n in CURVE_LINES),' '.join('%+.1f'%v for v in off),line['text']),flush=True)
        return off,line['text']
    try:
        run.wait('SHELL_STATE UI_KIT');run.wait('LAYOUT_AUDIT UI_KIT ')
        rows=[page(1,True,'UI_KIT')]
        for index in range(2,CURVE_TEXTS+1):
            press(run,'Return');run.wait('LAYOUT_AUDIT UI_KIT:%don '%index);rows.append(page(index,True,'UI_KIT:%don'%index))
        press(run,'Return');run.wait('LAYOUT_AUDIT UI_KIT:1on ')
        press(run,'Down');run.wait('SHELL_FOCUS UI_KIT 2')
        press(run,'Return');run.wait('LAYOUT_AUDIT UI_KIT:1off ');rows.append(page(1,False,'UI_KIT:1off'))
        press(run,'Return');run.wait('LAYOUT_AUDIT UI_KIT:1on ');rows.append(page(1,True,'UI_KIT:1on'))
        # The calculated rectangle is an outer limit: nothing may stick out of it (2 units: round letters, smoothing). Inside it the ink may stay short by the
        # side bearing and the open corner of a tilted round letter, at most a quarter of the 44 unit text; a line in the wrong place is off by more.
        unit=min(int(size.split('x')[0])/1280,height/720)
        for off,text in rows:
            outside=max(-off[0],-off[1],off[2],off[3]);inside=max(off[0],off[1],-off[2],-off[3])
            assert outside<=2*unit+.5 and inside<=11*unit,'%r is not where it was calculated: %s'%(text,off)
        nodes=check_log(run,'curve','UI_KIT');assert max(nodes)<=BUDGET,'curve page node budget: %s'%nodes
        print('UI KIT curve    %s %d pictures, nodes max %d%s'%(size,len(rows),max(nodes),', straight text only (engine without curves)' if old else ''),flush=True)
    finally:clean(run);run.close()


def main():
    size=sys.argv[2] if len(sys.argv)>2 else '1280x800'
    cases=sys.argv[3:] or ['help','warning','sheet','dialog','leak','theme','curve']
    # RIFF_KIT_LABEL keeps the images of different engines (before / after) apart: build/evidence/ui-kit/<label>/<size>/
    out=ROOT/'build/evidence/ui-kit'/os.environ.get('RIFF_KIT_LABEL','run')/size;out.mkdir(parents=True,exist_ok=True)
    for case in cases:
        if case=='help':case_help(size,out)
        elif case=='warning':case_help(size,out,True)
        elif case=='sheet':case_sheet(size,out)
        elif case=='dialog':case_dialog(size,out)
        elif case=='leak':case_leak(size,out)
        elif case=='theme':case_sheet(size,out,'alternate')
        elif case=='curve':case_curve(size,out)
        else:raise SystemExit('unknown case '+case)
    print('UI KIT SHOTS PASS',size,','.join(cases))


if __name__=='__main__':main()
