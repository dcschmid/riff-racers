"""Measured provisional edits and integration into the existing content pipeline."""
import copy
import html
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly, find_peaks
from production import ROOT, GAF, PROFILE, CATALOG, read, write, sha
sys.path.insert(0, str(ROOT / 'tools'))
from audio_pipeline import music


def loudness(path):
    p = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(path),
                        '-af', 'loudnorm=I=-18:TP=-4:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True, check=True)
    return json.JSONDecoder().raw_decode(p.stderr[p.stderr.rfind('{'):])[0]


def loop_region(x, rate, minimum):
    # Recurrent phrase candidates on the measured onset grid, with spectral/energy matching.
    # This proposes boundaries; it does not certify harmony or human-perceived phrasing.
    mono = resample_poly(x.mean(axis=1), 1, rate // 2000)
    hop = 40
    frames = np.array([mono[i:i+hop] for i in range(0, len(mono)-hop, hop)])
    energy = np.sqrt(np.mean(frames**2, axis=1))
    onset = np.maximum(0, np.diff(energy, prepend=energy[0]))
    corr = np.correlate(onset-onset.mean(), onset-onset.mean(), mode='full')[len(onset)-1:]
    lags = np.arange(13, 51)
    lag = int(lags[np.argmax(corr[lags])])
    beat = lag * .02
    peaks, _ = find_peaks(onset, distance=max(1, int(lag*.75)), prominence=np.std(onset)*.3)
    starts = peaks[(peaks*.02 > 4) & (peaks*.02 < 28)]
    best = None
    # Multiband log spectra over one bar distinguish chord/riff texture better than RMS alone.
    spectra = np.log1p(np.abs(np.fft.rfft(frames, axis=1))*20)
    for a in starts:
        for bars in range(max(8, int(np.ceil(minimum/(16*beat)))*4), int((len(x)/rate-12)/(4*beat))+1, 4):
            ideal = a + round(bars*4*lag)
            options = peaks[np.abs(peaks-ideal) < lag*.35]
            for b in options:
                if b*.02 > len(x)/rate-6 or (b-a)*.02 < minimum:
                    continue
                width = min(lag*4, len(spectra)-b)
                s1,s2 = spectra[a:a+width],spectra[b:b+width]
                if len(s1)!=len(s2) or width<lag*2:
                    continue
                score = float(np.mean((s1-s2)**2)) + abs(float(np.mean(energy[a:a+width])-np.mean(energy[b:b+width])))*10
                score += abs(b-ideal)/lag*.05
                if best is None or score < best[0]: best=(score,a*.02,b*.02,bars)
    if best is None:
        raise ValueError('no usable measured phrase candidate')
    score,a,b,bars = best
    return a,b,dict(bpm_hint=60/beat, bars_hint=bars, spectral_distance=score,
                    method='onset-grid and recurrent spectral phrase proposal; human review pending')


def prepare():
    takes = read(PROFILE / 'takes.json', {})
    catalog = read(CATALOG)
    manifest = read(PROFILE / 'prepared.json', {})
    for cue in catalog['cues']:
        id = cue['id']
        options = [(key,t) for key,t in takes.items() if key.startswith(id+'_') and not key.endswith('_style') and t.get('wav')]
        if not options or cue['group']=='race' and len(options)<2:
            raise ValueError('generation pending: '+id)
        # Technical choice only: prefer unclipped, non-silent takes with moderate HF energy.
        def score(pair):
            m=pair[1]['metrics'];return abs(m.get('rms_db',-18)+18)+max(0,m.get('peak_db',0)+.5)*10+max(0,m.get('hf_delta_db',-10)+6)*2
        key,take = min(options,key=score)
        fingerprint=sha(Path(take['wav']))
        revision='phrase-v2'
        if manifest.get(id,{}).get('raw_sha256')==fingerprint and manifest[id].get('revision')==revision and (ROOT/manifest[id]['source']).exists():
            continue
        x,rate=sf.read(take['wav'],dtype='float32',always_2d=True)
        if not np.isfinite(x).all() or np.max(np.abs(x))<.001: raise ValueError('invalid samples '+id)
        raw_length=len(x)/rate
        clip_fraction=float(np.mean(np.abs(x)>=.9999))
        if clip_fraction>.0001: raise ValueError('excessive raw clipping '+id)
        if x.shape[1]!=2 or raw_length < (120 if cue['group']=='race' else 8):
            raise ValueError('incomplete generated source '+id)
        edit={'method':'complete one-shot with 30ms entry and 250ms tail fades'}
        if cue['loop']:
            if cue['group']=='ambience':
                a,b=1.,raw_length-2;edit={'method':'stationary ambience with 1s complementary overlap; listen for repetition'};overlap=1.
            else:
                a,b,edit=loop_region(x,rate,120 if cue['group']=='race' else min(30,raw_length*.45));overlap=.02
            n=round(overlap*rate);start,end=round(a*rate),round(b*rate)
            y=x[start:end].copy();phase=np.linspace(0,np.pi,n)[:,None];w=.5-.5*np.cos(phase)
            y[:n]=x[end:end+n]*(1-w)+y[:n]*w
            edit.update(region=[a,b],overlap=overlap)
        else:
            y=x.copy();n=round(.03*rate);y[:n]*=np.linspace(0,1,n)[:,None]
            n=round(.25*rate);y[-n:]*=np.linspace(1,0,n)[:,None]
        # Keep a distinct immutable derived source. Raw generator takes remain external.
        source=f'assets/audio/source/gaf/{id}_{revision}.wav'
        dest=ROOT/source;dest.parent.mkdir(parents=True,exist_ok=True)
        from math import gcd
        g=gcd(rate,44100);y=resample_poly(y,44100//g,rate//g,axis=0)
        import io
        buffer=io.BytesIO();sf.write(buffer,y,44100,format='WAV',subtype='PCM_24')
        data=buffer.getvalue()
        if dest.exists() and dest.read_bytes()!=data:
            raise ValueError('refuse to overwrite archived source '+source)
        if not dest.exists(): dest.write_bytes(data)
        measure=loudness(dest)
        target=-23 if cue['group']=='ambience' else -18
        gain=min(0,target-float(measure['input_i']),-4-float(measure['input_tp']))
        archived=PROFILE/'masters'/f'{id}_{revision}_48k.wav'
        archived.parent.mkdir(exist_ok=True)
        mastered=resample_poly(y,160,147,axis=0)*10**(gain/20)
        archive_buffer=io.BytesIO();sf.write(archive_buffer,mastered,48000,format='WAV',subtype='PCM_24')
        if archived.exists() and archived.read_bytes()!=archive_buffer.getvalue():
            raise ValueError('refuse to replace mastered archive '+id)
        if not archived.exists():archived.write_bytes(archive_buffer.getvalue())
        manifest[id]=dict(revision=revision,mastered_archive=str(archived),mastered_archive_sha256=sha(archived),source=source,sha256=sha(dest),raw=take['wav'],raw_sha256=fingerprint,
            selected_take=key,seed=take['request']['seed'],candidates=[k for k,_ in options],
            duration=len(y)/44100,raw_duration=raw_length,raw_clip_fraction=clip_fraction,edit=edit,loudness=measure,gain_db=gain,
            status='provisional',listening='Genre, vocal leakage, riff identity and loop phrasing NOT approved')
        write(PROFILE/'prepared.json',manifest)
    write(ROOT/'docs/audio-production/prepared.json',manifest)
    rows=['<!doctype html><meta charset="utf-8"><title>Riff Racers A/B review</title><h1>Provisional audio review</h1><p>Human approval pending: genre, no vocals, riff identity, cymbals, seam over five repetitions and in-game SFX masking.</p>']
    for cue in catalog['cues']:
        rows.append('<h2>'+html.escape(cue['title'])+'</h2><p>'+html.escape(cue.get('listening_check','Check texture, fatigue and repetition.'))+'</p>')
        for key,t in takes.items():
            if key.startswith(cue['id']+'_') and t.get('wav'):
                rows.append('<p>'+html.escape(key)+' · seed '+str(t['request']['seed'])+' · '+str(t['metrics'].get('duration_s'))+'s</p><audio controls preload="none" src="'+Path(t['wav']).as_uri()+'"></audio>')
    (PROFILE/'listen.html').write_text('\n'.join(rows))


def integrate():
    prepared=read(PROFILE/'prepared.json');catalog=read(CATALOG)
    config=music.load(ROOT)
    backup=PROFILE/'original-music.json'
    if not backup.exists():write(backup,config)
    packs=read(ROOT/'assets/licenses/registry.json')
    sounds=read(ROOT/'game/content/audio/sounds.json')
    recipes=read(ROOT/'assets/audio/recipes.json')
    for cue in catalog['cues']:
        id=cue['id'];p=prepared[id];amb=cue['group']=='ambience'
        pack=dict(id='generated-'+id,name=cue['title'],creator='BrimFrame',website='https://github.com/dcschmid/game-audio-forge',
            url='https://huggingface.co/thepatch/stable-audio-3-small-sfx-GGUF' if amb else 'https://huggingface.co/ACE-Step/Ace-Step1.5',
            download='Local GAF production, 2026-11-08',license='LicenseRef-Project-Generated',
            license_file='docs/audio-production/licenses/GENERATED_OUTPUTS.md',
            backend_license_file='docs/audio-production/licenses/stable-audio-community.txt' if amb else 'docs/audio-production/licenses/ace-step-MIT.txt',
            source=p['source'],sha256=p['sha256'],original_filename=Path(p['raw']).name,
            modifications=p['edit']['method'],origin='project_generated',generator='sa3-small-sfx' if amb else 'ACE-Step-1.5',
            provenance='docs/audio-production/prepared.json',seed=p['seed'],prompt=cue['caption'])
        packs['packs']=[x for x in packs['packs'] if x['id']!=pack['id']]+[pack]
        if amb:
            asset=f'assets/audio/processed/gaf/{id}.ogg'
            recipes=[r for r in recipes if r['output']!=asset]
            recipes.append(dict(output=asset,duration=min(19,p['duration']),loop=True,crossfade=1,peak_db=-10,
                layers=[dict(source=p['source'],start=0,gain=.3)]))
            track={'ambient_arena':'iron_chorus','ambient_scrapyard':'razorline_riot','ambient_cathedral':'cathedral_of_ash','ambient_forge':'machine_reign','ambient_frostfire':'frostfire_run'}[id]
            bank='iron_chorus' if track=='iron_chorus' else 'metal_world_1'
            sounds[id]=dict(asset='/'+asset,category='ambience',bank=bank,gain=.3,gain_min=1,gain_max=1,pitch_min=1,pitch_max=1,cooldown=0,loop=True,positional=False,max_voices=1,priority=12)
            profile=ROOT/f'game/content/audio/worlds/{track}.json';data=read(profile)
            # One quiet place bed replaces one generic global layer, retaining zone, weather and hazard detail.
            old={'iron_chorus':'industrial_hum','razorline_riot':'mw_machinery_hard','cathedral_of_ash':'mw_cavern_drone','machine_reign':'mw_factory_hum','frostfire_run':'mw_wind_gust'}[track]
            data['global_layers'].pop(old,None);data['global_layers'][id]=.4
            write(profile,data)
            continue
        config['masters'][id]=dict(title=cue['title'],world='metal',track=cue['track'],subgenre=cue['genre'],source=p['source'],sha256=p['sha256'],duration=p['duration'],review_status='provisional',processing={'gain_db':p['gain_db']})
        runtime_id={'w01_01_iron_chorus':'iron_chorus','w01_02_razorline_riot':'razorline_riot','w01_03_into_the_cathedral':'cathedral_of_ash','w01_04_thunderforge':'machine_reign','w01_05_frostfire_run':'frostfire_run','global_main_menu':'menu','global_results':'results'}.get(id)
        targets=[runtime_id+'_continuous',runtime_id+'_main']+([runtime_id+'_preview'] if cue['group']=='race' else []) if runtime_id else [id]
        for n,key in enumerate(targets):
            entry=dict(master=id,bank='music_'+(runtime_id or id),asset=f'/assets/audio/processed/music/gaf/{id}.ogg',region=[0,p['duration']],loop=cue['loop'] if not runtime_id or cue['group']=='race' and n<2 else n==1,fade=0,overlap=0,notes='Provisional local ACE-Step; human review pending')
            if n:entry['alias']=targets[0]
            if key.endswith('_preview'):entry['bank']='music_'+runtime_id+'_preview'
            config['cues'][key]=entry
        if cue['group']=='race':config['tracks'][runtime_id]['music_id']=id
    config['worlds']['metal'].update(garage_music='global_garage',championship_music='global_championship',podium_music='global_podium',champion_music='global_champion',rewind_music='global_riff_rewind')
    write(ROOT/'assets/licenses/registry.json',packs);write(ROOT/'game/content/audio/sounds.json',sounds)
    write(ROOT/'assets/audio/recipes.json',recipes);write(ROOT/music.CONFIG,config)
    music.process(ROOT)
    from audio_pipeline import content
    if any('gaf/' in error or 'missing processed audio: ambient_' in error for error in content.check(ROOT)):
        subprocess.run([sys.executable,str(ROOT/'tools/audio'),'process','--only','/gaf/'],cwd=ROOT,check=True)
    subprocess.run([sys.executable,str(ROOT/'tools/audio'),'ogg-process'],cwd=ROOT,check=True)
    subprocess.run([str(ROOT/'tools/assets'),'data'],cwd=ROOT,check=True)


def validate():
    from quality import measure
    measure()
    subprocess.run([sys.executable,str(ROOT/'tools/audio'),'check'],cwd=ROOT,check=True)
    subprocess.run([str(ROOT/'tools/validate')],cwd=ROOT,check=True)
