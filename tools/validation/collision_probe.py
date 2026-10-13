#!/usr/bin/env python3
"""Actual-engine trials of everything solid on a track: drive badly into it and see whether anything can be driven through (real Bullet scene, one engine run).

  python3 tools/validation/collision_probe.py <dmengine> [--timeout S] [--no-jumps]

The trials are written from track.json (the same geometry the Bullet scene is generated from) to build/evidence/<track>/collision-trials.json and run by game/main/collision_probe.lua:
  wall      barrier pieces of the road, the shortcut corridors and the pit lane, sampled every ~35 m: the kart starts 3 m inside, aimed 35 degrees into the wall at 24 m/s
  prop      every landmark with collision boxes (gantries, gates, debris): the kart drives from the road at its centre at 18 m/s
  body      the solid stone body of every ramp (ramp supports): the kart drives into it from the side at 12 m/s
  jump      every twin-ramp: a pilot takes each ramp lane at 12 .. 30 m/s; a clean run does not touch a wall, is not recovered and ends on the road
A trial fails when the kart's centre ever lies inside a solid box (or crosses the plane of a wall). These are scripted bots, not human playtests.
"""
import json, math, os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import engine_args
import track_paths
from track_geometry import geometry, route_walls, pit_walls, landmark_geometry, ramp_supports, main_distance, pit_clearance

OUTPUT = engine_args.evidence_dir(ROOT)
SPACING = 35.0
KART = .85


def drivable(track, x, z):
    """True where a kart can be: on the main road or its shoulder (up to the barrier line), in a shortcut corridor, or in the pit lane."""
    if main_distance(track, x, z) < track['shoulder'] - .3 or pit_clearance(track, x, z) < .3:
        return True
    for r in track.get('shortcuts', []):
        for a, b in zip(r['points'], r['points'][1:]):
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
            if math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u) < r['width'] / 2 - .3:
                return True
    return False


def wall_trials(track, pieces, label, speed, start, every=SPACING):
    """One trial per ~`every` metres of a wall list: from `start` metres inside, 35 degrees into the wall."""
    out, walked, last = [], 0.0, -1e9
    for k, (x, y, z, w, h, d, yaw, pitch) in enumerate(pieces):
        walked += d
        if d < 3.0:
            continue                    # a connector between a pit wall and the barrier (1.6 m): driven obliquely the kart slides past it along the neighbouring wall, which says nothing about the wall
        if walked - last < every and k:
            continue
        last = walked
        nx, nz = math.cos(yaw), -math.sin(yaw)
        inside = None
        for sign in (1, -1):
            if drivable(track, x - sign * nx * 2.2, z - sign * nz * 2.2) and not drivable(track, x + sign * nx * 2.2, z + sign * nz * 2.2):
                inside = sign                   # the wall's `out` direction is sign * (nx, nz)
        if inside is None:
            continue
        ox, oz = inside * nx, inside * nz
        sx, sz = x - ox * start, z - oz * start
        heading = math.atan2(ox * math.cos(math.radians(35)) - oz * math.sin(math.radians(35)), oz * math.cos(math.radians(35)) + ox * math.sin(math.radians(35)))
        out.append(dict(id=f'{label}_{k}', kind='wall', x=round(sx, 3), y=round(y - .65 + .3, 3), z=round(sz, 3), yaw=round(heading, 4), speed=speed, steer=0, throttle=1,
                        time=1.4, plane=dict(nx=round(ox, 5), nz=round(oz, 5), d=round(ox * x + oz * z, 4)), at=[round(x, 1), round(z, 1)]))
    return out


def joint_trials(track, pieces, label, every=3, speed=22):
    """One trial per `every`th corner of a wall list: the joint between two consecutive pieces that turn by 3 degrees or more (the outside of a bend, where one box per node left a gap of up
    to 2.4 m and a 1.7 m kart slipped through). The kart starts 3 m inside and 5 m back, aimed at the joint pushed 1 m outside; the plane is the bisector of the two wall faces through the
    joint, and a kart whose centre crosses it came through the corner."""
    out, seen = [], 0
    for k, (a, b) in enumerate(zip(pieces, pieces[1:])):
        xa, ya, za, wa, ha, da, yawa, pa = a
        xb, yb, zb, wb, hb, db, yawb, pb = b
        turn = (yawb - yawa + math.pi) % math.tau - math.pi
        end = (xa + math.sin(yawa) * da / 2, za + math.cos(yawa) * da / 2)
        begin = (xb - math.sin(yawb) * db / 2, zb - math.cos(yawb) * db / 2)
        if abs(turn) < .06 or math.hypot(end[0] - begin[0], end[1] - begin[1]) > 3.0:
            continue
        seen += 1
        if seen % every:
            continue
        nx, nz = math.cos(yawa), -math.sin(yawa)
        inside = None
        for sign in (1, -1):
            if drivable(track, end[0] - sign * nx * 2.2, end[1] - sign * nz * 2.2) and not drivable(track, end[0] + sign * nx * 2.2, end[1] + sign * nz * 2.2):
                inside = sign
        if inside is None:
            continue
        ox, oz = inside * nx, inside * nz
        mx, mz = ox + inside * math.cos(yawb), oz - inside * math.sin(yawb)
        length = math.hypot(mx, mz)
        mx, mz = mx / length, mz / length
        sx, sz = end[0] - ox * 3.0 - math.sin(yawa) * 5.0, end[1] - oz * 3.0 - math.cos(yawa) * 5.0
        heading = math.atan2(end[0] + mx - sx, end[1] + mz - sz)
        out.append(dict(id=f'{label}_{k}', kind='wall', x=round(sx, 3), y=round(ya - .65 + .3, 3), z=round(sz, 3), yaw=round(heading, 4), speed=speed, steer=0, throttle=1, time=1.4,
                        plane=dict(nx=round(mx, 5), nz=round(mz, 5), d=round(mx * end[0] + mz * end[1], 4)), at=[round(end[0], 1), round(end[1], 1)]))
    return out


def box_trial(ident, kind, cx, cy, cz, w, h, d, yaw, ax, az, speed, time):
    """The kart starts at (ax, az) and drives at the box's centre; fails when its centre gets inside the box shrunk by 15 cm."""
    heading = math.atan2(cx - ax, cz - az)
    return dict(id=ident, kind=kind, x=round(ax, 3), y=round(cy - h / 2 + .3 if h < 3 else 0, 3), z=round(az, 3), yaw=round(heading, 4), speed=speed, steer=0, throttle=1, time=time,
                box=dict(cx=round(cx, 3), cz=round(cz, 3), yaw=round(yaw, 4), hw=round(w / 2 - .15, 3), hd=round(d / 2 - .15, 3)), at=[round(cx, 1), round(cz, 1)])


def road_start(track, x, z):
    """(x, z, y) of the racing-line node nearest to a point."""
    n = min(track['points'], key=lambda p: (p['x'] - x) ** 2 + (p['z'] - z) ** 2)
    return n['x'], n['z'], n.get('y', 0)


def trials(track, jumps=True, shoulders=True):
    road, walls, ramps = geometry(track)
    out = []
    n = len(walls)
    half = n // 2
    for label, part in (('wall_a', walls[:half]), ('wall_b', walls[half:])):
        out += wall_trials(track, part, label, 24, 3.0)
    out += joint_trials(track, walls, 'joint')
    out += wall_trials(track, route_walls(track), 'corridor', 18, 1.6, 18.0)
    out += joint_trials(track, route_walls(track), 'joint_corridor', 2, 16)
    out += wall_trials(track, pit_walls(track), 'pit', 16, 2.0, 25.0)
    for name, x, y, z, w, h, d, yaw, pitch in landmark_geometry(track):
        ax, az, ay = road_start(track, x, z)
        if math.hypot(ax - x, az - z) < 5:
            continue
        t = box_trial('prop_' + name, 'prop', x, y, z, w, h, d, yaw, ax, az, 18, 1.8)
        t['y'] = round(ay + .3, 3)
        out.append(t)
    cheeks = ramp_supports(track)                           # masonry tracks only: two cheek walls per ramp, left then right (other tracks have none and no body trials)
    for k, r in enumerate(track.get('ramps', []) if len(cheeks) == 2 * len(track.get('ramps', [])) else []):
        for sign, (x, y, z, w, h, d, yaw, pitch) in ((-1, cheeks[2 * k]), (1, cheeks[2 * k + 1])):
            # from outside the plank, 3.5 m clear of the cheek, aimed at it: the kart must not get through to the ramp side (a plane through the cheek)
            ax, az = x + math.cos(yaw) * sign * 3.5, z - math.sin(yaw) * sign * 3.5
            if not drivable(track, ax, az):
                continue
            ox, oz = -sign * math.cos(yaw), sign * math.sin(yaw)          # toward the ramp
            out.append(dict(id=f"body_{r['id']}_{'l' if sign < 0 else 'r'}", kind='body', x=round(ax, 3), y=round(y - h / 2 + .3, 3), z=round(az, 3), yaw=round(math.atan2(ox, oz), 4), speed=12, steer=0,
                            throttle=1, time=1.3, plane=dict(nx=round(ox, 5), nz=round(oz, 5), d=round(ox * x + oz * z, 4)), at=[round(x, 1), round(z, 1)]))
    if shoulders:
        # shoulder runs: a pilot drives the outer edge of the road (asphalt edge + 2.2 m, on the shoulder) of both sides for ~110 m at 14 m/s, every ~160 m of the lap; it must never fall through
        # the road (a hole in the slabs on the outside of a bend), and must not be recovered
        pts = track['points']
        step, last = 0, -1e9
        total = 0.0
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            total += math.hypot(q['x'] - p['x'], q['z'] - p['z'])
            if total - last >= 160:
                last = total
                width = p.get('width', track['width'])
                for sign in (-1, 1):
                    out.append(dict(id=f'shoulder_{i + 1}_{"l" if sign < 0 else "r"}', kind='jump', node=(i + 18) % len(pts) + 1, lane=sign * (width / 2 + 2.2), speed=14, back=110, time=9.0, shoulder=True))
    if jumps:
        for r in track.get('ramps', []):
            if r.get('route'):
                continue
            for speed in (12, 16, 20, 24, 28, 30):
                out.append(dict(id=f"jump_{r['id']}_{speed}", kind='jump', node=r['node'], lane=r.get('offset', 0), speed=speed, back=40, time=6.5, ramp=r['id']))
    return out


def run(engine, path, timeout, port=8190):
    log = OUTPUT / 'collision-probe.log'
    command = [engine, '--config=racing.boot_mode=race', f'--config=racing.collision_probe={path}', '--config=physics.max_fixed_timesteps=8', '--config=engine.max_time_step=0.2',
               '--config=sound.device=null', f'--config=engine.webserver_port={port}', '--config=display.width=640', '--config=display.height=360', *engine_args.track_config(), engine_args.project_file()]
    with log.open('w') as stream:
        process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT, env={**os.environ, 'LP_NUM_THREADS': os.environ.get('LP_NUM_THREADS', '2')})
        started = time.monotonic()
        while process.poll() is None:
            text = log.read_text()
            if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:
                process.terminate(); raise RuntimeError('engine script/resource error in ' + str(log))
            if time.monotonic() - started > timeout:
                process.terminate(); raise RuntimeError(f'collision probe exceeded {timeout}s')
            time.sleep(.5)
    lines = [l for l in log.read_text().splitlines() if 'COLLISION_TRIAL ' in l]
    if not lines or 'COLLISION_PROBE_DONE' not in log.read_text():
        raise RuntimeError('collision probe did not finish; inspect ' + str(log))
    return [dict(item.split('=', 1) for item in l.split('COLLISION_TRIAL ', 1)[1].split() if '=' in item) for l in lines]


def judge(track, trial, result):
    """(ok, note) for one trial."""
    if trial.get('shoulder'):
        n = min(track['points'], key=lambda p: (p['x'] - float(result['end_x'])) ** 2 + (p['z'] - float(result['end_z'])) ** 2)
        if float(result['end_y']) < n.get('y', 0) - 1.0:
            return False, f"fell through: ended {float(result['end_y']):.1f} m (the road there is {n.get('y', 0):.1f} m)"
        return True, ''
    if trial['kind'] == 'jump':
        ramp = next(r for r in track['ramps'] if r['id'] == trial['ramp'])
        if int(result['recov']):
            return False, 'recovered'
        if int(result['walls']):
            return False, f"{result['walls']} wall contacts"
        if result['grounded'] != 'true':
            return False, 'still airborne at the end'
        if result['land_x'] == '-':
            return trial['speed'] < 16, 'no landing recorded'
        a, b = track['points'][ramp['node'] - 1], track['points'][ramp['node'] % len(track['points'])]
        yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
        s = (float(result['land_x']) - a['x']) * math.sin(yaw) + (float(result['land_z']) - a['z']) * math.cos(yaw)
        zone = next((z for z in track.get('landing_zones', []) if z['ramp'] == ramp['id']), None)
        if zone and s > zone['finish'] + 45:
            return False, f"landed {s:.0f} m past the ramp node, {s - zone['finish']:.0f} m beyond its landing zone"
        return True, f"landed {s:.0f} m past the ramp node"
    if int(result['crossed']) and trial['kind'] in ('wall', 'body'):
        return False, f"centre crossed the plane of the solid by {float(result['max_s']):.2f} m"
    if result.get('inside') == '1':
        return False, f"centre inside the solid by {float(result['depth']):.2f} m"
    return True, ''                                   # a recovery after the kart was stopped (pinned against the solid) is the intended end of a head-on trial


def main():
    args = sys.argv[1:]
    engine = args.pop(0)
    timeout = int(args.pop(args.index('--timeout') + 1)) if '--timeout' in args else 900
    if '--timeout' in args: args.remove('--timeout')
    jumps = '--no-jumps' not in args
    track = json.loads((ROOT / track_paths.for_id(engine_args.track_id()).track_json).read_text())
    plan = trials(track, jumps, '--no-shoulders' not in args)
    only = os.environ.get('COLLISION_ONLY')                 # COLLISION_ONLY=jump_gap_normal_20 runs (and prints the path of) a single trial
    if only:
        plan = [dict(t, debug=True) for t in plan if t['id'] in only.split(',')]
    path = OUTPUT / 'collision-trials.json'
    path.write_text(json.dumps(plan))
    print(f'COLLISION PROBE {len(plan)} trials ({sum(1 for t in plan if t["kind"] == "wall")} wall, {sum(1 for t in plan if t["kind"] == "prop")} prop, '
          f'{sum(1 for t in plan if t["kind"] == "body")} body, {sum(1 for t in plan if t["kind"] == "jump")} jump)', flush=True)
    results = run(engine, str(path.resolve()), timeout)
    by_id = {r['id']: r for r in results}
    failures = []
    for t in plan:
        r = by_id.get(t['id'])
        if r is None:
            failures.append(t['id']); print('COLLISION FAIL', t['id'], 'no result'); continue
        ok, note = judge(track, t, r)
        if not ok:
            failures.append(t['id'])
            print(f"COLLISION FAIL {t['id']:34s} {t['kind']:5s} at {t.get('at', '')} {note}", flush=True)
    (OUTPUT / 'collision-probe.json').write_text(json.dumps(dict(trials=plan, results=results, failures=failures), indent=1) + '\n')
    if failures:
        print('COLLISION PROBE FAIL:', len(failures), 'of', len(plan)); sys.exit(1)
    print('COLLISION PROBE PASS:', len(plan), 'trials')


if __name__ == '__main__':
    try: main()
    except (RuntimeError, OSError) as error:
        print('COLLISION PROBE FAIL:', error); sys.exit(1)
