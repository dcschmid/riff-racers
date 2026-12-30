"""S4-09: the asset gate. From owner-approved candidates to controlled, game-ready, fully attributed assets.

What gets in: only candidates that have BOTH a technical pass (this tool, with real decoders) AND a manual pass (the owner's listening, recorded with date and wording in the
candidate ledgers of S4-07 / S4-08). Nothing else is written into the game tree by this tool.

  apply-sfx   put the approved sound-effect cuts through the project's own pipeline: sources copied into assets/audio/source (hash-checked against the register), one registry pack per
              new source, one `approved` recipe per cut (tools/audio_pipeline/approved.py), one sounds.json entry per moment with the approved cuts as `variants` (the voice
              allocator already rotates through variants, so the cuts play alternately).
  qa          technical QA of what the game will load (the Vorbis files) with real decoders: format, silence, clipping, peak, loudness, duration, hash chain.
  apply-music-provisional   (S4-29 round 4) NOT the gate: the owner-instructed take of a track built in as a PROVISIONAL final-lap cue before it has been heard (`review_status: provisional`, no
              listening approval claimed, no row in approved-assets.csv); the heard cue stays as the fallback.
  manifest    approved-assets.csv: one row per runtime asset with source, version, processing, hashes, QA, licence, listening approval and target reference.

Nothing here wires a sound to a game event: the triggers belong to the packages S4-19 (walls), S4-20 (pit), S4-27 (crowd), S4-29 (final lap) and S4-31 (finish).
"""
import argparse
import csv
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gaf_jobs  # noqa: E402
import gaf_preflight  # noqa: E402
import level_match  # noqa: E402
import recorded_sources as rs  # noqa: E402

SPRINT = ROOT / 'docs/engineering/audio-sprint-4'
RECIPES = ROOT / 'assets/audio/recipes.json'
SOUNDS = ROOT / 'game/content/audio/sounds.json'
REGISTRY = ROOT / 'assets/licenses/registry.json'
APPROVED_CSV = SPRINT / 'approved-assets.csv'
PEAK_DB = -12.0                                   # the project's default peak for a processed sound effect
CEILING_DB = -1.0                                 # a decoded Vorbis file must keep this much true-peak headroom (the project's own Vorbis rule is the same 1 dB)

# piece (S4-07) -> the sound id the game registry will carry and how the voice allocator plays it
MOMENTS = {
    'pit-wheel-off': dict(bus='pit', sound='pit_wheel_off', folder='gameplay', gain=0.8, positional=True, max_voices=1, priority=70, cooldown=0.05, pack='pit', target='S4-20: pit.lua, wheels coming off the hubs (service 0.28 to 0.50)', gap='GM-PIT-05'),
    'pit-wheel-laydown': dict(bus='pit', sound='pit_wheel_laydown', folder='gameplay', gain=0.8, positional=True, max_voices=1, priority=70, cooldown=0.05, pack='pit', target='S4-20: pit.lua, wheels laid down (service 0.28 to 0.50)', gap='GM-PIT-05'),
    'pit-wheel-fit': dict(bus='pit', sound='pit_wheel_fit', folder='gameplay', gain=0.8, positional=True, max_voices=1, priority=70, cooldown=0.05, pack='pit', target='S4-20: pit.lua, wheels fitted (service from 0.56)', gap='GM-PIT-06'),
    'con-stone-impact': dict(bus='collision', sound='wall_stone_hit', folder='kart/collision', gain=0.574, positional=False, max_voices=1, priority=60, cooldown=0.25, pack='contact', target='S4-19: collision on a stone wall material', gap='GM-CON-04'),
    'con-ice-impact': dict(bus='collision', sound='wall_ice_hit', folder='kart/collision', gain=0.574, positional=False, max_voices=1, priority=60, cooldown=0.25, pack='contact', target='S4-19: collision on an ice wall material', gap='GM-CON-04'),
    # A-19 (2026-11-25): the pit limiter. READY BUT EMPTY: both pieces have candidates and no heard cut, so `apply_sfx` writes nothing for them (see `heard` in `apply_sfx`) until the owner's listening result is in the ledger
    'pit-limiter-on': dict(bus='pit', sound='pit_limiter_on', folder='gameplay', gain=0.8, positional=False, max_voices=1, priority=70, cooldown=0.5, pack='pit', target='A-19: pit.lua, the player kart engages the lane limit (first limited state, PIT_SPEED_LIMITED)', gap='GM-PIT-02'),
    'pit-limiter-off': dict(bus='pit', sound='pit_limiter_off', folder='gameplay', gain=0.8, positional=False, max_voices=1, priority=70, cooldown=0.5, pack='pit', target='A-19: pit.lua, the player kart is released from the lane limit (PIT_MERGE)', gap='GM-PIT-10'),
    # S4-23 follow-up (2026-11-25): the strike of the riot pyro of Razorline Riot, READY BUT EMPTY like the limiter. An ambience one-shot of the bank metal_world_1 (like mw_spark_zap and mw_press_thud),
    # played by ambience.lua through the profile key `cue_overrides` (razorline_riot.json): the moment a heard cut is registered here the strike changes from the steam hiss to this sound.
    'pyro-strike': dict(bus='environment', sound='mw_flame_burst', stem='flame_burst', folder='worlds/metal_world_1', bank='metal_world_1', category='ambience', pitch=(0.98, 1.02), gain_jitter=(0.96, 1.0), gain=0.3, positional=True, max_voices=1, priority=65, cooldown=1.0, pack='pyro', target='S4-23: ambience.lua cue_overrides flame/strike of razorline_riot (the strike of the riot pyro)', gap='GM-CON-05'),
    # S4-24: the one real recording among the cathedral accent candidates (a stone into a well), READY BUT EMPTY like the pyro strike: an ambience one-shot of the bank metal_world_1, played as a random accent by
    # the profile (the planned profile docs/engineering/audio-sprint-4/world-mix/cathedral_of_ash.planned.json). The rendered hall clanks (hall_render.py) are NOT in the gate yet: they need a source of our own.
    'cathedral-accent': dict(bus='environment', sound='mw_hall_stone', stem='hall_stone', folder='worlds/metal_world_1', bank='metal_world_1', category='ambience', pitch=(0.98, 1.02), gain_jitter=(0.96, 1.0), gain=0.255, positional=True, max_voices=1, priority=65, cooldown=4.0, pack='cathedral', target='S4-24: random accent of cathedral_of_ash (nave, grand_apse, ruined_gallery) as the planned profile has it', gap='GM-AMB-09'),
    'crowd-start': dict(bus='crowd', sound='crowd_start_swell', folder='race', gain=0.6, positional=False, max_voices=1, priority=20, cooldown=0.5, pack='crowd', target='S4-27: cheer swell at the start (race.go_serial edge)', gap='GM-AMB-06'),
    'crowd-last-lap': dict(bus='crowd', sound='crowd_last_lap_swell', folder='race', gain=0.6, positional=False, max_voices=1, priority=20, cooldown=0.5, pack='crowd', target='S4-27: cheer swell on the final-lap edge', gap='GM-AMB-06'),
    'crowd-finish': dict(bus='crowd', sound='crowd_finish_swell', folder='race', gain=0.6, positional=False, max_voices=1, priority=20, cooldown=0.5, pack='crowd', target='S4-27: cheer swell when a driver finishes', gap='GM-AMB-06'),
}


def sha256_file(path):
    return gaf_preflight.sha256(Path(path))


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, data, ensure_ascii):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=ensure_ascii) + '\n', encoding='utf-8')


def approved_cuts():
    """Every recorded cut with the owner's listening result in its ledger row (S4-07). The technical pass is `qa`."""
    entries = read_json(rs.MANIFEST)['cuts']
    return [e for e in entries if e.get('owner_heard') and e['owner_heard']['result'] in ('good', 'all fit')]


def variant_name(cut):
    return cut['id'].split('-')[-1]                     # r1, r2, r3 (the number the owner heard in the listening set)


def runtime_source(sid, src):
    """Where a recorded source lives in the game repository (and the member of a zip)."""
    if 'zip' in src:
        return src['zip'], src['member']
    name = Path(src['preview_url']).name                # 764164_11744683-hq.mp3: the file name the Freesound CDN gives the preview
    return 'assets/audio/source/freesound/' + name, None


def output_path(cut):
    m = MOMENTS[cut['piece']]
    return 'assets/audio/processed/%s/%s_%s.wav' % (m['folder'], m.get('stem', m['sound']), variant_name(cut))


def recipe_for(cut, sources):
    src, member = runtime_source(cut['source'], sources[cut['source']])
    layer = {'source': src, 'start': cut['start'], 'duration': cut['length']}
    if member:
        layer['member'] = member
    return {'output': output_path(cut), 'synth': 'approved', 'duration': cut['length'], 'layers': [layer], 'fade_in_ms': round(cut['fade_in'] * 1000, 1), 'fade_out_ms': round(cut['fade_out'] * 1000, 1),
            'peak_db': level_match.peak_for(Path(output_path(cut)).stem, PEAK_DB), 'loop': False, 'notes': [], 'noise': 0, 'approved_from': {'ledger': 'docs/engineering/audio-sprint-4/recorded-sources/manifest.json', 'candidate_id': cut['id'], 'candidate_sha256': cut['sha256']}}


def sound_entry(piece, variants):
    m = MOMENTS[piece]
    pitch, jitter = m.get('pitch', (1, 1)), m.get('gain_jitter', (1, 1))
    return {'asset': variants[0], 'category': m.get('category', 'sfx'), 'bus': m['bus'], 'bank': m.get('bank', 'race'), 'gain': m['gain'], 'pitch_min': pitch[0], 'pitch_max': pitch[1], 'gain_min': jitter[0], 'gain_max': jitter[1], 'cooldown': m['cooldown'],
            'max_voices': m['max_voices'], 'loop': False, 'priority': m['priority'], 'positional': m['positional'], **({'variants': variants} if len(variants) > 1 else {})}


def registry_pack(sid, src, outputs):
    path, _ = runtime_source(sid, src)
    return {'id': 'audio-fs-%s' % sid, 'name': src['title'], 'creator': src['author'], 'website': 'Freesound', 'url': src['url'], 'download': src['preview_url'],
            'license': 'CC0-1.0', 'license_file': 'assets/audio/licenses/CC0-1.0.txt', 'source': path, 'sha256': src['file_sha256'], 'original_filename': src['title'],
            'obtained_filename': Path(path).name,
            'modifications': 'Exported deterministically by tools/audio_pipeline/approved.py (recipes in assets/audio/recipes.json): trim, mono 44.1 kHz, raised-cosine fades and a static gain; no EQ, no saturation; source unchanged.',
            'provenance_note': src.get('provenance_note', ''), 'provenance_risk': src.get('provenance_risk', ''), 'license_review': 'L36 in docs/engineering/audio-sprint-4/14-licenses.md',
            'runtime_outputs': outputs}


def apply_sfx(root=ROOT, store=None):
    sources = read_json(rs.SOURCES)['sources']
    store = Path(store) if store else rs.store_root()
    cuts = approved_cuts()
    recipes, registry, sounds = read_json(RECIPES), read_json(REGISTRY), read_json(SOUNDS)
    keep = [r for r in recipes if r.get('synth') != 'approved']
    new_recipes = [recipe_for(c, sources) for c in cuts]
    # sources: copy and verify (the register holds the sha256 of the preview that the owner's cuts were made from)
    by_source = {}
    for c in cuts:
        by_source.setdefault(c['source'], []).append(output_path(c))
    for sid, outputs in by_source.items():
        src = sources[sid]
        path, member = runtime_source(sid, src)
        if member:                                                       # a member of a zip the project already holds (L32): nothing to copy
            digest = hashlib.sha256(__import__('zipfile').ZipFile(root / path).read(member)).hexdigest()
            if digest != src['file_sha256']:
                raise SystemExit('%s: zip member differs from the register' % sid)
            continue
        target = root / path
        if not target.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(rs.source_file(store, sid), target)
        if sha256_file(target) != src['file_sha256']:
            raise SystemExit('%s: source differs from the register (sha256)' % sid)
    # the audio-fs-* packs are rewritten IN PLACE (a pack that is already there keeps its position, a new one is appended, one without an approved cut any more is dropped): running the gate twice changes nothing
    fresh = {'audio-fs-%s' % sid: registry_pack(sid, sources[sid], outs) for sid, outs in by_source.items() if 'zip' not in sources[sid]}
    for pack in fresh.values():                                          # (SOUND-01) a computed sound (`synth: riff`) may mix the same recording in: its output stays listed
        mixed = {r['output'] for r in keep if r.get('synth') == 'riff' and any(l['source'] == pack['source'] for l in r['layers'])}
        if mixed:
            pack['runtime_outputs'] = sorted(set(pack['runtime_outputs']) | mixed)
    packs = [fresh.pop(p['id']) if p['id'] in fresh else p for p in registry['packs'] if not p['id'].startswith('audio-fs-') or p['id'] in fresh]
    registry['packs'] = packs + list(fresh.values())
    for p in registry['packs']:
        if p['id'] == 'audio-impact-sounds':                              # the Kenney zip: list what the approved exports take from it
            p['runtime_outputs'] = sorted(set(p.get('runtime_outputs', [])) | {o for sid, outs in by_source.items() if 'zip' in sources[sid] for o in outs})
    # sounds.json: one entry per moment, the approved cuts as variants (rotation is the allocator's job)
    heard = {c['piece'] for c in cuts}
    for piece, m in MOMENTS.items():
        if piece not in heard:                                           # a moment nobody has listened to yet gets NO entry: the game does not know the sound and its trigger stays silent
            sounds.pop(m['sound'], None)
            continue
        variants = ['/' + output_path(c) for c in sorted((c for c in cuts if c['piece'] == piece), key=variant_name)]
        sounds[m['sound']] = sound_entry(piece, variants)
    write_json(RECIPES, keep + new_recipes, True)
    write_json(REGISTRY, registry, False)
    write_json(SOUNDS, sounds, True)
    return {'recipes': len(new_recipes), 'sources': len(by_source), 'sounds': len(heard)}


MUSIC = ROOT / 'game/content/audio/music.json'
MUSIC_LEDGER = SPRINT / 'music-candidates/manifest.csv'
MUSIC_PROVENANCE = 'docs/engineering/audio-sprint-4/music-candidates/manifest.csv'
TRACK_NUMBER = {'iron_chorus': '01', 'razorline_riot': '02', 'cathedral_of_ash': '03', 'machine_reign': '04', 'frostfire_run': '05'}
STING_NAMES = {'mus-sting-victory': 'victory', 'mus-sting-new-record': 'new_record', 'mus-sting-reward-unlock': 'reward_unlock'}
TARGET_LUFS = -16.0                               # the game's music derivatives aim near -16 LUFS (docs/music.md)
TRUE_PEAK_CEILING_DB = -2.0                       # music.json encoding.true_peak_ceiling_db
REPLACED = {'GM-MUS-03'}                            # SOUND-01 (2026-12-23): the owner chose new race songs; their final-lap pieces come from the same songs (race_songs.py), the S4-08 pieces are out of the game
STING_FADE_OUT_S = 0.25                           # the fade of the excerpt the owner heard (S4-08 listening set)


def oversampled_peak_db(path):
    import soundfile as sf
    from scipy.signal import resample_poly
    x, _ = sf.read(path, dtype='float32', always_2d=True)
    return 20 * math.log10(max(1e-12, float(np.max(np.abs(resample_poly(x, 4, 1, axis=0))))))


def music_rows():
    with open(MUSIC_LEDGER, newline='', encoding='utf-8') as f:
        return [r for r in csv.DictReader(f) if r['decision'] == 'candidate' and r['gap_id'] not in REPLACED]


def prepare_master(store, row, target):
    """The approved candidate as a project master: 44.1 kHz stereo PCM16 (music.json requires it). A final-lap piece is the whole candidate; a sting is the excerpt the owner heard
    (the first N seconds with a 5 ms fade-in and the 0.25 s linear fade-out), so the cue can play the whole master."""
    source = Path(store) / row['file']
    cmd = ['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-i', str(source)]
    if row['gap_id'] == 'GM-MUS-02':
        n = float(row['sting_proposed_excerpt_s'])
        cmd += ['-t', '%.3f' % n, '-af', 'afade=t=in:st=0:d=0.005,afade=t=out:st=%.3f:d=%.3f' % (n - STING_FADE_OUT_S, STING_FADE_OUT_S)]
    cmd += ['-ar', '44100', '-ac', '2', '-c:a', 'pcm_s16le', '-bitexact', str(target)]
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(cmd, check=True)


def master_id(row):
    piece = row['piece']
    if piece in STING_NAMES:
        return 'w01_sting_%s_v1' % STING_NAMES[piece]
    track = row['track_ref']
    return 'w01_%s_%s_final_lap_v1' % (TRACK_NUMBER[track], track)


def apply_music(root=ROOT, store=None):
    import soundfile as sf
    store = Path(store) if store else rs.store_root()
    config, registry = read_json(MUSIC), read_json(REGISTRY)
    out = []
    registry['packs'] = [p for p in registry['packs'] if not p['id'].startswith('generated-w01_') or p['id'] not in {'generated-' + master_id(r) for r in music_rows()}]
    for row in music_rows():
        mid = master_id(row)
        target = root / 'assets/audio/source/gaf' / (mid + '.wav')
        prepare_master(store, row, target)
        info = sf.info(target)
        duration = math.floor(info.frames / info.samplerate * 100) / 100
        lufs = gaf_jobs.gaf_smoke.measure_wav(target)['integrated_lufs']
        gain = round(min(TARGET_LUFS - lufs, TRUE_PEAK_CEILING_DB - oversampled_peak_db(target) - 0.6), 2)
        side = read_json(Path(store) / Path(row['file']).with_name(row['candidate_id'] + '.job.json'))
        is_sting = row['gap_id'] == 'GM-MUS-02'
        track = None if is_sting else row['track_ref']
        title = ('%s sting (S4-08 %s)' % (STING_NAMES[row['piece']].replace('_', ' ').title(), row['candidate_id'])) if is_sting else ('%s final lap (S4-08 %s)' % (track.replace('_', ' ').title(), row['candidate_id']))
        config['masters'][mid] = {'title': title, 'world': 'metal', 'track': track, 'subgenre': 'Metal; instrumental (ACE-Step %s)' % row['method'], 'source': 'assets/audio/source/gaf/%s.wav' % mid,
                                  'sha256': sha256_file(target), 'duration': duration, 'review_status': 'reviewed',
                                  'review_note': 'owner listening 2026-11-23 (S4-08): "ich finde die alle gut geworden"', 'processing': {'gain_db': gain}}
        cue_key = ('%s_sting' % STING_NAMES[row['piece']]) if is_sting else ('%s_final_lap' % track)
        asset = '/assets/audio/processed/music/gaf/%s.ogg' % mid
        config['cues'][cue_key] = {'master': mid, 'bank': 'music_%s' % cue_key, 'asset': asset, 'region': [0, duration], 'loop': False, 'fade': 0.005 if is_sting else 0.01, 'overlap': 0,
                                   'notes': 'S4-08 candidate %s, approved by the owner after listening; not looping: the player returns to the main cue 2 s before the end' % row['candidate_id']}
        pack = {'id': 'generated-%s' % mid, 'name': title, 'creator': 'BrimFrame', 'website': 'https://github.com/dcschmid/game-audio-forge', 'url': 'https://huggingface.co/ACE-Step/Ace-Step1.5',
                'download': 'Local GAF production, 2026-11-23 (job %s)' % row['candidate_id'], 'license': 'LicenseRef-Project-Generated', 'license_file': 'docs/audio-production/licenses/GENERATED_OUTPUTS.md',
                'backend_license_file': 'docs/audio-production/licenses/ace-step-MIT.txt', 'source': 'assets/audio/source/gaf/%s.wav' % mid, 'sha256': sha256_file(target),
                'original_filename': side['result']['gaf_original'], 'modifications': ('44.1 kHz stereo PCM16 master by ffmpeg' + ('; excerpt of the first %s s with a 5 ms fade-in and a 0.25 s fade-out' % row['sting_proposed_excerpt_s'] if is_sting else '; whole candidate')
                                                                                      + '; static gain applied at export (music.json processing.gain_db)'),
                'origin': 'project_generated', 'generator': 'ACE-Step-1.5', 'provenance': MUSIC_PROVENANCE, 'seed': int(row['seed']), 'prompt': row['prompt'], 'candidate_id': row['candidate_id'],
                'candidate_sha256': row['sha256'], 'generation_method': row['method'], 'gaf_commit': row['gaf_commit']}
        if row['method'] == 'cover':
            pack['cover_source'] = row['cover_source']
            pack['cover_strength'] = float(row['cover_strength'])
        registry['packs'] = [p for p in registry['packs'] if p['id'] != pack['id']] + [pack]
        out.append((mid, cue_key, gain, duration))
    write_json(MUSIC, config, False)
    write_json(REGISTRY, registry, False)
    return out


ROUND4 = SPRINT / 'music-candidates/s4-29-round4.json'
ROUND4_PROVENANCE = 'docs/engineering/audio-sprint-4/music-candidates/s4-29-round4.json'
PROVISIONAL_NOTE = ('owner instruction 2026-11-26 ("ja mach das bitte"): the top-ranked take of the S4-29 round-4 ledger is built in BEFORE the owner has listened to it; listening result pending '
                    '(not an approval: the take is not in approved-assets.csv and the gate above does not apply to it)')


def apply_music_provisional(root=ROOT, store=None, takes=None):
    """S4-29 round 4: build the owner-instructed take of a track in as a PROVISIONAL final-lap cue (review_status `provisional`, like the race pieces that await listening). NOT the gate above: there is no
    listening approval, so nothing here is written to approved-assets.csv and no review note claims one. The master is the whole take (44.1 kHz stereo PCM16 by ffmpeg), the gain the same rule as apply_music
    (-16 LUFS, at most -2 dBTP with 0.6 dB for the Vorbis overshoot), the registry pack carries the full provenance. A track that already has a final-lap cue keeps it: the new cue is added as `<track>_final_lap_vN`
    and `tracks.<track>.final_lap` points at it, so the heard cue stays in the build as the fallback (one line to go back). `takes`: {track: candidate id}, default the first of `best` in the round-4 ledger."""
    import soundfile as sf
    store = Path(store) if store else rs.store_root()
    ledger = read_json(ROUND4)
    byid = {t['id']: t for t in ledger['takes']}
    takes = takes or {track: ids[0] for track, ids in ledger['best'].items()}
    config, registry = read_json(MUSIC), read_json(REGISTRY)
    out = []
    for track, cid in sorted(takes.items()):
        row = byid[cid]
        if not row.get('compatible'):
            raise ValueError('%s is not tempo- and key-compatible with its race song: it is not built in' % cid)
        # a master and a cue key that are NEW: never an existing one (the heard cue of the track keeps its master, its file and its approval); the same take again reuses its own names
        mine = next((p['id'][len('generated-'):] for p in registry['packs'] if p.get('candidate_id') == cid and p['id'].startswith('generated-w01_')), None)
        n = 1
        while mine is None and 'w01_%s_%s_final_lap_v%d' % (TRACK_NUMBER[track], track, n) in config['masters']:
            n += 1
        mid = mine or 'w01_%s_%s_final_lap_v%d' % (TRACK_NUMBER[track], track, n)
        base = '%s_final_lap' % track
        cue_key = next((k for k, c in config['cues'].items() if c['master'] == mid), None) or (base if base not in config['cues'] else '%s_v%d' % (base, n))
        target = root / 'assets/audio/source/gaf' / (mid + '.wav')
        prepare_master(store, {'file': row['file'], 'gap_id': 'GM-MUS-03'}, target)
        info = sf.info(target)
        duration = math.floor(info.frames / info.samplerate * 100) / 100
        lufs = gaf_jobs.gaf_smoke.measure_wav(target)['integrated_lufs']
        gain = round(min(TARGET_LUFS - lufs, TRUE_PEAK_CEILING_DB - oversampled_peak_db(target) - 0.6), 2)
        side = read_json(Path(row['file']).with_name(cid + '.job.json'))
        title = '%s final lap (S4-29 %s, provisional)' % (track.replace('_', ' ').title(), cid)
        config['masters'][mid] = {'title': title, 'world': 'metal', 'track': track, 'subgenre': 'Metal; instrumental (ACE-Step %s)' % row['method'], 'source': 'assets/audio/source/gaf/%s.wav' % mid,
                                  'sha256': sha256_file(target), 'duration': duration, 'review_status': 'provisional', 'review_note': PROVISIONAL_NOTE, 'processing': {'gain_db': gain}}
        config['cues'][cue_key] = {'master': mid, 'bank': 'music_%s' % cue_key, 'asset': '/assets/audio/processed/music/gaf/%s.ogg' % mid, 'region': [0, duration], 'loop': False, 'fade': 0.01, 'overlap': 0,
                                   'notes': 'S4-29 round-4 candidate %s, PROVISIONAL (built in on the owner\'s instruction before listening); not looping: the player leaves it at final_lap_leave and returns to the main cue' % cid}
        previous = next((k for k, c in config['cues'].items() if k.startswith(track + '_final_lap') and k != cue_key and config['masters'][c['master']].get('review_status') == 'reviewed'), None)       # the cue the owner heard, if any
        config['tracks'][track]['final_lap'] = cue_key
        config['tracks'][track]['notes'] = ('Final lap: the cue %s (S4-29 round-4 candidate %s, provisional: built in before the owner listened) starts on a transition marker (or after at most 6 s), is entered at final_lap_entry, '
                                            'left at final_lap_leave and does not loop%s.' % (cue_key, cid, '; the cue the owner heard, %s, stays in the build as the fallback (set tracks.%s.final_lap back to it)' % (previous, track) if previous and previous != cue_key else ''))
        pack = {'id': 'generated-%s' % mid, 'name': title, 'creator': 'BrimFrame', 'website': 'https://github.com/dcschmid/game-audio-forge', 'url': 'https://huggingface.co/ACE-Step/Ace-Step1.5',
                'download': 'Local GAF production, 2026-11-26 (job %s)' % cid, 'license': 'LicenseRef-Project-Generated', 'license_file': 'docs/audio-production/licenses/GENERATED_OUTPUTS.md',
                'backend_license_file': 'docs/audio-production/licenses/ace-step-MIT.txt', 'source': 'assets/audio/source/gaf/%s.wav' % mid, 'sha256': sha256_file(target),
                'original_filename': side['result']['gaf_original'], 'modifications': '44.1 kHz stereo PCM16 master by ffmpeg; whole candidate; static gain applied at export (music.json processing.gain_db)',
                'origin': 'project_generated', 'generator': 'ACE-Step-1.5', 'provenance': ROUND4_PROVENANCE, 'seed': int(side['job']['seed']), 'prompt': side['job']['prompt'], 'candidate_id': cid,
                'candidate_sha256': row['sha256'], 'generation_method': row['method'], 'gaf_commit': side['environment']['gaf_commit']}
        if row['method'] == 'cover':
            pack['cover_source'] = side['job'].get('cover', {}).get('source', '')
            pack['cover_strength'] = float(side['job'].get('cover', {}).get('strength', 1.0))
        registry['packs'] = [p for p in registry['packs'] if p['id'] != pack['id']] + [pack]
        out.append((mid, cue_key, gain, duration))
    write_json(MUSIC, config, False)
    write_json(REGISTRY, registry, False)
    return out


LISTENING_APPROVALS = SPRINT / 'listening-approvals.json'
VORBIS_MANIFEST = ROOT / 'assets/audio/processed/vorbis-manifest.json'
PROCESSED_MANIFEST = ROOT / 'assets/audio/processed/manifest.json'
MUSIC_MANIFEST = ROOT / 'assets/audio/processed/music/manifest.json'
SFX_CEILING_DB = -1.0
MUSIC_CEILING_DB = -2.0
COLUMNS = ['asset_id', 'kind', 'moment', 'runtime_file', 'runtime_sha256', 'wav_file', 'wav_sha256', 'format', 'duration_s', 'source_ref', 'source_sha256', 'source_author', 'source_url', 'generator_or_recording',
           'seed', 'candidate_id', 'candidate_sha256', 'candidate_ledger', 'processing', 'processing_sha256', 'export_command', 'qa_result', 'qa_sample_peak_db', 'qa_true_peak_dbtp', 'qa_lufs', 'qa_edge_first',
           'qa_edge_last', 'qa_dc_offset', 'qa_clip_samples', 'qa_loop_or_ending', 'listening_approval', 'license_ref', 'license_stage', 'license_note', 'target_reference', 'variant_group', 'rotation', 'wired']


def decode_native(path):
    """What a player gets out of the file: float samples (frames, channels) at 44.1 kHz, decoded by ffmpeg's libvorbis/pcm decoders."""
    channels = int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=channels', '-of', 'default=nw=1:nk=1', str(path)], capture_output=True, text=True).stdout.strip())
    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(path), '-f', 'f32le', '-ar', '44100', '-ac', str(channels), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, channels).astype(np.float64)


def qa(path, kind, expected_duration, expected_channels):
    """Technical pass/fail of one runtime file (the Vorbis the game loads): format, silence, clipping, peaks, loudness, duration, edges, DC. Returns (metrics, failures)."""
    x = decode_native(path)
    info = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=codec_name,sample_rate,channels', '-of', 'json', str(path)], capture_output=True, text=True).stdout
    stream = json.loads(info)['streams'][0]
    measured = gaf_jobs.gaf_smoke.measure_wav(Path(path))
    from scipy.signal import resample_poly
    peak = float(np.max(np.abs(x)))
    true_peak = 20 * math.log10(max(1e-12, float(np.max(np.abs(resample_poly(x, 4, 1, axis=0))))))
    metrics = {'codec': stream['codec_name'], 'sample_rate': int(stream['sample_rate']), 'channels': int(stream['channels']), 'duration_s': round(len(x) / 44100, 3),
               'sample_peak_db': round(20 * math.log10(max(1e-12, peak)), 1), 'true_peak_dbtp': round(true_peak, 1), 'lufs': measured['integrated_lufs'] if len(x) / 44100 >= 0.4 else None,
               'edge_first': round(float(np.max(np.abs(x[0]))), 4), 'edge_last': round(float(np.max(np.abs(x[-1]))), 4), 'dc_offset': round(float(np.mean(x)), 5), 'clip_samples': int(np.sum(np.abs(x) >= 0.999))}
    ceiling = SFX_CEILING_DB if kind == 'sfx' else MUSIC_CEILING_DB
    failures = []
    if metrics['codec'] != 'vorbis' or metrics['sample_rate'] != 44100:
        failures.append('format %s %d Hz (expected vorbis 44100 Hz)' % (metrics['codec'], metrics['sample_rate']))
    if metrics['channels'] != expected_channels:
        failures.append('%d channels (expected %d)' % (metrics['channels'], expected_channels))
    if peak < 10 ** (-50 / 20):
        failures.append('silent file')
    if metrics['clip_samples']:
        failures.append('%d samples at full scale' % metrics['clip_samples'])
    if true_peak > ceiling:
        failures.append('true peak %.1f dBTP above the %.0f dBTP ceiling' % (true_peak, ceiling))
    if abs(metrics['duration_s'] - expected_duration) > 0.05:
        failures.append('duration %.3f s differs from the %.3f s of its recipe' % (metrics['duration_s'], expected_duration))
    if metrics['edge_first'] > 0.02 or metrics['edge_last'] > 0.02:
        failures.append('a hard edge (first %.3f, last %.3f): click risk' % (metrics['edge_first'], metrics['edge_last']))
    if abs(metrics['dc_offset']) > 0.01:
        failures.append('DC offset %.4f' % metrics['dc_offset'])
    return metrics, failures


def approval_for(cid, approvals):
    for a in approvals['approvals']:
        if cid in a['candidates'] or any(cid.startswith(p) for p in a.get('prefixes', [])):
            return '%s: "%s" (%s)' % (a['date'], a['wording'], a['scope'])
    return ''


def build_manifest(root=ROOT):
    """One row per runtime asset of the approved set, QA run on the files the game loads. Returns (rows, failures)."""
    approvals = read_json(LISTENING_APPROVALS)
    sources = read_json(rs.SOURCES)['sources']
    recipes = {r['output']: r for r in read_json(RECIPES) if r.get('synth') == 'approved'}
    processed, vorbis = read_json(PROCESSED_MANIFEST), read_json(VORBIS_MANIFEST)
    registry = {p['id']: p for p in read_json(REGISTRY)['packs']}
    sounds = read_json(SOUNDS)
    rows, failures = [], []
    for cut in approved_cuts():
        out = output_path(cut)
        recipe = recipes[out]
        m = MOMENTS[cut['piece']]
        src = sources[cut['source']]
        runtime = out[:-4] + '.ogg'
        metrics, fails = qa(root / runtime, 'sfx', recipe['duration'], 1)
        failures += ['%s: %s' % (runtime, f) for f in fails]
        src_path, member = runtime_source(cut['source'], src)
        pack = registry.get('audio-fs-%s' % cut['source']) or registry['audio-impact-sounds']
        variants = [v for v in sounds[m['sound']].get('variants', [sounds[m['sound']]['asset']])]
        rows.append({'asset_id': '%s_%s' % (m['sound'], variant_name(cut)), 'kind': 'sfx', 'moment': cut['piece'], 'runtime_file': runtime, 'runtime_sha256': vorbis[out]['sha256'], 'wav_file': out,
                     'wav_sha256': processed[out]['sha256'], 'format': '%s %d Hz %dch' % (metrics['codec'], metrics['sample_rate'], metrics['channels']), 'duration_s': metrics['duration_s'],
                     'source_ref': pack['id'] + (' member ' + member if member else ''), 'source_sha256': src['file_sha256'], 'source_author': src['author'], 'source_url': src['url'],
                     'generator_or_recording': 'recorded, CC0 (Kenney Impact Sounds)' if member else 'recorded, CC0 (Freesound HQ preview)', 'seed': '', 'candidate_id': cut['id'], 'candidate_sha256': cut['sha256'],
                     'candidate_ledger': 'docs/engineering/audio-sprint-4/recorded-sources/manifest.json', 'processing': 'recipes.json synth approved: trim %.2f s from %.2f s, fades %s/%s ms, mono 44.1 kHz, static gain to %.1f dBFS peak%s; Vorbis q6 by vorbis.py' % (cut['length'], cut['start'], recipe['fade_in_ms'], recipe['fade_out_ms'], recipe['peak_db'], level_match.note_for(Path(out).stem)),
                     'processing_sha256': processed[out]['recipe_sha256'], 'export_command': './tools/audio process --only gameplay/pit_wheel_,collision/wall_,race/crowd_,worlds/metal_world_1/flame_burst_ (WAV); ogg-process (Vorbis)',
                     'qa_result': 'PASS' if not fails else 'FAIL', 'qa_sample_peak_db': metrics['sample_peak_db'], 'qa_true_peak_dbtp': metrics['true_peak_dbtp'], 'qa_lufs': metrics['lufs'] if metrics['lufs'] is not None else 'n/a (<0.4 s)',
                     'qa_edge_first': metrics['edge_first'], 'qa_edge_last': metrics['edge_last'], 'qa_dc_offset': metrics['dc_offset'], 'qa_clip_samples': metrics['clip_samples'], 'qa_loop_or_ending': 'one-shot, 30 ms or longer fade-out',
                     'listening_approval': approval_for(cut['id'], approvals), 'license_ref': 'L32' if member else 'L36', 'license_stage': 'CLEAR' if member else 'REVIEW',
                     'license_note': ('CC0 in the zip License.txt' if member else 'CC0 on the sound page; provenance risk %s (%s); accepted by the owner when approving the cut' % (src.get('provenance_risk'), 'L36')),
                     'target_reference': '%s (variant %d of %d)' % (m['target'], variants.index('/' + out) + 1, len(variants)), 'variant_group': m['sound'], 'rotation': 'round robin over the variants (voices.lua rotates through the sound components)',
                     'wired': ('wired by contact.lua STYLES (S4-19)' if m['sound'] in ('wall_stone_hit', 'wall_ice_hit') else 'wired by pit.lua, markers of the visible service (S4-20)' if m['sound'].startswith('pit_wheel_') else 'wired by ambience.lua cue_overrides: the strike of the riot pyro of razorline_riot (S4-23 follow-up)' if m['sound'] == 'mw_flame_burst' else 'registered in sounds.json, not triggered yet (%s)' % m['target'].split(':')[0])})
    config = read_json(MUSIC)
    mmanifest = read_json(MUSIC_MANIFEST)
    from music_measure import measure as measure_music
    for row in music_rows():
        mid = master_id(row)
        master = config['masters'][mid]
        cue_key = [k for k, c in config['cues'].items() if c['master'] == mid][0]
        cue = config['cues'][cue_key]
        runtime = cue['asset'].lstrip('/')
        pack = registry['generated-' + mid]
        expected = master['duration']
        metrics, fails = qa(root / runtime, 'music', expected, 2)
        failures += ['%s: %s' % (runtime, f) for f in fails]
        seam = measure_music(root / runtime, loop=True, with_loudness=False)
        is_sting = row['gap_id'] == 'GM-MUS-02'
        wired = ('worlds.metal.%s in music.json (results mode, overlay at gain 0.65)' % cue_key) if is_sting else ('tracks.%s.final_lap in music.json' % row['track_ref'])
        rows.append({'asset_id': cue_key, 'kind': 'music', 'moment': row['game_state'], 'runtime_file': runtime, 'runtime_sha256': mmanifest[runtime]['sha256'], 'wav_file': master['source'] + ' (master, git-ignored)', 'wav_sha256': master['sha256'],
                     'format': '%s %d Hz %dch' % (metrics['codec'], metrics['sample_rate'], metrics['channels']), 'duration_s': metrics['duration_s'], 'source_ref': pack['id'], 'source_sha256': row['sha256'], 'source_author': 'project (BrimFrame)',
                     'source_url': pack['url'], 'generator_or_recording': 'ACE-Step 1.5 via GAF (%s%s)' % (row['method'], ', cover strength %s' % row['cover_strength'] if row['method'] == 'cover' else ''), 'seed': row['seed'], 'candidate_id': row['candidate_id'],
                     'candidate_sha256': row['sha256'], 'candidate_ledger': MUSIC_PROVENANCE, 'processing': 'music.json master gain %.2f dB, region 0 to %.2f s, fade %s s; Vorbis q6 by music_dsp.py%s' % (master['processing']['gain_db'], expected, cue['fade'], ('; master = excerpt of the first %s s with a 0.25 s fade-out' % row['sting_proposed_excerpt_s']) if is_sting else ''),
                     'processing_sha256': mmanifest[runtime]['recipe_sha256'], 'export_command': './tools/audio music-process (master prepared by tools/audio_pipeline/asset_gate.py apply-music)', 'qa_result': 'PASS' if not fails else 'FAIL',
                     'qa_sample_peak_db': metrics['sample_peak_db'], 'qa_true_peak_dbtp': metrics['true_peak_dbtp'], 'qa_lufs': metrics['lufs'], 'qa_edge_first': metrics['edge_first'], 'qa_edge_last': metrics['edge_last'], 'qa_dc_offset': metrics['dc_offset'],
                     'qa_clip_samples': metrics['clip_samples'], 'qa_loop_or_ending': 'no loop (the player returns to the main cue 2 s before the end); ending: %s; level jump at a restart would be %+.1f dB' % (seam['ending']['kind'], seam['loop_seam']['level_jump_db']),
                     'listening_approval': approval_for(row['candidate_id'], approvals), 'license_ref': 'L20', 'license_stage': 'CLEAR', 'license_note': 'ACE-Step weights and outputs MIT (L20); the licence of AI-generated music itself is not settled law (14-licenses.md)',
                     'target_reference': row['game_state'], 'variant_group': cue_key, 'rotation': 'none: one approved cue for this moment', 'wired': wired})
    return rows, failures


def write_approved(rows):
    APPROVED_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(APPROVED_CSV, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator='\n', restval='')
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('command', choices=['apply-sfx', 'apply-music', 'apply-music-provisional', 'manifest'])
    ap.add_argument('--store', default=None)
    args = ap.parse_args(argv)
    if args.command == 'apply-sfx':
        print(json.dumps(apply_sfx(store=args.store)))
    if args.command == 'manifest':
        rows, failures = build_manifest()
        write_approved(rows)
        for r in rows:
            print('%-34s %-5s %s %6.1f LUFS %s dBTP  %s' % (r['asset_id'], r['kind'], r['qa_result'], float(r['qa_lufs']) if str(r['qa_lufs']).replace('-', '').replace('.', '').isdigit() else 0.0, r['qa_true_peak_dbtp'], r['wired'][:60]))
        for f in failures:
            print('FAIL:', f, file=sys.stderr)
        print('approved-assets.csv: %d rows, %d failures' % (len(rows), len(failures)))
        return 1 if failures else 0
    if args.command == 'apply-music':
        for line in apply_music(store=args.store):
            print('%-42s cue %-26s gain %6.2f dB  %6.2f s' % line)
    if args.command == 'apply-music-provisional':
        for line in apply_music_provisional(store=args.store):
            print('%-42s cue %-30s gain %6.2f dB  %6.2f s  PROVISIONAL (no listening)' % line)
    return 0


if __name__ == '__main__':
    sys.exit(main())
