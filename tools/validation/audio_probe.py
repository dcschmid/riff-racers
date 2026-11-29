#!/usr/bin/env python3
"""Real native playback into an isolated PipeWire monitor; no null audio device."""
import hashlib,json,os,signal,subprocess,sys,time
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT=Path(__file__).resolve().parents[2];os.chdir(ROOT)
sys.path.insert(0,str(ROOT/'tools/validation'))
import engine_args
archive=Path(engine_args.project_file()).with_suffix('.arcd')
archive_sha=hashlib.sha256(archive.read_bytes()).hexdigest() if archive.exists() else None
OUTPUT=Path(os.environ.get('RIFF_AUDIO_EVIDENCE',str(ROOT/'build/audio-evidence')))
if not OUTPUT.resolve().is_relative_to((ROOT/'build').resolve()):raise ValueError('audio evidence must stay under build/')
if os.environ.get('RIFF_TRACK') and os.environ['RIFF_TRACK']!='iron_chorus':OUTPUT=OUTPUT/os.environ['RIFF_TRACK']
OUTPUT.mkdir(parents=True,exist_ok=True)
mode=sys.argv[2] if len(sys.argv)>2 else 'race'
music=sys.argv[3] if len(sys.argv)>3 else '0'
tier=sys.argv[4] if len(sys.argv)>4 else 'headliner'
pace=os.environ.get('RIFF_MUSIC_PACE','normal')
laps=int(os.environ.get('RIFF_MUSIC_LAPS','3'))
name=mode+('-'+tier if mode=='fixture' else '-'+pace+('-'+str(laps)+'laps' if laps!=3 else '') if mode=='music' else '')+'-music'+music;log=OUTPUT/(name+'.log');recording=OUTPUT/(name+'.wav')
module=subprocess.check_output(['pactl','load-module','module-null-sink','sink_name=riff_audio_test','rate=44100','channels=2'],text=True).strip()
sink_index=next(s['index'] for s in json.loads(subprocess.check_output(['pactl','--format=json','list','sinks'],text=True)) if s['name']=='riff_audio_test')
routed=set()
env={**os.environ,'PULSE_SINK':'riff_audio_test','LP_NUM_THREADS':'2','ALSOFT_DRIVERS':'pulse','DM_SERVICE_PORT':'dynamic'}
recorder=None;process=None;max_rss=0
try:
    recorder=subprocess.Popen(['parecord','--device=riff_audio_test.monitor','--file-format=wav','--format=s16le','--rate=44100','--channels=2',str(recording)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    with log.open('w') as stream:
        boot='track_select' if mode=='music-menu' else 'race'
        autoplay='0' if mode in ('music','music-menu') else '1'
        command=[sys.argv[1],'--config=racing.boot_mode='+boot,'--config=racing.autoplay='+autoplay,'--config=racing.audio_probe='+mode,
            '--config=racing.test_music='+music,'--config=racing.audio_debug=1','--config=racing.preferences=audio_probe','--config=racing.difficulty='+tier,
            '--config=physics.max_fixed_timesteps=8','--config=engine.max_time_step=0.2','--config=engine.run_while_iconified=1',
            '--config=profiler.port=18097',*engine_args.track_config()]
        if os.environ.get('RIFF_AUDIO_WEATHER_PRESET'):
            preset=os.environ['RIFF_AUDIO_WEATHER_PRESET']
            if not preset.replace('_','').isalnum():raise ValueError('invalid weather preset')
            command+=['--config=racing.weather=on','--config=racing.weather_preset='+preset,'--config=racing.weather_log=1']
        if os.environ.get('RIFF_SOUNDTRACK_PROBE')=='1':command+=['--config=racing.soundtrack_probe=1']
        if os.environ.get('RIFF_FIELD_PROBE')=='1':command+=['--config=racing.field_probe=stress']      # S4-15: twelve drivers scripted around the player (game/main/field_probe.lua)
        if os.environ.get('RIFF_VOICE_PROBE') in ('1','restart','restart_coop','samecomponent'):command+=['--config=racing.voice_probe='+os.environ['RIFF_VOICE_PROBE']]      # S4-14: the native voice API protocol instead of the fixture show (mode fixture)
        if os.environ.get('RIFF_AUDIO_STATE')=='1':command+=['--config=racing.audio_state=1']      # S4-10: AUDIO_STATE lines of the player's kart in the log (dev recorder)
        if mode=='race':command+=['--config=racing.smoke=1']
        if mode=='music':command+=['--config=racing.music_probe=1','--config=racing.lap_probe='+pace,'--config=racing.lap_probe_laps='+str(laps)]
        if os.environ.get('RIFF_MUSIC_FULL_GRID')=='1':command+=['--config=racing.music_full_grid=1']
        if mode=='music-menu':command+=['--config=racing.music_probe=1','--config=racing.music_menu_probe=1']
        if music=='0':command+=['--config=racing.music_enabled=0']
        process=subprocess.Popen(command+[engine_args.project_file()],env=env,stdout=stream,stderr=subprocess.STDOUT)
        started=time.monotonic();screenshot=False;results_shot=False
        while process.poll() is None:
            content=log.read_text()
            streams=json.loads(subprocess.check_output(['pactl','--format=json','list','sink-inputs'],text=True))
            for item in streams:
                if item.get('properties',{}).get('application.process.id')==str(process.pid) and item['index'] not in routed:
                    # OpenAL may create a temporary enumeration stream and destroy it
                    # between listing and routing. Retry the next actual stream.
                    moved=True
                    if item['sink']!=sink_index:
                        moved=subprocess.run(['pactl','move-sink-input',str(item['index']),'riff_audio_test'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
                    if moved:
                        volume=subprocess.run(['pactl','set-sink-input-volume',str(item['index']),'100%'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                        if volume.returncode==0:routed.add(item['index'])
            if os.environ.get('RIFF_VOICE_PROBE'):       # S4-14: the voice protocol provokes exactly two engine errors on purpose (a flood of plays, a component that does not exist)
                content='\n'.join(l for l in content.splitlines() if 'all sounds instances are used' not in l and 'no_such_component' not in l)
            if any(e in content for e in ['ERROR:SCRIPT:','ERROR:RESOURCE:','ERROR:GAMESYS:','ERROR:SOUND:','ERROR:ENGINE:']):raise RuntimeError('native audio/runtime error; inspect '+str(log))
            if time.monotonic()-started>float(os.environ.get('DEFOLD_PROBE_TIMEOUT','360')):raise RuntimeError('audio probe timeout')
            try:
                for line in Path('/proc/'+str(process.pid)+'/status').read_text().splitlines():
                    if line.startswith('VmRSS:'):max_rss=max(max_rss,int(line.split()[1]))
            except FileNotFoundError:pass
            if not screenshot and time.monotonic()-started>15:
                subprocess.run(['import','-window','root',str(OUTPUT/(name+'.png'))],check=True,timeout=10);screenshot=True
            if not results_shot and 'MUSIC_RESPONSE mode=results' in content:
                subprocess.run(['import','-window','root',str(OUTPUT/(name+'-results.png'))],check=True,timeout=10);results_shot=True
            time.sleep(.2)
        marker='MUSIC_MENU_PASS' if mode=='music-menu' else 'MUSIC_PROBE_PASS' if mode=='music' else 'RUNTIME_SMOKE_PASS' if mode=='race' else 'FIELD_PROBE_PASS' if os.environ.get('RIFF_FIELD_PROBE')=='1' else 'AUDIO_FIXTURE_PASS'
        if process.returncode!=0 or marker not in log.read_text():raise RuntimeError('audio probe incomplete: '+str(log))
finally:
    if process and process.poll() is None:process.terminate();process.wait(timeout=10)
    if recorder:
        recorder.send_signal(signal.SIGINT);recorder.wait(timeout=10)
    subprocess.run(['pactl','unload-module',module],check=True)
x,rate=sf.read(recording);peak=float(np.max(np.abs(x)));rms=float(np.sqrt(np.mean(x*x)))
metrics=dict(full_grid=os.environ.get('RIFF_MUSIC_FULL_GRID')=='1',mode=mode,difficulty=tier,test_music=music,pace=pace,laps=laps if mode in ('music','race') else None,fixture_only=mode=='fixture',archive_sha256=archive_sha,timestamp_clock='wall' if 'MUSIC_PROBE_CLOCK wall' in log.read_text() else 'simulation',seconds=len(x)/rate,peak_db=20*np.log10(max(1e-12,peak)),rms_db=20*np.log10(max(1e-12,rms)),clipped_samples=int(np.sum(np.abs(x)>=.999)),max_rss_kib=max_rss)
(OUTPUT/(name+'.json')).write_text(json.dumps(metrics,indent=2)+'\n')
if rms<1e-5:raise RuntimeError('recording is silent; check routing')
if metrics['clipped_samples']:raise RuntimeError('recording clipped')
if music=='0' and metrics['peak_db']>-6:raise RuntimeError('SFX headroom below 6 dB')
print('AUDIO PLAYBACK PASS:',json.dumps(metrics))
