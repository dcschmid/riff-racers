"""THE FORGE: the arched portal at the end of the cliff run, the hall ribs and wall panels along the road, the giant crucible in the middle of the loop with its lava lake, the machines
beside the Furnace Cut, and the foundry on its decks behind the loop with the blast furnace and the stacks. Placed from the chord frame of the Furnace Cut (s along the chord from the fork,
v to its right, plan-right positive); the road is flat at the forge level, the compound stands on the ground (crucible, blast furnace, stacks) or on foundry decks at the road level.
"""
import math
from layout_features import at
from layout_props import face_yaw
from track_geometry import clear_route_spot, main_distance
from tracks import machine_reign_cuts as cuts
from tracks.machine_reign_dress import stations, flame

FORGE_Y = 30.0


def frame(ctx, s, v):
    return cuts.frame(ctx, 'furnace_entry', 'furnace_exit', s, v)


def clear_of_routes(P, x, z, margin):
    """True when (x, z) is `margin` m clear of every shortcut corridor (its edge, not its centre line)."""
    for r in P.track.get('shortcuts', []):
        for a, b in zip(r['points'], r['points'][1:]):
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz or 1)))
            if math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u) < r['width'] / 2 + margin:
                return False
    return True


def big(P, base, asset, x, z, yaw, y, scale, radius):
    """A landmark that stands where nothing else may: it claims `radius` m of ground for the filler rules that run after it."""
    item = P.put(base, asset, x, z, yaw, y, scale, spans=True)
    if item is not None:
        P.occupied.append((x, z, radius))
    return item


def deck_prop(P, ctx, deck, base, asset, du, dv, yaw_off=0.0, scale=None):
    """A prop at (du along the chord, dv to its right) of a deck centre, standing on the deck surface (the forge level)."""
    x, z, h = frame(ctx, deck[0] + du, deck[1] + dv)
    return big(P, base, asset, x, z, h + yaw_off, FORGE_Y, scale, 16.0)


def forge(P, ctx):
    m = ctx.marks
    entry = ctx.node_before(m['furnace_entry'], 18.0)
    item = P.at_node('forge_portal', 'tf-forge-portal', entry, 0, face='back', spans=True, scale=[1.1, 1.0, 1.0])
    if item is not None:
        P.occupied.append((item['position']['x'], item['position']['z'], 22.0))
    lo, hi = ctx.zone('forge')
    for k, (node, along) in enumerate(stations(ctx, lo + 1, hi, 28.0, first=10.0)):
        legs = [at(ctx.nodes, node, along, s * 15.9)[:2] for s in (-1, 1)]
        if any(not clear_of_routes(P, x, z, 2.2) for x, z in legs):          # a leg of the rib may not stand in the Furnace Cut (the audit found one in the middle of its corridor)
            continue
        P.at_node('forge_rib', 'tf-forge-rib', node, 0, along=along, face='forward', spans=True, scale=[1.12, 1.0, 1.0])
    # wall panels: the outside of the loop and both sides of the straights, the hall's skin. The module is 12 m long and 1.7 m thick: its long axis runs along the road (`face='road'` stood it
    # across the road as a fin that reached 3.6 m into the shoulder, a solid with no collision). A steam vent stands in the hall wall instead of a panel.
    vents = [h for h in P.track.get('timed_hazards', []) if h['id'].startswith('steam')]
    walls = []
    for k, (node, along) in enumerate(stations(ctx, lo + 1, hi, 12.0, first=6.0)):
        side = P.outside(node)
        x, z, _ = at(ctx.nodes, node, along, side * (P.edge(node) + 2.4))
        if any(math.hypot(x - at(ctx.nodes, h['node'], 0, h['side'] * P.edge(h['node']))[0], z - at(ctx.nodes, h['node'], 0, h['side'] * P.edge(h['node']))[1]) < 9.0 for h in vents):
            continue
        item = P.at_node('forge_wall', 'tf-forge-wall-a', node, side * (P.edge(node) + 2.4), along=along, face='forward')
        if item is not None:
            walls.append((item, node, along, side))
    # the central crucible on its lava lake, in the pocket between the loop and the cut
    x, z, h = frame(ctx, 56.0, -18.0)
    big(P, 'lava_lake', 'tf-lava-pool-a', x, z, h, 0.0, [.95, .95, .95], 22.0)
    big(P, 'crucible', 'tf-crucible', x, z, h + math.pi / 2, 0.0, [.8, .8, .8], 14.0)
    flame(P, {'position': dict(x=x, y=29.0, z=z)}, 7.5, 2.6)
    P.sparks.append((x, 37.5, z))
    P.smoke.append((x, 40.0, z, 1.6))
    # the Furnace Cut: the gate where the walls begin and three machines beside the slalom
    # the gate stands where the corridor has left the road far enough for both legs to be clear of it (a leg on the road was a solid with no collision)
    route = next(r for r in P.track['shortcuts'] if r['id'] == 'furnace_cut')
    spot = clear_route_spot(P.track, route, False, leg=5.2, clear=5.5)
    if spot is not None:
        P.put('cut_gate', 'tf-cut-gate', spot[0], spot[1], spot[2] + math.pi, FORGE_Y, None, spans=True)
    for s, asset in ((36.0, 'tf-forge-machine-a'), (56.0, 'tf-forge-machine-b'), (78.0, 'tf-forge-machine-c')):
        x, z, h = frame(ctx, s, 9.5)
        big(P, 'cut_machine', asset, x, z, h - math.pi / 2, FORGE_Y, None, 6.0)
    # rotating gears on the wall panels of the hall (the deco share of the quality tier decides how many turn)
    for k, (item, node, along, side) in enumerate(walls[:6]):                  # the gear sits on the road-facing face of the panel (the panel's own yaw runs along the road)
        gx, gz, heading = at(ctx.nodes, node, along, side * (P.edge(node) + 1.2))
        P.deco.append(('gear-wheel', gx, item['position']['y'] + 5.2, gz, face_yaw(heading, side, 'road'), dict(type='rotate', axis='z', speed=.25 if k % 2 else -.25, bpm_sync=True, music_gain=.15)))
    # foundry decks (carry buildings at the road level), the blast furnace, the stacks and the far silhouettes
    decks = ((54.0, -78.0), (38.0, 46.0))
    for du, (s, v) in enumerate(decks):
        x, z, h = frame(ctx, s, v)
        big(P, 'foundry_deck', 'tf-foundry-deck', x, z, h, FORGE_Y, None, 30.0)
    deck = decks[0]
    deck_prop(P, ctx, deck, 'hall', 'tf-hall-block', -14.0, 0.0, math.pi / 2)
    deck_prop(P, ctx, deck, 'hall', 'tf-hall-block', 15.0, -2.0, math.pi / 2)
    deck_prop(P, ctx, deck, 'silos', 'tf-silo-cluster', 0.0, -10.0, 0.0)
    deck = decks[1]
    deck_prop(P, ctx, deck, 'hall', 'tf-hall-block', -4.0, 6.0, -math.pi / 2)
    deck_prop(P, ctx, deck, 'silos', 'tf-silo-cluster', 14.0, -8.0, math.pi)
    for k, (s_, v_) in enumerate(((14.0, 4.0), (40.0, -8.0))):
        x, z, h = frame(ctx, 38.0 + 20.0 * k, 10.5)
        P.deco.append(('robot-arm', x, FORGE_Y, z, h - math.pi / 2, dict(type='sweep', axis='y', speed=.12, amplitude=.7, music_gain=.2, phase=round(k * .3, 2))))
    x, z, h = frame(ctx, 58.0, -142.0)
    big(P, 'blast_furnace', 'tf-blast-furnace', x, z, h, 0.0, [1.15, 1.15, 1.15], 30.0)
    for name, s, v, asset in (('stack', 100.0, -112.0, 'tf-stack-a'), ('stack', 6.0, -108.0, 'tf-stack-b'), ('stack', 120.0, 70.0, 'tf-stack-b')):
        x, z, h = frame(ctx, s, v)
        item = big(P, name, asset, x, z, h, 0.0, None, 8.0)
        if item is not None:
            top = 70.0 if asset == 'tf-stack-a' else 54.0
            flame(P, dict(position=dict(x=x, y=top, z=z)), 1.2, 3.2)
            P.smoke.append((x, top + 3.0, z, 2.2))
    x, z, h = frame(ctx, 110.0, -66.0)
    big(P, 'pipe_bridge', 'tf-pipe-bridge', x, z, h + math.pi / 2, 0.0, None, 28.0)
    x, z, h = frame(ctx, -6.0, 60.0)
    big(P, 'crane', 'tf-crane-gantry', x, z, h + math.pi / 2, 0.0, None, 24.0)
    x, z, h = frame(ctx, 30.0, -128.0)
    big(P, 'slag', 'tf-slag-heap', x, z, h, 0.0, [1.4, 1.4, 1.4], 16.0)
    x, z, h = frame(ctx, 92.0, 30.0)
    big(P, 'lava_lake', 'tf-lava-pool-b', x, z, h, 0.0, None, 22.0)
