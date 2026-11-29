#!/usr/bin/env python3
"""Independent spot check of audio-inventory.csv (Sprint 4, S4-02). Read-only.

The inventory is measured with ffprobe/ffmpeg. This script re-reads the files WITHOUT ffmpeg's measuring filters:
  * every WAV up to 6 MB through the standard library `wave` module (sample rate, channels, duration, sample peak, sha256)
  * every 5th Ogg decoded to raw float32 by ffmpeg (sample count and sample peak counted here, in Python)
and compares both with the CSV. Exit code 1 on any mismatch.

    python3 -I tools/audio_pipeline/inventory_spotcheck.py [--csv docs/engineering/audio-sprint-4/audio-inventory.csv]
"""
import argparse, array, csv, hashlib, math, subprocess, sys, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WAV_LIMIT = 6_000_000


def peak_db(values, scale):
    peak = max((abs(v) for v in values), default=0)
    return 20 * math.log10(peak / scale) if peak else float('-inf')


def differs(measured_db, csv_value, tolerance):
    if csv_value == '':
        return measured_db != float('-inf')
    return abs(measured_db - float(csv_value)) > tolerance


def check_wavs(rows):
    bad, checked = [], 0
    for r in rows:
        if not r['path'].endswith('.wav') or int(r['size_bytes']) > WAV_LIMIT:
            continue
        with wave.open(str(ROOT / r['path'])) as w:
            frames, rate, channels, width = w.getnframes(), w.getframerate(), w.getnchannels(), w.getsampwidth()
            raw = w.readframes(frames)
        if width == 2:
            values, scale = array.array('h', raw), 32768
        elif width == 3:
            values, scale = [int.from_bytes(raw[i:i + 3], 'little', signed=True) for i in range(0, len(raw), 3)], 8388608
        else:
            bad.append((r['path'], 'sample width', width))
            continue
        checked += 1
        if (rate != int(r['sample_rate_hz']) or channels != int(r['channels']) or abs(frames / rate - float(r['duration_s'])) > .002
                or differs(peak_db(values, scale), r['sample_peak_dbfs'], .02)):
            bad.append((r['path'], 'format/duration/peak differs from the CSV'))
        if hashlib.sha256((ROOT / r['path']).read_bytes()).hexdigest() != r['sha256']:
            bad.append((r['path'], 'sha256 differs from the CSV'))
    return checked, bad


def check_oggs(rows, every=5):
    oggs = sorted((r for r in rows if r['path'].endswith('.ogg')), key=lambda r: r['path'])
    bad = []
    for r in oggs[::every]:
        raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(ROOT / r['path']), '-f', 'f32le', '-'], capture_output=True).stdout
        samples = array.array('f')
        samples.frombytes(raw)
        duration = len(samples) // int(r['channels']) / int(r['sample_rate_hz'])
        if abs(duration - float(r['duration_s'])) > .03 or differs(peak_db(samples, 1.0), r['sample_peak_dbfs'], .05):
            bad.append((r['path'], 'duration/peak differs from the CSV'))
    return len(oggs[::every]), len(oggs), bad


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('--csv', default=str(ROOT / 'docs/engineering/audio-sprint-4/audio-inventory.csv'))
    args = ap.parse_args()
    with open(args.csv, encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    wavs, bad_wav = check_wavs(rows)
    oggs, total, bad_ogg = check_oggs(rows)
    print(f'WAV  checked with the wave module: {wavs}, mismatches: {len(bad_wav)}')
    print(f'Ogg  checked by raw float32 decode: {oggs} of {total}, mismatches: {len(bad_ogg)}')
    for item in bad_wav + bad_ogg:
        print('  MISMATCH', *item)
    return 1 if bad_wav or bad_ogg else 0


if __name__ == '__main__':
    sys.exit(main())
