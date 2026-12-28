#!/usr/bin/env python3
"""S4-23: the sound colour of a track world (game/content/audio/worlds/<track>.json), as numbers, and the same thing in the real engine.

A world profile is a few lines of data: global layers, layers per zone (loops, fading with the zone), emitters (a loop bound to landmarks, the two nearest sound), accents (a one-shot every 6 to 12 s in a
zone). What the player hears of it is not visible in the file: two layers add up (`global + zone`, the gain is clamped at 2), the sound's own gain multiplies, and a loop file is 20 dB or more quieter than
the engine. This tool makes it visible and checks it:

  measure                   the level and the spectrum of every ambience asset (ffmpeg ebur128, numpy): docs/engineering/audio-sprint-4/world-mix/asset-levels.json
  table  [WORLD ...]        the static bed of every zone: layers, effective level of each (file loudness + 20 log10(sound gain x layer gain)), their energy sum, loops, own and shared files
  check  WORLD              the rules of S4-23 (below); exit 1 on a violation
  capture --track T --mode lap|bed|field|race|racebed|racemusic|restart|music|musicfield|group|pit|stress|show|access --out DIR
                            one real engine run (the dev switch racing.audio_state=1 prints AUDIO_BED, AUDIO_CONTACT, ...), the mix recorded by OpenAL Soft's own `wave` backend (no PipeWire,
                            nothing reaches the speakers); music is off in these runs (racing.test_music unset), so the recording is engine + effects + ambience; mode `bed` also silences the effects and the engine
                            (racing.audio_bed_only=1), so the recording is the world's ambience alone
  render --before F --out D  a listening set: the bed of every zone before and after at one common gain (a model of the mixing sum, not an engine recording)
  fixture --run N=DIR ... --out F  the analyses of several captures in one json (tests/fixtures/world_mix_engine_1_14_1.json)
  analyze DIR               the recording cut at the zone changes (loudness, true peak of every zone), the layer gains the engine really used against the model, the counters of the run

The rules of `check` (all numbers are mine, the first is the project's own reference):
  R1  no zone bed (the layers plus the emitters of the zone at their foot) is louder than the loudest bed Iron Chorus had in S4-23 (its arena, -35.5 LUFS): a world may have its own colour, not more level
  R2  every layer, emitter and accent is a registered sound of the world's bank, an emitter matches a landmark of the track (no invented object), a layer is a loop, an accent is not
  R3  no accent of a zone is a sound that a hazard cue of the same zone uses (an accent that sounds like the telegraph of a hazard is a false warning) and none is a contact sound
  R4  the loops that can sound at the same time (two neighbouring zones while the fade overlaps, plus the two emitter voices) leave room for one one-shot and for the weather's voices (up to two rain loops and the wind it adds, WEATHER_VOICES) in the category's voices (11 since the follow-up of S4-25, 8 before)
  R5  every zone has a layer, or an emitter standing in it, whose file Iron Chorus does not use, within 12 dB of the zone's loudest layer (otherwise its colour is not there to be heard)
  R6  an accent (file loudness + the sound's gain x the accent's level) stays at least 4.5 dB under the engine loop at full gain (the number is mine, taken from the recorded mix of the Cathedral, see the document)
  R7  a hazard cue at the hazard (spatial gain 1, the profile's cue level) stays at least 3 dB under the engine loop at full gain
  R8  (S4-22) one crowd loop per zone: the crowd sounds of a zone's layers and of the emitters in reach of it are one sound, not two recordings of the same crowd
  R10 (S4-25) no layer is masked in every band that carries it: under the sum of the other layers of its zone by 8 dB or more in every octave band where it has energy, with the wind of the track's own weather
      (it holds a voice and adds nothing; the LUFS gap alone is not enough: a crackle 18 dB under the rest in loudness is 18 dB OVER it above 4 kHz). Held only for the worlds in SPECTRAL_CLEAN
  R11 (S4-25) the cues a profile plays without the sound's cooldown (`cue_free`) do not meet: no two of them of the same sound, from hazards that can be heard from one place, are closer in time than the sound is long
  R12 (S4-26) no wind carpet: in the worlds in GUST_CLEAN every layer with `wind` in its id in a zone is a gust (profile key `gusts`: it rises from a floor to its gain and falls back) unless it is 6 dB or more under the rest of the zone;
      a gust has a floor of at most 0.5 of its gain, a mean energy at least 3 dB under its peak and is over before the next one starts
  R13 (S4-26) the bed in the heaviest weather of the track, at the peak of a gust, with the profile's `wind_lift` (the share of the weather's wind the layers take), stays under the cap of R1 less the model's margin
  R9  (S4-22) the crowd layer at the top of its swell (profile key `crowd_reaction` x the biggest event of the track's `atmosphere.cheer`) stays at least 4.5 dB under the engine loop, like an accent (R6)
  R14 (S4-27) a crowd swell one-shot (profile key `crowd_events`: a gain per race event; the loudest of the sound's variants at the registry gain times the profile gain) stays at least 4.5 dB under the engine loop
  R15 (S4-27) ... and, on average over its variants (they alternate), is not under the bed of the zone it is heard in (the start in `pit`, the last lap and the flag in the first art zone of the track: the
      engine's AUDIO_CROWD lines say where), so that the swell is not buried under the sound it is the answer of
  (the `mean` and `quiet` columns of `crowd` print what the alternation does: the variants of the last-lap swell are 2.8 dB apart)
  R16 (S4-27) the three swells keep the order of Sprint 3 (finish at least start at least last lap, by the loudest variant), name a registered one-shot of the race bank with one voice, and a world that gives one has
      the three event names only
  (The player's engine is the same asset in every world, so R1 also keeps the bed-to-engine distance of Iron Chorus: the table prints it.)
  crowd  [WORLD ...]        (S4-27) the swell design of each world: the bed of the line, the ceiling (R14), the floor (R15), the gain each event may have and the gain the profile has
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
AMBIENCE_VOICES = 11                   # voices.lua limits.ambience (S4-25 follow-up: 8 before, with the weather's loops on top of the profile's 7 the category ran out in the rain)
WEATHER_VOICES = 3                     # weather.lua and ambience.lua: the rain's light and heavy loop (both play while they crossfade, rain 0.3 to 0.85) and the high wind the ambience mixer adds
ONE_SHOT_ROOM = 1
EMITTER_VOICES = 2                     # ambience.lua: `n<=2`
CAP_WORLD = 'iron_chorus'
CAP_REFERENCE_LUFS = -35.5            # S4-22: the loudest bed Iron Chorus HAD when R1 was made (arena and pit, model -35.50, engine -35.5 in S4-23). Iron's own rest bed is lower since S4-22 (the swell has room above it);
                                      # the other worlds keep the distance they were measured against, so the reference does not move down with it
MODEL_MARGIN_DB = 1.0                  # the model reads the engine to within 1.0 dB on the high side (S4-23: -1.8 to +1.0 dB in the zones a lap stays in for more than three seconds); a world that is not the reference keeps this distance from the cap
OWN_WITHIN_DB = 12.0
MASKED_BY_DB = 8.0                      # S4-25: a layer this far under the sum of the others in every band that carries it contributes less than 0.65 dB there and cannot be told apart
SPECTRAL_CLEAN = {'machine_reign': 0.55, 'iron_chorus': 0.55, 'razorline_riot': 0.55, 'cathedral_of_ash': 0.36, 'frostfire_run': 1.2}
                                           # the wind of the heaviest weather of each track's ladder (weather.lua wind: rain x 0.55, snow x 1.2): heavy rain 1.0 on Thunderforge, Iron Chorus and Razorline Riot, rain 0.65 in the Cathedral,
                                           # heavy snow 1.0 on Frostfire Run. R10 held only Thunderforge in S4-25; the masked layers of the others were named in 08-metal-world-soundscapes.md section 15.8 and are cleared in its follow-up
GUST_CLEAN = ('frostfire_run',)         # S4-26: the worlds R12 and R13 hold (the others keep their constant wind; Thunderforge's is masked or lifted only by rain)
HAZARD_RANGE_M = 120.0                  # ambience.lua HAZARD_RANGE
CUE_EXPIRY_S = 0.15                     # service.lua: a one-shot's voice is held for its duration / pitch + 0.15 s
ACCENT_LEVEL = 0.65                    # ambience.lua: the level of a random accent unless the profile names one (`accent_levels`)
CUE_UNDER_ENGINE_DB = 3.0              # S4-24: the Cathedral's pendulum bell was 5.5 dB OVER the engine loop at the pendulum (the loudest cue of the game by 20 dB) and sat 3.6 dB under the whole mix in the engine's bands
ACCENT_UNDER_ENGINE_DB = 4.5           # S4-24, measured in the recorded mix: the Cathedral's bell accent at -27.4 LUFS (1.7 dB OVER the engine loop) rose the engine's bands by 4.6 dB, at -34.1 by 1.5 dB, the creak at -49.7 by 0.1 dB; my limit sits between the first two (a median rise of 3 dB)
SETTLE_S = 2.5                        # seconds after a zone change before a window is measured: a layer has covered 98 % of its way at a fade of 0.6 s
FADE_OVERLAP_S = 3.0                   # a layer that fades out stays above the 0.008 stop level for tau x ln(g/0.008) seconds: about 3 s from gain 1 at the tau of 0.6 s
CONTACT_SOUNDS = ('collision_', 'wall_')
# S4-27: the crowd's swell one-shots (game/core/audio/crowd.lua; profile key `crowd_events`)
SWELL_SOUNDS = {'go': 'crowd_start_swell', 'final_lap': 'crowd_last_lap_swell', 'finish': 'crowd_finish_swell'}
SWELL_ORDER = ('finish', 'go', 'final_lap')        # the loudness order of Sprint 3's cheer profile (finish 1.1 > go 0.8 > last lap 0.45 on Iron Chorus, the same order on every track) and of its priorities (4 > 2 > 1)
SWELL_STEP_DB = 1.0                    # one rank down from the finish per step: finish, start, last lap (design number, an EAR question: the recordings differ by themselves, the step only keeps Sprint 3's order)
SWELL_FLOOR_DB = 0.0                   # the variants of an event are, on average, not under the bed of the line (R15)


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


def crowd_loops(world, track, zone, sounds):
    """S4-22: the crowd loops that can sound in one zone for as long as the player stays in it: the zone's layers (global plus zone) and the emitters whose landmarks lie within reach of the zone, by sound id
    (a layer and an emitter of ONE sound share its single voice, so they are one loop). A crowd sound is a sound whose id (without the bank prefix `mw_`) starts with `crowd`."""
    ids = set(targets(world, zone)) | set(emitters_in_reach(world, track, [zone]))
    return sorted(i for i in ids if (i[3:] if i.startswith('mw_') else i).startswith('crowd'))


def reaction_peak(world_name, world):
    """S4-22: the biggest swell the arena's profile (game/content/foundation/vfx.json tracks.<id>.atmosphere.cheer) ever kicks to: the largest of its event levels, the pass included. None without a profile."""
    cheer = (((read_json(ROOT / 'game/content/foundation/vfx.json').get('tracks') or {}).get(world_name) or {}).get('atmosphere') or {}).get('cheer') or {}
    levels_ = [cheer[k] for k in ('go', 'final_lap', 'finish', 'pass', 'route_landing') if isinstance(cheer.get(k), (int, float))]
    return min(max(levels_), cheer.get('cap', 99)) if levels_ else None


_SPECTRA = {}


def band_levels(sid, assets):
    """Octave-band levels (dB) of an asset, shifted so that their energy sum is the asset's measured loudness: the shape of the sound in the bands, at the level the model uses."""
    import numpy as np
    import soundfile as sf
    if sid not in _SPECTRA:
        x, rate = sf.read(str(ROOT / assets[sid]['file']))
        x = x if x.ndim == 1 else x.mean(axis=1)
        freq = np.fft.rfftfreq(len(x), 1 / rate)
        window = np.hanning(len(x))
        power = 2 * np.abs(np.fft.rfft(x * window)) ** 2 / (len(x) * np.sum(window ** 2))
        bands = np.array([10 * math.log10(float(power[(freq >= c / math.sqrt(2)) & (freq < c * math.sqrt(2))].sum()) + 1e-20) for c in BANDS_HZ])
        _SPECTRA[sid] = bands + (assets[sid]['lufs'] - 10 * math.log10(float(np.sum(10 ** (bands / 10)))))
    return _SPECTRA[sid]


def lifted(world, zone, wind=0.0):
    """The gains of a zone's layers at the peak of a gust in a weather with the given wind (ambience.lua M.step): every layer with `wind` in its id is lifted by 1 + wind x wind_lift, and a metal_world_1 world adds
    mw_wind_high at 0.2 x wind x wind_lift. Without wind: the targets."""
    base = targets(world, zone)
    wind = wind * world.get('wind_lift', 1)
    if wind > 0:
        base = {sid: g * (1 + wind) if 'wind' in sid else g for sid, g in base.items()}
        if world.get('bank') == 'metal_world_1':
            base['mw_wind_high'] = max(base.get('mw_wind_high', 0), .2 * wind)
    return {sid: min(2.0, g) for sid, g in base.items()}


def gust_levels(g, n=20000):
    """The envelope of ambience.lua M.gust_level over one cycle of the mean interval: an array of levels in [floor, 1]."""
    import numpy as np
    cycle = (g['every'][0] + g['every'][1]) / 2
    t = np.linspace(0, cycle, n, endpoint=False)
    rise, hold, fall, floor = g['rise'], g['hold'], g['fall'], g['floor']
    return np.where(t < rise, floor + (1 - floor) * (.5 - .5 * np.cos(np.pi * t / rise)),
                    np.where(t < rise + hold, 1, np.where(t < rise + hold + fall, 1 - (1 - floor) * (.5 - .5 * np.cos(np.pi * (t - rise - hold) / fall)), floor)))


def gust_stats(g):
    """(mean energy in dB under the peak, share of the time within 3 dB of the peak) of a gust spec."""
    lv = gust_levels(g)
    return 10 * math.log10(float((lv ** 2).mean())), float((lv >= 10 ** (-3 / 20)).mean())


def layer_margins(world, zone, sounds, assets, wind=0.0):
    """layer -> the smallest margin (dB) by which it lies under the sum of the other layers of the zone, over the bands where it has energy (within 25 dB of its own loudest band). 99 for a lone layer.
    `wind` is the weather's wind (ambience.lua: every layer with `wind` in its id is lifted by 1 + wind, and a metal_world_1 world adds mw_wind_high at 0.2 x wind): in rain a wind layer that was masked in the dry is not."""
    import numpy as np
    base = lifted(world, zone, wind)
    layers = {sid: g for sid, g in base.items() if sid in assets}
    own = {sid: band_levels(sid, assets) + 20 * math.log10(sounds[sid]['gain'] * g) for sid, g in layers.items()}
    out = {}
    for sid, mine in own.items():
        others = [v for o, v in own.items() if o != sid]
        if not others:
            out[sid] = 99.0
            continue
        rest = 10 * np.log10(np.sum([10 ** (v / 10) for v in others], axis=0))
        live = mine > mine.max() - 25
        out[sid] = float((rest - mine)[live].min())
    return out


def masked_layers(world, sounds=None, assets=None, wind=0.0):
    """[(zone, layer, margin)] of the layers that are masked in every band that carries them (R10): in the dry AND at the given wind (a wind layer masked in the dry is lifted by the weather, a layer another layer
    of the zone masks only in the storm is heard in the dry: only what is masked in both can go without anyone hearing it)."""
    sounds = sounds or read_json(SOUNDS)
    assets = assets or levels()
    out = []
    for z in world['zones']:
        dry = layer_margins(world, z, sounds, assets, 0.0)
        wet = layer_margins(world, z, sounds, assets, wind) if wind > 0 else dry
        for sid in dry:
            m = min(dry[sid], wet.get(sid, dry[sid]))
            if m >= MASKED_BY_DB and sid in targets(world, z):       # the profile's own layers: what the weather adds is not the profile's
                out.append((z, sid, round(m, 1)))
    return out


def voice(h):
    """The hazard as the sound sees it (ambience.lua hazard_cues / set_name), or None when it is `silent`. The Thermal Vent Sequence (Frostfire Run, Sprint 6 F05-T09) is a surface (`grate`, cue `thermal`) with the
    flame set of the lava vents it replaced; only its first row speaks. The Ice Bridge Winds (F05-T10, cue `icewind`) have a set of their own, `gust`; the Icefall Signals (F05-T11, cue
    `icefall`) creak and thud with the `press` set; the Cinder Drifts (F05-T12, cue `cinder`) blow with the `gust` set, the first of the two fields for both."""
    if h.get('silent'):
        return None
    own = {'thermal': 'flame', 'icewind': 'gust', 'cinder': 'gust', 'icefall': 'press'}.get(h.get('cue')) if h['kind'] == 'grate' else None
    return dict(h, kind='burst', cue=own) if own else h


def cue_events(world, track, name, horizon=120.0):
    """[(time, hazard id, node)] of the cues of this name the hazards of the track ask for in `horizon` seconds (ambience.lua CUES and gimmicks.stage)."""
    out = []
    for h in filter(None, map(voice, track.get('timed_hazards', []))):
        if (h['kind'] == 'grate' and h.get('cue') in ('fog', 'drips', 'wind', 'heat')) or (h['kind'] == 'gate' and h.get('cue') == 'organ'):          # Stage Fog (C03-T10), Stone Drips (C03-T12) and the Organ Shutters (C03-T11) are silent
            continue           # Stage Fog (C03-T10) is silent (ambience.lua hazard_cues)
        kind = 'swing' if h['kind'] == 'swing' else 'hammer' if h['kind'] == 'sweep' and h.get('cue') == 'hammer' else 'grate' if h['kind'] == 'grate' and h.get('cue') not in ('forge', 'gravel', 'rivets', 'steam') else 'press' if (h['kind'] in ('press', 'sweep') or h.get('cue') in ('forge', 'gravel', 'rivets')) else (h.get('cue') or 'steam') if h['kind'] == 'burst' or h.get('cue') == 'steam' else 'piston'
        if kind == 'swing':
            continue
        idle = h['period'] - h['telegraph'] - h['strike'] - h['extended'] - h['retract']
        starts = {'telegraph': idle, 'strike': idle + h['telegraph'], 'extended': idle + h['telegraph'] + h['strike']}
        for stage, (cue, _) in HAZARD_CUE_LEVELS.get(kind, {}).items():
            if cue != name or stage not in starts:
                continue
            k = 0
            while True:
                t = (h.get('offset') or 0) + starts[stage] + k * h['period']
                if t >= horizon:
                    break
                out.append((round(t % horizon if t >= 0 else t, 3), h['id'], h['node']))
                k += 1
    return sorted(out)


def cue_clashes(world, track, assets):
    """[(name, first hazard, second hazard, gap in s, the sound's length in s)] of the `cue_free` cues of the same sound that two hazards in earshot of one place ask for closer than the sound is long (R11)."""
    pts = track['points']
    clashes = []
    for name in world.get('cue_free', []):
        sid = next((i for i in ('mw_' + name, name) if i in assets), None)
        if sid is None:
            continue
        length = assets[sid]['duration_s'] / 0.98 + CUE_EXPIRY_S
        events = cue_events(world, track, name)
        for i, (t1, h1, n1) in enumerate(events):
            for t2, h2, n2 in events[i + 1:]:
                if t2 - t1 >= length:
                    break
                p1, p2 = pts[n1 - 1], pts[n2 - 1]
                if h1 == h2 or math.hypot(p1['x'] - p2['x'], p1['z'] - p2['z']) <= 2 * HAZARD_RANGE_M:
                    clashes.append((name, h1, h2, round(t2 - t1, 2), round(length, 2)))
    return clashes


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


def bed_peak_at(world, zone, sounds, assets, track, wind):
    """bed_peak (the layers and the emitters of the zone at their foot) with the layers lifted by the weather's wind (`lifted`), at the peak of a gust."""
    layers = {sid: g for sid, g in lifted(world, zone, wind).items() if sid in assets}
    energy = sum(10 ** (effective_db(sid, g, sounds, assets) / 10) for sid, g in layers.items())
    for sid, gain in emitter_zones(world, track).get(zone, []):
        if sid in assets and sounds[sid]['max_voices'] - (1 if sid in layers else 0) > 0:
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
    sets = {'press': ('structure_creak', 'press_thud'), 'piston': ('steam_vent',), 'steam': ('steam_vent',), 'flame': ('spark_zap', 'steam_vent'), 'arc': ('spark_zap',), 'hammer': ('metal_clank',), 'gust': ('gust_rise', 'gust_blow')}
    out = {}
    for h in filter(None, map(voice, track.get('timed_hazards', []))):
        if (h['kind'] == 'grate' and h.get('cue') in ('fog', 'drips', 'wind', 'heat')) or (h['kind'] == 'gate' and h.get('cue') == 'organ'):          # Stage Fog (C03-T10), Stone Drips (C03-T12) and the Organ Shutters (C03-T11) are silent
            continue           # Stage Fog (C03-T10) is silent (ambience.lua hazard_cues)
        if h['kind'] == 'swing':
            names = ('bell_toll',)
        elif h['kind'] == 'burst' or h.get('cue') == 'steam':           # a steam vent hisses the same as a burst and as a wet edge (a grate, Thunderforge, T04-T10)
            names = sets.get(h.get('cue') or 'steam', ())
        elif h['kind'] == 'sweep' and h.get('cue') == 'hammer':           # a Hammer Sweeper (Thunderforge, T04-T11) clanks twice (ambience.lua set_name)
            names = sets['hammer']
        elif (h['kind'] in ('press', 'sweep') or h.get('cue') in ('forge', 'gravel', 'rivets')):           # a scaffold sweep (I01-T11) and a forge grate (I01-T12, Iron Chorus) play the press cues (ambience.lua set_name)
            names = sets['press']
        elif h['kind'] == 'grate':
            names = ('grate_warm', 'grate_hiss')     # a hot grate (Iron Chorus, I01-T10): its own sizzle (ambience.lua set_name)
        else:
            names = sets['piston']
        names = set(names)
        kind = 'hammer' if h['kind'] == 'sweep' and h.get('cue') == 'hammer' else 'grate' if h['kind'] == 'grate' and h.get('cue') not in ('forge', 'gravel', 'rivets', 'steam') else 'flame' if h['kind'] == 'burst' and h.get('cue') == 'flame' else (h.get('cue') or 'steam') if h['kind'] == 'burst' or h.get('cue') == 'steam' else 'press' if (h['kind'] in ('press', 'sweep') or h.get('cue') in ('forge', 'gravel', 'rivets')) else 'piston'
        for stage in ((world or {}).get('cue_overrides', {}).get(kind) or {}).values():       # a profile may name its own sound for a stage of the cue set (ambience.lua)
            names.add(stage[0])
        out.setdefault(zone_of_node(track, h['node']), set()).update(names)
    return out


HAZARD_CUE_LEVELS = {'press': {'telegraph': ('structure_creak', .9), 'extended': ('press_thud', 1.2)}, 'piston': {'strike': ('steam_vent', 1.1)}, 'steam': {'telegraph': ('steam_vent', .45), 'strike': ('steam_vent', 1.2)},
                     'flame': {'telegraph': ('spark_zap', .4), 'strike': ('steam_vent', 1.05)}, 'arc': {'telegraph': ('spark_zap', .5), 'strike': ('spark_zap', 1.3)}, 'hammer': {'telegraph': ('metal_clank', 1), 'strike': ('metal_clank', .7)}, 'grate': {'telegraph': ('grate_warm', .8), 'strike': ('grate_hiss', 1.1)},
                     'gust': {'telegraph': ('gust_rise', 1), 'strike': ('gust_blow', 1)}}    # ambience.lua CUES


def cue_levels(world, track):
    """zone -> [(registered sound id, stage, level)] of every cue a hazard of the zone can play, with the profile's own sound and level where it names one (`cue_overrides`)."""
    out = {}
    bank_prefix = 'mw_' if world.get('bank') == 'metal_world_1' else ''
    for h in filter(None, map(voice, track.get('timed_hazards', []))):
        if (h['kind'] == 'grate' and h.get('cue') in ('fog', 'drips', 'wind', 'heat')) or (h['kind'] == 'gate' and h.get('cue') == 'organ'):          # Stage Fog (C03-T10), Stone Drips (C03-T12) and the Organ Shutters (C03-T11) are silent
            continue           # Stage Fog (C03-T10) is silent (ambience.lua hazard_cues)
        zone = zone_of_node(track, h['node'])
        if h['kind'] == 'swing':
            stages = {'swing': ('bell_toll', 1.0)}
            kind = 'swing'
        else:
            kind = 'hammer' if h['kind'] == 'sweep' and h.get('cue') == 'hammer' else 'grate' if h['kind'] == 'grate' and h.get('cue') not in ('forge', 'gravel', 'rivets', 'steam') else 'flame' if h['kind'] == 'burst' and h.get('cue') == 'flame' else (h.get('cue') or 'steam') if h['kind'] == 'burst' or h.get('cue') == 'steam' else 'press' if (h['kind'] in ('press', 'sweep') or h.get('cue') in ('forge', 'gravel', 'rivets')) else 'piston'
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
    cap = max(max(bed_peak(cap_world, z, sounds, assets, cap_track) or -99.0 for z in cap_world['zones']), CAP_REFERENCE_LUFS)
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
    room = AMBIENCE_VOICES - WEATHER_VOICES - ONE_SHOT_ROOM
    if worst > room:
        problems.append('R4 up to %d ambience voices at once leave no room for a one-shot and the weather (limit %d of %d: %d for the weather, %d for a one-shot)' % (worst, room, AMBIENCE_VOICES, WEATHER_VOICES, ONE_SHOT_ROOM))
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
    # R8 (S4-22): one crowd loop per zone. Two crowd recordings under each other all lap long are the "double permanent crowd loop": the second only makes the first louder and the arena a roar
    for z in world['zones']:
        loops = crowd_loops(world, track, z, sounds)
        if len(loops) > 1:
            problems.append('R8 zone %s has %d crowd loops at once (%s): one is the crowd, the others are the same crowd twice' % (z, len(loops), ', '.join(loops)))
    # R10 (S4-25)
    if world_name in SPECTRAL_CLEAN:
        for z, sid, margin in masked_layers(world, sounds, assets, SPECTRAL_CLEAN[world_name]):
            problems.append('R10 zone %s: layer %s is masked in every band that carries it, in the dry and in the track\'s own weather (%.1f dB under the rest of the zone): it holds a voice and adds nothing' % (z, sid, margin))
    # R12 and R13 (S4-26)
    if world_name in GUST_CLEAN:
        gusts = world.get('gusts') or {}
        listed = set(gusts.get('sounds', []))
        if gusts:
            under, duty = gust_stats(gusts)
            if gusts['floor'] > .5:
                problems.append('R12 gusts: the floor %.2f is more than half of the peak: the wind is a carpet with ripples' % gusts['floor'])
            if under > -3:
                problems.append('R12 gusts: the mean energy is only %.1f dB under the peak (at least 3 dB)' % under)
            if gusts['rise'] + gusts['hold'] + gusts['fall'] >= gusts['every'][0]:
                problems.append('R12 gusts: a gust (%.1f s) is not over when the next may start (%.1f s)' % (gusts['rise'] + gusts['hold'] + gusts['fall'], gusts['every'][0]))
        for z in world['zones']:
            for sid, g in targets(world, z).items():
                if 'wind' in sid and sid not in listed and sid in assets:
                    others = [effective_db(o, og, sounds, assets) for o, og in targets(world, z).items() if o != sid and o in assets]
                    rest = 10 * math.log10(sum(10 ** (db / 10) for db in others)) if others else -99.0
                    if effective_db(sid, g, sounds, assets) > rest - 6:
                        problems.append('R12 zone %s: the wind layer %s runs at one level (%.1f LUFS, %.1f under the rest of the zone) and is not a gust: a wind carpet' % (z, sid, effective_db(sid, g, sounds, assets), rest - effective_db(sid, g, sounds, assets)))
        storm = SPECTRAL_CLEAN.get(world_name, 0.0)
        for z in world['zones']:
            peak = bed_peak_at(world, z, sounds, assets, track, storm)
            if peak is not None and peak > cap + 0.05 - MODEL_MARGIN_DB:
                problems.append('R13 zone %s: the bed at the peak of a gust in the heaviest weather of the track (wind %.2f x lift %.2f) is %.1f LUFS, louder than the cap %.1f less the margin of the model (%.1f dB)' % (z, storm, world.get('wind_lift', 1), peak, cap, MODEL_MARGIN_DB))
    # R11 (S4-25)
    for name, a, b, gap, length in cue_clashes(world, track, assets):
        problems.append('R11 cue %s: hazards %s and %s ask for it %.2f s apart, the sound is %.2f s long: the second would be refused' % (name, a, b, gap, length))
    # R9 (S4-22): the crowd at the top of its swell (the profile's `crowd_reaction`: gain x the biggest event of the arena) stays under the engine loop by the same distance as an accent (R6)
    reaction = world.get('crowd_reaction')
    if reaction:
        peak = reaction_peak(world_name, world)
        for z in world['zones']:
            t = targets(world, z).get(reaction['sound'])
            if t is None or peak is None or reaction['sound'] not in assets:
                continue
            lifted = min(reaction.get('max', 2.0), t * (1 + reaction['gain'] * peak))
            eff = effective_db(reaction['sound'], lifted, sounds, assets)
            if eff > engine - ACCENT_UNDER_ENGINE_DB:
                problems.append('R9 zone %s: the crowd at the top of the swell is %.1f LUFS (gain %.2f): less than %.1f dB under the engine loop (%.1f)' % (z, eff, lifted, ACCENT_UNDER_ENGINE_DB, engine))
    # R14 to R16 (S4-27): the swell one-shots
    problems += swell_problems(world_name, world, track, sounds, assets)
    return problems


_VARIANT_LUFS = {}


def swell_variants(sid, sounds):
    """The integrated loudness of every variant file of a one-shot sound (ffmpeg ebur128): the registry's variants alternate, so a profile gain has to hold for the loudest and the quietest of them."""
    if sid not in _VARIANT_LUFS:
        files = sounds[sid].get('variants') or [sounds[sid]['asset']]
        _VARIANT_LUFS[sid] = [loudness(ROOT / f.lstrip('/'))[0] for f in files]
    return _VARIANT_LUFS[sid]


def event_zone(kind, track):
    """The art zone a swell is heard in, as the engine's AUDIO_CROWD lines say: the start in `pit` (the zone a kart is in before the first art zone: ambience.lua), the last lap and the flag in the FIRST art zone
    of the track (the start/finish line is where it begins: Iron Chorus and Razorline Riot `arena`, measured)."""
    return 'pit' if kind == 'go' else zone_order(track)[0]


def line_bed(world, track, sounds, assets, kind='finish'):
    """The bed (LUFS) of the zone the event is heard in, and the zone."""
    zone = event_zone(kind, track)
    total = bed(world, zone, sounds, assets)[0] if zone in world.get('zones', {}) else None
    return total, zone


def swell_level(sid, gain, sounds, lufs):
    return lufs + 20 * math.log10(sounds[sid]['gain'] * gain)


def swell_strength(world_name):
    """Sprint 3's finish swell of the track (vfx.json tracks.<id>.atmosphere.cheer.finish) against the strongest of the five: 1.0 for Iron Chorus, 0.73 for three, 0.64 for the Cathedral. 1.0 without a profile."""
    tracks = read_json(ROOT / 'game/content/foundation/vfx.json').get('tracks') or {}
    finish = lambda t: (((tracks.get(t) or {}).get('atmosphere') or {}).get('cheer') or {}).get('finish')
    values = [finish(t) for t in tracks if isinstance(finish(t), (int, float))]
    mine = finish(world_name)
    return mine / max(values) if isinstance(mine, (int, float)) and values else 1.0


def swell_design(world_name, world, track, sounds, assets):
    """The design of a world's swells as numbers: the engine loop (the ceiling, R14) and, for every event, the bed of the zone it is heard in (the floor, R15), the target level and the gain it may have. The top of a
    swell lies between its zone's bed (the cheer has to rise out of it) and the ceiling (it must not bury the engine), in the proportion of Sprint 3's own strength of the finish on this track (vfx.json
    `cheer.finish`: 1.1 on Iron Chorus, the strongest, 0.8 on three tracks, 0.7 in the Cathedral): the strongest arena reaches the ceiling, a smaller one stops short of it, a quieter zone starts lower. The start and the
    last lap stand SWELL_STEP_DB under the top of the finish per rank. The gain is the one at which the variants (they alternate) are on average at the target, capped so that the loudest stays under the ceiling.
    The profile's own gain, if it has one, is read against the same numbers."""
    engine = assets['engine_low']['lufs'] + 20 * math.log10(sounds['engine_low']['gain'])
    ceiling = engine - ACCENT_UNDER_ENGINE_DB
    strength = swell_strength(world_name)
    events = {}
    for rank, kind in enumerate(SWELL_ORDER):
        sid = SWELL_SOUNDS[kind]
        lufs = swell_variants(sid, sounds)
        bed_db, zone = line_bed(world, track, sounds, assets, kind)
        top = ceiling if bed_db is None else bed_db + max(0.0, ceiling - bed_db) * strength
        target = top - SWELL_STEP_DB * rank
        mean = sum(lufs) / len(lufs)
        by_mean = 10 ** ((target - mean) / 20) / sounds[sid]['gain']            # the gain at which the variants, on average, are at the target (they alternate: the owner chose to keep all of them)
        by_ceiling = 10 ** ((ceiling - max(lufs)) / 20) / sounds[sid]['gain']   # the most the loudest variant may have (R14)
        row = {'sound': sid, 'zone': zone, 'bed_db': None if bed_db is None else round(bed_db, 1), 'floor_db': None if bed_db is None else round(bed_db + SWELL_FLOOR_DB, 1), 'target_db': round(target, 1),
               'gain_for_target': round(min(by_mean, by_ceiling), 3), 'variants_lufs': [round(v, 1) for v in lufs]}
        gain = ((world.get('crowd_events') or {}).get(kind) or {}).get('gain')
        if isinstance(gain, (int, float)):
            row['gain'] = gain
            row['loud_db'] = round(swell_level(sid, gain, sounds, max(lufs)), 1)
            row['mean_db'] = round(swell_level(sid, gain, sounds, mean), 1)
            row['quiet_db'] = round(swell_level(sid, gain, sounds, min(lufs)), 1)
        events[kind] = row
    return {'engine_db': round(engine, 1), 'ceiling_db': round(ceiling, 1), 'strength': round(strength, 2), 'events': events}


def swell_problems(world_name, world, track, sounds, assets):
    """R14, R15 and R16 for a world's `crowd_events` (none without the key)."""
    events = world.get('crowd_events')
    if events is None:
        return []
    problems = []
    if not isinstance(events, dict) or not events or set(events) - set(SWELL_SOUNDS):
        return ['R16 crowd_events names events other than %s' % ', '.join(sorted(SWELL_SOUNDS))]
    design = swell_design(world_name, world, track, sounds, assets)
    for kind, row in design['events'].items():
        if kind not in events:
            continue
        sid = row['sound']
        d = sounds.get(sid)
        if not d or d.get('loop') or d.get('bank') != 'race' or d.get('category') != 'sfx' or d.get('max_voices') != 1:
            problems.append('R16 event %s: %s is not a one-shot of the race bank with one voice' % (kind, sid))
            continue
        if 'gain' not in row:
            problems.append('R16 event %s has no gain' % kind)
            continue
        if row['loud_db'] > design['ceiling_db'] + 0.05:
            problems.append('R14 event %s: the loudest variant is %.1f LUFS (gain %.2f): less than %.1f dB under the engine loop (%.1f)' % (kind, row['loud_db'], row['gain'], ACCENT_UNDER_ENGINE_DB, design['engine_db']))
        if row['floor_db'] is not None and row['mean_db'] < row['floor_db'] - 0.05:
            problems.append('R15 event %s: the variants are %.1f LUFS on average (gain %.2f): under the bed of the zone it is heard in, %s %.1f' % (kind, row['mean_db'], row['gain'], row['zone'], row['bed_db']))
    given = [k for k in SWELL_ORDER if k in events and 'mean_db' in design['events'][k]]
    for a, b in zip(given, given[1:]):
        if design['events'][a]['mean_db'] + 0.05 < design['events'][b]['mean_db']:
            problems.append('R16 the %s swell (%.1f LUFS) is quieter than the %s swell (%.1f): Sprint 3 has finish at least start at least last lap' % (a, design['events'][a]['mean_db'], b, design['events'][b]['mean_db']))
    return problems


def print_crowd(names):
    sounds = read_json(SOUNDS)
    assets = levels()
    for name in names:
        world = read_json(WORLDS / (name + '.json'))
        d = swell_design(name, world, track_of(name), sounds, assets)
        print('== %s   engine loop %.1f, ceiling %.1f (R14), Sprint 3 strength of the finish %.2f' % (name, d['engine_db'], d['ceiling_db'], d['strength']))
        for kind in SWELL_ORDER:
            row = d['events'][kind]
            have = ('profile gain %.2f -> %.1f LUFS loudest, %.1f mean, %.1f quietest' % (row['gain'], row['loud_db'], row['mean_db'], row['quiet_db'])) if 'gain' in row else 'no gain in the profile'
            print('   %-9s %-22s in %-9s bed %.1f (floor, R15) target %.1f LUFS -> gain %.3f for the variants on average (%s LUFS)   %s' % (kind, row['sound'], row['zone'], row['bed_db'], row['target_db'], row['gain_for_target'], ', '.join('%.1f' % v for v in row['variants_lufs']), have))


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
def configs(mode, track, weather=None, extra=None):
    sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
    import baseline
    merged = dict(baseline.COMMON)
    merged.update({'racing.audio_state': '1', 'racing.audio_debug': '1', 'racing.track': track, 'racing.devtools_perf': '0'})
    if weather:       # S4-25: the real weather of the track (the probes are dry unless they ask): a preset of race_options.lua (light_rain, heavy_rain, snow, ...)
        merged.update({'racing.weather': 'on', 'racing.weather_log': '1'})
        if weather.startswith('state='):       # S4-26: a weather STATE of the track's ladder (race_options.lua racing.weather_state): the Cathedral's ladder stops at `rain`, its presets do not reach it (`heavy_rain` fell back to a cloudy day)
            merged['racing.weather_state'] = weather[len('state='):]
        else:
            merged['racing.weather_preset'] = weather
    for item in extra or []:         # S4-27: any other engine config of the run, KEY=VALUE (e.g. racing.audio_crowd=0: the same build with the crowd's answer left out, the `before` of a before/after pair)
        key, _, value = item.partition('=')
        merged[key] = value
    if mode in ('lap', 'bed'):       # one moving kart (the field is parked by the lap fixture), one flying lap, the process ends itself at LAP_PROBE_PASS
        merged.update({'racing.autoplay': '0', 'racing.lap_probe': 'normal', 'racing.lap_probe_laps': '2'})
        if mode == 'bed':   # only the world's ambience is audible (session.lua, racing.audio_bed_only): the recording IS the bed
            merged['racing.audio_bed_only'] = '1'
    elif mode in ('race', 'racebed', 'racemusic'):    # S4-22: the project's own full race (the one `./tools/defold audio-smoke` plays): twelve karts, the AI drives the player, three laps from the start to the flag
        merged.update({'racing.autoplay': '1', 'racing.smoke': '1', 'racing.audio_probe': 'race', 'racing.preferences': 'audio_probe', 'physics.max_fixed_timesteps': '8', 'engine.max_time_step': '0.2'})
        if mode == 'racebed':       # only the ambience is audible: the crowd alone over a whole race (the pass and the flag included)
            merged['racing.audio_bed_only'] = '1'
        if mode == 'racemusic':     # the race with its soundtrack (racing.test_music=1: the music starts with the race, volume 0.8 as the game's own probe plays it): the crowd against the music
            merged['racing.test_music'] = '1'
    elif mode in ('music', 'musicfield'):    # S4-28: the app's own soundtrack coordinator through a whole race (game/app/music_probe.lua prints MUSIC_PROBE_CUE / MUSIC_RESPONSE; session.lua prints MUSIC_STATE with racing.audio_state=1)
        merged.update({'racing.autoplay': '0', 'racing.preferences': 'audio_probe', 'physics.max_fixed_timesteps': '8', 'engine.max_time_step': '0.2', 'racing.audio_probe': 'music', 'racing.test_music': '2', 'racing.music_probe': '1'})
        if mode == 'music':          # the baseline's AB-09: ONE moving kart (the field is parked by the lap fixture), two laps
            merged.update({'racing.lap_probe': 'normal', 'racing.lap_probe_laps': '2'})
        else:                        # the twelve-kart field, the AI drives the player, `racing.foundation_laps` laps: duels, passes, the last lap, the flag
            merged.update({'racing.autoplay': '1', 'racing.foundation_laps': '2'})
    elif mode == 'group':    # S4-33: the mixer groups' protocol (game/main/group_probe.lua): every voice of the game at gain 0 (racing.audio_solo=none), the probe plays one reference sound per group and moves the sliders
        merged.update({'racing.autoplay': '1', 'racing.audio_probe': 'fixture', 'racing.group_probe': '1', 'racing.audio_solo': 'none', 'racing.music_enabled': '0', 'racing.preferences': 'audio_probe', 'physics.max_fixed_timesteps': '8', 'engine.max_time_step': '0.2'})
    elif mode == 'access':   # S4-35: the player's audio options in the real engine (game/main/access_probe.lua): every voice of the game at gain 0, the probe plays its own through the real service
        merged.update({'racing.autoplay': '1', 'racing.audio_probe': 'fixture', 'racing.access_probe': '1', 'racing.audio_solo': 'none', 'racing.music_enabled': '0', 'racing.preferences': 'audio_probe', 'physics.max_fixed_timesteps': '8', 'engine.max_time_step': '0.2'})
    elif mode in ('stress', 'show'):      # S4-34: the worst moments of the mix: `stress` = the baseline's AB-11 (twelve drivers scripted around the player: grid, streams, weave, burst, game/main/field_probe.lua), `show` = AB-07 (36 s of injected drift,
        # landing, collision, remix and route events, the pause and the UI cues, game/main/audio_probe.lua), both with the real soundtrack coordinator: what the mix does when everything happens at once
        merged.update({'racing.autoplay': '1', 'racing.audio_probe': 'fixture', 'racing.test_music': '2', 'racing.preferences': 'audio_probe', 'physics.max_fixed_timesteps': '8', 'engine.max_time_step': '0.2'})
        if mode == 'stress':
            merged['racing.field_probe'] = 'stress'
    elif mode == 'pit':      # S4-34: a human pit stop with the crew and the real soundtrack coordinator (the baseline's AB-10: the qa fixture `pitstop`, game/app/pit_audio_probe.lua)
        merged.update({'racing.autoplay': '0', 'racing.preferences': 'audio_probe', 'physics.max_fixed_timesteps': '8', 'engine.max_time_step': '0.2', 'racing.audio_probe': 'pit', 'racing.test_music': '2', 'racing.music_probe': '1',
                       'racing.pit_audio_probe': '1', 'racing.qa_scenario': 'pitstop', 'racing.cap_request': '1'})
    elif mode == 'restart':  # S4-22: the race is paused and restarted from the pause menu three times (the shell's `retry`, the path the menu takes), game/main/voice_probe.lua mode `restart`
        merged.update({'racing.autoplay': '1', 'racing.audio_probe': 'fixture', 'racing.voice_probe': 'restart', 'racing.preferences': 'audio_probe', 'physics.max_fixed_timesteps': '8', 'engine.max_time_step': '0.2'})
    else:                   # twelve AI karts racing from the standing start: the dense field
        merged.update(baseline.BENCH)
        merged.update({'racing.benchmark_warmup': '5', 'racing.benchmark_seconds': '130'})
    return [k + '=' + v for k, v in merged.items()], baseline


def capture(track, mode, out, weather=None, extra=None, tail=10.0, route=None, display='nested'):
    import time
    sys.path.insert(0, str(ROOT / 'tools'))
    from dev_lib.common import Engine, ensure_private_netns
    ensure_private_netns([sys.executable, *sys.argv])
    cfg, baseline = configs(mode, track, weather, extra)
    state = baseline.machine_state()
    if display == 'nested' and not state['ok']:
        print('BLOCKED: the screen is locked or off (%s): a nested game window runs at 1 fps' % state)
        return 2
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    recording = folder / 'output.wav'
    conf = folder / 'alsoft.conf'
    conf.write_text('[general]\ndrivers=wave\n[wave]\nfile=%s\n' % recording)
    env = {'VK_DRIVER_FILES': baseline.RADEON_ICD, 'VK_ICD_FILENAMES': baseline.RADEON_ICD, 'RIFF_NO_DIALOG': '1', 'LP_NUM_THREADS': '2', 'ALSOFT_DRIVERS': 'wave', 'ALSOFT_CONF': str(conf)}
    guard = None
    if route:        # (S4-38) the REAL signal route: OpenAL Soft's pulse or pipewire backend -> PipeWire -> the isolated sink (tools/audio_pipeline/route.py); the recording is that sink's monitor
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import route as route_mod
        guard = route_mod.IsolatedSink()
        guard.__enter__()
        conf.unlink()
        env.pop('ALSOFT_CONF')
        env['ALSOFT_DRIVERS'] = route
        env['PULSE_SINK' if route == 'pulse' else 'PIPEWIRE_NODE'] = route_mod.SINK
        recorder = route_mod.record_monitor(0, recording)
        time.sleep(0.5)
    t0 = time.time()
    done = {'music': 'MUSIC_RESPONSE mode=results', 'musicfield': 'MUSIC_RESPONSE mode=results', 'lap': 'LAP_PROBE_PASS', 'bed': 'LAP_PROBE_PASS', 'race': 'RUNTIME_SMOKE_PASS', 'racebed': 'RUNTIME_SMOKE_PASS', 'racemusic': 'RUNTIME_SMOKE_PASS', 'restart': 'AUDIO_FIXTURE_PASS voice_probe_restart', 'group': 'AUDIO_FIXTURE_PASS group_probe', 'pit': 'AUDIO_PIT_NATIVE_PASS', 'stress': 'FIELD_PROBE_PASS', 'show': 'AUDIO_FIXTURE_PASS', 'access': 'AUDIO_FIXTURE_PASS access_probe'}.get(mode, 'RENDER_BENCHMARK')
    stream_info = None
    try:
        with Engine(folder, configs=cfg, size=baseline.SIZE, env=env, engine_bin=baseline.ENGINE_BIN, display=display) as engine:
            deadline = time.monotonic() + 600
            seen_at = None
            while engine.proc.poll() is None and time.monotonic() < deadline:
                if mode in ('music', 'musicfield') and 'MUSIC_RESPONSE mode=results' in engine.log():      # the probe's own end marker needs the RESULTS screen, which the build does not reach (12-performance.md F-02): stop 10 s after
                    seen_at = seen_at or time.monotonic()
                    if time.monotonic() - seen_at >= tail:
                        break
                if route and stream_info is None:          # (S4-38) the engine's own stream, as PipeWire sees it, once: where it plays, at what rate, with what latency, muted or not
                    stream_info = route_mod.engine_stream()
                    if stream_info:
                        stream_info['sink'] = route_mod.sink_state()
                time.sleep(.5)
            t_end = time.time()
            code = engine.proc.poll()
            log = engine.log()
    finally:
        if route:
            time.sleep(0.8)
            recorder.terminate()
            recorder.wait(timeout=15)
            guard.__exit__(None, None, None)
    (folder / 'engine.log').write_text(log)
    (folder / 'capture.json').write_text(json.dumps({'track': track, 'mode': mode, 'weather': weather, 'extra': extra or [], 'started': t0, 'ended': t_end, 'exit': code, 'finished': done in log, 'configs': cfg, **({'route': {'backend': route, 'sink': route_mod.SINK, 'stream': stream_info, 'guard': guard.guard}} if route else {})}, indent=1))
    print('capture %s %s: exit %s, %.0f s, %s' % (track, mode, code, t_end - t0, 'complete' if done in log else 'NOT COMPLETE (%s missing)' % done))
    return 0 if (code == 0 or mode in ('music', 'musicfield')) and done in log else 1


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


def parse_cheer(log):
    """S4-22: the AUDIO_CHEER lines (wall clock, race time, swell, phase) of the dev recorder: one row every time the swell moved by 0.01."""
    rows = []
    for line in log.splitlines():
        m = re.search(r'AUDIO_CHEER (\d+\.\d+),(\d+\.\d+),(\d+\.\d+),(\S+)$', line)
        if m:
            rows.append({'epoch': float(m[1]), 'race': float(m[2]), 'value': float(m[3]), 'phase': m[4]})
    return rows


def race_edges(log, laps_total=None):
    """S4-22: the wall-clock times of the race's own events, from the RR_EV lines of the dev log: the start (phase racing), the first human kart's last-lap start (its lap `laps_total - 1` is done) and the flag (its lap
    `laps_total` is done). The swell's events are named by these, not guessed from the height of a peak."""
    edges = {}
    events = []
    for m in re.finditer(r'RR_EV (\{.*\})\s*$', log, re.M):
        try:
            events.append(json.loads(m[1]))
        except ValueError:
            continue
    if laps_total is None:                        # the race says how many laps it has (a lap probe runs two)
        laps_total = next((ev['laps_total'] for ev in events if isinstance(ev.get('laps_total'), int)), 3)
    for ev in events:
        if ev.get('event') == 'phase' and ev.get('phase') == 'racing':
            edges.setdefault('go', ev['w'])
        elif ev.get('event') == 'lap' and ev.get('driver_id') == 1:
            if ev.get('lap') == laps_total - 1:
                edges.setdefault('final_lap', ev['w'])
            elif ev.get('lap') == laps_total:
                edges.setdefault('finish', ev['w'])
    return edges


def swell_events(rows, edges=None, min_peak=.12, prominence=.1, merge_s=2.0, tolerance_s=1.5):
    """The events of the arena's swell, found as peaks of its trace (a swell is smooth: it rises at 6 per second and falls with a time constant of two seconds). The kind is the race event (`edges`, wall-clock times from
    race_edges) the rise began at (within `tolerance_s`); a peak that began at no edge is a pass."""
    edges = edges or {}
    peaks = []
    for i, r in enumerate(rows):
        left = rows[i - 1]['value'] if i else 0.0
        right = rows[i + 1]['value'] if i + 1 < len(rows) else 0.0
        if r['value'] >= min_peak and r['value'] >= left and r['value'] > right:
            before = [q['value'] for q in rows[max(0, i - 80):i]] or [0.0]
            if r['value'] - min(before) >= prominence:
                peaks.append(i)
    merged = []
    for i in peaks:
        if merged and rows[i]['epoch'] - rows[merged[-1]]['epoch'] < merge_s:
            if rows[i]['value'] > rows[merged[-1]]['value']:
                merged[-1] = i
        else:
            merged.append(i)
    events = []
    for i in merged:
        r = rows[i]
        j = i                                    # back along the rise: the recorder writes a row every 0.05 s while the swell moves, so a gap of more than 0.2 s is where the rise began
        while j > 0 and rows[j - 1]['value'] < rows[j]['value'] and rows[j]['epoch'] - rows[j - 1]['epoch'] < .2:
            j -= 1
        start = rows[j]['epoch']
        near = [(abs(start - t), kind) for kind, t in edges.items() if abs(start - t) <= tolerance_s]
        events.append({'kind': min(near)[1] if near else 'pass', 'epoch': r['epoch'], 'start_epoch': start, 'peak': r['value'], 'race': r['race']})
    return events


def swell_duty(rows):
    """How long the arena's swell is up: the share of the race (by the trace's own clock) over 0.05, 0.15 and 0.5, and the longest stretch over 0.15 (a roar that never ends would be most of the race)."""
    if len(rows) < 2:
        return {}
    total = rows[-1]['epoch'] - rows[0]['epoch']
    out = {'seconds': round(total, 1)}
    for level in (.05, .15, .5):
        up = sum(b['epoch'] - a['epoch'] for a, b in zip(rows, rows[1:]) if a['value'] > level)
        out['share_over_%.2f' % level] = round(up / total, 3)
    longest = run = 0.0
    for a, b in zip(rows, rows[1:]):
        run = run + (b['epoch'] - a['epoch']) if a['value'] > .15 else 0.0
        longest = max(longest, run)
    out['longest_over_0.15_s'] = round(longest, 1)
    return out


def reaction_report(log, wav, x, rate, t_rec0):
    """S4-22: what the recorded mix does at every event of the swell: loudness (EBU R128, 3 s windows) before and after, the rise per octave band, the crowd layer's own gain, the zone."""
    import numpy as np
    rows = parse_cheer(log)
    beds = parse_beds(log)
    events = swell_events(rows, race_edges(log))
    report = {'rows': len(rows), 'duty': swell_duty(rows), 'events': []}
    for e in events:
        t0 = e['start_epoch'] - t_rec0
        before_win, after_win = (t0 - 3.0, 2.5), (t0 + 0.2, 3.0)
        before = window_stats(x, rate, *before_win)
        after = window_stats(x, rate, *after_win)
        lb, _ = window_loudness(wav, *before_win)
        la, tp = window_loudness(wav, *after_win)
        near = min(beds, key=lambda b: abs(b['epoch'] - e['epoch'])) if beds else None
        gains = [(b['epoch'], b['layers'].get('crowd_stage', b['layers'].get('mw_crowd_stage', (0, 0, False)))[1]) for b in beds if abs(b['epoch'] - e['epoch']) <= 6]
        entry = {'kind': e['kind'], 'race_s': round(e['race'], 1), 'peak': round(e['peak'], 3), 'zone': near['zone'] if near else None,
                 'lufs_before': lb, 'lufs_after': la, 'lufs_rise': round(la - lb, 1) if la is not None and lb is not None else None,
                 'crowd_gain_max': round(max([g for _, g in gains] or [0]), 3), 'crowd_gain_min': round(min([g for _, g in gains] or [0]), 3)}
        if before and after:
            entry['band_rise_db'] = [round(a - b, 1) for a, b in zip(after['bands_db'], before['bands_db'])]
            entry['bands_after_db'] = after['bands_db']
        report['events'].append(entry)
    by = {}
    for e in report['events']:
        by.setdefault(e['kind'], []).append(e)
    report['by_kind'] = {k: {'events': len(v), 'median_peak': round(float(np.median([e['peak'] for e in v])), 3),
                             'median_lufs_rise': round(float(np.median([e['lufs_rise'] for e in v if e['lufs_rise'] is not None] or [0])), 1),
                             'median_band_rise_db': [round(float(np.median([e['band_rise_db'][i] for e in v if 'band_rise_db' in e] or [0])), 1) for i in range(len(BANDS_HZ))]} for k, v in by.items()}
    return report


def masking(bed, mix):
    """S4-22: for every event kind the swell raised in both runs, how far under the whole mix the crowd (the bed-only run) is in each octave band over the three seconds after the event, and the biggest value over
    the bands the engine and the effects live in (125 to 1000 Hz). Both runs are the same lap (seed 731); the events are matched by kind and by their order."""
    out = {}
    for kind in sorted({e['kind'] for e in bed['events']} & {e['kind'] for e in mix['events']}):
        a = [e for e in bed['events'] if e['kind'] == kind and 'bands_after_db' in e]
        b = [e for e in mix['events'] if e['kind'] == kind and 'bands_after_db' in e]
        rows = [[round(x - y, 1) for x, y in zip(p['bands_after_db'], q['bands_after_db'])] for p, q in zip(a, b)]
        if rows:
            i0, i1 = BANDS_HZ.index(125), BANDS_HZ.index(1000)
            out[kind] = {'events': len(rows), 'bed_minus_mix_db': [round(sum(r[i] for r in rows) / len(rows), 1) for i in range(len(BANDS_HZ))], 'worst_125_1000_db': max(max(r[i0:i1 + 1]) for r in rows)}
    return out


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
        e['true_peak_max'] = max([t for t in e['true_peak'] if t is not None] or [None])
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
    if 'AUDIO_CHEER' in log:
        report['reactions'] = reaction_report(log, wav, x, rate, t_rec0)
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
    w = sub.add_parser('crowd')
    w.add_argument('worlds', nargs='*', default=['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'])
    cap = sub.add_parser('capture')
    cap.add_argument('--track', required=True)
    cap.add_argument('--mode', choices=['lap', 'bed', 'field', 'race', 'racebed', 'racemusic', 'restart', 'music', 'musicfield', 'group', 'pit', 'stress', 'show', 'access'], required=True)
    cap.add_argument('--out', required=True)
    cap.add_argument('--set', action='append', default=[], metavar='KEY=VALUE', help='another engine config of the run (repeatable), e.g. racing.audio_crowd=0')
    cap.add_argument('--tail', type=float, default=10.0, help='music modes: seconds to record after the results music has started (the S4-31 presentation scripts run longer than the default 10)')
    cap.add_argument('--route', choices=['pulse', 'pipewire'], default=None, help='(S4-38) play through the REAL route into the isolated virtual sink instead of OpenAL\'s wave file driver: OpenAL Soft backend -> PipeWire -> sink s438_test, recorded from its monitor')
    cap.add_argument('--display', choices=['nested', 'existing'], default='nested', help='existing: use the DISPLAY of the caller (e.g. gamescope --backend headless), not a nested Xwayland')
    cap.add_argument('--weather', default=None, help='a weather preset of race_options.lua (light_rain, heavy_rain, snow, ...): the run is no longer dry')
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
    if args.cmd == 'crowd':
        print_crowd(args.worlds)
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
        return capture(args.track, args.mode, args.out, args.weather, args.set, args.tail, args.route, args.display)
    print(json.dumps(analyze(args.folder, args.world), indent=1, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
