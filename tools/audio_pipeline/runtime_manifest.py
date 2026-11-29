#!/usr/bin/env python3
"""S4-36: the audio that the game really ships (the runtime manifest), measured from the build and the files it was built from.

What is IN the bundle is not what is in the repository: the repository holds masters (WAV), sources, candidates and old continuous tracks; Defold packs only what the collections reach.
This tool reads the resource graph of the last `./tools/defold build` (build/default/game.graph.json) and the archive index (game.arci), takes every sound data resource (.oggc / .wavc / .opusc)
that the archive holds and writes ONE ROW PER FILE: where it comes from, what it is (codec, rate, channels, duration, bitrate, loudness, peaks), what it costs (bytes in the archive, the
PCM it decodes to, which scenes keep it resident), what it is for (registry ids, music cues, components, looping or not) and what is wrong with it (findings): the format, the silence at its edges,
the seam of a loop. Nothing is written into the game; the outputs are docs/engineering/audio-sprint-4/audio-runtime-manifest.csv and audio-runtime-report.json.

    .cache/ui-qa/bin/python tools/audio_pipeline/runtime_manifest.py build          # writes both files (needs the build, ffmpeg, ffprobe, soundfile, numpy)
    .cache/ui-qa/bin/python tools/audio_pipeline/runtime_manifest.py check          # compares the committed files with a fresh run; exit 1 on a difference

The limits of the checks are mine and written down in THRESHOLDS with the reason; a finding is a number outside them, never a guess.
"""
import argparse
import collections
import csv
import hashlib
import json
import math
import re
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory  # noqa: E402  (the measurement of S4-02: ffprobe + ffmpeg ebur128/astats)

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / 'docs/engineering/audio-sprint-4'
CSV_PATH = DOCS / 'audio-runtime-manifest.csv'
REPORT_PATH = DOCS / 'audio-runtime-report.json'
BUILD = ROOT / 'build/default'
SOUND_EXT = ('.oggc', '.wavc', '.opusc')

# The limits. Each one says why; the first group is the format contract of the project (docs/audio.md, tools/audio_pipeline/vorbis.py), the rest is what an ear or a mixer notices.
THRESHOLDS = {
    'codec': 'vorbis',              # the decoder of the engine build (stb_vorbis) and of every file the gate approved; Opus has no verified decoder path (03-audio-assets.md section 17)
    'sample_rate_hz': 44100,        # the project standard; the device runs at 48 kHz and the engine resamples (S4-03 baseline), so a second rate would only add a converter
    'channels_music': 2,            # music is stereo
    'channels_other': 1,            # effects, loops and ambience are mono: their stereo image is the pan (S4-35)
    'silence_dbfs': -60.0,          # below this a sample is "silence" for the edges
    'loop_edge_silence_ms': 5.0,    # a loop that starts or ends with more than 5 ms of silence has an audible hole at every wrap (the wrap is sample-exact in the engine)
    'oneshot_lead_ms': 25.0,        # more than ~25 ms of nothing before the attack is latency the player feels as lag
    'oneshot_tail_ms': 250.0,       # more than 250 ms of digital silence at the end is bytes for nothing (small, but it also holds a voice slot)
    'master_seam_ratio': 1.0,       # the WAV master of a loop: |x[0] - straight-line guess from the last two samples| over the 99th percentile of the same miss inside the file. Above 1 the pipeline's crossfade did not close the loop
    'seam_vs_codec_error': 1.0,     # the Vorbis file's wrap step over the largest difference between the file and its master: a step bigger than the codec's own error anywhere in the file is a seam defect; a smaller one is codec noise
    'seam_ratio_without_master': 6.0,  # no master to measure the codec error against: the wrap step over the file's own roughness (the wraps measured in this project are 0.0 to 1.9 apart from one engine loop, 10.5 at q6, 1.5 at q4)
    'seam_level_db': 3.0,           # 250 ms RMS before the seam against 250 ms after it: 3 dB is the smallest level step heard as a pump, and it only counts when it is also larger than EVERY step between neighbouring windows inside the file by 1 dB (then the wrap is the one place where the level jumps; a 95th percentile would flag 5 % of all seams by chance)
    'seam_level_music_db': 6.0,     # music loops are whole pieces that restart: 1 s windows, a step of 6 dB or more that is also larger than every step inside the piece is listed as a NOTE (for the ear, not a defect)
    'long_resident_bytes': 1 << 20, # a file over 1 MiB is a candidate for streaming (the cache is 4 MiB, the chunk 256 KiB)
}
COLUMNS = ['bundle_path', 'source_path', 'source_tracked', 'source_sha256', 'build_matches_source', 'archive_bytes', 'archive_stored_bytes',
           'class', 'container', 'codec', 'sample_rate_hz', 'channels', 'duration_s', 'bitrate_kbps', 'integrated_lufs', 'true_peak_dbtp', 'sample_peak_dbfs',
           'lead_silence_ms', 'tail_silence_ms', 'loop', 'master_seam_ratio', 'seam_vs_codec_error', 'seam_level_db', 'seam_level_max_internal_db', 'pcm16_bytes', 'size_vs_pcm16', 'components', 'groups',
           'registry_ids', 'music_cues', 'scopes', 'stream_class', 'findings', 'notes']


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------------------------------------- the build
def load_graph():
    graph_path = BUILD / 'game.graph.json'
    if not graph_path.is_file() or not (BUILD / 'game.arci').is_file():
        raise SystemExit('no build: run ./tools/defold build first (needs build/default/game.graph.json and game.arci)')
    graph = json.loads(graph_path.read_text())
    return {n['path']: n for n in graph}


def load_archive_index():
    """digest (hex) -> (bytes, stored bytes): the archive index (version 6): header, 64-byte hash slots, 16-byte entries (flags, offset, size, stored size or 0xffffffff when not compressed)."""
    data = (BUILD / 'game.arci').read_bytes()
    count, entries, hashes, hash_length = struct.unpack('>IIII', data[16:32])
    index = {}
    for i in range(count):
        digest = data[hashes + i * 64: hashes + i * 64 + hash_length].hex()
        flags, offset, size, stored = struct.unpack('>IIII', data[entries + i * 16: entries + i * 16 + 16])
        index[digest] = (size, size if stored == 0xffffffff else stored)
    return index


def closure(nodes, path, follow_proxy, seen=None):
    seen = set() if seen is None else seen
    if path in seen:
        return seen
    seen.add(path)
    node = nodes.get(path)
    if node is None:
        return seen
    for child in node['children']:
        if path.endswith('.collectionproxyc') and not follow_proxy:
            continue
        closure(nodes, child, follow_proxy, seen)
    return seen


def scopes_of(nodes):
    """The sets of sound data that are resident together: the shell (the app collection without its proxies) and, with it, one race collection behind its proxy."""
    shell = {p for p in closure(nodes, '/game/app/app.collectionc', False) if p.endswith(SOUND_EXT)}
    scopes = {'shell': shell}
    for path in sorted(nodes):
        m = re.match(r'/game/app/race_(\w+)\.collectionproxyc$', path)
        if m:
            scopes['race_' + m.group(1)] = {p for p in closure(nodes, path, True) if p.endswith(SOUND_EXT)}
    return scopes


# ------------------------------------------------------------------------------------------------------------------------------ the references
def parse_sound_files():
    out = {}
    for p in ROOT.glob('game/**/*.sound'):
        out['/' + p.relative_to(ROOT).as_posix() + 'c'] = inventory.parse_sound(p.relative_to(ROOT).as_posix())
    return out


def registry_maps():
    """source path (.ogg) -> registry ids, music cues."""
    ids = collections.defaultdict(list)
    sounds = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
    for sid, entry in sounds.items():
        for asset in entry.get('variants') or [entry['asset']]:
            ids[re.sub(r'\.wav$', '.ogg', asset).lstrip('/')].append(sid)
    cues = collections.defaultdict(list)
    music = json.loads((ROOT / 'game/content/audio/music.json').read_text())
    for cid, entry in music['cues'].items():
        if 'alias' in entry:
            continue
        cues[entry['asset'].lstrip('/')].append(cid)
    return ids, cues


# ----------------------------------------------------------------------------------------------------------------------------------- the audio
def decode(path):
    import soundfile as sf
    data, rate = sf.read(str(path), dtype='float64', always_2d=True)
    return data, rate


def edges(data, rate):
    """Milliseconds of silence (all channels under the silence level) before the first and after the last sound sample."""
    import numpy as np
    level = 10 ** (THRESHOLDS['silence_dbfs'] / 20)
    loud = np.abs(data).max(axis=1) >= level
    if not loud.any():
        return 1000.0 * len(data) / rate, 1000.0 * len(data) / rate
    first = int(np.argmax(loud))
    last = len(loud) - 1 - int(np.argmax(loud[::-1]))
    return 1000.0 * first / rate, 1000.0 * (len(loud) - 1 - last) / rate


def wrap_miss(data):
    """How far the first sample is from the straight-line guess made from the last two (worst channel), and the same miss as a multiple of the 99th percentile of the file's own misses (its roughness)."""
    import numpy as np
    worst, ratio = 0.0, 0.0
    for c in range(data.shape[1]):
        x = data[:, c]
        scale = float(np.percentile(np.abs(x[2:] - 2 * x[1:-1] + x[:-2]), 99)) + 1e-9
        miss = abs(x[0] - (2 * x[-1] - x[-2]))
        worst, ratio = max(worst, miss), max(ratio, miss / scale)
    return worst, ratio


def level_step(data, rate, window_s):
    """RMS (dB) of the last window minus the first window, and the largest step between neighbouring windows inside the file."""
    import numpy as np
    n = int(rate * window_s)
    frames = len(data) // n
    rms = np.array([np.sqrt(np.mean(data[i * n:(i + 1) * n] ** 2)) + 1e-9 for i in range(frames)])
    db = 20 * np.log10(rms)
    steps = np.abs(np.diff(db))
    return float(db[-1] - db[0]), float(steps.max()) if len(steps) else 0.0


def classify(rel, looping, duration):
    if '/music/' in rel:
        return 'music-loop' if looping else 'music'
    if looping:
        return 'loop'
    return 'one-shot' if duration < 3.0 else 'long'


def row_for(path, nodes, archive, refs, scopes, sound_defs):
    node = nodes[path]
    rel = path.lstrip('/')
    source_rel = re.sub(r'c$', '', rel)                      # .oggc -> .ogg
    source = ROOT / source_rel
    row = {c: '' for c in COLUMNS}
    row.update(bundle_path=path, source_path=source_rel)
    findings, notes = [], []
    tracked = subprocess.run(['git', '-C', str(ROOT), 'ls-files', '--error-unmatch', source_rel], capture_output=True, text=True).returncode == 0
    row['source_tracked'] = 'yes' if tracked else 'no'
    if not tracked:
        findings.append('NOT_TRACKED')
    if not source.is_file():
        findings.append('NO_SOURCE_FILE')
        row['findings'] = ' '.join(findings)
        return row
    row['source_sha256'] = sha256(source)
    built = BUILD / rel
    size, stored = archive.get(node['hexDigest'], (None, None))
    row['archive_bytes'], row['archive_stored_bytes'] = size if size is not None else '', stored if stored is not None else ''
    measured = inventory.measure(source_rel)
    for key in ('container', 'codec', 'sample_rate_hz', 'channels', 'duration_s', 'bitrate_kbps', 'integrated_lufs', 'true_peak_dbtp', 'sample_peak_dbfs'):
        row[key] = measured.get(key, '')
    if measured.get('decode_ok') != 'yes':
        findings.append('DECODE_FAILED')
    parents = sorted(p for p, n in nodes.items() if path in n['children'] and p.endswith('.soundc'))
    loops = {sound_defs.get(p, {}).get('looping', '0') == '1' for p in parents}
    looping = loops == {True}
    row['loop'] = 'mixed' if len(loops) > 1 else ('yes' if True in loops else 'no')       # mixed: one file used both ways (a preview and the loop): the seam matters for the looping components
    row['components'] = len(parents)
    row['groups'] = ' '.join(sorted({sound_defs.get(p, {}).get('group', '').strip('"') for p in parents} - {''}))
    row['registry_ids'] = ' '.join(sorted(set(refs[0].get(source_rel, []))))
    row['music_cues'] = ' '.join(sorted(set(refs[1].get(source_rel, []))))
    row['scopes'] = ' '.join(name for name, members in scopes.items() if path in members)
    row['class'] = classify(source_rel, True in loops, float(row['duration_s'] or 0))
    # the format contract
    is_music = '/music/' in source_rel
    if row['codec'] != THRESHOLDS['codec'] or row['container'] != 'ogg':
        findings.append('FORMAT_CODEC')
    if row['sample_rate_hz'] != THRESHOLDS['sample_rate_hz']:
        findings.append('FORMAT_RATE')
    if row['channels'] != (THRESHOLDS['channels_music'] if is_music else THRESHOLDS['channels_other']):
        findings.append('FORMAT_CHANNELS')
    data, rate = decode(source)
    built_data, built_rate = decode(built) if built.is_file() else (None, None)
    import numpy as np
    row['build_matches_source'] = 'yes' if built_data is not None and built_rate == rate and built_data.shape == data.shape and np.array_equal(built_data, data) else 'NO'    # the builder strips the comment header, the audio is identical
    if row['build_matches_source'] != 'yes':
        findings.append('BUILD_MISMATCH')
    lead, tail = edges(data, rate)
    row['lead_silence_ms'], row['tail_silence_ms'] = round(lead, 1), round(tail, 1)
    row['pcm16_bytes'] = len(data) * data.shape[1] * 2
    if row['archive_bytes']:
        row['size_vs_pcm16'] = round(row['pcm16_bytes'] / row['archive_bytes'], 1)
    if True in loops:
        if max(lead, tail) > THRESHOLDS['loop_edge_silence_ms']:
            findings.append('LOOP_EDGE_SILENCE')
        miss, ratio = wrap_miss(data)
        master = source.with_suffix('.wav')
        master_tracked = master.is_file() and subprocess.run(['git', '-C', str(ROOT), 'ls-files', '--error-unmatch', master.relative_to(ROOT).as_posix()], capture_output=True).returncode == 0
        if master_tracked:
            reference, ref_rate = decode(master)
            if ref_rate == rate and reference.shape == data.shape:
                _, master_ratio = wrap_miss(reference)
                codec_error = float(np.abs(data - reference).max()) + 1e-9
                row['master_seam_ratio'], row['seam_vs_codec_error'] = round(master_ratio, 2), round(miss / codec_error, 2)
                if master_ratio > THRESHOLDS['master_seam_ratio']:
                    findings.append('LOOP_MASTER_SEAM')
                if miss / codec_error > THRESHOLDS['seam_vs_codec_error']:
                    findings.append('LOOP_SEAM_CLICK')
                elif ratio > 6.0:
                    notes.append('wrap step %.1f x the file roughness but inside the codec error' % ratio)
        else:
            notes.append('no tracked master: wrap judged by the roughness ratio (%.1f)' % ratio)
            if ratio > THRESHOLDS['seam_ratio_without_master']:
                findings.append('LOOP_SEAM_CLICK')
        window = 1.0 if is_music else 0.25
        step, internal = level_step(data, rate, window)
        row['seam_level_db'], row['seam_level_max_internal_db'] = round(step, 2), round(internal, 2)
        limit = THRESHOLDS['seam_level_music_db'] if is_music else THRESHOLDS['seam_level_db']
        if abs(step) > max(limit, internal + 1.0):
            (notes if is_music else findings).append('MUSIC_LOOP_RESTART_STEP' if is_music else 'LOOP_SEAM_LEVEL')
    elif not is_music:
        if lead > THRESHOLDS['oneshot_lead_ms']:
            notes.append('LEAD_SILENCE')
        if tail > THRESHOLDS['oneshot_tail_ms']:
            notes.append('TAIL_SILENCE')
    row['stream_class'] = 'stream-candidate' if (row['archive_bytes'] or 0) > THRESHOLDS['long_resident_bytes'] else 'resident'
    row['findings'] = ' '.join(findings)
    row['notes'] = ' '.join(notes)
    return row


def build_rows():
    nodes = load_graph()
    archive = load_archive_index()
    scopes = scopes_of(nodes)
    sound_defs = parse_sound_files()
    refs = registry_maps()
    paths = sorted(p for p in nodes if p.endswith(SOUND_EXT))
    rows = []
    for path in paths:
        rows.append(row_for(path, nodes, archive, refs, scopes, sound_defs))
    return rows, nodes, archive, scopes


def aggregate(rows, nodes, archive, scopes):
    """The numbers of the report: sizes by class, the resident sets, the share of the archive, the findings."""
    total_archive = (BUILD / 'game.arcd').stat().st_size
    by_class = collections.OrderedDict()
    for r in rows:
        d = by_class.setdefault(r['class'], {'files': 0, 'bytes': 0, 'seconds': 0.0, 'pcm16_bytes': 0})
        d['files'] += 1
        d['bytes'] += int(r['archive_bytes'] or 0)
        d['seconds'] += float(r['duration_s'] or 0)
        d['pcm16_bytes'] += int(r['pcm16_bytes'] or 0)
    for d in by_class.values():
        d['seconds'] = round(d['seconds'], 1)
    size_of = {r['bundle_path']: int(r['archive_bytes'] or 0) for r in rows}
    resident = {}
    shell = scopes['shell']
    for name, members in scopes.items():
        if name == 'shell':
            continue
        both = shell | members
        resident[name] = {'files': len(both), 'bytes': sum(size_of[p] for p in both)}
    resident['shell'] = {'files': len(shell), 'bytes': sum(size_of[p] for p in shell)}
    findings = collections.Counter(code for r in rows for code in r['findings'].split() if code)
    notes = collections.Counter(code for r in rows for code in r['notes'].split() if code.isupper())
    return {
        'thresholds': THRESHOLDS,
        'archive_bytes': total_archive,
        'audio_files': len(rows),
        'audio_bytes': sum(size_of.values()),
        'audio_share_of_archive_pct': round(100 * sum(size_of.values()) / total_archive, 1),
        'stored_bytes': sum(int(r['archive_stored_bytes'] or 0) for r in rows),
        'by_class': by_class,
        'resident_sets': resident,
        'resident_max': max((v for k, v in resident.items() if k != 'shell'), key=lambda v: v['bytes']),
        'stream_candidates': [{'path': r['bundle_path'], 'bytes': int(r['archive_bytes'])} for r in rows if r['stream_class'] == 'stream-candidate'],
        'findings': dict(sorted(findings.items())),
        'notes': dict(sorted(notes.items())),
        'files_with_findings': sum(1 for r in rows if r['findings']),
    }


def write(rows, report, csv_path=CSV_PATH, report_path=REPORT_PATH):
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    report_path.write_text(json.dumps(report, indent=1, sort_keys=False) + '\n', encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('action', choices=('build', 'check'))
    ap.add_argument('--out', help='directory for the two files (default: docs/engineering/audio-sprint-4)')
    args = ap.parse_args()
    rows, nodes, archive, scopes = build_rows()
    report = aggregate(rows, nodes, archive, scopes)
    out = Path(args.out) if args.out else DOCS
    if args.action == 'build':
        out.mkdir(parents=True, exist_ok=True)
        write(rows, report, out / CSV_PATH.name, out / REPORT_PATH.name)
        print('%d runtime audio files, %.2f MB of %.2f MB archive (%.1f %%), findings: %s' % (len(rows), report['audio_bytes'] / 1e6, report['archive_bytes'] / 1e6, report['audio_share_of_archive_pct'], report['findings'] or 'none'))
        return 0
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp)
        write(rows, report, fresh / CSV_PATH.name, fresh / REPORT_PATH.name)
        committed = Path(args.out) if args.out else DOCS
        same = (fresh / CSV_PATH.name).read_bytes() == (committed / CSV_PATH.name).read_bytes() and (fresh / REPORT_PATH.name).read_bytes() == (committed / REPORT_PATH.name).read_bytes()
    print('manifest %s' % ('current' if same else 'DIFFERS from a fresh run'))
    return 0 if same else 1


if __name__ == '__main__':
    sys.exit(main())
