"""S4-16 follow-up (the owner's word: "ein Kerb-Klang ... mach das bitte"): the rolling sound of the kerb.

Until now the kerb ribbon rolled like the arena floor (`surface_offroad`, a mechanical rattle). The kerb is its own ground class now (game/core/audio/ground.lua), so it needs its own loop.

Free sources first (owner policy). What the project and Freesound's CC0 filter offer, measured here before anything was built (build/audio-evidence-s416-kerb has the numbers in the ledger):

  62652  "rumble strip exit 41.wav" (bsumusictech, CC0): a car on a highway rumble strip, 16.6 s. Steady between 8.8 s and 11.4 s (+-0.4 dB), a ~97 Hz pulse train with harmonics up to
         ~500 Hz. Used as the BODY of the loop. On its own it is a cabin drone (97 Hz carries ~all the energy), which small speakers do not reproduce, so it is not used alone.
  176215 (sengjinn) a pass-by over rumble strips: broadband road noise, no pulse structure, level moves 10 dB in a second: not steady enough for a loop. Not used.
  104634 (cognito perceptu) a sedan over rumble strips: 20-80 Hz carries all the energy, the uploader's own comment says the rumbles distort. Not used.

The TICKS are the bump of the strip itself: a grain of the Kenney Impact Sounds pack the project already holds (CC0, L32), cut to one period and repeated. The period is chosen so that a whole
number of them fits the loop (1.04 s = 45 ticks, 43.3 Hz) and the loop seam is seamless. This sequencing is mine, not a recording; the doc says so.

Everything is rendered by the project's own recipe renderer (tools/audio_pipeline/dsp.py, unchanged), so `./tools/audio process` reproduces the loop bit for bit.

    kerb_sound.py build   [--store DIR]   render the candidates, measure them, write the ledger docs/engineering/audio-sprint-4/kerb-candidates.json and the listening set
    kerb_sound.py verify  [--store DIR]   re-render and compare with the ledger (hashes) and with the wired loop
    kerb_sound.py apply                   wire the chosen candidate: source copy check, registry pack, recipe, sound entry, surfaces entry (then `./tools/audio process --only surface_kerb` and `generate`)

Candidates only until the owner has heard them: `listening` stays `pending`, nothing here claims a verdict.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dsp  # noqa: E402

SPRINT = ROOT / 'docs/engineering/audio-sprint-4'
LEDGER = SPRINT / 'kerb-candidates.json'
RECIPES = ROOT / 'assets/audio/recipes.json'
REGISTRY = ROOT / 'assets/licenses/registry.json'
SOUNDS = ROOT / 'game/content/audio/sounds.json'
SURFACES = ROOT / 'game/content/audio/surfaces.json'
DEFAULT_STORE = ROOT / 'build/s416-kerb'
LISTEN_DIR = ROOT / 'build/audio-evidence-s416-kerb'

SOURCE = dict(id='62652', title='rumble strip exit 41.wav', author='bsumusictech', url='https://freesound.org/people/bsumusictech/sounds/62652/',
              preview_url='https://cdn.freesound.org/previews/62/62652_791247-hq.mp3', file='assets/audio/source/freesound/62652_791247-hq.mp3',
              sha256='d491a2a28349e68c90cd9d79696465482e8c4c5423f413c94dd55ed387db2459', retrieved='2026-11-24',
              license_url='http://creativecommons.org/publicdomain/zero/1.0/',
              provenance_note='Page text: "Getting off of I69. Zoom recorder for group JAA." (uploaded 2008-11-07, 360 downloads) - a recording made by the uploader\'s group.',
              provenance_risk='low')
KENNEY = 'assets/audio/source/kenney/kenney_impact-sounds.zip'
OUTPUT = 'assets/audio/processed/kart/drift/surface_kerb.wav'
LOOP_S, CROSSFADE_S = 1.12, 0.08
TICKS_PER_LOOP = 45                                              # the loop the game plays is LOOP_S - CROSSFADE_S long (dsp.seam): a whole number of ticks fits it
PERIOD_S = (LOOP_S - CROSSFADE_S) / TICKS_PER_LOOP
WIRED = 'kerb_rumble'
# The level of the loop in the game (sounds.json `gain`; the floor loop and the road loop have 0.2). The kerb sits in the engine's own band (125 to 1000 Hz): at 0.2 and 30 m/s it is only 6 to 10 dB under the
# engine loops there (measured per band against the two engine layers at their gains, doc 06 section 10.2), which is about the edge of what a masker that loud lets through. 0.32 (+4 dB) puts it
# 2 to 6 dB under the engine in those bands: audible as a rumble beneath it, still a bed, not a lead. A choice, not a hearing.
SOUND_GAIN = 0.32


def body(pitch, gain, start, low, high):
    return dict(source=SOURCE['file'], start=start, duration=round(LOOP_S * pitch, 4), pitch=pitch, low=low, high=high, gain=gain)


def ticks(gain, member='Audio/impactWood_light_000.ogg'):
    return dict(source=KENNEY, member=member, start=0, duration=round(PERIOD_S, 6), low=80, high=3000, gain=gain, repeat=True)


# three candidates. The wired one (`kerb_rumble`) is body x1.5 (about 146 Hz, audible on small speakers) plus the ticks; `kerb_ticks` is the ticks alone (no recording in it); `kerb_deep` keeps
# the body at its natural 97 Hz and heavier.
CANDIDATES = {
    'kerb_rumble': dict(note='the wired loop: the rumble strip recording one and a half times faster (146 Hz) under a 43 Hz train of wood ticks',
                        layers=[body(1.5, 1.6, 9.0, 90, 1800), ticks(1.0)]),
    'kerb_ticks': dict(note='the ticks alone: the bump of the strip without the recording, brighter and without low body',
                       layers=[ticks(1.0)]),
    'kerb_deep': dict(note='the recording at its natural speed (97 Hz) and heavier, under the same ticks: the deepest of the three',
                      layers=[body(1.0, 2.0, 9.0, 60, 1200), ticks(1.0)]),
}


def recipe_of(candidate_id, output=OUTPUT):
    return {'output': output, 'duration': LOOP_S, 'layers': CANDIDATES[candidate_id]['layers'], 'loop': True, 'crossfade': CROSSFADE_S, 'peak_db': -18}


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def a_weight(x):
    f1, f2, f3, f4 = 20.598997, 107.65265, 737.86223, 12194.217
    nums = [(2 * np.pi * f4) ** 2 * 10 ** (1.9997 / 20), 0, 0, 0, 0]
    dens = np.polymul([1, 4 * np.pi * f4, (2 * np.pi * f4) ** 2], [1, 4 * np.pi * f1, (2 * np.pi * f1) ** 2])
    dens = np.polymul(np.polymul(dens, [1, 2 * np.pi * f3]), [1, 2 * np.pi * f2])
    b, a = signal.bilinear(nums, dens, dsp.RATE)
    return signal.lfilter(b, a, x)


BANDS = [(40, 80), (80, 160), (160, 320), (320, 640), (640, 1280), (1280, 2560), (2560, 5120), (5120, 10000)]


def measure(x):
    """What the loop is, in numbers: level, A-weighted level, centroid, band shares, the pulse rate of its envelope, the seam (jump from the last sample to the first, in standard deviations)."""
    x = np.asarray(x, dtype=float)
    db = lambda s: float(20 * np.log10(max(1e-12, np.sqrt(np.mean(s * s)))))
    f, p = signal.welch(x, dsp.RATE, nperseg=4096)
    env = np.abs(signal.hilbert(signal.sosfilt(signal.butter(4, [40, 3000], 'bandpass', fs=dsp.RATE, output='sos'), x)))
    env = signal.sosfilt(signal.butter(2, 300, 'low', fs=dsp.RATE, output='sos'), env)
    env = env - env.mean()
    spectrum, freqs = np.abs(np.fft.rfft(env)), np.fft.rfftfreq(len(env), 1 / dsp.RATE)
    band = (freqs > 8) & (freqs < 150)
    quarters = [db(x[i * len(x) // 4:(i + 1) * len(x) // 4]) for i in range(4)]
    return {'duration_s': round(len(x) / dsp.RATE, 3), 'peak_db': round(float(20 * np.log10(np.abs(x).max())), 2), 'rms_db': round(db(x), 2), 'a_weighted_rms_db': round(db(a_weight(x)), 2),
            'centroid_hz': round(float((f * p).sum() / p.sum())), 'pulse_hz': round(float(freqs[band][np.argmax(spectrum[band])]), 1),
            'bands_db': {'%d-%d' % b_: round(float(10 * np.log10(p[(f >= b_[0]) & (f < b_[1])].sum() / p.sum() + 1e-12)), 1) for b_ in BANDS},
            'level_drift_db': round(max(quarters) - min(quarters), 2), 'seam_jump_sd': round(float(abs(x[0] - x[-1]) / (np.std(x) + 1e-9)), 3)}


def make_root(store):
    """A render root outside the repository: the repository's sources by symlink, the outputs in the store."""
    root = Path(store) / 'root'
    (root / 'assets/audio').mkdir(parents=True, exist_ok=True)
    link = root / 'assets/audio/source'
    if not link.exists():
        link.symlink_to(ROOT / 'assets/audio/source')
    return root


def render_all(store):
    root, out = make_root(store), {}
    for cid in CANDIDATES:
        recipe = recipe_of(cid, 'assets/audio/processed/kerb-candidates/%s.wav' % cid)
        info = dsp.render(recipe, root)
        path = root / recipe['output']
        x, rate = sf.read(path)
        out[cid] = {'recipe': recipe, 'note': CANDIDATES[cid]['note'], 'sha256': sha256_file(path), 'file': str(path.relative_to(Path(store))), 'measure': measure(x), 'rendered': info,
                    'listening': 'pending', 'approved': False}
    return out


def existing_loops():
    out = {}
    for name in ('road', 'metal', 'offroad'):
        x, _ = sf.read(ROOT / ('assets/audio/processed/kart/drift/surface_%s.wav' % name))
        out[name] = {'measure': measure(x), 'sha256': sha256_file(ROOT / ('assets/audio/processed/kart/drift/surface_%s.wav' % name))}
    return out


def pitched(x, rate):
    return signal.resample_poly(x, 100, int(round(100 * rate)))


def listening_set(store, ledger):
    """What the owner hears: each candidate over the speed range the game plays it in (loop pitch 0.90 at standstill to 1.15 at full speed), the kerb among the other grounds, and the same
    among the engine loops at the levels the game gives them (a MODEL, not a game recording: the engine layers are the two registered loops at a fixed pitch)."""
    root, gain = make_root(store), 10 ** (20 / 20)               # +20 dB over game level, the same as the earlier listening sets
    LISTEN_DIR.mkdir(parents=True, exist_ok=True)
    sounds = read_json(SOUNDS)
    loops = {cid: sf.read(root / v['file'].replace('root/', '', 1))[0] for cid, v in ledger['candidates'].items()}
    loops.update({name: sf.read(ROOT / ('assets/audio/processed/kart/drift/surface_%s.wav' % name))[0] for name in ('road', 'metal', 'offroad')})
    # level in the game: the sound's own gain x the surfaces.json gain (the speed factor is left out: it is the same for all, 1 at 35 m/s)
    game = {'road': sounds['surface_road']['gain'] * .75, 'metal': sounds['surface_metal']['gain'] * .75, 'offroad': sounds['surface_offroad']['gain'] * 1.0}
    # the three candidates are matched to the wired one by A-weighted level, so the owner compares character and not loudness
    reference = ledger['candidates'][WIRED]['measure']['a_weighted_rms_db']
    for cid, c in ledger['candidates'].items():
        c['listening_level_match_db'] = round(reference - c['measure']['a_weighted_rms_db'], 2)
        game[cid] = SOUND_GAIN * 10 ** (c['listening_level_match_db'] / 20)
    files, engine_scale_db = {}, {}

    def tone(name, rate, seconds, level=None):
        x = pitched(loops[name], rate) * (game[name] if level is None else level) * gain
        return np.tile(x, int(np.ceil(seconds * dsp.RATE / len(x))))[:int(seconds * dsp.RATE)]

    def join(parts, fade=.15):
        n = int(fade * dsp.RATE)
        out = parts[0].copy()
        for part in parts[1:]:
            ramp = np.linspace(0, 1, n)
            tail = out[-n:] * (1 - ramp) + part[:n] * ramp
            out = np.concatenate((out[:-n], tail, part[n:]))
        return out

    def engine(seconds, rate=1.3):
        """The two engine layers at 30 m/s as the game mixes them (AUDIO_DEBUG: low 0.23, high 0.69, pitch about 1.5), each x its sound gain."""
        total = np.zeros(int(seconds * dsp.RATE))
        for name, mix in (('engine_low', .23), ('engine_high', .69)):
            x, _ = sf.read(ROOT / sounds[name]['asset'].lstrip('/'))
            x = pitched(x if x.ndim == 1 else x.mean(1), rate) * sounds[name]['gain'] * mix * gain
            total += np.tile(x, int(np.ceil(seconds * dsp.RATE / len(x))))[:len(total)]
        return total
    for cid in ledger['candidates']:
        files['%s-speed.wav' % cid] = join([tone(cid, r, 3.2) for r in (.90, 1.025, 1.15, 1.025, .90)], .4)
        files['%s-in-context.wav' % cid] = join([tone('road', 1.05, 2.0), tone(cid, 1.05, 2.0), tone('offroad', 1.05, 2.0), tone(cid, 1.05, 2.0), tone('road', 1.05, 2.0)])
        beds = join([tone('road', 1.05, 3.0), tone(cid, 1.05, 3.0), tone('offroad', 1.05, 3.0), tone(cid, 1.05, 3.0), tone('road', 1.05, 3.0)])
        mixed = beds + engine(len(beds) / dsp.RATE)
        scale = min(1.0, .5 / float(np.abs(mixed).max()))          # the engine at game level + 20 dB would clip: the whole mix is brought to a peak of 0.5, the relative levels stay
        files['%s-with-engine.wav' % cid] = mixed * scale
        engine_scale_db[cid] = round(float(20 * np.log10(scale)), 1)
    names = {}
    for name, x in files.items():
        peak = float(np.abs(x).max())
        if peak > .9:
            raise SystemExit('%s would clip (%.2f)' % (name, peak))
        sf.write(LISTEN_DIR / name, x, dsp.RATE, subtype='PCM_16')
        names[name] = {'sha256': sha256_file(LISTEN_DIR / name), 'peak_dbfs': round(20 * np.log10(peak), 1)}
    ledger['listening_levels'] = {'sound_gain_wired': SOUND_GAIN, 'game_gain_of_the_others': {k: round(v, 4) for k, v in game.items() if k in ('road', 'metal', 'offroad')},
                                  'with_engine_extra_gain_db': engine_scale_db,
                                  'note': 'the files are +20 dB over the game (the with-engine files lower by the dB given, relative levels kept); with-engine files are a model (two engine layers at 30 m/s, fixed pitch 1.3), not a game recording'}
    return names


def cmd_build(args):
    store = Path(args.store)
    ledger = {'schema': 1, 'status': 'candidates; not heard by the author, the owner has not heard them; nothing here is a verdict', 'wired': WIRED, 'source': SOURCE,
              'other_sources_checked': {'176215': 'sengjinn, a pass-by over rumble strips: broadband road noise without pulse structure, the level moves 10 dB within a second (not loopable)',
                                        '104634': 'cognito perceptu, a sedan over rumble strips: 20-80 Hz carries all the energy and the uploader\'s own comment says the rumbles distort'},
              'ticks': {'pack': 'audio-impact-sounds (Kenney Impact Sounds, CC0, L32)', 'member': 'Audio/impactWood_light_000.ogg', 'ticks_per_loop': TICKS_PER_LOOP, 'period_s': round(PERIOD_S, 6),
                        'rate_hz': round(1 / PERIOD_S, 2)},
              'candidates': render_all(store), 'existing': existing_loops()}
    ledger['listening_set'] = listening_set(store, ledger)
    # what the owner said about the listening samples is kept across a rebuild (it is not something this tool can know)
    if LEDGER.exists():
        before = json.loads(LEDGER.read_text())
        for key in ('owner_approval', 'status'):
            if key in before:
                ledger[key] = before[key]
        for cid, c in ledger['candidates'].items():
            old = before.get('candidates', {}).get(cid, {})
            c['listening'], c['approved'] = old.get('listening', c['listening']), old.get('approved', c['approved'])
    LEDGER.write_text(json.dumps(ledger, indent=2, sort_keys=True) + '\n')
    for cid, c in ledger['candidates'].items():
        m = c['measure']
        print('%-12s A-weighted %6.1f dB  centroid %4d Hz  pulse %5.1f Hz  drift %.2f dB  seam %.3f sd' % (cid, m['a_weighted_rms_db'], m['centroid_hz'], m['pulse_hz'], m['level_drift_db'], m['seam_jump_sd']))
    for name, c in ledger['existing'].items():
        m = c['measure']
        print('%-12s A-weighted %6.1f dB  centroid %4d Hz  pulse %5.1f Hz' % ('(' + name + ')', m['a_weighted_rms_db'], m['centroid_hz'], m['pulse_hz']))
    print('listening set:', LISTEN_DIR)
    return 0


def cmd_verify(args):
    ledger = json.loads(LEDGER.read_text())
    store = Path(args.store)
    fresh = render_all(store)
    bad = [cid for cid, c in fresh.items() if c['sha256'] != ledger['candidates'][cid]['sha256']]
    print('candidates re-rendered: %d, differing from the ledger: %s' % (len(fresh), bad or 'none'))
    wired = ROOT / OUTPUT
    if wired.exists():
        same = sha256_file(wired) == ledger['candidates'][WIRED]['sha256']
        print('wired loop %s is the ledger candidate %s: %s' % (OUTPUT, WIRED, 'yes' if same else 'NO'))
        bad = bad + ([] if same else ['wired'])
    return 1 if bad else 0


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, data, ensure_ascii):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=ensure_ascii) + '\n', encoding='utf-8')


def registry_pack():
    return {'id': 'audio-kerb-62652', 'name': SOURCE['title'], 'creator': SOURCE['author'], 'website': 'Freesound', 'url': SOURCE['url'], 'download': SOURCE['preview_url'], 'license': 'CC0-1.0',
            'license_file': 'assets/audio/licenses/CC0-1.0.txt', 'source': SOURCE['file'], 'sha256': SOURCE['sha256'], 'original_filename': SOURCE['title'], 'obtained_filename': Path(SOURCE['file']).name,
            'modifications': 'mono conversion, 44.1 kHz resampling, segment trim, bandpass EQ, pitch, gain staging, soft saturation and a raised-cosine loop overlap; exact parameters in recipes.json (surface_kerb.wav)',
            'provenance_note': SOURCE['provenance_note'], 'provenance_risk': SOURCE['provenance_risk'], 'license_review': 'L37 in docs/engineering/audio-sprint-4/14-licenses.md',
            'runtime_outputs': [OUTPUT]}


def cmd_apply(args):
    source = ROOT / SOURCE['file']
    if not source.is_file():
        raise SystemExit('the source %s is missing: download %s and check its sha256 %s' % (SOURCE['file'], SOURCE['preview_url'], SOURCE['sha256']))
    if sha256_file(source) != SOURCE['sha256']:
        raise SystemExit('the source differs from the register (sha256)')
    recipes = read_json(RECIPES)
    recipes = [r for r in recipes if r['output'] != OUTPUT]
    at = next(i for i, r in enumerate(recipes) if r['output'].endswith('/surface_offroad.wav')) + 1
    recipes.insert(at, recipe_of(WIRED))
    write_json(RECIPES, recipes, True)
    registry = read_json(REGISTRY)
    registry['packs'] = [p for p in registry['packs'] if p['id'] != 'audio-kerb-62652'] + [registry_pack()]
    for p in registry['packs']:
        if p['id'] == 'audio-impact-sounds':
            p['runtime_outputs'] = sorted(set(p.get('runtime_outputs', [])) | {OUTPUT})
    write_json(REGISTRY, registry, False)
    sounds = read_json(SOUNDS)
    entry = dict(sounds['surface_offroad'])
    entry['asset'] = '/' + OUTPUT
    entry['gain'] = SOUND_GAIN
    sounds['surface_kerb'] = entry
    write_json(SOUNDS, sounds, True)
    surfaces = read_json(SURFACES)
    surfaces['kerb'] = {'sound': 'surface_kerb', 'gain': 1, 'pitch': 0.9}
    write_json(SURFACES, surfaces, False)
    print('wired: recipe, registry pack, sound surface_kerb, surfaces kerb. Next: ./tools/audio process --only surface_kerb && ./tools/audio generate')
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('build', 'verify'):
        sub.add_parser(name).add_argument('--store', default=str(DEFAULT_STORE))
    sub.add_parser('apply')
    args = parser.parse_args(argv)
    return {'build': cmd_build, 'verify': cmd_verify, 'apply': cmd_apply}[args.command](args)


if __name__ == '__main__':
    sys.exit(main())
