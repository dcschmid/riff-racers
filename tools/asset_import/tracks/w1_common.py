"""Dressing helpers shared by the Metal World 1 tracks: hazard hardware, signal gantries, braking boards."""
import math
from layout_features import at
from layout_props import SIZE, face_yaw
from layout_life import entry

SIZE.update({'doom-gate-bay': (4.8, 13.0), 'doom-gate-leaf': (3.4, 11.4), 'cathedral-column': (5.2, 5.2), 'cathedral-rib-arch': (36, 4.2), 'rose-window': (24, 3.0), 'crypt-ledge': (9.6, 4.4), 'chain-gantry': (6.0, 2.4), 'fire-brazier': (2.4, 2.4), 'press-frame': (8.2, 2.6), 'press-head': (4.6, 6.2), 'machine-arch': (29, 3.4), 'robot-arm': (2.4, 4.4), 'gear-wheel': (5.4, 1.0), 'steam-vent-stack': (3.0, 3.0), 'factory-smokestack': (4.4, 4.4), 'gate-housing': (4.4, 13.4), 'gate-gantry': (22, 2.0), 'gate-lamp': (1.9, .8), 'brake-board-a': (3.6, .5),
             'brake-board-b': (3.6, .5), 'brake-board-c': (3.6, .5), 'razor-blade-arch': (29, 3.2), 'razor-banner': (1.7, .4),
             'frostfire-arch': (26.4, 3.0), 'timber-bridge-span': (9.6, 1.3), 'frost-crystal-cluster': (5.5, 4.0), 'pine-cluster': (9.6, 6.2),
             'cliff-face': (34, 11), 'watchfire-hall': (42, 27), 'frost-barrier-a': (.63, 4.5), 'frost-barrier-b': (.65, 4.5)})


def hazard_hardware(P, track, nodes, rows_with_gantry=(), reach_scale=True):
    """Housing + animated moving part + signal lamp per hazard, by kind. Returns life entries.

    gate/doom: gate-housing at the wall and a sliding gate-leaf. piston: the Iron Chorus piston housing/head.
    press: a press-frame gantry over the footprint and a press-head that drops (life axis y). Slide kinds also get a
    lamp hanging 7 m before the row (lit while the machine telegraphs or is out); `rows_with_gantry` lists nodes that
    additionally get an overhead gate-gantry placed 7 m before the row so it never overlaps a sliding part.
    """
    life, placed = [], set()
    for h in track['timed_hazards']:
        kind = h.get('kind', 'piston')
        wall = P.edge(h['node']) - .25
        y = round(P.node_y(h['node']), 3) if P.elev else 0
        side = h['side']
        if kind == 'press':
            lateral = side * (wall - h['reach'] / 2.0)
            P.at_node('press_frame', 'press-frame', h['node'], lateral, face='road', spans=True)
            x, z, heading = at(nodes, h['node'], 0, lateral)
            scale = round(h['reach'] / 6.2, 3)
            life.append(entry(h['id'] + '_ram', 'press-head', x, round(y + 6.4, 3), z, face_yaw(heading, side, 'road'), scale=scale,
                              environment_animation=dict(type='timed', hazard=h['id'], axis='y', sign=-1, travel=5.9)))
        else:
            housing = {'gate': 'gate-housing', 'doom': 'doom-gate-bay'}.get(kind, 'piston-housing')
            P.at_node('hazard_bay', housing, h['node'], side * wall, face='road', spans=True)
            x, z, heading = at(nodes, h['node'], 0, side * wall)
            yaw = face_yaw(heading, side, 'road')
            if kind == 'piston':
                life.append(entry(h['id'] + '_head', 'piston-head', x, y, z, yaw,
                                  environment_animation=dict(type='timed', hazard=h['id'], axis='z', travel=min(h['reach'], 7.5))))
            else:
                leaf, size = ('doom-gate-leaf', 11.0) if kind == 'doom' else ('gate-leaf', 12.0)
                scale = round(h['reach'] / size, 3) if reach_scale else None
                extra = dict(scale=scale) if scale and abs(scale - 1) > .02 else {}
                life.append(entry(h['id'] + '_leaf', leaf, x, y, z, yaw,
                                  environment_animation=dict(type='timed', hazard=h['id'], axis='z'), **extra))
        if kind in ('gate', 'press'):        # doom gates are readable from afar by their own size and slow creep
            if h['node'] in rows_with_gantry and h['node'] not in placed:
                placed.add(h['node'])
                P.at_node('row_gantry', 'gate-gantry', h['node'], 0, along=-7.0, face='back', spans=True)
            lx, lz, lheading = at(nodes, h['node'], -7.0, side * (wall - h['reach'] / 2.0))
            life.append(entry(h['id'] + '_lamp', 'gate-lamp', lx, round(y + 4.3, 3), lz, lheading + math.pi,
                              environment_animation=dict(type='timed', hazard=h['id'], lamp=True, fixed=True)))
    return life


def brake_boards(P, ctx, node, spacing=(100, 70, 40), side=1):
    """Three braking markers (3, 2, 1 slashes) before a corner, on the outside of the approach."""
    for asset, meters in zip(('brake-board-a', 'brake-board-b', 'brake-board-c'), spacing):
        n = ctx.node_before(node, meters)
        P.at_node('brake_board', asset, n, side * (P.edge(n) + 1.6), face='back')
