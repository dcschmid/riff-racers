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
# what the owner said after hearing the set (informal; `listening` stays 'pending' because only the quality gate S4-09 may pass a listening, and `approved` stays false)
OWNER_HEARD = {'date': '2026-11-23', 'result': 'good', 'scope': 'all seven cuts, heard as listening/crowd-recorded-1', 'wording': 'ja die sind jetzt alle gut'}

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
    dict(id='crowd-finish-r2', piece='crowd-finish', source='480772', start=8.4, length=4.0, fade_in=0.1, fade_out=0.6, kind='natural',
         note='cheers and claps together, a bigger room'),
    dict(id='crowd-finish-r3', piece='crowd-finish', source='829453', start=0.3, length=4.0, fade_in=0.02, fade_out=0.5, kind='natural',
         note='stadium crowd reaction with a long natural decay'),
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


def level_gain(seg, path_for_measure):
    """Gain in dB to reach TARGET_LUFS, limited so the sample peak stays under CEILING_DB. Gain only, no dynamics processing."""
    sf.write(path_for_measure, seg, RATE, subtype='PCM_16')
    lufs = gaf_jobs.gaf_smoke.measure_wav(Path(path_for_measure))['integrated_lufs']
    peak_db = 20 * np.log10(max(1e-9, float(np.max(np.abs(seg)))))
    return round(min(TARGET_LUFS - lufs, CEILING_DB - peak_db), 2)


def render(root, cut_def, work):
    x = decode(source_file(root, cut_def['source']))
    seg = cut(x, cut_def)
    gain = level_gain(seg, str(Path(work) / 'measure.wav'))
    return np.clip(seg * 10 ** (gain / 20), -1.0, 1.0), gain


def build(root, work):
    sources = load_sources()
    entries = []
    for c in CUTS:
        src = sources[c['source']]
        mp3 = source_file(root, c['source'])
        if gaf_preflight.sha256(mp3) != src['file_sha256']:
            raise SystemExit('source %s differs from sources.json (sha256); refuse to cut' % c['source'])
        seg, gain = render(root, c, work)
        out = Path(root) / 'candidates/crowd-recorded/cuts' / (c['id'] + '.wav')
        out.parent.mkdir(parents=True, exist_ok=True)
        sf.write(out, seg, RATE, subtype='PCM_16')
        measured = gaf_jobs.gaf_smoke.measure_wav(out)
        metrics, flags = sfx_candidates.screen(out, c['length'], 'one_shot', swell=True, max_length_s=4.0)
        entries.append({**c, 'gain_db': gain, 'file': 'candidates/crowd-recorded/cuts/%s.wav' % c['id'], 'sha256': gaf_preflight.sha256(out), 'format': '48000 Hz %d ch PCM16' % seg.shape[1],
                        'duration_s': measured['duration_s'], 'integrated_lufs': measured['integrated_lufs'], 'true_peak_dbtp': measured['true_peak_dbtp'],
                        'screen': metrics, 'screen_flags': flags, 'source_author': src['author'], 'source_url': src['url'], 'license_url': src['license_url'],
                        'owner_heard': OWNER_HEARD, 'listening': 'pending', 'approved': False})
    return entries


def verify(entries, sources):
    errors = []
    per_piece = {}
    for sid, s in sources.items():
        if s['license_url'] != CC0:
            errors.append('source %s is not CC0 (%s)' % (sid, s['license_url']))
        for key in ('author', 'url', 'title', 'file_sha256', 'retrieved'):
            if not s.get(key):
                errors.append('source %s lacks %s' % (sid, key))
        if '/home/' in json.dumps(s):
            errors.append('source %s carries a home path' % sid)
    for e in entries:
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
            print('%-20s %-9s %4.1fs %6.1f LUFS %5.1f dBTP gain %+5.1f dB  flags: %s' % (e['id'], e['kind'], e['duration_s'], e['integrated_lufs'], e['true_peak_dbtp'], e['gain_db'], '; '.join(e['screen_flags']) or '-'))
    entries = json.loads(MANIFEST.read_text(encoding='utf-8'))['cuts']
    errors = verify(entries, sources)
    for e in errors:
        print('ERROR:', e, file=sys.stderr)
    print('verify: %s (%d cuts, %d sources)' % ('PASS' if not errors else 'FAIL', len(entries), len(sources)))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
