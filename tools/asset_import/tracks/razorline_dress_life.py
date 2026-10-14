"""RAZORLINE RIOT background life: a few large, readable motions instead of a hundred small ones. Everything is visual only and stands beyond the barrier line, far from the racing line
or inside the pit lane; the model-component budget of the race collection (256, tools/asset_import/presentation_assets.py) is the limit, so every entry earns its place:

  slewing cranes     three of the far cranes turn their jibs (a yaw sweep about the tower, one slow swing every 30-50 s): the view from the Razor Bridge, the arena and the ring
  stage lights       blinking beacons chase down both sides of the start straight toward the RIFF RACERS gantry, one every ~28 m, phase-shifted along the straight
  pit crew           three mechanics turn toward the lane (a yaw sweep, speed and phase differ per person), the others stand as landmarks
  pit status lights  red at the entry, green at the exit: blinking beacons beside the lane's two gantries
  stack smoke        three of the skyline's smokestacks breathe a plume of smoke (a scrolling column on the chimney top)

Every entry that the quality tier may thin out carries a `rank` (0..1) that its `deco` share compares with (game/core/environment/life.lua, quality_presets.lua): the cranes run from the
lowest tier that has any, the crew from the middle, the lights and the flags always. Gameplay does not read any of it.
"""
import math
import random
from layout_features import at
from layout_life import entry
from layout_props import SIZE, face_yaw
from track_geometry import main_distance

SIZE.update({'riot-far-crane': (60.0, 4.7), 'razor-beacon': (.8, .8), 'riot-flag-a': (3.0, .4), 'riot-flag-b': (3.0, .4)})
CRANE_SCALE = 1.2
CRANE_CLEAR = 38.0             # radius of the ground a crane claims (its jib is 30 m long): nothing else stands under it


def deco(P, base, asset, x, z, yaw, animation, y=0.0, radius=1.0, strict=True, **extra):
    """A decorative life prop on free ground: placed with the clearance rules of Placer.put (`free`), animated, never gameplay. `strict=False` is for a slim post at the barrier line (like a
    flag): only the pit lane footprint and the props already there are kept clear. Returns True when it found room."""
    ok = P.free(x, z, radius, not strict, min(radius, 1.5))
    if ok and not strict:
        ok = not any(math.hypot(x - ox, z - oz) < radius + orad - 1.0 for ox, oz, orad in P.occupied)
    if not ok:
        P.skipped += 1
        P.skips[base] = P.skips.get(base, 0) + 1
        return False
    P.moving.append((P.name(base), asset, x, round(y, 3), z, yaw, animation, extra))
    P.occupied.append((x, z, radius))
    return True


def far_cranes(P, ctx):
    """Three far cranes, 80-160 m from the road, one beside each of the three views that profit: the Razor Bridge (the city rises beside it), the Riot Arena and the Driftwall Ring. Seeded
    and found by node and metres, so a retuned lap moves them and never reshuffles them."""
    m = ctx.marks
    rnd = random.Random(31)
    placed = 0
    for k, (node, side) in enumerate(((m['bridge_top'] + 12, -1), (m['arena_end'] - 14, 1), (m['ring_end'] - 40, 1))):
        found = None
        for reach in (95.0, 115.0, 135.0, 80.0, 155.0):
            for along in (0.0, 30.0, -30.0, 60.0, -60.0):
                x, z, heading = at(P.nodes, node, along, side * (P.edge(node) + reach))
                if main_distance(P.track, x, z) > 60.0 and P.free(x, z, CRANE_CLEAR, False, 3.5) and not any(math.hypot(x - ox, z - oz) < 120 for ox, oz in found_cranes(P)):
                    found = (x, z)
                    break
            if found:
                break
        if not found:
            continue
        x, z = found
        P.moving.append((P.name('far_crane'), 'riot-far-crane', x, 0.0, z, rnd.uniform(0, math.tau),
                         dict(type='sweep', axis='y', amplitude=.55, speed=round(.020 + .004 * placed, 3), phase=round(.2 * placed, 2)), dict(deco_rank=round(.10 + .04 * placed, 2), scale=CRANE_SCALE)))
        P.occupied.append((x, z, CRANE_CLEAR))
        placed += 1
    return placed


def found_cranes(P):
    return [(x, z) for ident, asset, x, y, z, *_ in P.moving if asset == 'riot-far-crane']


def stage_lights(P, ctx):
    """A chase of blinking beacons down both sides of the start straight, toward the gantry: every ~28 m on the outside of the barrier, the phase advances along the straight so the blink
    runs toward the line (the show starts at the first stand and ends at the gantry)."""
    lo, hi = ctx.zone('arena')
    placed = 0
    step = max(1, ctx.node_after(lo, 28.0) - lo)
    for index, node in enumerate(range(lo + 2, hi - 2)[::step][:4]):
        for side in (-1, 1):
            x, z, heading = at(P.nodes, node, 0, side * (P.edge(node) + 1.7))
            animation = dict(type='blink', speed=.7, duty=.28, min=.06, max=1.0, phase=round((index * .22 + (.5 if side > 0 else 0)) % 1, 3))
            if deco(P, 'stage_light', 'razor-beacon', x, z, heading, animation, radius=.9, strict=False, scale=1.4, tint=[1.0, .62, .38]):
                placed += 1
    return placed


def pit_status(P, lane, markers):
    """Red status lights at the pit entry, green at the pit exit: a blinking beacon either side of the lane, a little past the gantries, outside the walls."""
    placed = 0
    for marker, tint in (('pit_speed_start', [1.0, .22, .18]), ('pit_speed_end', [.35, 1.0, .45])):
        s = markers[marker]['s'] + 5.0
        i = min(len(lane.s) - 1, max(range(len(lane.s)), key=lambda k: -abs(lane.s[k] - s)))
        left, right = lane.pts[i]['left'], lane.pts[i]['right']
        for k, lateral in enumerate((-(left + 1.4), right + 1.4)):
            x, z, yaw = lane.at(s, lateral)
            animation = dict(type='blink', speed=.9, duty=.5, min=.08, max=1.0, phase=round(.5 * k, 2))
            if deco(P, 'pit_status', 'razor-beacon', x, z, yaw, animation, radius=.9, strict=False, scale=1.4, tint=tint):
                placed += 1
    return placed


CHIMNEY = (0.0, 1.0, 41.8)      # the top of riot-stack's chimney in model space (Blender-style x right, y back, z up), at scale 1
PLUME_SCALE = 3.2


def stack_smoke(P, count=3):
    """A plume of smoke on the chimney of the three nearest skyline stacks that stand 70-220 m from the road: the industry is working, from the Razor Bridge and the arena alike."""
    stacks = [i for i in P.items if i['asset'].endswith('/riot-stack.glb')]
    stacks = sorted((main_distance(P.track, i['position']['x'], i['position']['z']), i['id']) for i in stacks if 70 <= main_distance(P.track, i['position']['x'], i['position']['z']) <= 220)
    by_id = {i['id']: i for i in P.items}
    placed = 0
    for k, (_, ident) in enumerate(stacks[:count]):
        item = by_id[ident]
        sc = max(item.get('scale') or [1.0])
        yaw, pos = item['yaw'], item['position']
        bx, by, bz = (c * sc for c in CHIMNEY)
        x, y, z = pos['x'] + math.cos(yaw) * bx - math.sin(yaw) * by, pos['y'] + bz, pos['z'] - math.sin(yaw) * bx - math.cos(yaw) * by
        P.moving.append((P.name('stack_smoke'), 'smoke-plume', x, round(y, 3), z, yaw, dict(type='scroll', axis='y', speed=.07, distance=10, phase=round(.3 + k * .27, 2), min=.6),
                         dict(scale=PLUME_SCALE, deco_rank=round(.2 + .1 * k, 2))))
        placed += 1
    return placed


def entries(P):
    """Life entries of everything placed here (P.moving): the rank and the scale of a prop ride in its animation extras."""
    out = []
    for ident, asset, x, y, z, yaw, animation, extra in P.moving:
        extra = dict(extra)
        out.append(entry(ident, asset, x, y, z, yaw, environment_animation=animation, **extra))
    return out
