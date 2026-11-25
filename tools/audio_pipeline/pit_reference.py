#!/usr/bin/env python3
"""S4-20: listening files for the pit stop, before and after, from the real stop of the engine.

`tests/fixtures/pit_stop_engine_1_14_1.json` holds one complete stop of the player in the real engine: the race clock of its states and every sound the audio made (marker, sound, level, pan, service
fraction, duration of the stop). This tool plays those sounds through the registered files:

  stop-new.wav   the six sounds of the stop at the second they happened (the first request cue too), the wheel sounds with their variants taking turns like the voice service's
  stop-old.wav   what pit.lua played before S4-20 for the same service: the wrench at 0.14, the mount at 0.74 and the wrench at 0.76 (the numbers of the old code), the wheels silent
  stop-new-unmatched.wav   the six sounds of the new stop with the wheel variants at the levels they had BEFORE the level match (all at -12 dBFS peak, the export's old rule): the A/B for the level match
  A MODEL, not a game recording: the engine, the mixer and the group levels are missing; both files are brought up by the SAME amount (the louder at -3 dBFS), which keeps the difference.
  The wheel sounds are the level-matched files of S4-20 (tools/audio_pipeline/level_match.py).

    pit_reference.py [--out build/audio-evidence-s420] [--fixture tests/fixtures/pit_stop_engine_1_14_1.json]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import contact_reference as cr  # noqa: E402
import level_match  # noqa: E402
from audio_pipeline import approved  # noqa: E402

OLD_MOMENTS = [('tool_on_1', .14, 'pit_wrench'), ('new_seated', .74, 'pit_mount'), ('tool_on_2', .76, 'pit_wrench')]


def unmatched(sounds, name):
    """The variants of a wheel sound as the export made them before the level match: every cut at -12 dBFS peak (rendered by the export itself into a temporary file)."""
    waves = []
    recipes = {Path(r['output']).stem: r for r in level_match.wall_recipes()}
    for path in sounds[name]['variants']:
        recipe = recipes[Path(path).stem]
        waves.append(np.asarray(level_match.read_mono(_render_at_base(recipe))[0], dtype=float))
    return waves


def _render_at_base(recipe):
    import tempfile
    folder = Path(tempfile.mkdtemp())
    approved.render(dict(recipe, output=str(folder / 'x.wav'), peak_db=level_match.BASE_PEAK_DB), ROOT)
    return folder / 'x.wav'


def render(cues, sounds, length, original=None):
    out = np.zeros(int((length + 1.5) * cr.RATE))
    cache, turn = {}, {}
    for c in cues:
        name = c['sound']
        cache.setdefault(name, original[name] if original and name in original else cr.load(sounds, name))
        n = turn.get(name, 0)
        turn[name] = n + 1
        wave = cr.resample(cache[name][n % len(cache[name])], c.get('pitch', 1.0))
        cr.put(out, c['t'], wave, sounds[name]['gain'] * c['gain'])
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--out', default=str(ROOT / 'build/audio-evidence-s420'))
    parser.add_argument('--fixture', default=str(ROOT / 'tests/fixtures/pit_stop_engine_1_14_1.json'))
    args = parser.parse_args(argv)
    stop = json.loads(Path(args.fixture).read_text())
    sounds = cr.registry()
    duration = stop['duration_s']
    start = next(t['time'] for t in stop['timeline'] if t['event'] == 'PIT_SERVICING')
    release = next(t['time'] for t in stop['timeline'] if t['event'] == 'PIT_RELEASE')
    t0 = start - .6
    wrench_pitch = .45 / max(.15, duration * .13)
    new = [{'t': c['t'] - t0, 'sound': c['sound'], 'gain': c['gain'], 'pitch': wrench_pitch if c['sound'] == 'pit_wrench' else 1.0} for c in stop['cues']]
    request = [{'t': r['t'] - t0, 'sound': 'confirm', 'gain': r['gain']} for r in stop['requests']]
    old = [{'t': start + at * duration - t0, 'sound': sound, 'gain': .75, 'pitch': wrench_pitch if sound == 'pit_wrench' else 1.0} for _, at, sound in OLD_MOMENTS]
    length = release - t0
    a, b = render(old, sounds, length), render(new, sounds, length)
    before = {name: unmatched(sounds, name) for name in ('pit_wheel_off', 'pit_wheel_laydown', 'pit_wheel_fit')}
    c = render(new, sounds, length, before)
    gain = 10 ** (-3 / 20) / max(float(np.abs(a).max()), float(np.abs(b).max()), float(np.abs(c).max()), 1e-9)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    sf.write(out / 'stop-old.wav', a * gain, cr.RATE)
    sf.write(out / 'stop-new.wav', b * gain, cr.RATE)
    sf.write(out / 'stop-new-unmatched.wav', c * gain, cr.RATE)
    report = {'duration_s': duration, 'old': {'cues': len(old), 'moments': [o[0] for o in OLD_MOMENTS], 'peak_dbfs': round(cr.peak_db(a * gain), 2)},
              'new': {'cues': len(new), 'markers': [c['marker'] for c in stop['cues']], 'peak_dbfs': round(cr.peak_db(b * gain), 2), 'first_to_last_s': round(new[-1]['t'] - new[0]['t'], 3)},
              'new_unmatched': {'peak_dbfs': round(cr.peak_db(c * gain), 2)},
              'request_cue_not_rendered': len(request)}
    (out / 'pit-reference.json').write_text(json.dumps(report, indent=1))
    print(json.dumps(report))
    return 0


if __name__ == '__main__':
    sys.exit(main())
