#!/usr/bin/env python3
"""Native visual fixtures and video; isolated synthetic series, never gameplay proof."""
import os,sys,time,subprocess
from pathlib import Path
import menu_probe as fixture
OUT=Path(os.environ.get('RIFF_SHOW_EVIDENCE',str(Path.home()/'Downloads/Riff Racers/Championship-UI-Review/after')))
OUT.mkdir(parents=True,exist_ok=True)
size=os.environ.get('RIFF_SHOW_SIZE','1280x720')
for case in sys.argv[2:] or ['selection','world','standings','results','ceremony','career','trophy','ai-ceremony','missing-ceremony']:
    mode='ceremony' if case.endswith('-ceremony') else 'selection' if case.startswith('driver-') else 'pick' if case.startswith('pick-') else 'results' if case.endswith('-results') else case
    extra=['--config=racing.show_review='+mode,'--config=racing.menu_window='+size]
    if case.startswith('driver-'):extra+=['--config=racing.show_player='+case[7:]]
    if case.startswith('pick-'):extra+=['--config=racing.show_player='+case[5:]]
    if case=='dnf-results':extra+=['--config=racing.show_player=imani_reed']
    if case=='dsq-results':extra+=['--config=racing.show_player=valen_koa']
    if os.environ.get('RIFF_SHOW_POS'):extra+=['--config=racing.show_pos='+os.environ['RIFF_SHOW_POS']]
    if os.environ.get('RIFF_SHOW_TABLES'):extra+=['--config=racing.show_tables=1']
    if os.environ.get('RIFF_SHOW_HOLD'):extra+=['--config=racing.show_hold='+os.environ['RIFF_SHOW_HOLD']]
    if os.environ.get('RIFF_SHOW_CLIP'):extra+=['--config=racing.show_clip='+os.environ['RIFF_SHOW_CLIP']]
    if os.environ.get('RIFF_SHOW_DIRECT'):extra+=['--config=racing.post_processing=0']
    if case=='ai-ceremony':extra+=['--config=racing.show_champion=daniel_stormforge','--config=racing.show_player=imani_reed']
    if case=='missing-ceremony':extra+=['--config=racing.show_champion=imani_reed']
    if case.endswith('-ceremony') and case not in ('ai-ceremony','missing-ceremony'):
        extra+=['--config=racing.show_champion='+case[:-9].replace('-','_'),'--config=racing.show_player=imani_reed']
    run=fixture.Run('show-'+case,'show-review-'+case+'-'+str(os.getpid()),tuple(extra));fixture.run=run
    recorder=None
    try:
        run.wait('SHOW_REVIEW_FIXTURE')
        run.wait('SHELL_SCENE')
        if os.environ.get('RIFF_SHOW_HOLD') and mode in ('ceremony','results','quick'):
            time.sleep(float(os.environ.get('RIFF_SHOW_WAIT','18')));subprocess.run(['import','-window','root',str(OUT/(case+'-hold'+os.environ['RIFF_SHOW_HOLD']+'-'+size+'.png'))],check=True)
        elif mode=='ceremony':
            recorder=subprocess.Popen(['ffmpeg','-nostdin','-y','-loglevel','error','-f','x11grab','-video_size',size,'-framerate','30','-i',os.environ['DISPLAY'],'-t','17','-c:v','mpeg4','-q:v','3','-pix_fmt','yuv420p',str(OUT/(case+'-'+size+'.mp4'))])
            def shot(label):subprocess.run(['import','-window','root',str(OUT/(case+'-'+label+'-'+size+'.png'))],check=True)
            # SHOW_PODIUM is logged when the podium scene is built, before SHOW_T 1.5; Run.wait only searches forward from the last match,
            # so waiting for it after SHOW_T 3.5 can never succeed. Wait for it first; this case still does not wait for the trophy hand-over (as before).
            if case=='missing-ceremony':run.wait('SHOW_PODIUM')
            run.wait('SHOW_T 1.5');shot('act1');run.wait('SHOW_T 3.5');shot('crane')
            if case!='missing-ceremony':run.wait('SHOW_TROPHY_ATTACH')
            for label,marker in [('lift','SHOW_T 6.0'),('hold','SHOW_T 8.5'),('final','SHOW_T 12.0')]:
                run.wait(marker);shot(label)
        elif mode=='results':
            for label,marker in [('t1','SHOW_T 1.0'),('t2','SHOW_T 2.0'),('t3','SHOW_T 3.0'),('final','SHOW_T 6.0')]:
                run.wait(marker);subprocess.run(['import','-window','root',str(OUT/(case+'-'+label+'-'+size+'.png'))],check=True)
        else:
            if mode=='standings':
                time.sleep(.08);subprocess.run(['import','-window','root',str(OUT/(case+'-ranking-move-'+size+'.png'))],check=True)
            time.sleep(1);subprocess.run(['import','-window','root',str(OUT/(case+'-'+size+'.png'))],check=True)
        text=run.log.read_text();assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,text[-2200:]
        print('SHOW REVIEW PASS',case,size,flush=True)
    finally:
        if recorder:assert recorder.wait(timeout=20)==0,'Video recording failed'
        run.close()
