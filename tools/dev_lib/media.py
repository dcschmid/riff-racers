"""Evidence about a recorded MP4 from ffprobe/ffmpeg: container facts, decodability, frame timing, duplicate frames, picture content.

`recorder.start()` succeeding proves nothing about the file (Sprint 6 rule). Every number here is measured from the file itself.
"""
import json
import statistics
import subprocess
from pathlib import Path

from .common import Blocked

FRAME_W, FRAME_H = 160, 90


def _run(cmd, **kwargs):
    try:
        return subprocess.run(cmd, capture_output=True, **kwargs)
    except FileNotFoundError:
        raise Blocked(cmd[0] + ' is not installed')


def probe(path):
    out = _run(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_streams', '-show_format', str(path)])
    if out.returncode:
        return {'error': out.stderr.decode(errors='replace')[:400]}
    data = json.loads(out.stdout)
    video = next((s for s in data.get('streams', []) if s.get('codec_type') == 'video'), {})
    return {'codec': video.get('codec_name'), 'profile': video.get('profile'), 'pix_fmt': video.get('pix_fmt'), 'width': video.get('width'),
            'height': video.get('height'), 'r_frame_rate': video.get('r_frame_rate'), 'avg_frame_rate': video.get('avg_frame_rate'),
            'nb_frames': int(video['nb_frames']) if video.get('nb_frames') else None, 'duration': float(data['format']['duration']) if data.get('format', {}).get('duration') else None,
            'size': int(data['format']['size']) if data.get('format', {}).get('size') else None, 'streams': [s.get('codec_type') for s in data.get('streams', [])],
            'color_range': video.get('color_range'), 'color_space': video.get('color_space')}


def decode_errors(path):
    """Bitstream decode errors. Decoding to raw gray frames (not to the `null` muxer): the recorder's timestamps are variable-frame-rate, and the null
    muxer then prints harmless "non monotonically increasing dts" lines that are no decode problem (docs/engineering/sprint-6/04-mp4-recorder.md)."""
    out = _run(['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:v', '-vf', 'scale=64:36', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'])
    return [line for line in out.stderr.decode(errors='replace').splitlines() if line.strip()] + ([] if out.returncode == 0 else ['ffmpeg exit %d' % out.returncode])


def timing(path):
    """Presentation-time statistics of the video packets: the real capture rate and gaps (dropped frames)."""
    out = _run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'packet=pts_time', '-of', 'csv=p=0', str(path)])
    stamps = sorted(float(x) for x in out.stdout.decode().split() if x.replace('.', '', 1).replace('-', '', 1).isdigit())
    if len(stamps) < 3:
        return {'packets': len(stamps)}
    gaps = [b - a for a, b in zip(stamps, stamps[1:])]
    median = statistics.median(gaps)
    span = stamps[-1] - stamps[0]
    return {'packets': len(stamps), 'span_s': round(span, 3), 'effective_fps': round((len(stamps) - 1) / span, 2) if span else None,
            'median_gap_ms': round(median * 1000, 2), 'max_gap_ms': round(max(gaps) * 1000, 2),
            'gaps_over_1_5x_median': sum(1 for g in gaps if g > 1.5 * median)}


def frames(path):
    """Content statistics from the decoded picture (160x90 gray): duplicate consecutive frames and how much of the picture is not black."""
    out = _run(['ffmpeg', '-v', 'error', '-i', str(path), '-vf', 'scale=%d:%d:flags=area,format=gray' % (FRAME_W, FRAME_H), '-f', 'rawvideo', '-'])
    size = FRAME_W * FRAME_H
    data = out.stdout
    count = len(data) // size
    if not count:
        return {'decoded_frames': 0}
    duplicates = sum(1 for i in range(1, count) if data[i * size:(i + 1) * size] == data[(i - 1) * size:i * size])
    middle = data[(count // 2) * size:(count // 2 + 1) * size]
    return {'decoded_frames': count, 'duplicate_consecutive': duplicates, 'unique_ratio': round(1 - duplicates / max(1, count - 1), 4),
            'middle_mean_luma': round(sum(middle) / size, 1), 'middle_non_black_fraction': round(sum(1 for v in middle if v > 16) / size, 4)}


def extract_frame(path, at_seconds, dest):
    out = _run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % at_seconds, '-i', str(path), '-frames:v', '1', str(dest)])
    return out.returncode == 0 and Path(dest).is_file()


def verify(path, expect_fps=None, expect_size=None, fps_tolerance=0.15):
    """One report with PASS/FAIL per check; nothing is assumed from the request that produced the file."""
    info = probe(path)
    report = {'file': str(path), 'probe': info, 'checks': {}}
    if 'error' in info:
        report['checks']['container'] = 'FAIL: ' + info['error']
        report['verdict'] = 'FAIL'
        return report
    errors = decode_errors(path)
    report['decode_errors'] = errors[:10]
    report['timing'] = timing(path)
    report['frames'] = frames(path)
    checks = report['checks']
    checks['codec_h264'] = 'PASS' if info['codec'] == 'h264' else 'FAIL: %s' % info['codec']
    checks['decodes_without_errors'] = 'PASS' if not errors else 'FAIL: %d messages' % len(errors)
    checks['video_only'] = 'PASS' if info['streams'] == ['video'] else 'NOTE: streams %s' % info['streams']
    if expect_size:
        checks['resolution'] = 'PASS' if (info['width'], info['height']) == tuple(expect_size) else 'FAIL: %sx%s' % (info['width'], info['height'])
    eff = report['timing'].get('effective_fps')
    if expect_fps and eff:
        checks['effective_fps'] = 'PASS' if abs(eff - expect_fps) <= expect_fps * fps_tolerance else 'FAIL: %.2f vs %d requested' % (eff, expect_fps)
    content = report['frames']
    checks['picture_not_black'] = 'PASS' if content.get('middle_non_black_fraction', 0) > 0.05 else 'FAIL: %s' % content.get('middle_non_black_fraction')
    checks['has_frames'] = 'PASS' if (content.get('decoded_frames') or 0) > 3 else 'FAIL'
    report['verdict'] = 'PASS' if all(v.startswith(('PASS', 'NOTE')) for v in checks.values()) else 'FAIL'
    return report
