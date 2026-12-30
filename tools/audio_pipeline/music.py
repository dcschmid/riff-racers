"""Original soundtrack registry, validation and native dynamic-bank generation."""
import hashlib, json, math, re
from pathlib import Path

CONFIG = 'game/content/audio/music.json'
MANIFEST = 'assets/audio/processed/music/manifest.json'


def load(root):
    return json.loads((root/CONFIG).read_text())


def project_original(pack):
    path = Path(pack.get('source',''))
    return (pack.get('origin') == 'project_original' and
        pack.get('license') == 'LicenseRef-Project-Original' and
        path.as_posix().startswith('assets/audio/source/mureka/') and
        '..' not in path.parts and path.suffix.lower() == '.wav')


PROVENANCE = ('docs/audio-production/prepared.json', 'docs/engineering/audio-sprint-4/music-candidates/manifest.csv', 'docs/engineering/audio-sprint-4/music-candidates/s4-29-round4.json', 'docs/engineering/sound-01/race-songs.json')


def project_generated(pack):
    """Narrow project-output exception; never grants a license to external samples."""
    path = Path(pack.get('source', ''))
    return (pack.get('origin') == 'project_generated' and
        pack.get('license') == 'LicenseRef-Project-Generated' and
        pack.get('generator') in ('ACE-Step-1.5', 'sa3-small-sfx') and
        path.as_posix().startswith('assets/audio/source/gaf/') and
        '..' not in path.parts and path.suffix == '.wav' and
        pack.get('provenance') in PROVENANCE and
        isinstance(pack.get('seed'), int) and bool(pack.get('prompt')))


def required_cues(config):
    result=set()
    for track in config['tracks'].values(): result.update(track.get(k) for k in ('continuous','main'))
    for world in config['worlds'].values(): result.update(world.get(k) for k in ('menu_music','results_music'))
    return result


def check(root, runtime=True):
    from .music_dsp import digest, safe_output
    if not (root/CONFIG).exists(): return []
    config = load(root); errors = []
    sources = {p['source']:p for p in json.loads((root/'assets/licenses/registry.json').read_text())['packs']}
    for key, master in config['masters'].items():
        pack = sources.get(master.get('source'), {})
        source = root/master.get('source','')
        if not (project_original(pack) or project_generated(pack) and pack.get("generator")=="ACE-Step-1.5") or pack.get('sha256') != master.get('sha256'):
            errors.append('unregistered project music: '+key)
        # The masters are git-ignored (large WAVs), so a fresh clone has none: an absent master is fine because the processed OGGs
        # and their manifest are what ships. A master that is present must still match its registered checksum.
        if source.is_file() and digest(source) != master.get('sha256'):
            errors.append('music SOURCE ASSET MODIFIED: '+key)
        gain = master.get('processing',{}).get('gain_db')
        if type(gain) not in (int,float) or not math.isfinite(gain) or not -30 <= gain <= 0:
            errors.append('invalid static music gain: '+key)
    manifest = json.loads((root/MANIFEST).read_text()) if (root/MANIFEST).exists() else {}
    assets = set();encoded = {}
    for key, cue in config['cues'].items():
        if not re.fullmatch(r'[a-z][a-z0-9_]*',key) or not re.fullmatch(r'music_[a-z0-9_]+',cue.get('bank','')):
            errors.append('invalid native music id/bank: '+key)
        try: destination = safe_output(root, cue['asset'].lstrip('/'))
        except (KeyError,ValueError): errors.append('unsafe music output: '+key);continue
        assets.add(cue['asset'].lstrip('/'))
        if cue.get('alias'):
            original=config['cues'].get(cue['alias'],{})
            if not original or original.get('alias') or any(cue.get(field,0 if field in ('overlap','fade') else None)!=original.get(field,0 if field in ('overlap','fade') else None)
                for field in ('asset','master','region','overlap','fade')):
                errors.append('music alias differs from encoded region: '+key)
        elif cue['asset'] in encoded:
            errors.append('duplicate encoded music output: '+key)
        else: encoded[cue['asset']]=key
        master = config['masters'].get(cue.get('master'),{})
        region = cue.get('region',[])
        if len(region)!=2 or any(type(t) not in (int,float) or not math.isfinite(t) for t in region) or not 0 <= region[0] < region[1] <= master.get('duration',0):
            errors.append('invalid music region: '+key);continue
        if region != [0,master['duration']] and master.get('review_status') != 'reviewed':
            errors.append('music region needs listening review: '+key)
        overlap = cue.get('overlap',0)
        if type(overlap) not in (int,float) or not 0 <= overlap < (region[1]-region[0])/2 or region[1]+overlap > master['duration']:
            errors.append('invalid music overlap: '+key)
        for marker in cue.get('transition_markers',[]):
            if type(marker) not in (int,float) or not math.isfinite(marker) or not 0<=marker<region[1]-region[0]:
                errors.append('invalid cue-local transition marker: '+key)
        if runtime:
            rel = cue['asset'].lstrip('/'); info = manifest.get(rel,{})
            if not destination.is_file():
                if key in required_cues(config): errors.append('missing processed music: '+key)
                else: continue
            elif digest(destination) != info.get('sha256'): errors.append('processed music stale: '+key)
            expected = hashlib.sha256(json.dumps(dict(cue=cue,master=master,encoding=config['encoding']),sort_keys=True).encode()).hexdigest()
            # Aliases sharing a file must have identical processing, except native looping/bank.
            if not cue.get('alias') and (info.get('recipe_sha256')!=expected or info.get('processor_sha256')!=digest(Path(__file__).with_name('music_dsp.py'))):
                errors.append('processed music recipe stale: '+key)
    if runtime and set(manifest)-assets: errors.append('processed music manifest stale: output index')
    for key, track in config['tracks'].items():
        if track.get('music_id') not in config['masters']:
            errors.append('missing track music master: '+key);continue
        for required in ('continuous','main'):
            if track.get(required) not in config['cues']: errors.append('missing required music cue: '+key+' '+required)
        main=config['cues'].get(track.get('main'),{})
        if main and not main.get('loop'): errors.append('main race fallback must loop: '+key)
        seconds=track.get('preview_seconds',20)
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 15<=seconds<=30:
            errors.append('music preview must be 15..30 seconds: '+key)
        for marker in track.get('transition_markers',[]):
            continuous=config['cues'].get(track.get('continuous'),{})
            duration=(continuous.get('region',[0,0])[1]-continuous.get('region',[0,0])[0])
            if type(marker) not in (int,float) or not math.isfinite(marker) or not 0 <= marker < duration:
                errors.append('invalid cue-local transition marker: '+key)
        markers=track.get('transition_markers',[])
        if any(b<=a for a,b in zip(markers,markers[1:]) if type(a) in (int,float) and type(b) in (int,float)): errors.append('transition markers must ascend: '+key)
        # S4-29: where the final-lap cue is entered, how much louder it plays than the race song (dB) and where the race song is re-entered when the cue ends before the lap does
        fin=config['cues'].get(track.get('final_lap'),{})
        fin_length=(fin.get('region',[0,0])[1]-fin.get('region',[0,0])[0]) if fin else 0
        num=lambda v:type(v) in (int,float) and math.isfinite(v)
        if 'final_lap_entry' in track and (not num(track['final_lap_entry']) or not 0<=track['final_lap_entry']<=max(0,fin_length-10)): errors.append('invalid final lap entry: '+key)
        if 'final_lap_trim_db' in track and (not num(track['final_lap_trim_db']) or not -6<=track['final_lap_trim_db']<=6): errors.append('invalid final lap trim: '+key)
        if 'final_lap_leave' in track and (not num(track['final_lap_leave']) or not track.get('final_lap_entry',0)+10<=track['final_lap_leave']<=fin_length): errors.append('invalid final lap leave: '+key)
        if track.get('final_lap_return') is not None and 'final_lap_return' in track:
            continuous=config['cues'].get(track.get('continuous'),{})
            length=(continuous.get('region',[0,0])[1]-continuous.get('region',[0,0])[0])
            if not num(track['final_lap_return']) or not 0<=track['final_lap_return']<length-10: errors.append('invalid final lap return: '+key)
    for key, world in config['worlds'].items():
        for required in ('menu_music','results_music'):
            if world.get(required) not in config['cues']: errors.append('missing world music: '+key+' '+required)
            elif not config['cues'][world[required]].get('loop'): errors.append('world music must loop: '+key+' '+required)
    return errors


def process(root):
    from .music_dsp import render
    errors = check(root, runtime=False)
    if errors: raise ValueError('; '.join(errors))
    config = load(root); manifest = {}
    previous = json.loads((root/MANIFEST).read_text()) if (root/MANIFEST).exists() else {}
    from .music_dsp import digest
    for cue in config['cues'].values():
        if cue.get('alias'): continue
        relative=cue['asset'].lstrip('/'); master=config['masters'][cue['master']]
        expected=hashlib.sha256(json.dumps(dict(cue=cue,master=master,encoding=config['encoding']),sort_keys=True).encode()).hexdigest()
        old=previous.get(relative,{})
        if (old.get('recipe_sha256')==expected and
            old.get('processor_sha256')==digest(Path(__file__).with_name('music_dsp.py')) and
            (root/relative).is_file() and digest(root/relative)==old.get('sha256')):
            manifest[relative]=old
        else:
            manifest[relative] = render(root, master, cue, config['encoding'])
    (root/MANIFEST).parent.mkdir(parents=True,exist_ok=True)
    (root/MANIFEST).write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


def artifacts(root):
    import sys
    sys.path.insert(0,str(root/'tools/asset_import'))
    from generate import lua
    config = load(root); out = {}; sounds = {}; banks = {}
    manifest = json.loads((root/MANIFEST).read_text()) if (root/MANIFEST).exists() else {}
    omitted=[]
    for key, cue in list(config['cues'].items()):
        if key not in required_cues(config) and not (root/cue['asset'].lstrip('/')).is_file():
            omitted.append(key);del config['cues'][key];continue
        name = 'm_'+key; bank = cue['bank']; path = 'game/content/audio/banks/'+name+'.sound'
        banks.setdefault(bank,{})[name] = path
        out[path] = f'sound: "{cue["asset"]}"\nlooping: {int(cue["loop"])}\ngroup: "music"\ngain: 1\nspeed: 1\n'
        duration = manifest.get(cue['asset'].lstrip('/'),{}).get('duration',cue['region'][1]-cue['region'][0])
        sounds[key] = dict(asset=cue['asset'],bank=bank,category='music',components=[name],loop=cue['loop'],
            max_voices=1,priority=100,gain=1,gain_min=1,gain_max=1,pitch_min=1,pitch_max=1,cooldown=0,duration=duration)
        cue['duration'] = duration
    for bank, components in banks.items():
        prototype = f'game/content/audio/music_banks/{bank}.collection'
        data = ''.join(f'components {{ id: "{name}" component: "/{path}" }}\n' for name,path in components.items())
        out[prototype] = 'name: "'+bank+'"\nembedded_instances { id: "music" data: '+json.dumps(data)+' }\n'
        out[f'game/content/audio/music_banks/{bank}.collectionfactory'] = f'prototype: "/{prototype}"\nload_dynamically: true\n'
    for track in config['tracks'].values():
        for optional in ('preview','final_lap'):
            if track.get(optional) not in config['cues']: track[optional] = track['main']
    config['optional_fallbacks']=omitted
    out['game/content/audio/music.lua'] = '-- Generated from music.json.\nreturn '+lua(config)+'\n'
    return out, sounds, banks


def components(root):
    _,_,banks = artifacts(root)
    return ''.join(f'components {{ id: "{bank}" component: "/game/content/audio/music_banks/{bank}.collectionfactory" }}\n' for bank in sorted(banks))
