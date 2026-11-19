#!/usr/bin/env python3
"""Sprint 3 / AP-07: stills of the drift smoke from the real game, at exact moments of a real drift.

The game's own capture setup (tools/dev_lib/capture_studio.py: boot_mode=race, autoplay, seed 731, twelve karts, the media director of game/main/devcap.lua) is recorded with ffmpeg x11grab (60 fps)
on the PRIVATE nested display; the director's CAPEV lines give the wall-clock time of every `drift_start` of every kart (racing.cap_log), its CAP samples (10 Hz) the drift flag per kart. One camera
cut at a known race time (CAPCAM line) is found in the video by scene detection and fixes the offset between the game's wall clock and the video, so a frame can be cut at "kart 1, .15 s after its
drift started" to within a frame or two. Run it once per build (the old and the new smoke), then `sheet` puts two builds side by side.

  tools/vfx_drift_capture.py capture --label new --out DIR [--track razorline_riot] [--seconds 40] [--rig rear34] [--kart 1]
  tools/vfx_drift_capture.py sheet --old DIR_OLD --new DIR_NEW --out FILE.png

Output of `capture`: DIR/<label>.mp4 (the take), DIR/<label>.json (events, cut offset, chosen frames), DIR/<label>_e<episode>_<start|end>_<ms>.png. Exit code 2 = BLOCKED.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json  # noqa: E402
from dev_lib.capture_studio import BASE, grab_command, sh  # noqa: E402

FPS = 60
LINE = re.compile(r'\b(CAPEV|CAPCAM|CAPSPARK|CAPJUMP|CAP) (\{.*\})\s*$')      # the engine prefixes every print with `DEBUG:SCRIPT: `
START_OFFSETS = (0.05, 0.15, 0.30, 0.50, 0.80, 1.50)      # seconds after the drift started
END_OFFSETS = (0.0, 0.30, 0.60, 1.00)         # seconds after the drift ended


def parse_log(text, kart):
    events, cams, samples = [], [], []
    for line in text.splitlines():
        found = LINE.search(line)
        if not found:
            continue
        tag = found.group(1)
        try:
            data = json.loads(found.group(2))
        except ValueError:
            continue
        if tag == 'CAPEV' and data.get('e') == 'drift_start':
            events.append({'driver': data.get('driver_id'), 't': data.get('t'), 'w': data.get('w')})
        elif tag == 'CAPCAM':
            cams.append(data)
        elif tag == 'CAP':
            row = next((r for r in data.get('k', []) if r[0] == kart), None)
            if row:
                samples.append({'t': data['t'], 'w': data['w'], 'drifting': bool(row[7]), 'speed': row[5], 'airborne': bool(row[6]), 'frame': data.get('frame')})
    return events, cams, samples


def drift_episodes(events, samples, kart):
    """Drifts of one kart: start from the event (exact), end from the 10 Hz samples (a tenth of a second); a drift that flickers (gap < .35 s) is one."""
    starts = [e for e in events if e['driver'] == kart]
    out = []
    for e in starts:
        end = None
        for s in samples:
            if s['t'] > e['t'] + 0.05 and not s['drifting']:
                end = s
                break
        if end is None:
            continue
        # a restart within .35 s of this end belongs to the same drift
        again = [x for x in starts if end['t'] <= x['t'] <= end['t'] + .35]
        out.append({'start_t': e['t'], 'start_w': e['w'], 'end_t': end['t'], 'end_w': end['w'], 'duration': round(end['t'] - e['t'], 2), 'flicker_restart': bool(again),
                    'speed': next((s['speed'] for s in samples if s['t'] >= e['t']), None)})
    return out


def cut_times(video, threshold=0.25):
    done = sh('ffmpeg', '-v', 'info', '-i', str(video), '-vf', "select='gt(scene,%s)',showinfo" % threshold, '-an', '-f', 'null', '-')
    return [float(m) for m in re.findall(r'pts_time:([\d.]+)', done.stderr)]


def cut_frame(video, time_s, dest):
    """One frame at `time_s` (ffmpeg seeks to the keyframe before it and decodes up to the exact frame: frame accurate, and fast on a long take)."""
    done = sh('ffmpeg', '-v', 'error', '-y', '-ss', '%.4f' % max(0.0, time_s), '-i', str(video), '-frames:v', '1', str(dest))
    return done.returncode == 0 and Path(dest).is_file()


def capture(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cut_at = args.seconds - 8          # the calibration cut sits near the end: drifts before it are all usable
    plan = '0:@%d:%s;%d:@%d:wide;%d:@%d:%s' % (args.kart, args.rig, cut_at, args.kart, cut_at + 1.5, args.kart, args.rig)
    configs = [*BASE, 'racing.track=' + args.track, 'racing.difficulty=headliner', 'racing.weather=off', 'racing.cap_plan=' + plan, 'racing.cap_log=1']
    result = {'label': args.label, 'track': args.track, 'seconds': args.seconds, 'plan': plan, 'configs': configs, 'host': host_facts()}
    size = (1280, 720)
    video = out / (args.label + '.mp4')
    if args.reuse:                                  # analyse a take that exists (no new recording)
        old = json.loads((out / (args.label + '.json')).read_text())
        t0, log = old['ffmpeg']['grab_started'], (out / (args.label + '-engine.log')).read_text(errors='replace')
        result['ffmpeg'] = old['ffmpeg']
    else:
        with Engine(out, configs=configs, size=size) as engine:
            engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"racing"', 240, 'racing phase')
            time.sleep(1)
            t0 = time.time()
            run = sh(*grab_command(engine.x.display, size, FPS, args.seconds, video))
            result['ffmpeg'] = {'returncode': run.returncode, 'stderr': run.stderr[:300], 'wall_s': round(time.time() - t0, 2), 'grab_started': round(t0, 3)}
            log = engine.log()
        (out / (args.label + '-engine.log')).write_text(log)
    events, cams, samples = parse_log(log, args.kart)
    result['cam_lines'] = cams
    cut_w = next((c['w'] for c in cams if str(c.get('mode', '')).endswith('wide')), None)
    cuts = cut_times(video)
    result['scene_cuts_s'] = cuts
    if cut_w is None or not cuts:
        result['status'] = 'BLOCKED: no camera cut found'
        write_json(out / (args.label + '.json'), result)
        raise Blocked(result['status'])
    expect = cut_w - t0
    cut_v = min(cuts, key=lambda c: abs(c - expect))
    offset = cut_v - cut_w                    # video time = wall time + offset
    result['sync'] = {'cut_wall': cut_w, 'cut_video_s': cut_v, 'expected_video_s': round(expect, 3), 'offset': round(offset, 4), 'grab_latency_s': round(cut_v - expect, 3)}
    episodes = drift_episodes(events, samples, args.kart)
    result['episodes'] = episodes
    result['drift_start_events'] = {'kart %s' % d: sum(1 for e in events if e['driver'] == d) for d in sorted({e['driver'] for e in events if e['driver']})}
    chosen = [e for e in episodes if e['duration'] >= 1.2 and not e['flicker_restart'] and e['start_t'] < cut_at - 2][:args.episodes]
    result['frames'] = []
    for index, e in enumerate(chosen):
        for kind, base, offsets in (('start', e['start_w'], START_OFFSETS), ('end', e['end_w'], END_OFFSETS)):
            for off in offsets:
                vt = base + off + offset
                name = '%s_e%d_%s_%03d.png' % (args.label, index + 1, kind, int(round(off * 1000)))
                ok = cut_frame(video, vt, out / name) if 0 <= vt <= args.seconds else False
                result['frames'].append({'episode': index + 1, 'kind': kind, 'offset_s': off, 'video_s': round(vt, 3), 'file': name, 'ok': ok})
    write_json(out / (args.label + '.json'), result)
    print(json.dumps({k: result[k] for k in ('sync', 'drift_start_events')}, indent=1))
    print('episodes of kart %d with >= 1.2 s: %d, frames: %d' % (args.kart, len(chosen), len([f for f in result['frames'] if f['ok']])))
    return 0


def sheet(args):
    from PIL import Image, ImageDraw
    old, new = json.loads((Path(args.old) / 'old.json').read_text()), json.loads((Path(args.new) / 'new.json').read_text())
    wanted = [r.split(':') for r in args.rows.split(',')] if args.rows else [('start', o) for o in START_OFFSETS] + [('end', o) for o in END_OFFSETS]
    rows = []
    for kind, off in wanted:
        off = float(off)

        def pick(doc, folder):
            f = next((x for x in doc['frames'] if x['episode'] == args.episode and x['kind'] == kind and abs(x['offset_s'] - off) < 1e-6 and x['ok']), None)
            return Path(folder) / f['file'] if f else None
        rows.append(('drift start' if kind == 'start' else 'drift end', off, pick(old, args.old), pick(new, args.new)))
    w, h = args.width, int(args.width * 9 / 16)
    canvas = Image.new('RGB', (2 * w + 3 * 8, len(rows) * (h + 22) + 8), (18, 18, 20))
    draw = ImageDraw.Draw(canvas)
    for i, (title, off, a, b) in enumerate(rows):
        y = 8 + i * (h + 22)
        draw.text((8, y), '%s +%.2f s    before (left)  |  after (right)' % (title, off), fill=(230, 230, 230))
        for col, path in enumerate((a, b)):
            if path and path.is_file():
                canvas.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (8 + col * (w + 8), y + 14))
    canvas.save(args.out, quality=90) if str(args.out).lower().endswith(('.jpg', '.jpeg')) else canvas.save(args.out)
    print('wrote', args.out, canvas.size)
    return 0


def main():
    ensure_private_netns([sys.executable, *sys.argv])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('capture')
    c.add_argument('--label', required=True)
    c.add_argument('--out', required=True)
    c.add_argument('--track', default='razorline_riot')
    c.add_argument('--seconds', type=int, default=40)
    c.add_argument('--rig', default='rear34')
    c.add_argument('--kart', type=int, default=1)
    c.add_argument('--episodes', type=int, default=3)
    c.add_argument('--reuse', action='store_true', help='analyse the existing take of this label instead of recording again')
    s = sub.add_parser('sheet')
    s.add_argument('--old', required=True)
    s.add_argument('--new', required=True)
    s.add_argument('--out', required=True)
    s.add_argument('--episode', type=int, default=1)
    s.add_argument('--width', type=int, default=640)
    s.add_argument('--rows', default='', help='kind:offset,... e.g. start:0.15,start:0.8,end:0.0 (default: every extracted frame)')
    args = ap.parse_args()
    try:
        return capture(args) if args.cmd == 'capture' else sheet(args)
    except Blocked as exc:
        print('BLOCKED:', exc)
        return 2


if __name__ == '__main__':
    sys.exit(main())
