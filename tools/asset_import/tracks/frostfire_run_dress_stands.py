"""THE AUDIENCE OF FROST AND FIRE (Sprint 6 F05-T04): one full grandstand on the start straight, lookouts behind stone and glass, a concert crowd at the Twin Dragon Stage, and nobody on the volcano.

* The Thermal Hall stands on the driver's left of the line, opposite the pit halls: a row of low vaults whose front edge is an arch of cold light, seven rows under radiators, three segments before the gate and
  five after it. Until now six small stations stood here 48 m apart, two crowds in turn. At each head of the row grows a crystal of steel and ice. The banners stand in the joints, where they hide nobody.
* Lookouts take the place of the old timber platforms, whose people were boxes: two on the outer rim of the Split and one beside the landing of the Frostfire Leap. The stand and the platform that stood on rock
  pillars over the lava are gone, and so are the two terraces 9 and 12 m from the lava vents of the Rift.
* Two camps, frost on the driver's left and fire on the right, like the lights and emblems of the track: every block of people is drawn for its side (crowd_build.TRACKS 'ff-frost', 'ff-fire').
* The people are life entries (layout_life.stand_people), each moves alone. No collider, everything is behind the barrier (tests/frostfire_circuit.lua).
Placed last of all: the filler rules draw from seeded streams, a claim made before them would move rocks and trees on the whole track. What stands on the site gives way instead.
"""
import math
from layout_features import at
from layout_life import stand_people
from tracks.frostfire_run_dress_set import plinth

PITCH, LATERAL = 21.0, 26.5                         # metres from segment to segment (the vaults share their columns); from the centre line to the middle of a segment, so the row is straight although the road narrows
ROWS = ((-19.5, -1, 3), (19.5, 1, 5))               # (metres from the line to the middle of the first segment, direction, how many); the frost tower of the gate stands between the two rows
FRONT, BACK = 5.4, 6.0                              # depth of a segment before and behind its middle
SITE = ('start_stand', 'start_platform', 'pine', 'snow_bank', 'wall_frost', 'fang_crystal')     # what gives way in the footprint of the hall
JOINTS = {'start_banner_5': -51.0, 'start_banner_7': -30.0, 'start_banner_11': 51.0, 'start_banner_13': 72.0, 'start_banner_15': 93.0}      # banners in front of the hall move to the nearest joint
SPLIT, LEAP = ('split_crowd_1', 'split_crowd_2'), ('leap_crowd_1', 'leap_crowd_2')
LEAP_NODE, LEAP_GAP, LEAP_TURN = 188, 11.5, 28.0    # node beside the landing of the Frostfire Leap, metres from the edge of the road to the middle of the lookout, degrees it turns toward the jump
CALM = (('crowd_5', 36, 1), ('crowd_6', 40, -1))    # the two terraces of the lava vents: (id, new node, side); the bend after the stage had no audience
FANS, FANS_AHEAD, FANS_TOP = 9.6, 19.0, 2.2         # the concert crowd: metres to each side of the stage's middle, metres in front of it, height of its snow terrace (the slope below rises from 0 to 1.6 m)
PEOPLE = {'ff-hall-a': ('crowd-ff-hall-a', 'crowd-ff-hall-b', 'crowd-ff-hall-c', 'crowd-ff-hall-d'), 'ff-hall-b': ('crowd-ff-hall-c', 'crowd-ff-hall-d', 'crowd-ff-hall-a', 'crowd-ff-hall-b'),
          'ff-lookout': ('crowd-ff-lookout-a', 'crowd-ff-lookout-b'), 'ff-stand-a': ('crowd-ff-stand-a', 'crowd-ff-stand-c'), 'ff-stand-b': ('crowd-ff-stand-b', 'crowd-ff-stand-d')}


def hall(P, ctx):
    from tracks.frostfire_run_dress import walk
    lap = sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(ctx.nodes, ctx.nodes[1:] + ctx.nodes[:1]))
    line = ctx.nodes[0]

    def in_the_way(item):
        p = item['position']
        if not item['id'].startswith(SITE):
            return False
        reach = 7.0 if item['id'].startswith('snow_bank') else 3.0
        z, side = p['z'] - line['z'], p['x'] - line['x']
        low, high = ROWS[0][0] - PITCH * (ROWS[0][2] - .5) - 9.0, ROWS[1][0] + PITCH * (ROWS[1][2] - .5) + 9.0
        return item['id'].startswith(('start_stand', 'start_platform')) or (10.0 < side < LATERAL + BACK + reach and low - reach < z < high + reach)
    P.items[:] = [item for item in P.items if not in_the_way(item)]
    for item in P.items:
        if item['id'] in JOINTS:
            item['position']['z'] = round(line['z'] + JOINTS[item['id']], 3)
    k = 0
    for first, way, count in ROWS:
        for i in range(count):
            node, along = walk(ctx, 1, (first + way * i * PITCH) % lap)
            P.at_node('thermal_hall', 'ff-hall-' + 'ab'[k % 2], node, LATERAL, along=along, face='road', y=0.0, ground=True, spans=True)
            k += 1
        ends = (first - way * PITCH / 2, first + way * PITCH * (count - .5))
        for along in ends:
            node, a = walk(ctx, 1, along % lap)
            P.at_node('hall_end', 'ff-hall-end', node, LATERAL, along=a, face='road', y=0.0, ground=True, spans=True)
        node, a = walk(ctx, 1, (ends[1] + way * 5.0) % lap)
        P.at_node('ice_crown', 'ff-ice-crown', node, LATERAL - 1.5, along=a, face='road', y=0.0, ground=True, spans=True)


def lookouts(P, ctx):
    for item in P.items:
        if item['id'] in SPLIT:
            item['asset'] = item['asset'].rsplit('/', 1)[0] + '/ff-lookout.glb'
        elif item['id'] == 'maw_stand_1':                          # both stations before the Maw stand on the driver's left: the frost camp
            item['asset'] = item['asset'].rsplit('/', 1)[0] + '/ff-stand-a.glb'
    P.items[:] = [item for item in P.items if item['id'] not in LEAP]
    node = LEAP_NODE
    lateral = -(ctx.nodes[node - 1]['width'] / 2 + LEAP_GAP)
    x, z, heading = at(ctx.nodes, node, 0.0, lateral)
    yaw = heading + math.pi / 2 - math.radians(LEAP_TURN)      # the front to the road, then toward the jump they came for
    y = P.node_y(node)
    plinth(P, x, z, y, 20.0, 11.0, yaw)
    P.put('leap_lookout', 'ff-lookout', x, z, yaw, y, spans=True)


def terraces(P, ctx):
    """The two terraces beside the lava vents move to calm ground; the others keep their place."""
    from tracks.frostfire_run_dress_crowd import OFFSET
    for ident, node, side in CALM:
        k = next((i for i, s in enumerate(P.spots) if s[0] == ident), None)
        if k is None:
            continue
        _, asset, x, y, z, _ = P.spots[k]
        near = min((i for i in P.items if i['id'].startswith('plinth')), key=lambda i: math.hypot(i['position']['x'] - x, i['position']['z'] - z))
        P.items.remove(near)
        lateral = side * (P.edge(node) + OFFSET)
        x, z, heading = at(ctx.nodes, node, 0.0, lateral)
        yaw, y = heading - side * math.pi / 2, P.node_y(node)
        P.spots[k] = (ident, asset, x, round(y, 3), z, yaw)
        px, pz, _ = at(ctx.nodes, node, 0.0, lateral + side * 1.0)
        plinth(P, px, pz, y, 24.0, 9.0, yaw)


def stage_terrace(P):
    """One flat terrace of rock and snow under the whole concert crowd: on the bare slope half of the people stood in the snow to the hip."""
    stage = next((i for i in P.items if i['id'] == 'dragon_stage_1'), None)
    if stage is not None:
        p, yaw, ahead = stage['position'], stage['yaw'], FANS_AHEAD - 1.7
        plinth(P, p['x'] + ahead * math.sin(yaw), p['z'] + ahead * math.cos(yaw), FANS_TOP + .3, 40.0, 11.0, yaw)


def stands(P, ctx):
    hall(P, ctx)
    lookouts(P, ctx)
    terraces(P, ctx)
    stage_terrace(P)


def people(P):
    """The life entries: the people of the stands and the concert crowd on the snow in front of the Twin Dragon Stage."""
    out = stand_people(P, PEOPLE)
    stage = next((i for i in P.items if i['id'] == 'dragon_stage_1'), None)
    if stage is not None:
        p, yaw = stage['position'], stage['yaw']
        for k, (side, asset) in enumerate(((-FANS, 'crowd-ff-fans-a'), (FANS, 'crowd-ff-fans-b'))):      # frost in front of the ice dragon, fire in front of the basalt one; they look at the stage
            x, z = p['x'] + side * math.cos(yaw) + FANS_AHEAD * math.sin(yaw), p['z'] - side * math.sin(yaw) + FANS_AHEAD * math.cos(yaw)
            out.append(dict(id='stage_fans_%d' % (k + 1), asset=asset, position=[round(x, 3), FANS_TOP, round(z, 3)], yaw=round(yaw + math.pi, 4)))
    return out
