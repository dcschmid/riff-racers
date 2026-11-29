#!/usr/bin/env python3
"""Sprint 3 / AP-11: what the effects of a dense twelve-kart race really use, in the real engine, per track.

One engine per track, the AI field racing (racing.autoplay, seed 731, difficulty headliner), the engine's own profiler counters every second (racing.profile_census: rmtp_ParticleFx = particle effects the
engine runs right now, rmtp_ParticleVertexCount, rmtp_GOInstances, rmtp_Model, rmtp_DrawCalls) and the game's own CAPFX line every half second of race time (game/main/devcap.lua, racing.cap_fx=1): karts inside the
range of the GPU effect fields, karts with smoke / dust / a puff, live entries of the 18-object spark pool and the totals of both cue gates (accepted, refused by reason). The frame times of the same run come
from the in-game sampler (racing.devtools_perf), NOTE: the profiler is switched on in this run, so they are for orientation; the clean frame and GPU cost of the pool is tools/vfx_spark_cost.py.

  tools/vfx_field_census.py run --out DIR [--tracks iron_chorus,...] [--seconds 100] [--label before]
"""
import argparse
import json
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json  # noqa: E402
from dev_lib.capture_studio import BASE  # noqa: E402

TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']
# A pack on purpose: all twelve karts on the straight before the Razorline kicker (node 21, the ramp that every kart takes), the player in the first lane, the others in the lanes and nodes around it
# (game/main/photo.lua place_field), 22 m/s, the AI drives them on: the whole field takes off and lands within about a second of each other. Not a race: the densest moment a race can bring, on purpose.
PACKS = {
    'razor_pack': ['racing.track=razorline_riot', 'racing.review_node=12', 'racing.review_speed=22', 'racing.review_lane=-5',
                   'racing.photo=pos=0,60,40;look=0,0,118;fov=50;field_n=0,0,0,0,-1,-1,-1,1,1,1,2;field_l=-8,-2.5,2.5,5,-3.5,0,4.9,-6,3.5,7,-1'],
}
PROP = re.compile(r"'(rmtp_\w+)': ([\d.]+)\s*$")
KEYS = ('rmtp_ParticleFx', 'rmtp_ParticleVertexCount', 'rmtp_GOInstances', 'rmtp_Model', 'rmtp_DrawCalls', 'rmtp_Factory')
CAPFX = re.compile(r'CAPFX (\{.*\})')


def census_rows(log):
    rows, current = [], None
    for line in log.splitlines():
        head = re.search(r'FX_CENSUS (\d+) wall=([\d.]+) phase=(\w+) elapsed=([\d.]+) paused=(\w+)', line)
        if head:
            current = dict(n=int(head[1]), phase=head[3], elapsed=float(head[4]))
            rows.append(current)
        elif current is not None:
            m = PROP.search(line)
            if m and m[1] in KEYS and m[1] not in current:
                current[m[1]] = float(m[2])
    return [r for r in rows if r['phase'] == 'racing']


def fx_rows(log):
    out = []
    for m in CAPFX.finditer(log):
        try:
            out.append(json.loads(m.group(1)))
        except ValueError:
            pass
    return out


def stat(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    values = sorted(values)
    return {'max': values[-1], 'p95': values[min(len(values) - 1, int(len(values) * .95))], 'median': statistics.median(values), 'mean': round(statistics.mean(values), 2)}


def gate_final(rows, name):
    """The last totals of one gate: accepted per kind, refused per reason (summed over the kinds)."""
    last = next((r[name] for r in reversed(rows) if r.get(name)), None)
    if not last:
        return None
    accepted, refused = {}, {}
    for kind, row in (last.get('gate') or {}).items():
        for reason, n in row.items():
            if reason == 'accepted':
                accepted[kind] = n
            else:
                refused[reason] = refused.get(reason, 0) + n
    peak = last.get('peak')
    return {'peak_alive_by_kind': peak, 'requests': last.get('req'), 'refused_by_reason_of_the_listener': last.get('ref'), 'accepted_by_kind': accepted, 'gate_refused_by_reason': refused,
            'lost_for_lack_of_room_by_rank_own_near_far': (lambda l: [l[2], l[1], l[0]] if l else None)(last.get('lost'))}


def run_track(track, args, out):
    base = PACKS[track] if track in PACKS else ['racing.track=' + track]
    configs = [*BASE, *base, 'racing.difficulty=headliner', 'racing.weather=off', 'racing.cap_log=1', 'racing.cap_fx=1', 'racing.profile_census=1', 'racing.devtools_perf=1']
    configs += args.extra
    with Engine(out / track, configs=configs, size=(1280, 720)) as engine:
        engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"racing"', 240, 'racing phase')
        time.sleep(args.seconds)
        log = engine.log()
    (out / track / 'census.log').write_text(log)
    fx = fx_rows(log)
    cen = census_rows(log)
    perf = []
    for m in re.finditer(r'RR_PERF (\{.*\})', log):
        try:
            perf.append(json.loads(m.group(1)))
        except ValueError:
            pass
    result = {'track': track, 'seconds': args.seconds, 'samples_game': len(fx), 'samples_engine': len(cen)}
    for key in ('n', 'vis', 'near25', 'near60', 'smoking', 'smoking_vis', 'pool', 'pool_contact'):
        result[key] = stat([r.get(key) for r in fx])
    for key in KEYS:
        result[key] = stat([r.get(key) for r in cen])
    # `denied`: a burst found nothing to take (after AP-11: every entry held a spark of a kart that matters more); `stolen`: a burst took the spark of a kart that matters more (the build before AP-11 counted it)
    result['sparks_denied_by_rank_own_near_far'] = (lambda s: [s[2], s[1], s[0]] if s else None)(next((r['denied'] for r in reversed(fx) if r.get('denied')), None))
    result['sparks_stolen_by_rank_own_near_far'] = (lambda s: [s[2], s[1], s[0]] if s else None)(next((r['stolen'] for r in reversed(fx) if r.get('stolen')), None))
    result['quality'] = next((r['q'] for r in fx if r.get('q')), None)
    result['hits_gate'] = gate_final(fx, 'hits')
    result['jumps_gate'] = gate_final(fx, 'jumps')
    result['perf_windows'] = len(perf)
    if perf:
        result['frame_ms'] = {'p50_median': round(statistics.median(r['p50_ms'] for r in perf), 2), 'p99_median': round(statistics.median(r['p99_ms'] for r in perf), 2), 'max': max(r['max_ms'] for r in perf),
                              'avg_fps': round(sum(r['frames'] for r in perf) / sum(r['span_s'] for r in perf), 1)}
    # the moments of the densest field: the ten samples with the most karts inside the field range
    result['densest'] = sorted(fx, key=lambda r: (-r.get('vis', 0), -r.get('smoking_vis', 0)))[:3]
    result['errors'] = [l for l in log.splitlines() if re.match(r'(ERROR):', l) and 'SOCKET: Unknown result code 19' not in l][:5]
    return result


def run(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tracks = args.tracks.split(',') if args.tracks else TRACKS
    result = {'label': args.label, 'seconds': args.seconds, 'tracks': {}, 'host': host_facts()}
    for track in tracks:
        print(time.strftime('%H:%M:%S'), track, flush=True)
        result['tracks'][track] = run_track(track, args, out)
        write_json(out / ('field_census_%s.json' % args.label), result)
        t = result['tracks'][track]
        print('  vis max %s smoking_vis max %s pool max %s ParticleFx max %s GOInstances max %s' % (t['vis'] and t['vis']['max'], t['smoking_vis'] and t['smoking_vis']['max'], t['pool'] and t['pool']['max'],
              t['rmtp_ParticleFx'] and t['rmtp_ParticleFx']['max'], t['rmtp_GOInstances'] and t['rmtp_GOInstances']['max']), flush=True)
    return 0


def main():
    ensure_private_netns([sys.executable, *sys.argv])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--out', required=True)
    r.add_argument('--tracks')
    r.add_argument('--seconds', type=int, default=100)
    r.add_argument('--label', default='run')
    r.add_argument('--extra', nargs='*', default=[], help='more engine configs, e.g. racing.cap_fx_stress=1')
    args = ap.parse_args()
    try:
        return run(args)
    except Blocked as exc:
        print('BLOCKED:', exc)
        return 3


if __name__ == '__main__':
    sys.exit(main())
