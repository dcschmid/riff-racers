#!/usr/bin/env python3
"""Complete native five-track championship, including a process restart after race two."""
import json,os,re,socket,subprocess,sys,time
from pathlib import Path
import engine_args
ROOT=Path(__file__).resolve().parents[2]
driver='mika_blaze' if os.environ.get('RIFF_CHAMP_DRIVER')=='mika_blaze' else 'imani_reed'
assert driver in json.loads((ROOT/'game/content/racers.json').read_text())['drivers']
OUT=ROOT/'build/evidence/championship'
if driver!='imani_reed':OUT=OUT/driver
OUT.mkdir(parents=True,exist_ok=True)
engine=str(ROOT/'build/engines/debug/combined/x86_64-linux/dmengine')
if len(sys.argv)>1:
    # ./tools/defold --engine <path> hands the engine over (every other probe takes it): a Debug engine of this project, from build/ (UI sprint 2, package 19: the
    # standard engine of 2026-11-17 carried extra extensions whose output garbles log lines, so a clean copy has to be usable)
    given=Path(sys.argv[1]).resolve()
    assert given==Path(engine).resolve() or (given.name=='dmengine' and given.is_relative_to(ROOT/'build')), 'Use a project debug engine below build/'
    engine=str(given)
profile='championship-probe-'+str(os.getpid())
save=None
for label,stop in [('first-two',2),('resume-final',0),('verify-completed',0)]:
    log=OUT/(label+'.log');screens=set();start=time.monotonic();recorder=None
    with socket.socket() as service, socket.socket() as profiler:
        service.bind(('127.0.0.1',0));profiler.bind(('127.0.0.1',0))
        ports=(service.getsockname()[1],profiler.getsockname()[1])
    with log.open('w') as stream:
        process=subprocess.Popen([engine,'--config=racing.menu_probe=1','--config=racing.championship_probe=1',
            '--config=racing.championship_driver='+driver,'--config=racing.preferences='+profile,'--config=racing.championship_stop_after='+str(stop),
            '--config=engine.webserver_port='+str(ports[0]),'--config=profiler.remotery_port='+str(ports[1]),
            '--config=racing.autoplay=1','--config=racing.weather=off','--config=racing.race_seed=731',
            '--config=display.width=1280','--config=display.height=720','--config=physics.max_fixed_timesteps=8',
            '--config=engine.max_time_step=0.2',*engine_args.track_config(),engine_args.project_file()],
            cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,env={**os.environ,'LP_NUM_THREADS':'2'})
        try:
            while process.poll() is None:
                text=log.read_text()
                if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:raise RuntimeError(text[-4000:])
                if time.monotonic()-start>1800:raise RuntimeError('Native championship timeout')
                if label=='resume-final' and recorder is None and 'SHOW_TROPHY_ATTACH' in text:
                    recorder=subprocess.Popen(['ffmpeg','-nostdin','-y','-loglevel','error','-f','x11grab','-video_size','1280x720','-framerate','30','-i',os.environ['DISPLAY'],'-t','14','-c:v','mpeg4','-q:v','3','-pix_fmt','yuv420p',str(OUT/(label+'-ceremony.mp4'))])
                # Screenshots of the actual screens while their controls remain live.
                for state in ('CHAMPIONSHIP_SETUP','CHAMPIONSHIP_STANDINGS','CHAMPIONSHIP_CEREMONY','CAREER'):
                    n=text.count('SHELL_VIEW '+state)
                    key=(state,n)
                    if n and key not in screens:
                        screens.add(key);time.sleep((.6 if label=='verify-completed' else 4) if state=='CHAMPIONSHIP_CEREMONY' else .2)
                        subprocess.run(['import','-window','root',str(OUT/(label+'-'+state.lower()+'-'+str(n)+'.png'))],check=True,timeout=15)
                if 'SHOW_CEREMONY_CLASSIFICATION' in text and ('final',0) not in screens:
                    screens.add(('final',0))
                    subprocess.run(['import','-window','root',str(OUT/(label+'-ceremony-final.png'))],check=True,timeout=15)
                time.sleep(.2)
        finally:
            if process.poll() is None:process.terminate();process.wait(timeout=10)
            if recorder:assert recorder.wait(timeout=15)==0,'Native ceremony recording failed'
    text=log.read_text()
    assert process.returncode==0 and ('CHAMP_NATIVE_CHECKPOINT races=2' if stop else 'CHAMP_NATIVE_PASS ') in text,text[-3000:]
    save=next((Path(line.split('SHELL_SAVE_PATH ',1)[1]) for line in text.splitlines() if 'SHELL_SAVE_PATH ' in line),save)
first=(OUT/'first-two.log').read_text();last=(OUT/'resume-final.log').read_text();verified=(OUT/'verify-completed.log').read_text();text=first+last
summary=json.loads(last.split('CHAMP_NATIVE_PASS ',1)[1].splitlines()[0])
assert json.loads(verified.split('CHAMP_NATIVE_PASS ',1)[1].splitlines()[0])==summary,'Completed career changed after restart'
assert 'CHAMP_NATIVE_START ' not in verified,'Completed run restarted a race'
starts=[dict(re.findall(r'(\w+)=([^\s]+)',line)) for line in text.splitlines() if 'CHAMP_NATIVE_START ' in line]
assert [r['track'] for r in starts]==['iron_chorus','razorline_riot','cathedral_of_ash','machine_reign','frostfire_run'],starts
assert all(r['grid']=='12' and r['laps']=='3' for r in starts)
results=[json.loads(line.split('CHAMP_NATIVE_RESULT ',1)[1]) for line in text.splitlines() if 'CHAMP_NATIVE_RESULT ' in line]
assert len(results)==5 and all(len(r['rows'])==12 for r in results)
report={'starts':starts,'results':results,'restart_after_race':2,'save_path':str(save),'summary':summary,'completion_reload':True}
(OUT/'native-report.json').write_text(json.dumps(report,indent=2)+'\n')
# Preserve the isolated save for further visual QA; never touch the player's default preferences.
print('CHAMPIONSHIP NATIVE PASS: five full races, twelve real results each, restart after race two, ceremony and career')
