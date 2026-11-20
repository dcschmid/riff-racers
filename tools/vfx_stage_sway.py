#!/usr/bin/env python3
"""Sprint 3 / AP-18: how the banners really moved in a film run, from the `CAPSWAY` lines of the engine (racing.cap_sway=1, game/main/devcap.lua): the sweep angle (degrees) of the three banners nearest to the
followed kart, one line per frame, plus the arena's swell and the quantized flutter. It answers "did the wider sweep jump?": per banner the largest step from one frame to the next, the largest change of
that step (the change of that step), before the swell (the countdown and the first frames: the banner's own motion), while the arena cheers and after, and a verdict against the banner's OWN motion before the swell
(3.3 times its largest step and 5 times its largest change of the step: the extra sway runs at 2.3 times the banner's own rate and adds at most 4.2 times its change).
  python3 tools/vfx_stage_sway.py build/ap20/st_go_cath/stage_go_cath_on.json [more.json ...] [--json out.json]
The angles are what `go.get(id, "euler.y")` returned in the running game, not a calculation. Steps are degrees PER FRAME (one line is one game frame): the game does not run at the film's 60 fps and a step divided by wall time would only measure the frame rate.
"""
import argparse
import json
import sys
from pathlib import Path


def unwrap(delta):
    if delta > 180:       # the angle wraps at 360
        return delta - 360
    if delta < -180:
        return delta + 360
    return delta


def stats(part):
    """`part` is a list of runs (lists of consecutive steps in degrees per frame); the change of the step is taken inside a run only."""
    steps = [v for run in part for v in run]
    if len(steps) < 4:
        return None
    jerk = [abs(b - a) for run in part for a, b in zip(run, run[1:])]
    return {'frames': len(steps), 'max_step_deg': round(max(abs(v) for v in steps), 3), 'max_step_change_deg': round(max(jerk), 3) if jerk else None}


def analyse(path):
    data = json.loads(Path(path).read_text())
    lines = [l for l in data.get('sway', []) if 'a' in l]
    if len(lines) < 60:
        return {'file': str(path), 'error': 'too few CAPSWAY lines (%d)' % len(lines)}
    out = {'file': str(path), 'scene': data.get('scene'), 'label': data.get('label'), 'lines': len(lines), 'banners': []}
    swell = [l['c'] > 0.004 for l in lines]
    if not any(swell):
        return {**out, 'error': 'no swell in the log'}
    out['swell_frames'] = sum(swell)
    out['swell_peak'] = max(l['c'] for l in lines)
    out['swell_spans'] = sum(1 for i in range(1, len(swell)) if swell[i] and not swell[i - 1]) + (1 if swell[0] else 0)
    out['extra_peak_deg'] = max((abs(v) for l in lines for v in l.get('x', [0])), default=0)
    for banner in range(len(lines[0]['a'])):
        quiet, during = [], []                    # runs of consecutive steps, in a quiet stretch and in a swell stretch
        current, kind = [], None
        for i in range(1, len(lines)):
            step = unwrap(lines[i]['a'][banner] - lines[i - 1]['a'][banner])
            k = swell[i]
            if kind is None or k != kind:
                if current:
                    (during if kind else quiet).append(current)
                current, kind = [], k
            current.append(step)
        if current:
            (during if kind else quiet).append(current)
        entry = {'banner': banner, 'quiet': stats(quiet), 'during': stats(during)}
        base = entry['quiet']
        if base and entry['during'] and base['max_step_change_deg']:
            # the limits: the banner's own motion in the quiet stretches, with room for the extra sway (its rate is 2.3 times the banner's, its size up to 0.6 of the amplitude: up to 3.3 times the steps and
            # 1 + 0.6 * 2.3^2 = 4.2 times the change of the step). A first version that restarted the native sweep measured 7.8 times the change of the step.
            entry['limit_step_deg'] = round(3.3 * base['max_step_deg'], 3)
            entry['limit_step_change_deg'] = round(5 * base['max_step_change_deg'], 3)
            entry['step_change_ratio'] = round(entry['during']['max_step_change_deg'] / base['max_step_change_deg'], 2)
            entry['no_jump'] = entry['during']['max_step_deg'] <= entry['limit_step_deg'] and entry['during']['max_step_change_deg'] <= entry['limit_step_change_deg']
            entry['peak_angle_quiet'] = round(max(abs(l['a'][banner]) for l, s in zip(lines, swell) if not s), 2)
            entry['peak_angle_swell'] = round(max(abs(l['a'][banner]) for l, s in zip(lines, swell) if s), 2)
        out['banners'].append(entry)
    return out


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('files', nargs='+')
    parser.add_argument('--json')
    args = parser.parse_args(argv)
    results = [analyse(f) for f in args.files]
    for r in results:
        print(json.dumps(r, indent=1))
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=1))
    bad = [r for r in results if 'error' in r or any(b.get('no_jump') is False for b in r['banners'])]
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
