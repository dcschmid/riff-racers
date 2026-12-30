#!/usr/bin/env python3
"""SOUND-01: the five race songs the owner chose on the listening page (2026-12-23), cut from the raw takes into seamless loops, and the final-lap piece of each song.

  race_songs.py measure     the beat grid of the raw takes (tempo by least squares over all beats, where the beat lies inside the grid)
  race_songs.py build       write the masters (assets/audio/source/gaf/*_s1.wav, git-ignored like all masters), music.json, the licence register and docs/engineering/sound-01/race-songs.json
                            afterwards: ./tools/audio music-process, tools/audio_pipeline/final_lap_plan.py plan --write, ./tools/audio generate

How a loop is cut: the takes keep their tempo to 0.1 ms per beat, so a loop is a whole number of bars. The seam (end -> start) is a place whose neighbours are alike in the song itself: what follows the start
is like what follows the end, or the same two parts follow each other elsewhere in the song. The cut lies just before the beat, and the last CROSS_S before the end fade into the music that led up to the start.
Razorline was made at 180 beats per minute; it is resampled to the 176 of the track data (2.2 % slower, 0.4 semitones lower), so that lights and spectators keep its time and no track value has to change.

The final-lap piece is the strongest part of the SAME song: same tempo, same key, a little louder (final_lap_plan.py sets the step). Loop and piece begin on the same beat of the bar, so the switch and the way
back are on bar lines known from the cut, not from an estimate. No new take, nothing the owner has not heard.
"""
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

ROOT = Path(__file__).resolve().parents[2]
RATE = 44100
CROSS_S = .06
LEAD_S = .012              # the cut lies this much before the attack of the beat
TARGET_LUFS = -18.0        # as loud as the songs before (-18.0 to -19.1)
FINAL_TARGET_LUFS = -16.5
PEAK_DB = -2.6             # music.json allows -2 dB true peak after the encoder
FINAL_S = 88.0             # length of a final-lap piece: a lap takes 60 to 100 s; if the piece ends first, the player goes back to the loop of the same song
LEDGER = 'docs/engineering/sound-01/race-songs.json'
CHOICE = 'owner listening 2026-12-23 (listening page SOUND-01)'
# take: the raw file of game-audio-forge; bpm: measured; data_bpm: the track data; start, bars: the loop (bars from the start of the take)
SONGS = {
    'iron_chorus': dict(master='w01_01_iron_chorus', title='Iron Chorus', bpm=148.0, data_bpm=148, start=4, bars=96),
    'razorline_riot': dict(master='w01_02_razorline_riot', title='Razorline Riot', bpm=180.0, data_bpm=176, start=4, bars=120),
    'cathedral_of_ash': dict(master='w01_03_into_the_cathedral', title='Cathedral Circuit', bpm=148.0, data_bpm=148, start=11, bars=92),
    'machine_reign': dict(master='w01_04_thunderforge', title='Thunderforge', bpm=120.0, data_bpm=120, start=20, bars=64),
    'frostfire_run': dict(master='w01_05_frostfire_run', title='Frostfire Run', bpm=140.0, data_bpm=140, start=4, bars=88),
}


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def takes():
    return {t['track']: t for t in json.loads((ROOT / LEDGER).read_text())['takes']}


def beat_offset(x, rate, bpm):
    """Where the beat lies inside a grid that starts at 0 (seconds), for the whole song and for four parts of it: the onset envelope folded with the beat."""
    hop = rate // 1000
    y = sosfilt(butter(2, [1500, 9000], 'band', fs=rate, output='sos'), x.mean(1)) ** 2
    level = np.log10(np.convolve(y, np.ones(2 * hop) / (2 * hop), 'same')[::hop] + 1e-7)
    onset = np.maximum(0, np.diff(level, prepend=level[0])); fs = rate / hop; beat = 60 / bpm * fs; bins = 400

    def fold(a, b):
        k = np.arange(a, b); hist = np.bincount(np.minimum((k % beat / beat * bins).astype(int), bins - 1), onset[a:b], bins)
        hist = np.convolve(np.r_[hist[-6:], hist, hist[:6]], np.hanning(13), 'valid'); p = int(np.argmax(hist))
        return (p - bins if p > bins * .7 else p) / bins * 60 / bpm
    n = len(onset); return fold(0, n), [fold(int(n * i / 5), int(n * (i + 1) / 5)) for i in range(4)]


def cut(x, a, n, rate, cross):
    """n samples from a; the end fades (equal power) into what leads up to the start, so the loop goes on without a step."""
    out = x[a:a + n].copy(); c = min(int(cross * rate), a)
    if c:
        w = np.linspace(0, np.pi / 2, c)[:, None]; out[-c:] = out[-c:] * np.cos(w) + x[a - c:a] * np.sin(w)
    return out


def strongest(y, zero, bar):
    """First bar (every fourth) and number of bars of the loudest FINAL_S seconds that also begin loud and do not run into the ending of the take."""
    import kweight
    power = kweight.power(y, RATE); n = int((len(y) - zero) / bar); level = np.array([kweight.lufs(power[int(zero + i * bar):int(zero + (i + 1) * bar)]) for i in range(n)])
    last = max(i for i in range(n) if level[i] > np.median(level) - 4) + 1; bars = math.floor(FINAL_S * RATE / bar); mean = lambda a, b: 10 * np.log10(np.mean(10 ** (level[a:b] / 10)))
    options = [a for a in range(0, last - bars + 1, 4) if mean(a, a + 4) >= np.median(level) - 1] or [max(0, last - bars)]
    return max(options, key=lambda a: mean(a, a + bars)), bars


def loudness(path):
    import music_measure
    return music_measure.loudness(path)


def oversampled_peak(x): return 20 * math.log10(float(np.max(np.abs(resample_poly(x, 4, 1, axis=0)))) + 1e-12)


def write_master(name, x, target):
    path = ROOT / 'assets/audio/source/gaf' / (name + '_s1.wav')
    x = x * min(1.0, .985 / float(np.max(np.abs(x)))); sf.write(path, x, RATE, subtype='PCM_16')
    lufs = loudness(path)['integrated_lufs']; y, _ = sf.read(path, always_2d=True)
    gain = round(min(target - lufs, PEAK_DB - oversampled_peak(y)), 2)
    return path, len(y), gain, lufs


def build():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    ledger = json.loads((ROOT / LEDGER).read_text()); by_track = takes()
    music_path, registry_path = ROOT / 'game/content/audio/music.json', ROOT / 'assets/licenses/registry.json'
    music, registry = json.loads(music_path.read_text()), json.loads(registry_path.read_text()); ledger['songs'] = {}
    for track, s in SONGS.items():
        take = by_track[track]; raw = Path(take['wav']).expanduser(); assert digest(raw) == take['sha256'], raw
        x, rate = sf.read(raw, always_2d=True); offset, parts = beat_offset(x, rate, s['bpm']); assert max(parts) - min(parts) < .004, (track, parts)
        speed = s['bpm'] / s['data_bpm']                                            # > 1: the song is made slower
        up, down = ratio(RATE * s['bpm'], rate * s['data_bpm'])
        y = resample_poly(x, up, down, axis=0); bar = 4 * 60 / s['data_bpm'] * RATE; zero = (offset - LEAD_S) * speed * RATE
        a, n = round(zero + s['start'] * bar), round(s['bars'] * bar); whole = cut(y, a, n, RATE, CROSS_S)
        first, bars = strongest(y, zero, bar); fa, fn = round(zero + first * bar), round(bars * bar); final = y[fa:fa + fn].copy(); f = int(.01 * RATE); final[:f] *= np.linspace(0, 1, f)[:, None]; tail = RATE; final[-tail:] *= np.cos(np.linspace(0, np.pi / 2, tail))[:, None]
        row = dict(beat_offset_ms=round(offset * 1000, 1), beat_offset_parts_ms=[round(v * 1000, 1) for v in parts], loop_bars=s['bars'], start_bar=s['start'], final_first_bar=first, final_bars=bars, bar_s=round(bar / RATE, 6)); ledger['songs'][track] = row
        for kind, data, target in (('race', whole, TARGET_LUFS), ('final', final, FINAL_TARGET_LUFS)):
            key = s['master'] if kind == 'race' else s['master'] + '_final_lap'
            path, frames, gain, lufs = write_master(key, data, target); duration = frames / RATE; rel = str(path.relative_to(ROOT)); title = s['title'] + (' — Main Race Theme' if kind == 'race' else ' — Final Lap (the strongest part of the race theme)')
            old = music['masters'].get(s['master'], {}); row[kind] = dict(source=rel, seconds=round(duration, 3), lufs=lufs, gain_db=gain)
            music['masters'][key] = dict(title=title, world='metal', track=track, subgenre=old.get('subgenre', 'Metal'), source=rel, sha256=digest(path), duration=duration, review_status='reviewed',
                                         review_note=CHOICE + (': "%s"' % take['choice'] if kind == 'race' else ': cut from the chosen race theme; the switch to it was approved in the listening set sound-01-listening-2'), processing=dict(gain_db=gain))
            asset = '/assets/audio/processed/music/gaf/%s.ogg' % key
            pack = dict(id='generated-' + key, name=title, creator='BrimFrame', website='https://github.com/dcschmid/game-audio-forge', url='https://huggingface.co/ACE-Step/Ace-Step1.5', download='Local GAF production, 2026-12-23',
                        license='LicenseRef-Project-Generated', license_file='docs/audio-production/licenses/GENERATED_OUTPUTS.md', backend_license_file='docs/audio-production/licenses/ace-step-MIT.txt', source=rel, sha256=digest(path),
                        original_filename=raw.name, modifications='whole-bar loop with an equal-power seam' if kind == 'race' else 'part of the same take, faded out', origin='project_generated', generator='ACE-Step-1.5', provenance=LEDGER,
                        seed=take['seed'], prompt=take['caption'])
            if speed != 1: pack['modifications'] += '; resampled from %g to %g beats per minute' % (s['bpm'], s['data_bpm'])
            at = next((i for i, p in enumerate(registry['packs']) if p['id'] == pack['id']), None)
            if at is None: registry['packs'].append(pack)
            else: registry['packs'][at] = pack
            if kind == 'race':
                for cue in ('continuous', 'main', 'preview'):
                    music['cues'][track + '_' + cue].update(asset=asset, master=key, region=[0, duration], notes='Chosen by the owner after listening (SOUND-01, 2026-12-23)')
            else:
                music['cues'][track + '_final_lap'] = dict(master=key, bank='music_%s_final_lap' % track, asset=asset, region=[0, duration], loop=False, fade=0, overlap=0,
                                                           notes='SOUND-01: the strongest part of the race theme; not looping: the player leaves it at final_lap_leave and returns to the main cue')
                entry = music['tracks'][track]; entry.update(final_lap=track + '_final_lap', transition_markers=[], notes='SOUND-01: race theme chosen by the owner; the final lap is the strongest part of the same song, entered on a beat')
                for k in ('final_lap_entry', 'final_lap_trim_db', 'final_lap_return', 'final_lap_leave'): entry.pop(k, None)      # belong to the files before: final_lap_plan.py plan --write measures them again
        print(track, json.dumps(row))
    # the pieces that belonged to the songs before: their tempo and key do not fit any more
    used = {c['master'] for c in music['cues'].values()}
    gone = [c for c, v in music['cues'].items() if v['master'].endswith(('_final_lap_v1', '_final_lap_v2'))]
    for c in gone: del music['cues'][c]
    used = {c['master'] for c in music['cues'].values()}; dead = [m for m in music['masters'] if '_final_lap_v' in m and m not in used]
    for m in dead: del music['masters'][m]
    registry['packs'] = [p for p in registry['packs'] if p['id'] not in {'generated-' + m for m in dead}]
    music_path.write_text(json.dumps(music, indent=2, ensure_ascii=False) + '\n'); registry_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + '\n')
    (ROOT / LEDGER).write_text(json.dumps(ledger, indent=1, ensure_ascii=False) + '\n'); print('removed cues', gone, 'masters', dead)


def ratio(a, b):
    a, b = int(a), int(b); g = math.gcd(a, b); return a // g, b // g


def measure():
    for track, s in SONGS.items():
        x, rate = sf.read(Path(takes()[track]['wav']).expanduser(), always_2d=True); print(track, [round(v * 1000, 1) if not isinstance(v, list) else [round(q * 1000, 1) for q in v] for v in beat_offset(x, rate, s['bpm'])])


if __name__ == '__main__':
    {'measure': measure, 'build': build}[sys.argv[1] if len(sys.argv) > 1 else 'measure']()
