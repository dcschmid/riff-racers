#!/usr/bin/env python3
"""S4-19 follow-up and S4-20: the variants of the wall sounds (wall_stone_hit_r1..r3, wall_ice_hit_r1..r3) and of the pit wheel sounds (pit_wheel_off / laydown / fit, r1..r3) at one loudness.

The S4-09 export gave every cut the same SAMPLE PEAK (-12 dBFS: gain only, the cut the owner heard). Equal peaks are not equal loudness: a short noisy crunch and a long dull thud differ by several dB
at the same peak, and the voice service plays the variants of a sound in turn, so the level of a wall hit varied with the variant, not with the impact. Measured on the unchanged exports (K-weighted
energy of the first 0.4 s, BS.1770 filters, zero padded, in LU): stone -31.3 / -34.0 / -30.7 (spread 3.3 dB), ice -38.3 / -34.3 / -31.3 (spread 7.0 dB), against -30.9 for the class sets of the metal
walls (collision_light / medium / heavy, the mean of their three means).

The pit wheel sounds (S4-20) are measured the same way: their variants differed by 4.3 / 6.2 / 6.4 LU and are matched to the loudness of the pit's own tool sound `pit_wrench` (-31.3 LU, the sound the owner
already hears in every service).

What this tool does is what the export already allows: a STATIC GAIN per cut (`peak_db` in assets/audio/recipes.json). The cut, the fades and the owner's listening approval are untouched; only the
level changes, to the common loudness of the class sets, so that one impact is about as loud on every wall and only the colour of the sound tells the walls apart. A variant never goes above the
ceiling below (the true-peak rule of the asset gate has headroom). The result is data: docs/engineering/audio-sprint-4/recorded-sources/levels.json, read by asset_gate.recipe_for().

    level_match.py measure     render every wall cut at -12 dBFS in a temporary folder, measure it, write levels.json
    level_match.py check       prove levels.json against a fresh measurement, assets/audio/recipes.json and the exported WAV files (exit 1 on a difference)
    level_match.py apply       write the peak_db of levels.json into assets/audio/recipes.json (then: ./tools/audio process --only collision/wall_ ; asset_gate.py manifest)
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from audio_pipeline import approved  # noqa: E402

LEVELS = ROOT / 'docs/engineering/audio-sprint-4/recorded-sources/levels.json'
RECIPES = ROOT / 'assets/audio/recipes.json'
PROCESSED = ROOT / 'assets/audio/processed'
COLLISION = PROCESSED / 'kart/collision'
WINDOW = 0.4                       # s: the loudness is the energy of the first 0.4 s (an impact is judged by its first moments), zero padded: a short sound has less of it
BASE_PEAK_DB = -12.0
CEILING_PEAK_DB = -3.0             # a variant is never louder than this sample peak
TOLERANCE_LU = 0.3                 # what `check` accepts between the target and an exported file (rounding of the gain to 0.1 dB, Vorbis is not looked at)
# sound -> (folder of its exported WAV files below assets/audio/processed, the reference its loudness is matched to)
GROUPS = {'wall_stone_hit': ('kart/collision', 'class_sets'), 'wall_ice_hit': ('kart/collision', 'class_sets'),
          'pit_wheel_off': ('gameplay', 'pit_wrench'), 'pit_wheel_laydown': ('gameplay', 'pit_wrench'), 'pit_wheel_fit': ('gameplay', 'pit_wrench')}
REFERENCE = ('collision_light', 'collision_medium', 'collision_heavy')


def k_filters(rate):
    """The two filters of ITU-R BS.1770-4 K-weighting (a high shelf and a high pass), designed for `rate`."""
    gain, q, fc = 3.999843853973347, 0.7071752369554196, 1681.9744509555319
    k = np.tan(np.pi * fc / rate)
    vh = 10 ** (gain / 20)
    vb = vh ** 0.4996667741545416
    a0 = 1 + k / q + k * k
    shelf = ([(vh + vb * k / q + k * k) / a0, 2 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0], [1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0])
    q2, fc2 = 0.5003270373238773, 38.13547087602444
    k = np.tan(np.pi * fc2 / rate)
    a0 = 1 + k / q2 + k * k
    high_pass = ([1, -2, 1], [1, 2 * (k * k - 1) / a0, (1 - k / q2 + k * k) / a0])
    return shelf, high_pass


def level(x, rate=44100):
    """The loudness of a short sound in LU: K-weighted mean square over the first WINDOW seconds (zero padded)."""
    (b1, a1), (b2, a2) = k_filters(rate)
    y = signal.lfilter(b2, a2, signal.lfilter(b1, a1, np.asarray(x, dtype=float)))
    n = int(WINDOW * rate)
    return float(-0.691 + 10 * np.log10(max(1e-20, float(np.sum(y[:n] ** 2)) / n)))


def read_mono(path):
    x, rate = sf.read(path)
    return (x.mean(axis=1) if x.ndim > 1 else x), rate


def reference_level(name='class_sets'):
    """The loudness a group is matched to: `class_sets` = the mean of the three class means of the metal walls (each class is the mean of its three variants), `pit_wrench` = the pit's tool sound."""
    if name == 'pit_wrench':
        return level(*read_mono(PROCESSED / 'gameplay/pit_wrench.wav'))
    means = []
    for name in REFERENCE:
        values = [level(*read_mono(COLLISION / ('%s_%d.wav' % (name, i)))) for i in (1, 2, 3)]
        means.append(float(np.mean(values)))
    return float(np.mean(means))


def group_of(name):
    """The group a cut belongs to (`wall_stone_hit_r1` -> `wall_stone_hit`), or None."""
    for group in GROUPS:
        if name.startswith(group + '_r'):
            return group
    return None


def wall_recipes():
    return [r for r in json.loads(RECIPES.read_text()) if r.get('synth') == 'approved' and group_of(Path(r['output']).stem)]


def baseline_level(recipe):
    """The loudness of the cut of `recipe` exported at -12 dBFS (rendered into a temporary file by the export itself)."""
    with tempfile.TemporaryDirectory() as folder:
        trial = dict(recipe, output=str(Path(folder) / 'trial.wav'), peak_db=BASE_PEAK_DB)         # an absolute output path: the export writes exactly there
        approved.render(trial, ROOT)
        return level(*read_mono(Path(folder) / 'trial.wav'))


def measure():
    targets = {name: reference_level(name) for name in sorted({g[1] for g in GROUPS.values()})}
    variants = {}
    for recipe in wall_recipes():
        name = Path(recipe['output']).stem
        reference = GROUPS[group_of(name)][1]
        base = baseline_level(recipe)
        peak = min(CEILING_PEAK_DB, round(BASE_PEAK_DB + (targets[reference] - base), 1))
        variants[name] = {'peak_db': peak, 'unmatched_lu': round(base, 1), 'reference': reference}
    return {'note': 'S4-19 follow-up (owner: "kannst du das selbstständig machen") and S4-20: a static gain per cut so that every variant of a sound has the loudness of its reference (the wall sounds: the metal class sets; the pit wheel sounds: pit_wrench); see tools/audio_pipeline/level_match.py',
            'measure': 'BS.1770 K-weighted energy of the first 0.4 s, zero padded, LU', 'targets_lu': {k: round(v, 1) for k, v in targets.items()}, 'base_peak_db': BASE_PEAK_DB, 'ceiling_peak_db': CEILING_PEAK_DB,
            'variants': dict(sorted(variants.items()))}


def load_levels():
    return json.loads(LEVELS.read_text())


def peak_for(name, default=BASE_PEAK_DB):
    """The `peak_db` the export of the cut `name` uses (asset_gate.recipe_for): the level-matched one, or the project's -12 dBFS."""
    if not LEVELS.exists():
        return default
    return load_levels()['variants'].get(name, {}).get('peak_db', default)


def note_for(name):
    """The words the manifest row of the cut `name` carries about its level (empty for a cut that is not level-matched)."""
    row = load_levels()['variants'].get(name) if LEVELS.exists() else None
    if not row:
        return ''
    data = load_levels()
    return ' (level-matched: %.1f LU unmatched at -12 dBFS, %.1f LU target = %s, on the owner\'s instruction, levels.json)' % (row['unmatched_lu'], data['targets_lu'][row['reference']], row['reference'])


def apply():
    data = load_levels()
    recipes = json.loads(RECIPES.read_text())
    changed = 0
    for r in recipes:
        name = Path(r['output']).stem
        if r.get('synth') == 'approved' and name in data['variants'] and r.get('peak_db') != data['variants'][name]['peak_db']:
            r['peak_db'] = data['variants'][name]['peak_db']
            changed += 1
    RECIPES.write_text(json.dumps(recipes, indent=2) + '\n')
    return changed


def check():
    """Problems between levels.json, the recipes and the exported files (an empty list is a pass)."""
    data = load_levels()
    problems = []
    recipes = {Path(r['output']).stem: r for r in wall_recipes()}
    if set(recipes) != set(data['variants']):
        problems.append('levels.json names %s, the recipes %s' % (sorted(data['variants']), sorted(recipes)))
    for reference, target in data['targets_lu'].items():
        if abs(target - reference_level(reference)) > 0.05:
            problems.append('the target %.1f LU is not that of %s (%.1f LU)' % (target, reference, reference_level(reference)))
    for name, row in sorted(data['variants'].items()):
        if name in recipes and recipes[name].get('peak_db') != row['peak_db']:
            problems.append('%s: recipes.json has peak_db %s, levels.json %s' % (name, recipes[name].get('peak_db'), row['peak_db']))
        wav = PROCESSED / GROUPS[group_of(name)][0] / ('%s.wav' % name)
        if wav.exists():
            got = level(*read_mono(wav))
            target = data['targets_lu'][row['reference']]
            if abs(got - target) > TOLERANCE_LU:
                problems.append('%s: the exported file is %.1f LU, the target %.1f LU' % (name, got, target))
            peak = float(np.abs(read_mono(wav)[0]).max())
            if 20 * np.log10(peak) > data['ceiling_peak_db'] + 0.05:
                problems.append('%s: sample peak %.1f dBFS above the %.1f ceiling' % (name, 20 * np.log10(peak), data['ceiling_peak_db']))
        else:
            problems.append('%s: no exported file' % name)
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['measure', 'check', 'apply'])
    args = parser.parse_args(argv)
    if args.command == 'measure':
        data = measure()
        LEVELS.write_text(json.dumps(data, indent=1) + '\n')
        print('targets', data['targets_lu'])
        for name, row in data['variants'].items():
            print('%-20s unmatched %6.1f LU -> peak_db %5.1f (gain %+.1f dB)' % (name, row['unmatched_lu'], row['peak_db'], row['peak_db'] - BASE_PEAK_DB))
        return 0
    if args.command == 'apply':
        print('recipes changed:', apply())
        return 0
    problems = check()
    for p in problems:
        print('FAIL:', p)
    print('LEVEL CHECK %s' % ('FAIL' if problems else 'PASS'))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
