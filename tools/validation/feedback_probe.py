#!/usr/bin/env python3
"""Actual engine marker/cue checks. After build: xvfb-run python3 ... <engine> <WxH> [visual|results|audio|all]."""
import ctypes,json,os,signal,subprocess,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,ROOT
from select_shots_probe import press,capture

SIZE=sys.argv[2] if len(sys.argv)>2 else '1280x720'
OUT=ROOT/'build/evidence/feedback'/SIZE;OUT.mkdir(parents=True,exist_ok=True)

def rows(run,prefix):
    return [json.loads(line.split(prefix+' ',1)[1]) for line in run.log.read_text().splitlines() if prefix+' {' in line]

def boot(label,extra=()):
    run=Run('feedback-'+label+'-'+SIZE,'feedback-%s-%s-%s'%(label,SIZE,os.getpid()),
        ['--config=racing.menu_window='+SIZE,'--config=racing.ui_feedback_probe=1','--config=racing.music_enabled=0',*extra])
    menu_probe.run=run;return run

def clean(run):
    run.close()
    for line in run.log.read_text().splitlines():
        if 'SHELL_SAVE_PATH ' in line:
            path=Path(line.split('SHELL_SAVE_PATH ',1)[1]);path.unlink(missing_ok=True);Path(str(path)+'.backup').unlink(missing_ok=True)

def pointer(run,x,y):
    w,h=map(int,SIZE.split('x'));scale=min(w/1280,h/720)
    menu_probe.xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
    menu_probe.xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
    menu_probe.xt.XTestFakeMotionEvent(menu_probe.display,-1,int(w/2+(x-640)*scale),int(h/2+(360-y)*scale),0)
    start=run.log.stat().st_size;menu_probe.xt.XTestFakeButtonEvent(menu_probe.display,1,1,0);menu_probe.x.XFlush(menu_probe.display)
    try:edge(run,'SHELL_INPUT',start)
    finally:menu_probe.xt.XTestFakeButtonEvent(menu_probe.display,1,0,0);menu_probe.x.XFlush(menu_probe.display)
    edge(run,'SHELL_RELEASE',start)

def edge(run,marker,start):
    end=time.monotonic()+10
    while marker not in run.log.read_text()[start:]:
        if run.process.poll() is not None or time.monotonic()>end:raise RuntimeError('Missing '+marker)
        time.sleep(.005)

def visual():
    run=boot('visual',['--config=racing.boot_mode=track_select'])
    try:
        run.wait('SHELL_SCENE showcase');time.sleep(.4);press(run,'Return');run.wait('SHELL_VIEW TRACK_SELECT track')
        press(run,'Right');press(run,'Return');run.wait('SHELL_LOCKED razorline_riot')
        assert 'SHELL_STATE DIFFICULTY' not in run.log.read_text(),'locked confirm launched'
        capture(OUT,'locked-response');press(run,'Left');press(run,'Return');run.wait('SHELL_STATE DIFFICULTY');time.sleep(.4)
        # Capture inside the real 120 ms response; release before screenshot encoding can cause repeat.
        start=run.log.stat().st_size;menu_probe.key('Left',1)
        try:edge(run,'UI_RESPONSE_FRAME ',start)
        finally:menu_probe.key('Left',0)
        edge(run,'SHELL_RELEASE',start);capture(OUT,'difficulty-response');time.sleep(.3);capture(OUT,'difficulty-settled')
        samples=rows(run,'UI_RESPONSE_FRAME');active=[x for x in samples if x['command']=='difficulty:opening_act' and x['phase']=='active']
        settled=[x for x in samples if x['command']=='difficulty:opening_act' and x['phase']=='settled']
        assert active and settled,'response must render and expire'
        for x in samples:
            assert abs(x['box_w']-x['w'])<.001 and abs(x['box_h']-x['h'])<.001,'hit box resized'
            assert abs(x['applied_width']-x['width'])<.001,'marker was not applied'
            assert abs(x['width']-(6*x['focus']+2*x['pulse']))<.001,'unexpected marker width'
        assert active[-1]['pulse']>0 and settled[-1]['pulse']==0
        sound=[x for x in rows(run,'UI_FEEDBACK') if x['played']]
        assert sound and all(x['bank']=='ui' and x['category']=='ui' for x in sound),'cue escaped UI mixer'
        assert any(x['theme']=='metal' and x['id']=='navigate' and x['pitch']==.98 and x['gain']==.85 for x in sound)
        before=len(rows(run,'UI_RESPONSE_FRAME'));pointer(run,640,550);time.sleep(.25)
        assert len(rows(run,'UI_RESPONSE_FRAME'))==before,'blank click created feedback'
        (OUT/'visual-contracts.json').write_text(json.dumps({'frames':samples,'audio':sound},indent=2)+'\n')
        print('FEEDBACK VISUAL',SIZE,'PASS: active/settled native markers, fixed hit boxes, disabled/blank and UI bank',flush=True)
    finally:clean(run)

def results():
    seed='iron_chorus:1,razorline_riot:1,cathedral_of_ash:1,machine_reign:1'
    run=boot('results',['--config=racing.boot_mode=results','--config=racing.menu_campaign='+seed,
        '--config=racing.menu_results=track=frostfire_run,pos=1,grid=12'])
    try:
        from results_shots_probe import choose
        run.wait('SHELL_REVEAL ready');choose(run,'results_next');press(run,'Return');run.wait('SHELL_RESULT_PAGE performance')
        run.wait('UI_RESULT_CUE challenge_complete perfect:');start=run.log.stat().st_size
        pointer(run,1135,100);run.wait('SHELL_STATE MAIN_MENU');time.sleep(.8)
        after=run.log.read_text()[start:]
        assert 'UI_RESULT_CUE ' not in after,'result tail survived leaving'
        contexts=rows(run,'UI_AUDIO_CONTEXT');assert contexts[-1]['theme']=='default' and contexts[-1]['queued']==0,'stale global queue'
        capture(OUT,'results-exit');print('FEEDBACK RESULTS PASS: perfect-set tail cancelled, Default restored, global audio queue empty',flush=True)
    finally:clean(run)

def profiles():
    found={}
    for mode,expected in (('metal','metal'),('alternate','qa'),('invalid','default')):
        run=boot('profile-'+mode,['--config=racing.boot_mode=track_select','--config=racing.ui_theme_probe='+mode])
        try:
            run.wait('SHELL_SCENE showcase');time.sleep(.3);press(run,'Return');run.wait('SHELL_VIEW TRACK_SELECT track')
            cue=[x for x in rows(run,'UI_FEEDBACK') if x['id']=='confirm' and x['played']][-1]
            assert cue['theme']==expected and cue['bank']=='ui' and cue['category']=='ui'
            if mode=='alternate':assert cue['pitch']==1.08 and cue['gain']==.7,'configured sound options missing'
            if mode=='invalid':assert .98<=cue['pitch']<=1.02 and cue['gain']==1,'fallback changed native defaults'
            press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU');time.sleep(.4);press(run,'Down')
            nav=[x for x in rows(run,'UI_FEEDBACK') if x['id']=='navigate' and x['played']][-1]
            assert nav['theme']=='default' and nav['gain']==1,'world cue options leaked to Main Menu'
            found[mode]={'confirm':cue,'global_navigation':nav}
        finally:clean(run)
    (OUT/'cue-profiles.json').write_text(json.dumps(found,indent=2)+'\n')
    print('FEEDBACK PROFILES PASS: Metal, alternative options, invalid fallback, global Default and UI bank',flush=True)

def audio():
    import numpy as np
    import soundfile as sf
    name='riff_ui_feedback_'+str(os.getpid());module=subprocess.check_output(['pactl','load-module','module-null-sink','sink_name='+name,'rate=44100','channels=2'],text=True).strip()
    old={key:os.environ.get(key) for key in ('ALSOFT_DRIVERS','PULSE_SINK')};os.environ.update(ALSOFT_DRIVERS='pulse',PULSE_SINK=name)
    recorder=None;run=None;raw=OUT/'ui-output.wav'
    try:
        recorder=subprocess.Popen(['parecord','--device='+name+'.monitor','--file-format=wav','--format=s16le','--rate=44100','--channels=2',str(raw)],stderr=subprocess.DEVNULL)
        started=time.monotonic();run=boot('audio',['--config=racing.boot_mode=track_select']);run.wait('SHELL_SCENE showcase')
        # OpenAL's actual output stream belongs to this engine process, never the user's speakers.
        inputs=json.loads(subprocess.check_output(['pactl','--format=json','list','sink-inputs'],text=True))
        owned=[s for s in inputs if s.get('properties',{}).get('application.process.id')==str(run.process.pid)]
        assert owned,'native audio stream missing'
        for stream in owned:
            subprocess.run(['pactl','move-sink-input',str(stream['index']),name],check=True)
            subprocess.run(['pactl','set-sink-input-volume',str(stream['index']),'100%'],check=True)
        enabled=time.monotonic()-started
        press(run,'Return');press(run,'Return');run.wait('SHELL_STATE DIFFICULTY')
        press(run,'Left');press(run,'Right');press(run,'Escape');press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
        menu_probe.main_focus(run,'settings',lambda name:press(run,name));press(run,'Return');run.wait('SHELL_STATE SETTINGS')
        for _ in range(4):press(run,'Down')
        for _ in range(20):press(run,'Left')
        run.wait('SHELL_VOLUME ui 0.00');time.sleep(.4);muted=time.monotonic()-started
        for _ in range(3):press(run,'Up');press(run,'Down')
        time.sleep(.4);end=time.monotonic()-started
        samples=rows(run,'UI_FEEDBACK');assert any(x.get('ui_volume')==0 and x['played'] for x in samples)
        clean(run);run=None;recorder.send_signal(signal.SIGINT);recorder.wait(timeout=10);recorder=None
        data,rate=sf.read(raw);on=data[int((enabled+.3)*rate):int((enabled+1.5)*rate)];off=data[int((muted+.2)*rate):int((end-.1)*rate)]
        rms=lambda a:float(np.sqrt(np.mean(a*a)))
        a,b=rms(on),rms(off);assert a>.0001 and b<max(.00002,a*.01),(a,b)
        sf.write(OUT/'ui-enabled.wav',on,rate);sf.write(OUT/'ui-muted.wav',off,rate)
        (OUT/'audio-contract.json').write_text(json.dumps({'sample_rate':rate,'enabled_rms':a,'muted_rms':b,'native_ui_events':samples},indent=2)+'\n')
        print('FEEDBACK AUDIO PASS: native playback recorded, UI fader zero silences navigation; RMS',a,b,flush=True)
    finally:
        if run:clean(run)
        if recorder:recorder.send_signal(signal.SIGINT);recorder.wait(timeout=10)
        subprocess.run(['pactl','unload-module',module],check=True)
        for key,value in old.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value

if __name__=='__main__':
    selected=sys.argv[3] if len(sys.argv)>3 else 'all'
    for name,call in {'visual':visual,'results':results,'audio':audio,'profiles':profiles}.items():
        if selected in ('all',name):call()
