#!/usr/bin/env python3
"""Native visual fixtures and video; isolated synthetic series, never gameplay proof."""
import os,sys,time,subprocess
from pathlib import Path
import menu_probe as fixture
OUT=Path(os.environ.get('RIFF_SHOW_EVIDENCE',str(Path.home()/'Downloads/Riff Racers/Championship-UI-Review/after')))
OUT.mkdir(parents=True,exist_ok=True)
size=os.environ.get('RIFF_SHOW_SIZE','1280x720')
for case in sys.argv[2:] or ['selection','world','standings','results','ceremony','career','trophy','ai-ceremony','missing-ceremony']:
    mode='ceremony' if case.endswith('-ceremony') else 'selection' if case.startswith('driver-') else 'results' if case.endswith('-results') else case
    extra=['--config=racing.show_review='+mode,'--config=racing.menu_window='+size]
    if case.startswith('driver-'):extra+=['--config=racing.show_player='+case[7:]]
    if case=='dnf-results':extra+=['--config=racing.show_player=imani_reed']
    if case=='dsq-results':extra+=['--config=racing.show_player=valen_koa']
    if os.environ.get('RIFF_SHOW_DIRECT'):extra+=['--config=racing.post_processing=0']
    if case=='ai-ceremony':extra+=['--config=racing.show_champion=kira_pulse','--config=racing.show_player=imani_reed']
    if case=='missing-ceremony':extra+=['--config=racing.show_champion=imani_reed']
    if case.endswith('-ceremony') and case not in ('ai-ceremony','missing-ceremony'):
        extra+=['--config=racing.show_champion='+case[:-9].replace('-','_'),'--config=racing.show_player=imani_reed']
    run=fixture.Run('show-'+case,'show-review-'+case+'-'+str(os.getpid()),tuple(extra));fixture.run=run
    recorder=None
    try:
        run.wait('SHOW_REVIEW_FIXTURE')
        run.wait('SHELL_SCENE')
        if mode=='ceremony':
            recorder=subprocess.Popen(['ffmpeg','-nostdin','-y','-loglevel','error','-f','x11grab','-video_size',size,'-framerate','30','-i',os.environ['DISPLAY'],'-t','8','-c:v','mpeg4','-q:v','3','-pix_fmt','yuv420p',str(OUT/(case+'-'+size+'.mp4'))])
            run.wait('SHOW_TROPHY_ATTACH' if case!='missing-ceremony' else 'SHOW_PODIUM')
            for label,delay in [('stage',.3),('lift',1.9),('hold',1.8),('final',2.5)]:
                time.sleep(delay);subprocess.run(['import','-window','root',str(OUT/(case+'-'+label+'-'+size+'.png'))],check=True)
        else:
            if mode=='standings':
                time.sleep(.08);subprocess.run(['import','-window','root',str(OUT/(case+'-ranking-move-'+size+'.png'))],check=True)
            time.sleep(1);subprocess.run(['import','-window','root',str(OUT/(case+'-'+size+'.png'))],check=True)
        text=run.log.read_text();assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,text[-2200:]
        print('SHOW REVIEW PASS',case,size,flush=True)
    finally:
        if recorder:assert recorder.wait(timeout=20)==0,'Video recording failed'
        run.close()
