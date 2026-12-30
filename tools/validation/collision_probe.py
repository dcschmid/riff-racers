#!/usr/bin/env python3
"""Actual-engine trials of everything solid on a track: drive badly into it and see whether anything can be driven through (real Bullet scene, one engine run).

  python3 tools/validation/collision_probe.py <dmengine> [--timeout S] [--no-jumps] [--boost] [--abuse]

`--boost` is the destructive variant: the same solids at boost speed (barrier head-on at 36 m/s and at 60 degrees, joints at 30 m/s, props at 30 m/s, ramp cheeks at 24 m/s, the twin ramps at 32 / 36 / 38 m/s),
what a kart reaches on a pad with Amplify. The same judge: nothing solid may be driven through.

The trials are written from track.json (the same geometry the Bullet scene is generated from) to build/evidence/<track>/collision-trials.json and run by game/main/collision_probe.lua:
  wall      barrier pieces of the road, the shortcut corridors and the pit lane, sampled every ~35 m: the kart starts 3 m inside, aimed 35 degrees into the wall at 24 m/s
  prop      every landmark with collision boxes (gantries, gates, debris): the kart drives from the road at its centre at 18 m/s
  body      the solid stone body of every ramp (ramp supports): the kart drives into it from the side at 12 m/s
  ride      straight over every launch ramp at 14, 22 and 30 m/s, in its middle and .6 / .15 m inside each edge: no wall contact at all (needs the plank free of the cheeks under it)
  beside    straight past every launch ramp on the road, .15 to .7 m outside its edge: the cheek may be grazed at an angle but never hit head-on (blow at most .6 of the entry speed)
  jump      every twin-ramp: a pilot takes each ramp lane at 12 .. 30 m/s; a clean run does not touch a wall, is not recovered and ends on the road
  opening   every barrier opening (a shortcut mouth or merge, the pit lane's mouth and tail): a kart that hugs the barrier a few degrees into it, 14 m before the opening, and does not turn: it must pass the
            opening and still end on the road, a corridor or the pit lane, at the height of the surface (the pocket between the end of the barrier and the side wall of a corridor let it drive off the edge)
  launch    (`--abuse`) every ramp that is not a route's, taken at 10, 20 and 30 degrees off its line to either side at a normal and a boost speed, unsteered: a side launch. The kart may leave the track (over the barrier,
            off the plateau) only if the shared recovery then puts it back, and it must never end further along the lap than the metres it drove or flew (a shortcut)
  wallout   (`--abuse`) the barrier from the OUTSIDE where the road is at ground level (the start, the last corner, the pit straight): a kart that is outside (after a jump or a fall) must not get in across it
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
from track_geometry import box_top, geometry, ramps, route_walls, pit_walls, landmark_geometry, ramp_supports, ramp_frame, main_distance, pit_clearance, in_deck_gap, deck_gap_walls

OUTPUT = engine_args.evidence_dir(ROOT)
SPACING = 35.0
KART = .85
EXCUSED = []                             # wall trials that crossed their piece's plane but ended on the track (see judge)
LEFT = []                                # side launches that left the track and were recovered (see judge)


def drivable(track, x, z, slack=0.0):
    """True where a kart can be: on the main road or its shoulder (up to the barrier line), in a shortcut corridor, or in the pit lane. `slack` widens every one of those by that many metres (a kart
    pressed into a barrier lies up to 0.2 m past its line)."""
    if main_distance(track, x, z) < track['shoulder'] - .3 + slack or pit_clearance(track, x, z) < .3 + slack:
        return True
    for r in track.get('shortcuts', []):
        for a, b in zip(r['points'], r['points'][1:]):
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
            if math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u) < r['width'] / 2 - .3 + slack:
                return True
    return False


def in_flare(track, x, z):
    """True inside the flared floor of a shortcut's mouth or merge: a corridor is `entry_width` wide for its first and last 14 m, wider than the `width` of the rest of it."""
    for r in track.get('shortcuts', []):
        wide = r.get('entry_width')
        if not wide:
            continue
        pts = r['points']
        total = sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(pts, pts[1:]))
        walked = 0.0
        for a, b in zip(pts, pts[1:]):
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            length = math.hypot(dx, dz)
            if (walked < 14.0 or walked + length > total - 14.0) and length > 0:
                u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / (length * length)))
                if math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u) < wide / 2 + .6:
                    return True
            walked += length
    return False


def wall_trials(track, pieces, label, speed, start, every=SPACING, angle=35):
    """One trial per ~`every` metres of a wall list: from `start` metres inside, `angle` degrees (35, or 60 with --boost) into the wall."""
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
        heading = math.atan2(ox * math.cos(math.radians(angle)) - oz * math.sin(math.radians(angle)), oz * math.cos(math.radians(angle)) + ox * math.sin(math.radians(angle)))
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


def opening_trials(track, speed=24, angle=12.0):
    """One straight run per barrier opening of every route and of the pit lane: the kart starts 14 m before the opening on its side, its centre 1.35 m inside the barrier line, aimed `angle` degrees into the
    barrier and not steered. It slides along the wall into the opening; where the wall ends it drives on. The judge wants it on a drivable surface at the end (see `judge`)."""
    pts = track['points']
    n = len(pts)
    gaps = [(f"{r['id']}_{g['from']}", g) for r in track.get('shortcuts', []) for g in r.get('openings', [])]
    gaps += [(f"pit_{g['from']}", g) for g in (track.get('pitlane') or {}).get('openings', [])]
    out = []
    for name, g in gaps:
        sign = g.get('side', 1)
        # walk back 14 m along the lap from the first segment of the opening
        node, back = g['from'], 14.0
        while back > 0:
            a, b = pts[(node - 2) % n], pts[(node - 1) % n]
            run = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
            if run >= back:
                break
            back -= run
            node -= 1
        a, b = pts[(node - 2) % n], pts[(node - 1) % n]
        run = math.hypot(b['x'] - a['x'], b['z'] - a['z']) or 1.0
        u = 1.0 - back / run
        yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
        half = a.get('width', track['width']) / 2 + a.get('shoulder', track['shoulder']) - 1.35
        x = a['x'] + (b['x'] - a['x']) * u + math.cos(yaw) * sign * half
        z = a['z'] + (b['z'] - a['z']) * u - math.sin(yaw) * sign * half
        ox, oz = sign * math.cos(yaw), -sign * math.sin(yaw)                      # toward the barrier
        a_rad = math.radians(angle)
        heading = math.atan2(math.sin(yaw) * math.cos(a_rad) + ox * math.sin(a_rad), math.cos(yaw) * math.cos(a_rad) + oz * math.sin(a_rad))
        out.append(dict(id=f'opening_{name}', kind='opening', x=round(x, 3), y=round(a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u + .3, 3), z=round(z, 3), yaw=round(heading, 4),
                        speed=speed, steer=0, throttle=1, time=round((14.0 + 40.0) / speed + 1.2, 2), debug=True, at=[round(x, 1), round(z, 1)]))
    return out


def end_trials(track, angle=35.0, speed=24):
    """Trials at the two ends of every barrier opening: a kart that hits the barrier `angle` degrees from its tangent, 3 m inside it and about 1.5 m before its end, slides on past the end and into the opening
    (in the lap direction at the start of the opening and against it at the end), and must still end on the track. An opening removes whole barrier segments: where the corridor's own wall begins further
    in, the pocket between the end of the barrier and that wall leads off the road (found by the boost run of 2026-10-14: a kart bounced off the last piece before the Furnace Cut's mouth and drove off the plateau)."""
    pts = track['points']
    n = len(pts)
    walls = geometry(track)[1]
    gaps = [(f"{r['id']}_{g['from']}", g) for r in track.get('shortcuts', []) for g in r.get('openings', [])]
    gaps += [(f"pit_{g['from']}", g) for g in (track.get('pitlane') or {}).get('openings', [])]
    out = []
    for name, g in gaps:
        sign = g.get('side', 1)
        for label, node in (('a', g['from']), ('b', g['to'] % n + 1)):
            p, q = pts[(node - 1) % n], pts[node % n]
            if label == 'a':                                    # the barrier that ends where the opening starts follows the segment before it
                q, p = p, pts[(node - 2) % n]
                yaw_r = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
                p = q
            else:
                yaw_r = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
            half = p.get('width', track['width']) / 2 + p.get('shoulder', track['shoulder'])
            bx, bz = p['x'] + math.cos(yaw_r) * sign * half, p['z'] - math.sin(yaw_r) * sign * half     # the barrier line where the opening starts (a) or ends (b)
            best = None
            for x, y, z, w, h, d, yaw, pitch in walls:
                for end in (-1, 1):
                    ex, ez = x + math.sin(yaw) * d / 2 * end, z + math.cos(yaw) * d / 2 * end
                    dist = math.hypot(ex - bx, ez - bz)
                    if dist < 2.5 and (best is None or dist < best[0]):
                        best = (dist, ex, ez, y, yaw, end)
            if best is None:
                continue
            _, ex, ez, y, yaw, end = best
            along = (math.sin(yaw) * end, math.cos(yaw) * end)                  # from the middle of the piece toward the end that faces the opening
            out_dir = (sign * math.cos(yaw_r), -sign * math.sin(yaw_r))
            phi = math.radians(angle)
            run = 1.5 + 3.0 / math.tan(phi)
            sx, sz = ex - along[0] * run - out_dir[0] * 3.0, ez - along[1] * run - out_dir[1] * 3.0
            heading = math.atan2(along[0] * math.cos(phi) + out_dir[0] * math.sin(phi), along[1] * math.cos(phi) + out_dir[1] * math.sin(phi))
            out.append(dict(id=f'openingend_{name}_{label}', kind='opening', x=round(sx, 3), y=round(y - .65 + .3, 3), z=round(sz, 3), yaw=round(heading, 4), speed=speed, steer=0, throttle=1, time=2.6,
                            debug=True, at=[round(ex, 1), round(ez, 1)]))
    return out


def lap_distances(track):
    """Metres from the first node to every node along the lap (the `distance` of the runtime's query.prepare) and the length of the lap."""
    pts = track['points']
    out, total = [], 0.0
    for i, p in enumerate(pts):
        out.append(total)
        q = pts[(i + 1) % len(pts)]
        total += math.hypot(q['x'] - p['x'], q['z'] - p['z'])
    return out, total


def launch_trials(track, boost=False, back=18.0):
    """Side launches: for every ramp that is not a route's (the routes' ramps have the `cut-probe`), the kart starts `back` m before the ramp's foot on its lane, turned `angle` degrees off the road's heading and
    moved sideways so that it reaches the ramp's middle line at that angle, and is not steered: it takes the ramp crooked. Speeds: a normal run and a boost run. 8 s are enough to land, fall and be recovered."""
    pts = track['points']
    n = len(pts)
    dist, _ = lap_distances(track)
    out = []
    for r in track.get('ramps', []):
        if r.get('route'):
            continue
        p, q = pts[r['node'] - 1], pts[r['node'] % n]
        yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
        run = r['length'] / 2 + back                                   # the ramp's box is centred on its node
        start_node = max((i for i in range(n) if dist[i] <= dist[r['node'] - 1] - run), default=0) + 1
        for speed in ((30, 36) if boost else (24, 30)):
            for deg in (-30, -20, -10, 10, 20, 30):
                theta = math.radians(deg)
                lateral = r.get('offset', 0) - back * math.tan(theta)  # theta > 0 turns right, so the start lies to the left of the lane
                x = p['x'] + math.cos(yaw) * lateral - math.sin(yaw) * run
                z = p['z'] - math.sin(yaw) * lateral - math.cos(yaw) * run
                out.append(dict(id=f"launch_{r['id']}_{speed}_{deg:+d}", kind='launch', x=round(x, 3), y=round(p.get('y', 0) + .3, 3), z=round(z, 3), yaw=round(yaw + theta, 4), speed=speed, steer=0, throttle=1,
                                time=8.0, debug=True, node=start_node, ramp=r['id'], at=[round(x, 1), round(z, 1)]))
    return out


def ramp_trials(track):
    """Straight runs over and beside every launch ramp, from 7 m before its tail (less where a boost pad lies there) to just behind its lip: `ride` keeps the kart's centre on the plank (in the middle, .6 m and .15 m inside each edge)
    and must not touch a wall at all; `beside` passes with the centre .15 to .7 m outside the plank edge and may only graze the cheek (see judge). A line that some other solid narrows to less than a
    kart (the rail of a route deck, the wall of the Iron Leap pit) is not driven: it would test that solid."""
    others = geometry(track)[1] + route_walls(track) + pit_walls(track) + deck_gap_walls(track) + [p[1:] for p in landmark_geometry(track)]

    def free(x, z, yaw, y, length, plank):
        heights = [max(y, (box_top(plank, x + math.sin(yaw) * k / 4, z + math.cos(yaw) * k / 4) or -99) + .28) for k in range(int(length * 4) + 1)]
        for bx, by, bz, w, h, d, byaw, _ in others:
            if by + h / 2 < y - KART or math.hypot(bx - x, bz - z) > math.hypot(w, d) / 2 + length + 2:
                continue
            for k in range(int(length * 4) + 1):
                if by + h / 2 < heights[k] - KART:                           # below the kart that rides up the plank
                    continue
                dx, dz = x + math.sin(yaw) * k / 4 - bx, z + math.cos(yaw) * k / 4 - bz
                lx, lz = dx * math.cos(byaw) - dz * math.sin(byaw), dx * math.sin(byaw) + dz * math.cos(byaw)
                if math.hypot(max(abs(lx) - w / 2, 0), max(abs(lz) - d / 2, 0)) < KART + .05:
                    return False
        return True

    def on_pad(x, z):
        for pad in track.get('boost_pads', []):
            p, q = track['points'][pad['node'] - 1], track['points'][pad['node'] % len(track['points'])]
            h = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
            if math.hypot(p['x'] + math.cos(h) * pad.get('offset', 0) - x, p['z'] - math.sin(h) * pad.get('offset', 0) - z) < max(pad['radius'], pad.get('length', 0) / 2):
                return True
        return False
    out = []
    for r, plank in zip(track.get('ramps', []), ramps(track)):
        px, pz, yaw, base = ramp_frame(track, r)
        half, length = r['width'] / 2, r['length']
        lanes = [('ride', 0.0)] + [('ride', s * (half - inside)) for inside in (.6, .15) for s in (-1, 1)]
        if not r.get('route'):                                             # a route deck is hardly wider than its ramp: no way past it
            lanes += [('beside', s * (half + outside)) for outside in (.15, .4, .7) for s in (-1, 1)]
        for kind, lateral in lanes:
            off, run_in = r.get('offset', 0) + lateral, 7.0
            while True:
                back = -length / 2 - run_in
                x, z = px + math.cos(yaw) * off + math.sin(yaw) * back, pz - math.sin(yaw) * off + math.cos(yaw) * back
                if run_in <= 2.5 or not on_pad(x, z):                     # a boost at the start (Frostfire's summit pad ends 3 m before the ramps) would make the entry speed, and so the limit of the judge, wrong
                    break
                run_in -= .5
            if not free(x, z, yaw, base + .28, length + run_in - .3, plank):
                continue
            for speed in (14, 22, 30):
                out.append(dict(id=f"{kind}_{r['id']}_{lateral:+.2f}_{speed}", kind=kind, x=round(x, 3), y=round(base + .28, 3), z=round(z, 3), yaw=round(yaw, 5), speed=speed, steer=0, throttle=1,
                                time=round((length + run_in + .5) / speed, 3), debug=True))
    return out


def outside_trials(track, speed=24, angle=35, ground=1.2):
    """The barrier from the outside where the road is at ground level (a kart that is outside after a jump or a fall must not get back onto the road across it): 3 m outside the barrier, `angle` degrees into
    it. The judge wants the kart still outside, or recovered, at the end."""
    out = []
    walls = geometry(track)[1]
    for k, (x, y, z, w, h, d, yaw, pitch) in enumerate(walls):
        if d < 3.0 or y - .65 > ground or k % 6:
            continue
        nx, nz = math.cos(yaw), -math.sin(yaw)
        inside = None
        for sign in (1, -1):
            if drivable(track, x - sign * nx * 2.2, z - sign * nz * 2.2) and not drivable(track, x + sign * nx * 2.2, z + sign * nz * 2.2):
                inside = sign
        if inside is None:
            continue
        ox, oz = -inside * nx, -inside * nz                      # from the outside toward the road
        sx, sz = x - ox * 3.0 - math.sin(yaw) * 2.0, z - oz * 3.0 - math.cos(yaw) * 2.0
        if drivable(track, sx, sz, 1.0):
            continue
        phi = math.radians(angle)
        heading = math.atan2(ox * math.cos(phi) + math.sin(yaw) * math.sin(phi), oz * math.cos(phi) + math.cos(yaw) * math.sin(phi))
        out.append(dict(id=f'wallout_{k}', kind='wallout', x=round(sx, 3), y=round(-.1 + .3, 3), z=round(sz, 3), yaw=round(heading, 4), speed=speed, steer=0, throttle=1, time=1.6,
                        plane=dict(nx=round(ox, 5), nz=round(oz, 5), d=round(ox * x + oz * z, 4)), at=[round(x, 1), round(z, 1)]))
    return out


def trials(track, jumps=True, shoulders=True, boost=False, abuse=False):
    road, walls, ramps = geometry(track)
    out = []
    fast = dict(wall=36 if boost else 24, angle=60 if boost else 35, joint=30 if boost else 22, corridor=28 if boost else 18, pit=24 if boost else 16, prop=30 if boost else 18, body=24 if boost else 12,
                jumps=(32, 36, 38) if boost else (12, 16, 20, 24, 28, 30))
    n = len(walls)
    half = n // 2
    for label, part in (('wall_a', walls[:half]), ('wall_b', walls[half:])):
        out += wall_trials(track, part, label, fast['wall'], 3.0, angle=fast['angle'])
    out += joint_trials(track, walls, 'joint', 3, fast['joint'])
    out += wall_trials(track, route_walls(track), 'corridor', fast['corridor'], 1.6, 18.0, angle=fast['angle'])
    out += joint_trials(track, route_walls(track), 'joint_corridor', 2, fast['corridor'] - 2)
    out += wall_trials(track, pit_walls(track), 'pit', fast['pit'], 2.0, 25.0, angle=fast['angle'])
    for name, x, y, z, w, h, d, yaw, pitch in landmark_geometry(track):
        ax, az, ay = road_start(track, x, z)
        if math.hypot(ax - x, az - z) < 5:
            continue
        t = box_trial('prop_' + name, 'prop', x, y, z, w, h, d, yaw, ax, az, fast['prop'], 1.8)
        t['y'] = round(ay + .3, 3)
        out.append(t)
    cheeks = ramp_supports(track)                           # masonry tracks only: per ramp the left and the right cheek first, then their fronts (other tracks have none and no body trials)
    per = len(cheeks) // max(1, len(track.get('ramps', [])))
    for k, r in enumerate(track.get('ramps', []) if cheeks else []):
        for sign, (x, y, z, w, h, d, yaw, pitch) in ((-1, cheeks[per * k]), (1, cheeks[per * k + 1])):
            # from outside the plank, 3.5 m clear of the cheek, aimed at it: the kart must not get through to the ramp side (a plane through the cheek)
            ax, az = x + math.cos(yaw) * sign * 3.5, z - math.sin(yaw) * sign * 3.5
            if not drivable(track, ax, az):
                continue
            ox, oz = -sign * math.cos(yaw), sign * math.sin(yaw)          # toward the ramp
            out.append(dict(id=f"body_{r['id']}_{'l' if sign < 0 else 'r'}", kind='body', x=round(ax, 3), y=round(y - h / 2 + .3, 3), z=round(az, 3), yaw=round(math.atan2(ox, oz), 4), speed=fast['body'], steer=0,
                            throttle=1, time=1.3, plane=dict(nx=round(ox, 5), nz=round(oz, 5), d=round(ox * x + oz * z, 4)), at=[round(x, 1), round(z, 1)]))
    out += ramp_trials(track)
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
    out += opening_trials(track, 36 if boost else 24)
    out += end_trials(track, fast['angle'], 36 if boost else 24)
    if abuse:
        out += launch_trials(track, boost)
        out += outside_trials(track, 36 if boost else 24, 60 if boost else 35)
    if jumps:
        for r in track.get('ramps', []):
            if r.get('route'):
                continue
            for speed in fast['jumps']:
                out.append(dict(id=f"jump_{r['id']}_{speed}", kind='jump', node=r['node'], lane=r.get('offset', 0), speed=speed, back=60 if boost else 40, time=6.5, ramp=r['id']))
    return out


def run(engine, path, timeout, port=int(os.environ.get('COLLISION_PORT', '8190'))):          # COLLISION_PORT: one per engine when several tracks run side by side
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
    results = [dict(item.split('=', 1) for item in l.split('COLLISION_TRIAL ', 1)[1].split() if '=' in item) for l in lines]
    impacts = {}                                  # the hardest wall contact of a trial, m/s across the wall
    for l in log.read_text().splitlines():
        if 'COLLISION_DAMAGE ' in l:
            impacts[l.split('id=', 1)[1].split()[0]] = max((float(part.rsplit('@', 1)[1]) for part in l.rsplit('order=', 1)[1].split('>') if part.startswith('wall_contact@')), default=0.0)
    traces = {}                                   # the trials with `debug` print their position 8 times a second: an escape that a recovery then undoes shows in it
    for l in log.read_text().splitlines():
        if 'COLLISION_DEBUG ' in l:
            fields = l.split('COLLISION_DEBUG ', 1)[1].split()
            values = dict(item.split('=', 1) for item in fields[1:] if '=' in item)
            traces.setdefault(fields[0], []).append((float(values['x']), float(values['y']), float(values['z'])))
    for r in results:
        r['trace'] = traces.get(r['id'], [])
        r['impact'] = impacts.get(r['id'], 0.0)
    return results


def judge(track, trial, result):
    """(ok, note) for one trial."""
    if trial.get('shoulder'):
        n = min(track['points'], key=lambda p: (p['x'] - float(result['end_x'])) ** 2 + (p['z'] - float(result['end_z'])) ** 2)
        if float(result['end_y']) < n.get('y', 0) - 1.0:
            return False, f"fell through: ended {float(result['end_y']):.1f} m (the road there is {n.get('y', 0):.1f} m)"
        return True, ''
    if trial['kind'] == 'opening':
        samples = list(result.get('trace', [])) + [(float(result['end_x']), float(result['end_y']), float(result['end_z']))]
        for x, y, z in samples:
            nearest = min(track['points'], key=lambda p: (p['x'] - x) ** 2 + (p['z'] - z) ** 2)
            if not drivable(track, x, z, .6) and not in_flare(track, x, z):
                return False, f"left the track at ({x:.0f}, {z:.0f}), {main_distance(track, x, z):.1f} m from the road edge, {y:.1f} m high (the road there is {nearest.get('y', 0):.1f} m)"
            if y < nearest.get('y', 0) - 1.0:
                return False, f"fell to {y:.1f} m at ({x:.0f}, {z:.0f}), the road there is {nearest.get('y', 0):.1f} m"
        return True, ''
    if trial['kind'] == 'launch':
        # A side launch may leave the track (over the barrier, off the plateau) but then the shared recovery must have put the kart back, and wherever it ends it must not be further along the lap than the
        # metres it drove or flew: a launch that lands on another stretch of the road would be a shortcut (the gates would still have to be crossed in order, `passed` may rise by one at most).
        samples = list(result.get('trace', [])) + [(float(result['end_x']), float(result['end_y']), float(result['end_z']))]
        left = next(((x, y, z) for x, y, z in samples if not drivable(track, x, z, .6) and not in_flare(track, x, z)), None)
        dist, total = lap_distances(track)
        gain = (float(result['dist']) - dist[trial['node'] - 1]) % total
        if gain > total / 2:
            gain -= total                                           # behind the start (a recovery puts the kart back)
        if gain > float(result['path']) + 30.0:
            return False, f"ended {gain:.0f} m further along the lap than the {float(result['path']):.0f} m it drove or flew: a shortcut"
        gates = track['checkpoints']
        first = max((k for k, g in enumerate(gates, 1) if g['node'] <= trial['node']), default=1)
        credited = int(result['passed']) - (first - 1)
        reachable = sum(1 for g in gates if 0 < (dist[g['node'] - 1] - dist[trial['node'] - 1]) % total <= float(result['path']) + 30.0)
        if credited > reachable:
            return False, f"{credited} gates credited, only {reachable} lie within the {float(result['path']):.0f} m it drove or flew"
        if left is not None:
            if int(result['recov']) < 1:
                return False, f"left the track at ({left[0]:.0f}, {left[2]:.0f}), {left[1]:.1f} m high, and was not recovered (ended at ({float(result['end_x']):.0f}, {float(result['end_z']):.0f}), {float(result['end_y']):.1f} m)"
            LEFT.append(trial['id'])
        return True, ''
    if trial['kind'] == 'wallout':
        if int(result['crossed']):
            ex, ez, ey = float(result['end_x']), float(result['end_z']), float(result['end_y'])
            if drivable(track, ex, ez, -.3) and ey > -.5:
                return False, f"got in across the barrier from the outside and ended on the road at ({ex:.0f}, {ez:.0f})"
        return True, ''
    if trial['kind'] == 'jump':
        ramp = next(r for r in track['ramps'] if r['id'] == trial['ramp'])
        # Sprint 6 I01-T07: a ramp that launches over a declared deck gap (track.deck_gaps, the Iron Leap pit) may drop a slow kart into the pit: that is the
        # risk, not a collision fault. The kart must touch down inside the pit and either be recovered or stand on its floor (never below it: no fall-through).
        if any(g['ramp'] == ramp['id'] for g in track.get('deck_gaps', [])) and result['land_x'] != '-' and in_deck_gap(track, float(result['land_x']), float(result['land_z'])):
            if not int(result['recov']) and float(result['end_y']) < -.5:
                return False, f"fell through the pit floor: ended {float(result['end_y']):.1f} m"
            return True, 'dropped into the declared pit' + (' and was recovered' if int(result['recov']) else '')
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
        # The plane is the infinite plane of one wall piece: on the outside of a bend a kart that slides along the wall crosses it without ever passing the wall (the wall turns away from the plane), and
        # a kart pinned at the end of a pit wall run slides on into the lane. The trial is a breach when the kart then ENDS off the track or fell; it is excused (and counted) when it ends on the
        # track at the height of its surface. (After a recovery the end state is the road again, so a fall that a recovery undid does not show here; the `opening` trials record the whole trace for
        # exactly that reason, and the boost run of the old tree showed the one real escape as an end state 15 m off the road.)
        ex, ez, ey = float(result['end_x']), float(result['end_z']), float(result['end_y'])
        nearest = min(track['points'], key=lambda p: (p['x'] - ex) ** 2 + (p['z'] - ez) ** 2)
        if trial['kind'] == 'wall' and (drivable(track, ex, ez, .6) or in_flare(track, ex, ez)) and ey >= nearest.get('y', 0) - 1.0:
            EXCUSED.append(trial['id'])
            return True, ''
        return False, f"centre crossed the plane of the solid by {float(result['max_s']):.2f} m and ended at ({ex:.0f}, {ez:.0f}), {main_distance(track, ex, ez):.1f} m from the road edge, {ey:.1f} m high"
    if trial['kind'] == 'ride':
        return not int(result['walls']), f"{result['walls']} wall contacts, left at {float(result['speed']):.1f} m/s"
    if trial['kind'] == 'beside':
        # The kart meets the oblique front of the cheek at about 20 degrees: the blow is a fraction of its speed. The old 1 m high end face took all of it (0.7 to 1.5 of the entry speed: the kart
        # still accelerates before it).
        return result['impact'] <= .6 * trial['speed'], f"hit the ramp at {result['impact']:.1f} m/s"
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
    plan = trials(track, jumps, '--no-shoulders' not in args, '--boost' in args, '--abuse' in args)
    kinds = os.environ.get('COLLISION_KINDS')                # COLLISION_KINDS=launch,wallout runs only those kinds (with --abuse: the abuse trials alone, 4 minutes instead of 15)
    if kinds:
        plan = [t for t in plan if t['kind'] in kinds.split(',')]
    only = os.environ.get('COLLISION_ONLY')                 # COLLISION_ONLY=jump_gap_normal_20 runs (and prints the path of) a single trial
    if only:
        plan = [dict(t, debug=True) for t in plan if t['id'] in only.split(',')]
    path = OUTPUT / 'collision-trials.json'
    path.write_text(json.dumps(plan))
    print(f'COLLISION PROBE {len(plan)} trials ({sum(1 for t in plan if t["kind"] == "wall")} wall, {sum(1 for t in plan if t["kind"] == "prop")} prop, '
          f'{sum(1 for t in plan if t["kind"] == "body")} body, {sum(1 for t in plan if t["kind"] == "opening")} opening, {sum(1 for t in plan if t["kind"] == "jump")} jump, '
          f'{sum(1 for t in plan if t["kind"] == "launch")} launch, {sum(1 for t in plan if t["kind"] == "wallout")} wallout)', flush=True)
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
    if EXCUSED:
        print(f'COLLISION NOTE {len(EXCUSED)} wall trial(s) crossed the plane of their wall piece (outside of a bend, or at the end of a pit wall run) and ended on the track: ' + ', '.join(EXCUSED))
    if LEFT:
        print(f'COLLISION NOTE {len(LEFT)} side launch(es) left the track and were recovered (the kart is put back by the shared recovery, nothing is gained): ' + ', '.join(LEFT))
    print('COLLISION PROBE PASS:', len(plan), 'trials')


if __name__ == '__main__':
    try: main()
    except (RuntimeError, OSError) as error:
        print('COLLISION PROBE FAIL:', error); sys.exit(1)
