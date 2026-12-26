#!/usr/bin/env python3
"""Geometry and navigation contract of a shipped track: what `track.json` and the colliders generated from it must satisfy together.

  python3 tools/validation/track_contract.py [track_id ...]      measured values and findings per track

Four rules (navigation lives in track_navigation.py), all computed from `track.json`, the box list `tools/asset_import/generate.py` builds from it and `game/core/kart/tuning.lua`:
  centre line  the lap is closed: every segment, the last-to-first one included, has a sane length and no node turns sharply
  width        road width and shoulder are finite at every node and never jump
  contacts     barrier pieces meet and the raised road has no holes (tools/asset_import/collision_audit.py, here for every registered track)
  navigation   walking the racing line, every shortcut and the pit lane over the ground colliders: no step the kart code would not follow,
               no wall closer than a kart radius; both ends of the pit lane lie on the road
Findings that already exist in the shipped data are listed with their measured value in track_contract_known.json. They are reported, not
failed; a worse value, a new finding or a listed finding that is gone fails.
This is static: it does not replace the engine probes (collision-probe, pit-probe, cut-probe, lap-probe).
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
import collision_audit                     # noqa: E402
import track_paths                         # noqa: E402
from track_geometry import angle_diff, segments                                                      # noqa: E402
from track_navigation import drivable_lines, finding, navigation, pit_joints, tuning, worse          # noqa: E402,F401

KNOWN = Path(__file__).with_name('track_contract_known.json')
# Data limits: chosen with margin above the measured range of the five shipped tracks (2026-12-07: segments 2.0-15.0 m, turn per node <= 17.5 deg,
# width change <= 0.45 m per metre, shoulder step <= 0.6 m).
SEGMENT = (1.0, 20.0)
MAX_TURN = 25.0
MAX_WIDTH_RATE = .5
MAX_SHOULDER_STEP = 1.0


def centreline(track):
    out, segs = [], segments(track)
    for i, s in enumerate(segs):
        p, node = s['p'], s['node']
        if not SEGMENT[0] <= s['length'] <= SEGMENT[1]:
            out.append(finding('segment', 'main', s['length'], p['x'], p['z'], f'segment {node}->{node % len(segs) + 1} is {s["length"]:.2f} m long (allowed {SEGMENT[0]}-{SEGMENT[1]} m)'))
        turn = math.degrees(abs(angle_diff(s['yaw'], segs[i - 1]['yaw'])))
        if turn > MAX_TURN:
            out.append(finding('turn', 'main', turn, p['x'], p['z'], f'the line turns {turn:.1f} deg at node {node} (allowed {MAX_TURN:.0f})'))
    return out


def widths(track):
    out, segs = [], segments(track)
    for i, s in enumerate(segs):
        p, after, node = s['p'], segs[(i + 1) % len(segs)], s['node']
        if not (math.isfinite(s['width']) and s['width'] > 0 and math.isfinite(s['shoulder']) and s['shoulder'] >= 0):
            out.append(finding('width', 'main', 0, p['x'], p['z'], f'node {node}: width {s["width"]} / shoulder {s["shoulder"]} is not a usable size'))
            continue
        rate = abs(after['width'] - s['width']) / max(s['length'], SEGMENT[0])
        if rate > MAX_WIDTH_RATE:
            out.append(finding('width', 'main', rate, p['x'], p['z'], f'width changes {rate:.2f} m per metre after node {node} (allowed {MAX_WIDTH_RATE})'))
        if abs(after['shoulder'] - s['shoulder']) > MAX_SHOULDER_STEP:
            out.append(finding('width', 'main', after['shoulder'] - s['shoulder'], p['x'], p['z'], f'shoulder jumps after node {node}'))
    return out


def contacts(track):
    out = [finding('wall_gap', 'main', gap, x, z, f'barrier pieces leave a {gap} m gap') for gap, x, z in collision_audit.wall_gaps(track)]
    return out + [finding('road_hole', 'main', 0, x, z, f'no slab under the raised road near node {node}') for node, x, z in collision_audit.road_holes(track)[0]]


def findings(track):
    return centreline(track) + widths(track) + contacts(track) + navigation(track)


def compare(track_id, found, known):
    """(errors, notes): a finding matches a known entry of the same track, kind and line within 6 m that is not worse by more than 0.02."""
    errors, notes, open_ = [], [], [k for k in known if k['track'] == track_id]
    for item in found:
        match = next((k for k in open_ if (k['kind'], k['line']) == (item['kind'], item['line']) and math.hypot(k['x'] - item['x'], k['z'] - item['z']) <= 6), None)
        where = f'{track_id} {item["line"]} at ({item["x"]}, {item["z"]}): {item["text"]}'
        slack = dict(item, value=item['value'] + (.02 if item['kind'] == 'blocked' else math.copysign(.02, -item['value'])))
        if match and not worse(slack, match):
            open_.remove(match)
            notes.append(f'known geometry finding: {where}')
        else:
            errors.append(f'geometry contract: {where}')
    errors += [f'geometry contract: known finding of {track_id} no longer occurs, remove it from {KNOWN.name}: {k["kind"]} {k["line"]} ({k["x"]}, {k["z"]})' for k in open_]
    return errors, notes


def check(track, track_id):
    return compare(track_id, findings(track), json.loads(KNOWN.read_text()))


def main(argv):
    failed = False
    for paths in track_paths.tracks(ROOT):
        if argv and paths.id not in argv:
            continue
        track = json.loads((ROOT / paths.track_json).read_text())
        segs = segments(track)
        turn = max(math.degrees(abs(angle_diff(s['yaw'], segs[i - 1]['yaw']))) for i, s in enumerate(segs))
        errors, notes = check(track, paths.id)
        failed = failed or bool(errors)
        print(f'{paths.id}: {len(segs)} segments {min(s["length"] for s in segs):.2f}-{max(s["length"] for s in segs):.2f} m (closing one {segs[-1]["length"]:.2f} m), '
              f'turn per node <= {turn:.1f} deg, width {min(s["width"] for s in segs)}-{max(s["width"] for s in segs)} m, lines {", ".join(drivable_lines(track))}: '
              f'{"FAIL" if errors else "PASS"} ({len(errors)} errors, {len(notes)} known)')
        for line in errors + notes:
            print('  ' + line)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
