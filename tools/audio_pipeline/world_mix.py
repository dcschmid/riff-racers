#!/usr/bin/env python3
"""S4-23: the sound colour of a track world (game/content/audio/worlds/<track>.json), as numbers, and the same thing in the real engine.

A world profile is a few lines of data: global layers, layers per zone (loops, fading with the zone), emitters (a loop bound to landmarks, the two nearest sound), accents (a one-shot every 6 to 12 s in a
zone). What the player hears of it is not visible in the file: two layers add up (`global + zone`, the gain is clamped at 2), the sound's own gain multiplies, and a loop file is 20 dB or more quieter than
the engine. This tool makes it visible and checks it:

  measure                   the level and the spectrum of every ambience asset (ffmpeg ebur128, numpy): docs/engineering/audio-sprint-4/world-mix/asset-levels.json
  table  [WORLD ...]        the static bed of every zone: layers, effective level of each (file loudness + 20 log10(sound gain x layer gain)), their energy sum, loops, own and shared files
  check  WORLD              the rules of S4-23 (below); exit 1 on a violation
  capture --track T --mode lap|bed|field --out DIR
                            one real engine run (the dev switch racing.audio_state=1 prints AUDIO_BED, AUDIO_CONTACT, ...), the mix recorded by OpenAL Soft's own `wave` backend (no PipeWire,
                            nothing reaches the speakers); music is off in these runs (racing.test_music unset), so the recording is engine + effects + ambience; mode `bed` also silences the effects and the engine
                            (racing.audio_bed_only=1), so the recording is the world's ambience alone
  render --before F --out D  a listening set: the bed of every zone before and after at one common gain (a model of the mixing sum, not an engine recording)
  fixture --run N=DIR ... --out F  the analyses of several captures in one json (tests/fixtures/world_mix_engine_1_14_1.json)
  analyze DIR               the recording cut at the zone changes (loudness, true peak of every zone), the layer gains the engine really used against the model, the counters of the run

The rules of `check` (all numbers are mine, the first is the project's own reference):
  R1  no zone bed (the layers plus the emitters of the zone at their foot) is louder than the loudest bed Iron Chorus already has (its arena): a world may have its own colour, not more level
  R2  every layer, emitter and accent is a registered sound of the world's bank, an emitter matches a landmark of the track (no invented object), a layer is a loop, an accent is not
  R3  no accent of a zone is a sound that a hazard cue of the same zone uses (an accent that sounds like the telegraph of a hazard is a false warning) and none is a contact sound
  R4  the loops that can sound at the same time (two neighbouring zones while the fade overlaps, plus the two emitter voices) leave room for one one-shot in the category's 8 voices
  R5  every zone has a layer, or an emitter standing in it, whose file Iron Chorus does not use, within 12 dB of the zone's loudest layer (otherwise its colour is not there to be heard)
  R6  an accent (file loudness + the sound's gain x the accent's level) stays at least 4.5 dB under the engine loop at full gain (the number is mine, taken from the recorded mix of the Cathedral, see the document)
  R7  a hazard cue at the hazard (spatial gain 1, the profile's cue level) stays at least 3 dB under the engine loop at full gain
  (The player's engine is the same asset in every world, so R1 also keeps the bed-to-engine distance of Iron Chorus: the table prints it.)
"""
import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOUNDS = ROOT / 'game/content/audio/sounds.json'
WORLDS = ROOT / 'game/content/audio/worlds'
OUT_DIR = ROOT / 'docs/engineering/audio-sprint-4/world-mix'
LEVELS = OUT_DIR / 'asset-levels.json'
AMBIENCE_VOICES = 8                    # voices.lua limits.ambience
ONE_SHOT_ROOM = 1
EMITTER_VOICES = 2                     # ambience.lua: `n<=2`
CAP_WORLD = 'iron_chorus'
MODEL_MARGIN_DB = 1.0                  # the model reads the engine to within 1.0 dB on the high side (S4-23: -1.8 to +1.0 dB in the zones a lap stays in for more than three seconds); a world that is not the reference keeps this distance from the cap
OWN_WITHIN_DB = 12.0
ACCENT_LEVEL = 0.65                    # ambience.lua: the level of a random accent unless the profile names one (`accent_levels`)
CUE_UNDER_ENGINE_DB = 3.0              # S4-24: the Cathedral's pendulum bell was 5.5 dB OVER the engine loop at the pendulum (the loudest cue of the game by 20 dB) and sat 3.6 dB under the whole mix in the engine's bands
ACCENT_UNDER_ENGINE_DB = 4.5           # S4-24, measured in the recorded mix: the Cathedral's bell accent at -27.4 LUFS (1.7 dB OVER the engine loop) rose the engine's bands by 4.6 dB, at -34.1 by 1.5 dB, the creak at -49.7 by 0.1 dB; my limit sits between the first two (a median rise of 3 dB)
SETTLE_S = 2.5                        # seconds after a zone change before a window is measured: a layer has covered 98 % of its way at a fade of 0.6 s
FADE_OVERLAP_S = 3.0                   # a layer that fades out stays above the 0.008 stop level for tau x ln(g/0.008) seconds: about 3 s from gain 1 at the tau of 0.6 s
CONTACT_SOUNDS = ('collision_', 'wall_')


# ---- the numbers of the assets -----------------------------------------------------------------------------------------------------------------------------------------------------------------
def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def decode(path, rate=44100):
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(path), '-ar', str(rate), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(float)


def loudness(path):
    err = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(path), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    i = re.findall(r'I:\s+(-?[\d.]+) LUFS', err)
    p = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', err)
    return (float(i[-1]) if i else None), (float(p[-1]) if p else None)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def measure():
    """Level and spectrum of every ambience sound of the two metal banks and of the player's engine loops."""
    import numpy as np
    sounds = read_json(SOUNDS)
    out = {}
    for sid, d in sorted(sounds.items()):
        if not (d['category'] == 'ambience' and d['bank'] in ('metal_world_1', 'iron_chorus') or sid in ('engine_low', 'engine_high')):
            continue
        rel = d['asset'].lstrip('/')
        path = ROOT / rel
        x = decode(path)
        n = len(x)
        freq = np.fft.rfftfreq(n, 1 / 44100)
        power = np.abs(np.fft.rfft(x * np.hanning(n))) ** 2
        total = power.sum() + 1e-12
        lufs, peak = loudness(path)
        out[sid] = {'file': rel, 'sha256': sha256(path), 'loop': d['loop'], 'bank': d['bank'], 'duration_s': round(n / 44100, 2), 'lufs': lufs, 'peak_dbfs': peak,
                    'centroid_hz': int((freq * power).sum() / total), 'low': round(float(power[freq < 250].sum() / total), 2), 'mid': round(float(power[(freq >= 250) & (freq < 2000)].sum() / total), 2),
                    'high': round(float(power[freq >= 2000].sum() / total), 2)}
    doc = {'schema': 'rr-world-mix-levels/1', 'method': 'ffmpeg ebur128 integrated loudness of the whole file; numpy FFT (Hann) for the spectrum; the files are the processed game assets', 'assets': out}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    LEVELS.write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    return doc


def levels(check_hashes=True):
    doc = read_json(LEVELS)
    if check_hashes:
        for sid, a in doc['assets'].items():
            if sha256(ROOT / a['file']) != a['sha256']:
                raise SystemExit('asset-levels.json is stale: %s changed (run world_mix.py measure)' % sid)
    return doc['assets']


# ---- the static bed -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def track_of(world_name):
    for rel in ('game/worlds/metal/%s/track.json' % world_name, 'game/worlds/metal/track.json' if world_name == 'iron_chorus' else None):
        if rel and (ROOT / rel).is_file():
            return read_json(ROOT / rel)
    raise SystemExit('no track for ' + world_name)


def targets(world, zone):
    """What ambience.lua M.step asks of every layer in a zone with one player: the global layer plus the zone's layer (the sum is clamped at 2 by the voice service)."""
    t = dict(world.get('global_layers', {}))
    for sid, g in (world.get('zones', {}).get(zone) or {}).items():
        t[sid] = t.get(sid, 0) + g
    return {sid: min(2.0, g) for sid, g in t.items() if g > 0.008}


def effective_db(sid, gain, sounds, assets):
    return assets[sid]['lufs'] + 20 * math.log10(sounds[sid]['gain'] * gain)


def bed(world, zone, sounds, assets):
    layers = [(effective_db(sid, g, sounds, assets), sid, g) for sid, g in targets(world, zone).items() if sid in assets]       # an unknown layer is reported by R2, not computed
    layers.sort(reverse=True)
    total = 10 * math.log10(sum(10 ** (db / 10) for db, _, _ in layers)) if layers else None
    return total, layers


def bed_peak(world, zone, sounds, assets, track):
    """The loudest the zone gets without a kart on the loop of an effect: the layers, plus every emitter of the zone at its foot (no distance) whose sound has a voice left (a running layer of the sound holds
    one): the flame pylons stand at the edge of the road, the kart passes them at three metres."""
    total, layers = bed(world, zone, sounds, assets)
    energy = sum(10 ** (db / 10) for db, _, _ in layers)
    in_layers = {sid for _, sid, _ in layers}
    for sid, gain in emitter_zones(world, track).get(zone, []):
        if sounds[sid]['max_voices'] - (1 if sid in in_layers else 0) > 0 and sid in assets:
            energy += 10 ** (effective_db(sid, gain, sounds, assets) / 10)
    return 10 * math.log10(energy) if energy else None


def iron_file(sid, assets):
    return '/worlds/iron_chorus/' in '/' + assets[sid]['file'].split('processed/', 1)[-1]


def zone_order(track):
    return [z['id'] for z in sorted(track['art_zones'], key=lambda z: z['nodes'][0])]


def zone_of_node(track, node):
    for z in track['art_zones']:
        if z['nodes'][0] <= node <= z['nodes'][1]:
            return z['id']


def hazard_cues(track, world=None):
    """The cue sounds the hazards of each zone use (ambience.lua CUES and cue_set): zone -> {cue sound name}."""
    sets = {'press': ('structure_creak', 'press_thud'), 'piston': ('steam_vent',), 'steam': ('steam_vent',), 'flame': ('spark_zap', 'steam_vent'), 'arc': ('spark_zap',)}
    out = {}
    for h in track.get('timed_hazards', []):
        if h['kind'] == 'swing':
            names = ('bell_toll',)
        elif h['kind'] == 'burst':
            names = sets.get(h.get('cue') or 'steam', ())
        elif h['kind'] == 'press':
            names = sets['press']
        else:
            names = sets['piston']
        names = set(names)
        kind = 'flame' if h['kind'] == 'burst' and h.get('cue') == 'flame' else (h.get('cue') or 'steam') if h['kind'] == 'burst' else 'press' if h['kind'] == 'press' else 'piston'
        for stage in ((world or {}).get('cue_overrides', {}).get(kind) or {}).values():       # a profile may name its own sound for a stage of the cue set (ambience.lua)
            names.add(stage[0])
        out.setdefault(zone_of_node(track, h['node']), set()).update(names)
    return out


HAZARD_CUE_LEVELS = {'press': {'telegraph': ('structure_creak', .9), 'extended': ('press_thud', 1.2)}, 'piston': {'strike': ('steam_vent', 1.1)}, 'steam': {'telegraph': ('steam_vent', .45), 'strike': ('steam_vent', 1.2)},
                     'flame': {'telegraph': ('spark_zap', .4), 'strike': ('steam_vent', 1.05)}, 'arc': {'telegraph': ('spark_zap', .5), 'strike': ('spark_zap', 1.3)}}    # ambience.lua CUES


def cue_levels(world, track):
    """zone -> [(registered sound id, stage, level)] of every cue a hazard of the zone can play, with the profile's own sound and level where it names one (`cue_overrides`)."""
    out = {}
    bank_prefix = 'mw_' if world.get('bank') == 'metal_world_1' else ''
    for h in track.get('timed_hazards', []):
        zone = zone_of_node(track, h['node'])
        if h['kind'] == 'swing':
            stages = {'swing': ('bell_toll', 1.0)}
            kind = 'swing'
        else:
            kind = 'flame' if h['kind'] == 'burst' and h.get('cue') == 'flame' else (h.get('cue') or 'steam') if h['kind'] == 'burst' else 'press' if h['kind'] == 'press' else 'piston'
            stages = HAZARD_CUE_LEVELS[kind]
        for stage, (name, level) in stages.items():
            over = ((world.get('cue_overrides') or {}).get(kind) or {}).get(stage)
            if over:
                name, level = over[0], over[1]
            out.setdefault(zone, []).append((bank_prefix + name, stage, level))
    return out


def emitter_zones(world, track):
    """zone -> [(sound, gain)] of the emitters whose landmarks stand in the zone (a landmark belongs to the zone of the nearest road node)."""
    pts = track['points']
    out = {}
    for e in world.get('emitters', []):
        for l in track.get('landmarks', []):
            if not l['id'].startswith(e['prefix']):
                continue
            pos = l['position']
            x, z = (pos[0], pos[2]) if isinstance(pos, list) else (pos['x'], pos['z'])
            node = min(range(len(pts)), key=lambda i: (pts[i]['x'] - x) ** 2 + (pts[i]['z'] - z) ** 2) + 1
            zone = zone_of_node(track, node)
            if zone and (e['sound'], e['gain']) not in out.setdefault(zone, []):
                out[zone].append((e['sound'], e['gain']))
    return out


def emitters_in_reach(world, track, zones):
    """sound -> how many landmarks of the emitter rules lie within the rule's radius of any road node of the given zones (the kart can be near them while it is in these zones)."""
    pts = track['points']
    nodes = [(pts[i]['x'], pts[i]['z']) for z in track['art_zones'] if z['id'] in zones for i in range(z['nodes'][0] - 1, min(z['nodes'][1], len(pts)))]
    found = {}
    for e in world.get('emitters', []):
        for l in track.get('landmarks', []):
            if not l['id'].startswith(e['prefix']):
                continue
            pos = l['position']
            x, z = (pos[0], pos[2]) if isinstance(pos, list) else (pos['x'], pos['z'])
            if any((nx - x) ** 2 + (nz - z) ** 2 <= e['radius'] ** 2 for nx, nz in nodes):
                found[e['sound']] = found.get(e['sound'], 0) + 1
    return found


def loop_sets(world, track, sounds):
    """The ambience voices that can sound at once: the layers of a zone and of the next one (their fades overlap for about FADE_OVERLAP_S) plus the (at most two) emitters whose landmarks are in reach of
    either zone, every sound limited by its own max_voices (a layer and an emitter of one sound share them)."""
    order = zone_order(track)
    layer_ids = {z: set(targets(world, z)) for z in order}
    worst = 0
    for i, z in enumerate(order):
        pair = (z, order[(i + 1) % len(order)])
        voices = {sid: 1 for zone in pair for sid in layer_ids[zone]}
        slots = EMITTER_VOICES
        for sid, n in sorted(emitters_in_reach(world, track, pair).items(), key=lambda kv: -kv[1]):
            for _ in range(min(slots, n)):
                if voices.get(sid, 0) < sounds[sid]['max_voices']:
                    voices[sid] = voices.get(sid, 0) + 1
                    slots -= 1
        worst = max(worst, sum(voices.values()))
    return layer_ids, worst


def wiring_errors(world, track, sounds):
    errors = []
    bank = world.get('bank')
    landmarks = [l['id'] for l in track.get('landmarks', [])]
    for sid in list(world.get('global_layers', {})) + [s for z in world.get('zones', {}).values() for s in z]:
        d = sounds.get(sid)
        if not d or not d['loop'] or d['category'] != 'ambience' or d['bank'] != bank:
            errors.append('layer %s is not a registered ambience loop of bank %s' % (sid, bank))
    for e in world.get('emitters', []):
        d = sounds.get(e['sound'])
        if not d or not d['loop'] or d['bank'] != bank:
            errors.append('emitter %s is not a loop of bank %s' % (e['sound'], bank))
        if not any(i.startswith(e['prefix']) for i in landmarks):
            errors.append('emitter prefix %s matches no landmark of the track' % e['prefix'])
    zone_ids = {z['id'] for z in track['art_zones']}
    for z in list(world.get('zones', {})) + list(world.get('accents', {})):
        if z not in zone_ids:
            errors.append('zone %s is not an art zone of the track' % z)
    for z, ids in world.get('accents', {}).items():
        for sid in ids:
            d = sounds.get(sid)
            if not d or d['loop'] or d['bank'] != bank:
                errors.append('accent %s of zone %s is not a one-shot of bank %s' % (sid, z, bank))
    return errors


def check(world_name, world=None, track=None, sounds=None, assets=None, cap_world=None):
    sounds = sounds or read_json(SOUNDS)
    assets = assets or levels()
    world = world or read_json(WORLDS / (world_name + '.json'))
    track = track or track_of(world_name)
    problems = []
    # R1
    cap_world = cap_world or read_json(WORLDS / (CAP_WORLD + '.json'))
    cap_track = track_of(CAP_WORLD)
    cap = max(bed_peak(cap_world, z, sounds, assets, cap_track) or -99.0 for z in cap_world['zones'])
    for z in world['zones']:
        total = bed_peak(world, z, sounds, assets, track)
        if total is not None and total > cap + 0.05 - (MODEL_MARGIN_DB if world_name != CAP_WORLD else 0):
            problems.append('R1 zone %s bed %.1f LUFS is louder than the loudest bed of %s (%.1f) less the margin of the model (%.1f dB)' % (z, total, CAP_WORLD, cap, MODEL_MARGIN_DB))
    # R2
    problems += ['R2 ' + e for e in wiring_errors(world, track, sounds)]
    # R3
    cues = hazard_cues(track, world)
    for z, ids in world.get('accents', {}).items():
        names = {n for n in cues.get(z, ())}
        for sid in ids:
            bare = sid[3:] if sid.startswith('mw_') else sid
            if bare in names:
                problems.append('R3 accent %s in zone %s is also the cue of a hazard in that zone' % (sid, z))
            if sid.startswith(CONTACT_SOUNDS):
                problems.append('R3 accent %s is a contact sound' % sid)
    # R4
    _, worst = loop_sets(world, track, sounds)
    if worst > AMBIENCE_VOICES - ONE_SHOT_ROOM:
        problems.append('R4 up to %d ambience voices at once leave no room for a one-shot (limit %d of %d)' % (worst, AMBIENCE_VOICES - ONE_SHOT_ROOM, AMBIENCE_VOICES))
    # R5
    for z in world['zones']:
        total, layers = bed(world, z, sounds, assets)
        if not layers:
            continue
        top = layers[0][0]
        own = [db for db, sid, _ in layers if not iron_file(sid, assets)]
        for sid, gain in emitter_zones(world, track).get(z, []):      # an emitter standing in the zone counts at its foot (no distance)
            if not iron_file(sid, assets):
                own.append(effective_db(sid, gain, sounds, assets))
        if not own or top - max(own) > OWN_WITHIN_DB:
            problems.append('R5 zone %s: no layer of its own within %.0f dB of the loudest (%.1f vs %s)' % (z, OWN_WITHIN_DB, top, '%.1f' % max(own) if own else 'none'))
    # R6
    engine = assets['engine_low']['lufs'] + 20 * math.log10(sounds['engine_low']['gain'])
    for z, ids in world.get('accents', {}).items():
        for sid in ids:
            if sid not in assets or sid not in sounds:
                continue
            level = (world.get('accent_levels') or {}).get(sid, ACCENT_LEVEL)
            eff = assets[sid]['lufs'] + 20 * math.log10(sounds[sid]['gain'] * level)
            if eff > engine - ACCENT_UNDER_ENGINE_DB:
                problems.append('R6 accent %s in zone %s is %.1f LUFS: less than %.0f dB under the engine loop (%.1f)' % (sid, z, eff, ACCENT_UNDER_ENGINE_DB, engine))
    # R7: the loudest a hazard cue gets (at the hazard: the spatial gain is 1) against the engine loop
    for z, rows in cue_levels(world, track).items():
        for sid, stage, level in rows:
            if sid not in assets or sid not in sounds:
                continue
            eff = assets[sid]['lufs'] + 20 * math.log10(sounds[sid]['gain'] * level)
            if eff > engine - CUE_UNDER_ENGINE_DB:
                problems.append('R7 the %s cue %s in zone %s is %.1f LUFS at the hazard: less than %.0f dB under the engine loop (%.1f)' % (stage, sid, z, eff, CUE_UNDER_ENGINE_DB, engine))
    return problems


def print_table(names):
    sounds, assets = read_json(SOUNDS), levels()
    engine = assets['engine_low']['lufs'] + 20 * math.log10(sounds['engine_low']['gain'])
    print('engine_low (the player loop at full gain, the loudest it gets): %.1f LUFS' % engine)
    for name in names:
        world, track = read_json(WORLDS / (name + '.json')), track_of(name)
        _, worst = loop_sets(world, track, sounds)
        print('== %s   (bank %s, fade %.2f s, most ambience voices at once: %d of %d)' % (name, world.get('bank'), world.get('fade_seconds', .75), worst, AMBIENCE_VOICES))
        for z in zone_order(track):
            if z not in world['zones']:
                continue
            total, layers = bed(world, z, sounds, assets)
            print('  %-10s %6.1f LUFS (%4.1f dB under the engine loop)  %s' % (z, total, engine - total, '  '.join('%s%s %.1f' % (sid.replace('mw_', ''), '' if iron_file(sid, assets) else '*', db) for db, sid, _ in layers)))
        for e in world.get('emitters', []):
            print('  emitter %-16s %-18s r=%3d gain %.2f -> %.1f LUFS at the foot' % (e['prefix'], e['sound'], e['radius'], e['gain'], effective_db(e['sound'], e['gain'], sounds, assets)))
        if world.get('accents'):
            print('  accents  ' + '; '.join('%s: %s' % (z, ','.join(a)) for z, a in world['accents'].items()))
    print('(* = a file Iron Chorus does not use)')


# ---- a listening set: the bed of every zone, before and after ---------------------------------------------------------------------------------------------------------------------------------------------
def render_bed(world, zone, sounds, assets, seconds=10.0, rate=44100):
    """What the kart standing in the zone hears of the world profile (the layers, without the engine, the emitters and the accents): every loop file looped to `seconds`, times the sound's gain and the
    layer's target. The game's mixing is this sum; the hard loop point is the file's own."""
    import numpy as np
    out = np.zeros(int(seconds * rate))
    for sid, gain in targets(world, zone).items():
        x = decode(ROOT / assets[sid]['file'], rate)
        out += np.tile(x, int(math.ceil(len(out) / len(x))))[:len(out)] * sounds[sid]['gain'] * gain
    return out


def render_set(before_world, after_world, out, seconds=10.0):
    """before/after clip of every zone at one common gain (the loudest clip at -6 dBFS), so the difference between two files is the difference of the profiles and nothing else."""
    import numpy as np
    import soundfile as sf
    sounds, assets = read_json(SOUNDS), levels()
    zones = [z for z in zone_order(track_of('razorline_riot')) if z in after_world['zones']]
    clips = {}
    for z in zones:
        clips[(z, 'before')] = render_bed(before_world, z, sounds, assets, seconds)
        clips[(z, 'after')] = render_bed(after_world, z, sounds, assets, seconds)
    gain = 10 ** (-6 / 20) / max(float(np.abs(c).max()) for c in clips.values())
    Path(out).mkdir(parents=True, exist_ok=True)
    report = {'common_gain_db': round(20 * math.log10(gain), 1), 'zones': {}}
    for (z, which), c in clips.items():
        sf.write(str(Path(out) / ('%s_%s.wav' % (z, which))), c * gain, 44100, subtype='PCM_16')
        report['zones'].setdefault(z, {})[which] = {'peak_dbfs': round(20 * math.log10(float(np.abs(c * gain).max())), 1), 'bed_lufs_model': round(bed(before_world if which == 'before' else after_world, z, sounds, assets)[0], 1)}
    (Path(out) / 'render.json').write_text(json.dumps(report, indent=1))
    return report


# ---- the real engine ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def configs(mode, track):
    sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
    import baseline
    merged = dict(baseline.COMMON)
    merged.update({'racing.audio_state': '1', 'racing.audio_debug': '1', 'racing.track': track, 'racing.devtools_perf': '0'})
    if mode in ('lap', 'bed'):       # one moving kart (the field is parked by the lap fixture), one flying lap, the process ends itself at LAP_PROBE_PASS
        merged.update({'racing.autoplay': '0', 'racing.lap_probe': 'normal', 'racing.lap_probe_laps': '2'})
        if mode == 'bed':   # only the world's ambience is audible (session.lua, racing.audio_bed_only): the recording IS the bed
            merged['racing.audio_bed_only'] = '1'
    else:                   # twelve AI karts racing from the standing start: the dense field
        merged.update(baseline.BENCH)
        merged.update({'racing.benchmark_warmup': '5', 'racing.benchmark_seconds': '130'})
    return [k + '=' + v for k, v in merged.items()], baseline


def capture(track, mode, out):
    import time
    sys.path.insert(0, str(ROOT / 'tools'))
    from dev_lib.common import Engine, ensure_private_netns
    ensure_private_netns([sys.executable, *sys.argv])
    cfg, baseline = configs(mode, track)
    state = baseline.machine_state()
    if not state['ok']:
        print('BLOCKED: the screen is locked or off (%s): a nested game window runs at 1 fps' % state)
        return 2
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    recording = folder / 'output.wav'
    conf = folder / 'alsoft.conf'
    conf.write_text('[general]\ndrivers=wave\n[wave]\nfile=%s\n' % recording)
    env = {'VK_DRIVER_FILES': baseline.RADEON_ICD, 'VK_ICD_FILENAMES': baseline.RADEON_ICD, 'RIFF_NO_DIALOG': '1', 'LP_NUM_THREADS': '2', 'ALSOFT_DRIVERS': 'wave', 'ALSOFT_CONF': str(conf)}
    t0 = time.time()
    done = 'LAP_PROBE_PASS' if mode in ('lap', 'bed') else 'RENDER_BENCHMARK'
    with Engine(folder, configs=cfg, size=baseline.SIZE, env=env, engine_bin=baseline.ENGINE_BIN) as engine:
        deadline = time.monotonic() + 600
        while engine.proc.poll() is None and time.monotonic() < deadline:
            time.sleep(.5)
        t_end = time.time()
        code = engine.proc.poll()
        log = engine.log()
    (folder / 'engine.log').write_text(log)
    (folder / 'capture.json').write_text(json.dumps({'track': track, 'mode': mode, 'started': t0, 'ended': t_end, 'exit': code, 'finished': done in log, 'configs': cfg}, indent=1))
    print('capture %s %s: exit %s, %.0f s, %s' % (track, mode, code, t_end - t0, 'complete' if done in log else 'NOT COMPLETE (%s missing)' % done))
    return 0 if code == 0 and done in log else 1


def parse_beds(log):
    rows = []
    for line in log.splitlines():
        m = re.search(r'AUDIO_BED (\S+)$', line)
        if not m:
            continue
        f = m.group(1).split(',')
        layers = {}
        if f[3] != '-':
            for item in f[3].split(';'):
                sid, target, gain, run = item.split(':')
                layers[sid] = (float(target), float(gain), run == '1')
        emitters = []
        if f[4] != '-':
            for item in f[4].split(';'):
                sid, gain, run = item.split(':')
                emitters.append((sid, float(gain), run == '1'))
        rows.append({'epoch': float(f[0]), 'race': float(f[1]), 'zone': f[2], 'layers': layers, 'emitters': emitters})
    return rows


BANDS_HZ = (31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)       # octave band centres


def window_stats(x, rate, start, length):
    """Octave-band levels (dBFS of the band RMS), the mono fold-down and the channel correlation of one window of a recording (a numpy array, frames x channels)."""
    import numpy as np
    a, b = int(max(0, start) * rate), int((start + length) * rate)
    seg = x[a:b]
    if seg.ndim == 1:
        seg = np.stack([seg, seg], axis=1)
    if len(seg) < rate // 2:
        return None
    mid = seg.mean(axis=1)
    freq = np.fft.rfftfreq(len(mid), 1 / rate)
    window = np.hanning(len(mid))
    power = 2 * np.abs(np.fft.rfft(mid * window)) ** 2 / (len(mid) * np.sum(window ** 2))        # mean square per bin (one-sided): the sum over the bins of a band is its mean square
    bands = []
    for c in BANDS_HZ:
        lo, hi = c / math.sqrt(2), c * math.sqrt(2)
        e = float(power[(freq >= lo) & (freq < hi)].sum())
        bands.append(round(10 * math.log10(e + 1e-20), 1))
    left, right = seg[:, 0], seg[:, 1]
    pl, pr = float(np.mean(left ** 2)) + 1e-20, float(np.mean(right ** 2)) + 1e-20
    pm = float(np.mean(((left + right) / 2) ** 2)) + 1e-20
    corr = float(np.mean(left * right) / math.sqrt(pl * pr))
    return {'bands_db': bands, 'mono_fold_db': round(10 * math.log10(pm / ((pl + pr) / 2)), 2), 'correlation': round(corr, 3), 'balance_db': round(10 * math.log10(pl / pr), 2)}


def window_loudness(path, start, length):
    err = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-ss', '%.3f' % max(0, start), '-t', '%.3f' % length, '-i', str(path), '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    i = re.search(r'Integrated loudness:\s*\n\s*I:\s*(-?[\d.]+) LUFS', err)
    p = re.search(r'True peak:\s*\n\s*Peak:\s*(-?[\d.]+) dBFS', err)
    return (float(i[1]) if i else None), (float(p[1]) if p else None)


def field_report(log, track):
    """The contacts, hits and drifts of a dense-field run, from the dev recorder (racing.audio_state=1): what the physics sent, what the audio made of it, and whether every event can have happened.
    An event cannot have happened when a wall is hit with more than the kart's own speed (the impact is the part of the velocity along the contact normal), when a kart contact has no other kart or the kart
    itself, or when it comes from an unknown kind of body."""
    events = []
    for line in log.splitlines():
        m = re.search(r'AUDIO_CONTACT (\d.*)$', line)          # the contact id of a prop body has a space in it ("hash: [/circuit/rampbody1]"), never a comma
        if not m:
            continue
        f = m.group(1).split(',')
        if f[1] not in ('wall_contact', 'significant_collision'):
            continue
        node = int(f[9]) if f[9].isdigit() else None
        events.append({'t': float(f[0]), 'event': f[1], 'driver': int(f[2]), 'kind': f[3], 'impact': float(f[5]), 'tangent': float(f[6]), 'other': f[7], 'speed': float(f[8]), 'node': node})
    by_kind, by_zone, impossible = {}, {}, []
    for e in events:
        by_kind[(e['event'], e['kind'])] = by_kind.get((e['event'], e['kind']), 0) + 1
        zone = zone_of_node(track, e['node']) if e['node'] else None
        row = by_zone.setdefault(zone or '-', {'events': 0, 'ge_light': 0, 'ge_heavy': 0, 'player': 0})
        row['events'] += 1
        row['ge_light'] += e['impact'] >= 2.0 and 1 or 0
        row['ge_heavy'] += e['impact'] >= 10.0 and 1 or 0
        row['player'] += e['driver'] == 1 and 1 or 0
        # a wall does not move: the impact (the part of the velocity along its normal) cannot be larger than the kart's speed; a kart can be hit by a faster one, so for a kart-kart contact only the pair is checked
        static = e['kind'] in ('barrier', 'prop')
        if (static and (e['impact'] > e['speed'] + 0.75 or e['tangent'] > e['speed'] + 0.75)) or e['kind'] not in ('barrier', 'kart', 'prop') or (e['kind'] == 'kart' and e['other'] in ('-', str(e['driver']))):
            impossible.append(e)
    last = {}
    for key in ('AUDIO_HITS ', 'AUDIO_DRIFT ', 'AUDIO_FIELD ', 'AUDIO_PIT_COUNTS '):
        lines = [l for l in log.splitlines() if key in l]
        if lines:
            body = lines[-1].split(key, 1)[1]
            if key == 'AUDIO_HITS ':       # "events=.. hits=.. ... rivals events=.. hits=.. ...": the player's counters, then the rivals' (the keys repeat)
                mine, _, rivals = body.partition(' rivals ')
                last['AUDIO_HITS'] = {k: v for k, v in re.findall(r'(\w+)=(\S+)', mine)}
                last['AUDIO_HITS_RIVALS'] = {k: v for k, v in re.findall(r'(\w+)=(\S+)', rivals)}
            else:
                last[key.strip()] = {k: v for k, v in re.findall(r'(\w+)=(\S+)', body)}
    seconds = max((e['t'] for e in events), default=0)
    race = [float(m) for m in re.findall(r'AUDIO_STATE (\d[^,]*)', log)][-1:] or [0]
    return {'events': len(events), 'by_kind': {'%s/%s' % k: v for k, v in sorted(by_kind.items())}, 'by_zone': by_zone, 'impossible': len(impossible), 'impossible_examples': impossible[:3],
            'last_event_t': round(seconds, 1), 'recorder_last': last, 'race_seconds_hint': race[0]}


ACCENT_LENGTH_S = {'mw_bell_toll': 4.6, 'mw_structure_creak': 1.6, 'mw_metal_clank': 0.5, 'mw_spark_zap': 0.4, 'mw_steam_vent': 0.8, 'mw_press_thud': 0.7}


def accent_effects(log, x, rate, t_rec0, sounds):
    """What every random accent does to the recorded mix: the octave bands of the accent's own stretch against the stretch just before it (a positive number is the accent standing above what was there:
    the engine, the drift and the effects of the mix, or, in a bed-only recording, the bed). One row per sound: how often it came, the median and the largest rise per band."""
    import numpy as np
    events = []
    for line in log.splitlines():
        m = re.search(r'AUDIO_ACCENT (\d+\.\d+),(\d+\.\d+),(\S+),(\S+),(\S+),(\S+)$', line)
        if m:
            events.append({'epoch': float(m[1]), 'zone': m[3], 'sound': m[4], 'gain': float(m[5]), 'pan': float(m[6])})
    by = {}
    for e in events:
        length = ACCENT_LENGTH_S.get(e['sound']) or (sounds.get(e['sound']) or {}).get('duration') or 1.5
        start = e['epoch'] - t_rec0
        after = window_stats(x, rate, start, min(length, 3.0))
        before = window_stats(x, rate, start - 2.0, 1.8)
        if not after or not before:
            continue
        by.setdefault(e['sound'], []).append({'zone': e['zone'], 'delta': [round(a - b, 1) for a, b in zip(after['bands_db'], before['bands_db'])]})
    out = {}
    for sound, rows in by.items():
        d = np.array([r['delta'] for r in rows])
        out[sound] = {'events': len(rows), 'zones': sorted({r['zone'] for r in rows}), 'median_rise_db': [round(float(v), 1) for v in np.median(d, axis=0)], 'max_rise_db': [round(float(v), 1) for v in d.max(axis=0)]}
    return {'bands_hz': list(BANDS_HZ), 'sounds': out, 'events_total': len(events)}


def analyze(folder, world_name=None):
    import numpy as np
    import soundfile as sf
    folder = Path(folder)
    meta = json.loads((folder / 'capture.json').read_text())
    world_name = world_name or meta['track']
    log = (folder / 'engine.log').read_text(errors='replace')
    beds = parse_beds(log)
    sounds, assets = read_json(SOUNDS), levels()
    world = read_json(WORLDS / (world_name + '.json'))
    track = track_of(world_name)
    wav = folder / 'output.wav'
    info = sf.info(str(wav))
    t_rec0 = meta['ended'] - info.duration                 # the wave device mixes in real time until the engine exits (baseline.py uses the same alignment)
    x, rate = sf.read(str(wav))
    mono = np.abs(x).max(axis=1) if x.ndim > 1 else np.abs(x)
    report = {'track': world_name, 'mode': meta['mode'], 'recorded_s': round(info.duration, 1), 'samples_at_full_scale': int((mono >= .999).sum()), 'sample_peak_dbfs': round(20 * math.log10(max(float(mono.max()), 1e-12)), 2), 'zones': {}}
    # the model against the engine: the layer gains the fade reached, per zone, after the fade has settled
    by_zone = {}
    for r in beds:
        by_zone.setdefault(r['zone'], []).append(r)
    runs = []
    for r in beds:
        if runs and runs[-1]['zone'] == r['zone'] and r['epoch'] - runs[-1]['rows'][-1]['epoch'] < 3:
            runs[-1]['rows'].append(r)
        else:
            runs.append({'zone': r['zone'], 'rows': [r]})
    for run in runs:
        z, rows = run['zone'], run['rows']
        settled = [r for r in rows if r['epoch'] - rows[0]['epoch'] >= SETTLE_S] or rows[-1:]
        if len(rows) < 2:
            continue
        model = targets(world, z)
        worst = 0.0
        missing = []
        for sid, target in model.items():
            gains = [r['layers'].get(sid, (0, 0, False)) for r in settled]
            mean_gain = sum(g[1] for g in gains) / len(gains)
            worst = max(worst, abs(mean_gain - target))
            if not all(g[2] for g in gains) and target > .05:
                missing.append(sid)
        start, length = rows[0]['epoch'] + SETTLE_S - t_rec0, max(1.0, rows[-1]['epoch'] - rows[0]['epoch'] - SETTLE_S)
        lufs, tp = window_loudness(wav, start, length) if length >= 1 else (None, None)
        entry = report['zones'].setdefault(z, {'visits': 0, 'seconds': 0.0, 'lufs': [], 'true_peak': [], 'gain_error': 0.0, 'layers_not_running': set(), 'emitters': set(), 'stats': []})
        stats = window_stats(x, rate, start, length) if length >= 1 else None
        if stats:
            entry['stats'].append(stats)
        entry['visits'] += 1
        entry['seconds'] += length
        if lufs is not None:
            entry['lufs'].append(lufs)
            entry['true_peak'].append(tp)
        entry['gain_error'] = max(entry['gain_error'], round(worst, 3))
        entry['layers_not_running'].update(missing)
        for r in rows:
            for sid, gain, running in r['emitters']:
                if running:
                    entry['emitters'].add(sid)
    for z, e in report['zones'].items():
        e['seconds'] = round(e['seconds'], 1)
        if e['stats']:
            e['bands_db'] = [round(float(np.median([s['bands_db'][i] for s in e['stats']])), 1) for i in range(len(BANDS_HZ))]
            for key in ('mono_fold_db', 'correlation', 'balance_db'):
                e[key] = round(float(np.median([s[key] for s in e['stats']])), 3)
        del e['stats']
        e['lufs_median'] = round(float(np.median(e['lufs'])), 1) if e['lufs'] else None
        e['true_peak_max'] = max(e['true_peak']) if e['true_peak'] else None
        e['layers_not_running'] = sorted(e['layers_not_running'])
        e['emitters'] = sorted(e['emitters'])
        del e['lufs'], e['true_peak']
    api = [l.split('AUDIO_API sound=', 1)[1].strip() for l in log.splitlines() if 'AUDIO_API sound=' in l]
    if api:
        report['sound_api'] = api[0].split(',')
    debug = [l for l in log.splitlines() if 'AUDIO_FIELD' in l]
    peaks = [int(re.search(r'peak_ambience=(\d+)', l)[1]) for l in debug if re.search(r'peak_ambience=(\d+)', l)]
    report['ambience_voices_peak'] = max(peaks) if peaks else None
    denied = [l for l in log.splitlines() if 'AUDIO_DEBUG' in l and 'denied' in l]
    report['category_full_lines'] = sum(1 for l in denied if re.search(r'category_full[^ ]*=\d+', l))
    last_debug = [l for l in log.splitlines() if 'AUDIO_DEBUG' in l]
    m = re.search(r'denied=(\S+) denied_top=(.*)$', last_debug[-1]) if last_debug else None
    report['denied'] = {'by_reason': m[1] if m else None, 'top': m[2] if m else None}        # no_bank/paused/same_sound/category_full/no_component, and the three most refused sounds
    report['script_errors'] = sum(1 for l in log.splitlines() if 'ERROR:SCRIPT' in l)
    if 'AUDIO_ACCENT' in log:
        report['accents'] = accent_effects(log, x, rate, t_rec0, sounds)
    if meta['mode'] == 'field':
        report['field'] = field_report(log, track)
    (folder / 'analysis.json').write_text(json.dumps(report, indent=1, sort_keys=True))
    return report


def fixture(runs, out):
    """tests/fixtures/world_mix_engine_1_14_1.json: the analyses of the recorded runs (name=folder), without the big per-event lists."""
    doc = {'note': 'S4-23: runs of tools/audio_pipeline/world_mix.py capture + analyze on Defold 1.14.1 (debug engine, Radeon 890M, seed 731, racing.audio_state=1, OpenAL Soft wave backend, music off). before_* = the Razorline '
                   'Riot profile of HEAD ea99115; after_* = the profile of S4-23; iron_* = Iron Chorus (not changed); *_bed = racing.audio_bed_only=1 (only the ambience is audible); *_lap = one kart, two laps '
                   '(the field is parked by the lap fixture); *_field = twelve AI karts, 130 s from the standing start.', 'runs': {}}
    for spec in runs:
        name, folder = spec.split('=', 1)
        report = json.loads((Path(folder) / 'analysis.json').read_text())
        field = report.get('field')
        if field:
            field = {k: v for k, v in field.items() if k not in ('impossible_examples',)}
        report['field'] = field
        if field is None:
            del report['field']
        doc['runs'][name] = report
    Path(out).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('measure')
    t = sub.add_parser('table')
    t.add_argument('worlds', nargs='*', default=['iron_chorus', 'razorline_riot'])
    c = sub.add_parser('check')
    c.add_argument('world')
    cap = sub.add_parser('capture')
    cap.add_argument('--track', required=True)
    cap.add_argument('--mode', choices=['lap', 'bed', 'field'], required=True)
    cap.add_argument('--out', required=True)
    r = sub.add_parser('render')
    r.add_argument('--before', required=True, help='the world profile before (a json file, e.g. `git show HEAD:game/content/audio/worlds/razorline_riot.json > before.json`)')
    r.add_argument('--world', default='razorline_riot')
    r.add_argument('--out', required=True)
    f = sub.add_parser('fixture')
    f.add_argument('--run', action='append', required=True, help='name=folder of an analysed capture')
    f.add_argument('--out', required=True)
    a = sub.add_parser('analyze')
    a.add_argument('folder')
    a.add_argument('--world')
    args = ap.parse_args(argv)
    if args.cmd == 'measure':
        doc = measure()
        print('measured %d assets -> %s' % (len(doc['assets']), LEVELS.relative_to(ROOT)))
        return 0
    if args.cmd == 'table':
        print_table(args.worlds)
        return 0
    if args.cmd == 'check':
        problems = check(args.world)
        for p in problems:
            print('PROBLEM:', p)
        print('WORLD MIX %s: %s' % (args.world, 'FAIL' if problems else 'PASS'))
        return 1 if problems else 0
    if args.cmd == 'render':
        print(json.dumps(render_set(read_json(args.before), read_json(WORLDS / (args.world + '.json')), args.out), indent=1))
        return 0
    if args.cmd == 'fixture':
        fixture(args.run, args.out)
        return 0
    if args.cmd == 'capture':
        return capture(args.track, args.mode, args.out)
    print(json.dumps(analyze(args.folder, args.world), indent=1, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
