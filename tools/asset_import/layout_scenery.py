"""Per-section dressing recipes. Each section gets its own silhouette and colour idea."""
import math
from layout_features import at, node_at_distance
from layout_props import Placer, face_yaw, turn_at


def route_point(route, u):
    pts = route['points']
    lengths = [math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(pts, pts[1:])]
    target, run = u * sum(lengths), 0.0
    for a, b, ln in zip(pts, pts[1:], lengths):
        if run + ln >= target:
            t = (target - run) / ln
            return (a['x'] + (b['x'] - a['x']) * t, a['y'] + (b['y'] - a['y']) * t, a['z'] + (b['z'] - a['z']) * t,
                    math.atan2(b['x'] - a['x'], b['z'] - a['z']))
        run += ln
    b = pts[-1]
    return b['x'], b['y'], b['z'], math.atan2(pts[-1]['x'] - pts[-2]['x'], pts[-1]['z'] - pts[-2]['z'])


def furnace_run(P):
    lo, hi = P.zones['furnace']
    P.pistons = []
    for h in P.track['timed_hazards']:
        edge = P.edge(h['node']) - .25
        item = P.at_node('piston', 'piston-housing', h['node'], h['side'] * edge, face='road', spans=True)
        x, z, heading = at(P.nodes, h['node'], 0, h['side'] * edge)
        P.occupied.append((*at(P.nodes, h['node'], 0, h['side'] * (edge + 4.4))[:2], 6.0))
        P.pistons.append(dict(id=h['id'], x=x, z=z, yaw=face_yaw(heading, h['side'], 'road')))
    P.banks = []
    for node in range(lo + 2, hi, 4):
        side = P.outside(node)
        item = P.at_node('furnace_bank', 'furnace-module', node, side * (P.edge(node) + 6.5))
        if item:
            P.banks.append(item)
            P.at_node('furnace_feed', 'pipe-module', node + 2, side * (P.edge(node) + 2.6), face='road')
    P.line('furnace_light', ['track-light'], range(lo + 1, hi, 3), 0, 2.0)


def blast_jump(P):
    m = P.marks
    P.at_node('furnace_gantry', 'furnace-gantry', m['jump_start'] + 1, 0, face='back', spans=True)
    ramp = m['ramp']
    for k, off in enumerate((4, 9, 15, 22)):
        for s in (-1, 1):
            node = ramp + off
            item = P.at_node('jump_furnace', 'furnace-module', node, s * (P.edge(node) + 6.5))
            if item and k % 2 == 0:
                P.banks.append(item)
    for s in (-1, 1):
        P.at_node('jump_pipe', 'pipe-module', ramp + 12, s * (P.edge(ramp + 12) + 2.8))
    lo, hi = P.zones['jump']
    P.line('jump_light', ['track-light'], range(lo + 1, hi, 2), 0, 1.8)


def backstage(P):
    lo, hi = P.zones['backstage']
    for node in range(lo + 3, hi - 1, 3):
        side = P.outside(node)
        asset = ['equipment-case-stack', 'speaker-tower', 'equipment-case-stack'][(node // 3) % 3]
        P.at_node('backstage_prop', asset, node, side * (P.edge(node) + 3.2))
        P.at_node('backstage_light', 'track-light', node + 1, -side * (P.edge(node) + 1.8))
    for node in (lo + 6, lo + 12):
        side = P.outside(node)
        for level in (0, 1.05):
            P.at_node('stage_support', 'stage-truss', node, side * (P.edge(node) + 6.5), y=level, face='road')


def solo_route(P):
    r = P.track['shortcuts'][0]
    for k, u in enumerate((.25, .40)):
        x, y, z, heading = route_point(r, u)
        P.put('solo_production_gate', 'solo-route-gate', x, z, heading + math.pi, y=round(y - .1, 3),
              boxes=P.box_for_gate(), spans=True)
    lo, hi = P.zones['solo']
    for node in range(lo + 3, hi - 2, 3):
        side = P.outside(node)
        asset = ['pipe-module', 'equipment-case-stack', 'speaker-tower'][(node // 3) % 3]
        P.at_node('solo_prop', asset, node, side * (P.edge(node) + 3.4))
    P.line('solo_light', ['track-light'], range(lo + 2, hi - 1, 4), -P.outside(lo + 4), 2.2)


def main_stage(P):
    mid = P.straight_middle('stage')
    P.stage_node = mid
    edge = P.edge(mid)
    P.at_node('stage_portal', 'stage-portal', mid, 0, face='back', spans=True)
    stage = P.at_node('main_stage', 'main-stage', mid, edge + 6 + 11 + 3, face='road', spans=True)
    P.stage = stage
    P.occupied.append((stage['position']['x'], stage['position']['z'], 22))
    for k, off in enumerate((-18, -9, 0, 9, 18)):
        P.at_node('stage_crowd', 'crowd-silhouettes', mid + round(off / 5), -(edge + 3.5), face='road')
    for off in (-24, -8, 8, 24):
        P.at_node('stage_screen', 'led-screen', mid + round(off / 5), -(edge + 9), face='road')
    for off in (-20, -10, 10, 20):
        P.at_node('stage_spot', 'spotlight-tower', mid + round(off / 5), edge + 4, face='road')
    for off in (-14, 14):
        P.at_node('stage_speaker', 'speaker-tower', mid + round(off / 5), edge + 7.5, face='road')
    lo, hi = P.zones['stage']
    P.line('stage_light', ['track-light'], range(lo + 2, hi - 1, 3), 0, 1.6)


def mosh_pit(P):
    lo, hi = P.zones['mosh']
    a, b = P.nodes[lo - 1], P.nodes[hi - 1]
    cx, cz = (a['x'] + b['x']) / 2, (a['z'] + b['z']) / 2
    P.mosh = (cx, cz)
    P.occupied.append((cx, cz, 17))
    for k in range(8):
        ang = k * math.tau / 8 + .2
        x, z = cx + math.sin(ang) * 11.5, cz + math.cos(ang) * 11.5
        P.put('mosh_crowd', 'crowd-silhouettes', x, z, ang + math.pi, spans=True, claim=False)
    P.put('mosh_tower', 'spotlight-tower', cx, cz, 0, spans=True, claim=False)
    for node in range(lo + 1, hi, 4):
        side = P.outside(node)
        P.at_node('mosh_tower', 'spotlight-tower', node, side * (P.edge(node) + 5))
        P.at_node('mosh_speaker', 'speaker-tower', node + 2, side * (P.edge(node) + 9))
    P.line('mosh_light', ['track-light'], range(lo + 2, hi - 1, 4), -P.outside(lo + 3), 1.6)


def amp_tunnel(P):
    m = P.marks
    first, last = m['tunnel_start'] + 5, m['tunnel_end'] - 3
    P.tunnel = (first, last)
    for node in range(first, last):
        P.at_node('tunnel_segment', 'amp-tunnel-segment', node, 0, along=4.0, face='forward', spans=True)
    P.at_node('tunnel_portal_in', 'amp-tunnel-portal', first, 0, face='back', spans=True)
    P.at_node('tunnel_portal_out', 'amp-tunnel-portal', last, 0, face='forward', spans=True)
    for node in range(m['tunnel_start'] + 1, first, 2):
        P.line('tunnel_runin', ['speaker-tower', 'track-light'], [node], 0, 3.0)
    lo, hi = P.zones['tunnel']
    for node in range(last + 1, hi, 3):
        P.line('tunnel_runout', ['track-light'], [node], 0, 2.0)


def maintenance(P):
    r = P.track['shortcuts'][1]
    heading0 = route_point(r, 0)[3]
    P.corridor = r
    for run in r['openings']:
        node = (run['from'] + run['to']) // 2
        wx, _, wz = at(P.nodes, node, 0, run['side'] * P.edge(node))[0], 0, at(P.nodes, node, 0, run['side'] * P.edge(node))[1]
        best, u_best = 1e9, 0
        for k in range(101):
            x, y, z, h = route_point(r, k / 100)
            d = math.hypot(x - wx, z - wz)
            if d < best:
                best, u_best = d, k / 100
        x, y, z, h = route_point(r, u_best)
        P.put('maintenance_door', 'maintenance-door', x, z, h + math.pi, spans=True)
    x, y, z, h = route_point(r, .5)
    P.put('maintenance_block', 'maintenance-block', x, z, h, spans=True)
    lo, hi = P.zones['maintenance']
    for node in range(lo + 4, hi - 2, 3):
        side = P.outside(node)
        asset = ['pipe-module', 'equipment-case-stack', 'speaker-tower', 'pipe-module'][(node // 3) % 4]
        P.at_node('service_prop', asset, node, side * (P.edge(node) + 3.2))
    P.line('service_light', ['track-light'], range(lo + 3, hi - 1, 4), -P.outside(lo + 6), 2.0)


def final_riff(P):
    m = P.marks
    P.at_node('final_riff_arch', 'final-riff-arch', m['sweeper_end'] - 9, 0, face='back', spans=True)
    lo, hi = P.zones['final_riff']
    for k, node in enumerate(range(lo + 1, hi + 1, 2)):
        for s in (-1, 1):
            P.at_node('final_mast', 'track-light', node, s * (P.edge(node) + 1.8))
    for node in (lo + 3, hi - 3):
        for s in (-1, 1):
            P.at_node('final_speaker', 'speaker-tower', node, s * (P.edge(node) + 6))


def pit(P):
    n = len(P.nodes)
    for node, s, asset in ((n - 2, 1, 'equipment-case-stack'), (n - 4, -1, 'equipment-case-stack'),
                           (n - 1, 1, 'speaker-tower'), (n - 3, -1, 'speaker-tower')):
        P.at_node('pit_prop', asset, node, s * (P.edge(node) + 4.0))


def dress(P):
    for step in (furnace_run, blast_jump, backstage, solo_route, main_stage, mosh_pit, amp_tunnel,
                 maintenance, final_riff, pit):
        step(P)
    return P
