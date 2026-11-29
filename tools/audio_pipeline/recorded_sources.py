"""S4-07 (after the owner's decision): crowd swells cut from CC0 field recordings, with the provenance of every source kept.

The generative model and the procedural synth both failed the owner's ear on the crowd. Real recordings are the usual answer, so this tool:

  sources  the Freesound sounds used, each with author, page URL, licence URL (read on the sound's own page, CC0 only), the HQ preview file that was downloaded
           and its SHA-256. The preview is a lossy MP3 (the original WAV needs a Freesound login); the project already uses Freesound previews the same way.
  cuts     short event swells (start / last lap / finish) cut from those files: a start time, a length, two fades and a gain. No other processing.
  verify   re-checks the licence field, the source hashes and (when the candidate store exists) that every cut still renders to the recorded SHA-256.

Output: WAV (48 kHz, source channels, PCM16) in the candidate store outside the game repository, and docs/engineering/audio-sprint-4/recorded-sources/{sources,manifest}.json.
Candidates only: not heard by the author, not approved, nothing is wired into the game.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gaf_jobs  # noqa: E402
import gaf_preflight  # noqa: E402
import sfx_candidates  # noqa: E402

RATE = 48000
OUT_DIR = ROOT / 'docs/engineering/audio-sprint-4/recorded-sources'
SOURCES = OUT_DIR / 'sources.json'
MANIFEST = OUT_DIR / 'manifest.json'
CC0 = 'http://creativecommons.org/publicdomain/zero/1.0/'
TARGET_LUFS = -16.0
CEILING_DB = -1.0
MAX_CUTS_PER_PIECE = 3
PEAK_TARGET_DB = -3.0                                    # one-shots shorter than the 0.4 s loudness block are levelled by sample peak instead of LUFS
# per piece: runtime budget (the sfx presets' delivery.max_length_s) and whether it is a swell (S4-07 screen)
PIECES = {
    'crowd-start': dict(max_length_s=4.0, swell=True), 'crowd-last-lap': dict(max_length_s=4.0, swell=True), 'crowd-finish': dict(max_length_s=4.0, swell=True),
    'pit-wheel-off': dict(max_length_s=0.9, swell=False), 'pit-wheel-laydown': dict(max_length_s=0.9, swell=False), 'pit-wheel-fit': dict(max_length_s=0.9, swell=False),
    'con-stone-impact': dict(max_length_s=0.5, swell=False), 'con-ice-impact': dict(max_length_s=0.5, swell=False),
    # A-19 (2026-11-25): the pit limiter. Budgets are mine: an engine that runs into its limit and one that is let go again, each about a second.
    'pit-limiter-on': dict(max_length_s=1.5, swell=False), 'pit-limiter-off': dict(max_length_s=1.3, swell=False),
    # S4-23 follow-up (2026-11-25): the strike of the riot pyro (a column of fire for about a second: the strike stage 0.25 s and the extended stage 0.85 s of the hazard)
    'pyro-strike': dict(max_length_s=1.3, swell=False),
    # S4-24 (2026-11-25): a stone dropped into a well, as the one real recording among the cathedral accent candidates (the rendered hall clanks are in hall_render.py)
    'cathedral-accent': dict(max_length_s=2.6, swell=False),
}
HEARD_NOTHING = ('pit-limiter', 'pyro-strike', 'cathedral-accent')                         # pieces the owner has not heard yet: no `owner_heard` in the ledger (the gate only takes heard cuts)
# what the owner said after hearing the set (informal; `listening` stays 'pending' because only the quality gate S4-09 may pass a listening, and `approved` stays false)
OWNER_HEARD = {'date': '2026-11-23', 'result': 'good', 'scope': 'all seven cuts, heard as listening/crowd-recorded-1', 'wording': 'ja die sind jetzt alle gut'}
OWNER_HEARD_ONESHOTS = {'date': '2026-11-23', 'result': 'all fit', 'scope': 'all fifteen cuts, heard as listening/pit-contact-1', 'wording': 'ja passt alles'}

# piece -> what the game moment needs (same pieces and lengths as the model and synth candidates)
CUTS = [
    dict(id='crowd-start-r1', piece='crowd-start', source='764164', start=0.85, length=3.2, fade_in=0.02, fade_out=1.6, kind='natural attack',
         note='steady cheering with whistles, no clapping; it starts from silence in about half a second, the fade-out is mine'),
    dict(id='crowd-start-r2', piece='crowd-start', source='829453', start=7.3, length=3.4, fade_in=0.02, fade_out=0.4, kind='natural',
         note='stadium crowd reaction: sudden onset, then it dies down on its own'),
    dict(id='crowd-last-lap-r1', piece='crowd-last-lap', source='398258', start=255.0, length=4.0, fade_in=0.1, fade_out=0.5, kind='natural',
         note='arena atmosphere: the roar builds for two seconds and falls again'),
    dict(id='crowd-last-lap-r2', piece='crowd-last-lap', source='397434', start=3.0, length=3.6, fade_in=1.5, fade_out=1.2, kind='enveloped',
         note='steady cheer under my swell envelope (slow rise, short fall)'),
    dict(id='crowd-finish-r1', piece='crowd-finish', source='645337', start=13.8, length=4.0, fade_in=0.1, fade_out=0.6, kind='natural',
         note='concert crowd: a cheer bursts out of the background and fades'),
    dict(id='crowd-finish-r3', piece='crowd-finish', source='829453', start=0.3, length=4.0, fade_in=0.02, fade_out=0.5, kind='natural',
         note='stadium crowd reaction with a long natural decay'),
    # one-shots from the Kenney Impact Sounds pack the project already holds (CC0); members the game's collision sounds do not use
    dict(id='pit-wheel-off-r1', piece='pit-wheel-off', source='kenney-impactPlate_heavy_001', start=0.0, length=0.34, fade_in=0.001, fade_out=0.03, kind='kenney', level='peak',
         note='a heavy steel plate ringing out after the hit: the wheel leaving the hub with a clunk'),
    dict(id='pit-wheel-off-r2', piece='pit-wheel-off', source='kenney-impactMetal_heavy_003', start=0.0, length=0.20, fade_in=0.001, fade_out=0.03, kind='kenney', level='peak',
         note='a short hard metal clunk'),
    dict(id='pit-wheel-off-r3', piece='pit-wheel-off', source='kenney-impactPlate_medium_003', start=0.0, length=0.65, fade_in=0.001, fade_out=0.03, kind='kenney', level='peak',
         note='a longer plate clunk with more ring'),
    dict(id='pit-wheel-laydown-r1', piece='pit-wheel-laydown', source='kenney-impactSoft_heavy_001', start=0.0, length=0.56, fade_in=0.001, fade_out=0.03, kind='kenney', level='peak',
         note='a dull low thud (about 180 Hz): a rubber wheel set down'),
    dict(id='pit-wheel-laydown-r2', piece='pit-wheel-laydown', source='kenney-impactPunch_heavy_002', start=0.0, length=0.45, fade_in=0.001, fade_out=0.03, kind='kenney', level='peak',
         note='a dull heavy thump with some body (about 330 Hz)'),
    dict(id='pit-wheel-laydown-r3', piece='pit-wheel-laydown', source='kenney-impactPlate_heavy_004', start=0.0, length=0.55, fade_in=0.001, fade_out=0.03, kind='kenney', level='peak',
         note='a metallic drop with a softer onset: the rim touching the ground'),
    dict(id='pit-wheel-fit-r1', piece='pit-wheel-fit', source='kenney-impactMetal_light_004', start=0.0, length=0.21, fade_in=0.001, fade_out=0.03, kind='kenney', level='peak',
         note='a bright short metal click: the wheel seating on the hub'),
    dict(id='pit-wheel-fit-r2', piece='pit-wheel-fit', source='kenney-impactTin_medium_000', start=0.0, length=0.15, fade_in=0.001, fade_out=0.03, kind='kenney', level='peak',
         note='a tin-like tick'),
    dict(id='pit-wheel-fit-r3', piece='pit-wheel-fit', source='kenney-impactMetal_medium_004', start=0.0, length=0.10, fade_in=0.001, fade_out=0.03, kind='kenney', level='peak',
         note='a short mid metal knock'),
    dict(id='con-stone-impact-r1', piece='con-stone-impact', source='kenney-impactMining_004', start=0.0, length=0.49, fade_in=0.001, fade_out=0.12, kind='kenney trimmed', level='peak',
         note='the dullest of the rock hits (about 600 Hz), trimmed to 0.5 s'),
    dict(id='con-stone-impact-r2', piece='con-stone-impact', source='kenney-impactMining_002', start=0.0, length=0.49, fade_in=0.001, fade_out=0.12, kind='kenney trimmed', level='peak',
         note='a rock hit with a bit more body, trimmed to 0.5 s'),
    dict(id='con-stone-impact-r3', piece='con-stone-impact', source='kenney-impactMining_001', start=0.0, length=0.49, fade_in=0.001, fade_out=0.12, kind='kenney trimmed', level='peak',
         note='the brightest rock hit, trimmed to 0.5 s'),
    dict(id='con-ice-impact-r1', piece='con-ice-impact', source='kenney-impactGlass_heavy_000', start=0.0, length=0.23, fade_in=0.001, fade_out=0.03, kind='kenney', level='peak',
         note='a heavy glass crack, the closest thing to a block of ice in this pack'),
    dict(id='con-ice-impact-r2', piece='con-ice-impact', source='kenney-impactGlass_medium_004', start=0.0, length=0.49, fade_in=0.001, fade_out=0.12, kind='kenney trimmed', level='peak',
         note='a longer glass crack, trimmed to 0.5 s'),
    dict(id='con-ice-impact-r3', piece='con-ice-impact', source='kenney-footstep_snow_001', start=0.0, length=0.37, fade_in=0.001, fade_out=0.03, kind='kenney', level='peak',
         note='a crunch of snow: the chips of an ice wall'),
    # A-19: one-shots for the pit limiter, cut from two CC0 engine recordings. The windows were chosen from numbers (level, pitch track, ignition-cut dips), NOT by ear: the author has not heard them.
    dict(id='pit-limiter-on-r1', piece='pit-limiter-on', source='369797', start=20.30, length=1.30, fade_in=0.02, fade_out=0.20, kind='natural attack',
         note='a 2003 Impreza (uploader: "launch rev limiter") revving up from a quiet point (-31 dB) to the limit at about 4200 to 4500 rpm (the firing rate reads 140-150 Hz; two firings per revolution of a four-cylinder is my assumption); the fade-out is mine'),
    dict(id='pit-limiter-on-r2', piece='pit-limiter-on', source='369797', start=21.85, length=1.20, fade_in=0.05, fade_out=0.30, kind='natural',
         note='the same recording: the engine at the limit, three ignition cuts (dips of 6 dB or more at 21.95, 22.27, 22.66 s); it starts in the middle of the revs, so it has no attack'),
    dict(id='pit-limiter-off-r1', piece='pit-limiter-off', source='369797', start=24.40, length=1.00, fade_in=0.05, fade_out=0.25, kind='natural',
         note='the same recording: the last ignition cuts (24.48 to 24.81 s), then the revs fall back to idle at about 25.0 s'),
    dict(id='pit-limiter-off-r2', piece='pit-limiter-off', source='651534', start=3.00, length=1.20, fade_in=0.08, fade_out=0.25, kind='natural trimmed',
         note='a different engine (a V8, binaural, high-passed by the uploader): a throttle blip peaking at 3.4-3.6 s and falling away; the pair with the Impreza cuts is not one engine'),
    # S4-23 follow-up: the strike of the riot pyro. Windows chosen from the 50 ms envelope and the spectrum, NOT by ear.
    dict(id='pyro-strike-r1', piece='pyro-strike', source='637533', start=0.0, length=0.9, fade_in=0.005, fade_out=0.25, kind='natural attack',
         note='a barbecue gas flame bursting: the loudest 0.5 s are a low whump (57 % of the energy below 250 Hz) with crackle, it falls 45 dB by 0.9 s; the fade-out is mine'),
    dict(id='pyro-strike-r2', piece='pyro-strike', source='459884', start=0.0, length=1.1, fade_in=0.005, fade_out=0.35, kind='natural attack',
         note='a propane flamethrower shot: it starts at its peak and the roar (mostly 250 Hz to 2 kHz) falls 13 dB in 1.1 s: a column that stands; the fade-out is mine'),
    dict(id='pyro-strike-r3', piece='pyro-strike', source='412558', start=0.30, length=1.2, fade_in=0.02, fade_out=0.40, kind='natural',
         note='fire taking a cardboard box: 0.1 s of quiet sizzle (-20 dB), the whoosh peaks 0.25 s into the clip and falls to -17 dB by 0.5 s, then burns on; mostly below 250 Hz (90 %)'),
    # S4-24: window chosen from the 50 ms envelope, NOT by ear
    dict(id='cathedral-accent-r1', piece='cathedral-accent', source='528525', start=0.0, length=2.4, fade_in=0.002, fade_out=0.8, kind='natural attack',
         note='a stone hitting into a well: the hit is the loudest 50 ms, the echo falls 30 dB in 0.65 s and 60 dB in about 2.4 s (69 % of the energy under 250 Hz); the fade-out is mine'),
]


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def load_sources():
    return json.loads(SOURCES.read_text(encoding='utf-8'))['sources']


def store_root():
    return gaf_jobs.default_root(gaf_jobs.GAF_DEFAULT.expanduser())


def source_file(root, sid):
    return Path(root) / 'candidates/crowd-recorded' / ('freesound-%s' % sid) / ('freesound-%s-hq.mp3' % sid)


def decode(path):
    """-> float32 array (frames, channels) at 48 kHz; ffmpeg only decodes and resamples."""
    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(path), '-ar', str(RATE), '-f', 'f32le', '-acodec', 'pcm_f32le', '-'],
                         capture_output=True, check=True).stdout
    channels = int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=channels', '-of', 'default=nw=1:nk=1', str(path)], capture_output=True, text=True).stdout.strip())
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, channels).astype(np.float64)


def fade(n, rising):
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, max(2, n)))
    return ramp if rising else ramp[::-1]


def cut(x, cut_def):
    a = int(round(cut_def['start'] * RATE))
    b = a + int(round(cut_def['length'] * RATE))
    seg = x[a:b].copy()
    fi, fo = int(cut_def['fade_in'] * RATE), int(cut_def['fade_out'] * RATE)
    seg[:fi] *= fade(fi, True)[:, None]
    seg[-fo:] *= fade(fo, False)[:, None]
    return seg


def level_gain(seg, path_for_measure, mode='lufs'):
    """Gain in dB. 'lufs': reach TARGET_LUFS, limited so the sample peak stays under CEILING_DB. 'peak': reach PEAK_TARGET_DB. Gain only, no dynamics processing."""
    peak_db = 20 * np.log10(max(1e-9, float(np.max(np.abs(seg)))))
    if mode == 'peak':
        return round(PEAK_TARGET_DB - peak_db, 2)
    sf.write(path_for_measure, seg, RATE, subtype='PCM_16')
    lufs = gaf_jobs.gaf_smoke.measure_wav(Path(path_for_measure))['integrated_lufs']
    return round(min(TARGET_LUFS - lufs, CEILING_DB - peak_db), 2)


def materialize(root, sid, src, work):
    """-> (path, sha256 of the source bytes). A Freesound preview is a file in the candidate store, a Kenney sound is a member of the project's own zip."""
    if 'zip' in src:
        data = zipfile.ZipFile(ROOT / src['zip']).read(src['member'])
        path = Path(work) / (sid + Path(src['member']).suffix)
        path.write_bytes(data)
        return path, sha256_bytes(data)
    path = source_file(root, sid)
    return path, gaf_preflight.sha256(path)


def render(root, cut_def, work, sources=None):
    src = (sources or load_sources())[cut_def['source']]
    path, _ = materialize(root, cut_def['source'], src, work)
    seg = cut(decode(path), cut_def)
    mode = cut_def.get('level', 'lufs')
    gain = level_gain(seg, str(Path(work) / 'measure.wav'), mode)
    return np.clip(seg * 10 ** (gain / 20), -1.0, 1.0), gain


def build(root, work):
    sources = load_sources()
    entries = []
    for c in CUTS:
        src = sources[c['source']]
        _, digest = materialize(root, c['source'], src, work)
        if digest != src['file_sha256']:
            raise SystemExit('source %s differs from sources.json (sha256); refuse to cut' % c['source'])
        seg, gain = render(root, c, work, sources)
        out = Path(root) / 'candidates/crowd-recorded/cuts' / (c['id'] + '.wav')
        out.parent.mkdir(parents=True, exist_ok=True)
        sf.write(out, seg, RATE, subtype='PCM_16')
        measured = gaf_jobs.gaf_smoke.measure_wav(out)
        budget = PIECES[c['piece']]
        metrics, flags = sfx_candidates.screen(out, c['length'], 'one_shot', swell=budget['swell'], max_length_s=budget['max_length_s'])
        entry = {**c, 'gain_db': gain, 'file': 'candidates/crowd-recorded/cuts/%s.wav' % c['id'], 'sha256': gaf_preflight.sha256(out), 'format': '48000 Hz %d ch PCM16' % seg.shape[1],
                 'duration_s': measured['duration_s'], 'integrated_lufs': measured['integrated_lufs'] if measured['duration_s'] >= 0.4 else None, 'true_peak_dbtp': measured['true_peak_dbtp'], 'sample_peak_db': round(20 * np.log10(float(np.max(np.abs(seg * 10 ** (gain / 20))))), 1),
                 'screen': metrics, 'screen_flags': flags, 'source_author': src['author'], 'source_url': src['url'], 'license_url': src['license_url'],
                 'owner_heard': OWNER_HEARD if c['piece'].startswith('crowd') else OWNER_HEARD_ONESHOTS, 'listening': 'pending', 'approved': False}
        if c['piece'].startswith(HEARD_NOTHING):
            entry['owner_heard'] = None
        if c['piece'].startswith('crowd'):
            entry.pop('sample_peak_db')                          # keep the crowd entries exactly as recorded before the one-shot extension
        entries.append(entry)
    return entries


def verify(entries, sources):
    errors = []
    per_piece = {}
    for sid, s in sources.items():
        if s['license_url'] != CC0:
            errors.append('source %s is not CC0 (%s)' % (sid, s['license_url']))
        for key in ('author', 'url', 'title', 'file_sha256', 'retrieved') + (() if 'zip' in s else ('provenance_note', 'provenance_risk')):
            if not s.get(key):
                errors.append('source %s lacks %s' % (sid, key))
        if '/home/' in json.dumps(s):
            errors.append('source %s carries a home path' % sid)
    for e in entries:
        if e['piece'] not in PIECES:
            errors.append('%s: unknown piece %s' % (e['id'], e['piece']))
        per_piece[e['piece']] = per_piece.get(e['piece'], 0) + 1
        if e['source'] not in sources:
            errors.append('%s: unknown source %s' % (e['id'], e['source']))
        if e.get('approved') is not False or e.get('listening') != 'pending':
            errors.append('%s: only the quality gate (S4-09) may approve or pass a listening' % e['id'])
    for piece, n in per_piece.items():
        if n > MAX_CUTS_PER_PIECE:
            errors.append('%s has %d cuts (limit %d)' % (piece, n, MAX_CUTS_PER_PIECE))
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('command', choices=['build', 'verify'])
    ap.add_argument('--root', default=None, help='candidate store (default: <gaf>/output/riff-racers-s4, or $RR_GAF_ROOT)')
    args = ap.parse_args(argv)
    root = Path(args.root) if args.root else store_root()
    sources = load_sources()
    if args.command == 'build':
        import tempfile
        with tempfile.TemporaryDirectory() as work:
            entries = build(root, work)
        ff = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True).stdout.splitlines()[0]
        MANIFEST.write_text(json.dumps({'schema': 'rr-recorded-cuts/1', 'ffmpeg': ff, 'target_lufs': TARGET_LUFS, 'ceiling_db': CEILING_DB, 'cuts': entries}, indent=1, sort_keys=True) + '\n')
        for e in entries:
            lufs = '%6.1f LUFS' % e['integrated_lufs'] if e['integrated_lufs'] is not None else '  n/a (<0.4 s)'
            print('%-22s %-15s %4.2fs %s %5.1f dBTP gain %+5.1f dB  flags: %s' % (e['id'], e['kind'], e['duration_s'], lufs, e['true_peak_dbtp'], e['gain_db'], '; '.join(e['screen_flags']) or '-'))
    entries = json.loads(MANIFEST.read_text(encoding='utf-8'))['cuts']
    errors = verify(entries, sources)
    for e in errors:
        print('ERROR:', e, file=sys.stderr)
    print('verify: %s (%d cuts, %d sources)' % ('PASS' if not errors else 'FAIL', len(entries), len(sources)))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
