"""INDUSTRIAL YARDS AND CROWDS: the Forge Works around the mountain road. The start straight and the grid straight are lined with work crews on steel terraces behind the
barrier, warehouses, container stacks and floodlight towers; the valley below the cliff and the forge holds the rest of the works (cooling towers with steam, tank farms, flare
stacks with fire, warehouses, containers) on slag and wet concrete plates. Everything is placed from the lap (node frames and zones, metres), never from hand coordinates, and a
spot without room is simply skipped by the Placer."""
import math
import people
from layout_features import at
from layout_props import face_yaw
from track_geometry import main_distance
from tracks.machine_reign_dress import stations

DECK = .68
START_ZONES = (('start', 1, 17), ('pit', 262, 282))


def side_terraces(P, ctx):
    """Steel terraces with a cheering work crew behind the barrier on the left of the start and the grid straight (the pit lane stands on the right)."""
    k = 0
    for zone in ('start', 'pit'):
        lo, hi = ctx.zone(zone)
        for node, along in stations(ctx, lo + 1, hi - 1, 34.0, first=14.0):
            if abs(P.nodes[node - 1]['x']) > 1 or abs(P.nodes[node - 1]['z']) < 40:
                continue                                          # only the straight itself, and not under the start gate
            P.spot_at_node('crowd', 'crowd-tf-' + 'ab'[k % 2], node, -(P.edge(node) + 4.4), along=along, face='road', ground=True, y=0.0)
            k += 1


def yards(P, ctx):
    """Warehouses and container stacks behind the terraces, floodlight towers at the barrier."""
    k = 0
    for zone, first in (('start', 30.0), ('pit', 30.0)):
        lo, hi = ctx.zone(zone)
        for node, along in stations(ctx, lo + 1, hi - 1, 64.0, first=first):
            if abs(P.nodes[node - 1]['x']) > 1 or abs(P.nodes[node - 1]['z']) < 60:
                continue
            P.at_node('warehouse', 'tf-warehouse', node, -(P.edge(node) + 30.0 + (k % 2) * 6.0), along=along, face='road', ground=True, y=0.0)
            P.at_node('containers', 'tf-container-stack-' + 'ab'[k % 2], node, -(P.edge(node) + 15.0), along=along + 32.0, face='road', ground=True, y=0.0)
            P.at_node('floodlight', 'tf-floodlight-tower', node, -(P.edge(node) + 8.5), along=along - 20.0, face='road', ground=True, y=0.0)
            k += 1


def trackside(P, ctx):
    """Smaller works right behind the barrier on the stretches that are at ground level or flat: container stacks, pipe racks, tank farms and warehouses 13-35 m from the barrier, wherever the
    Placer finds room beside the terraces, so no fast straight is lined by nothing but the mountain."""
    k = 0
    for zone, pitch in (('start', 36.0), ('pit', 36.0), ('thunder', 36.0), ('hammer', 44.0), ('tunnel', 52.0), ('drop', 48.0), ('forge', 50.0)):
        lo, hi = ctx.zone(zone)
        for node, along in stations(ctx, lo + 1, hi - 1, pitch, first=pitch / 2):
            nd = P.nodes[node - 1]
            if zone in ('start', 'pit') and abs(nd['x']) < 1 and abs(nd['z']) < 50:
                continue                                          # the start gate and its sight line stay open
            asset = ('tf-container-stack-a', 'tf-pipe-rack', 'tf-container-stack-b', 'tf-tank-farm', 'tf-warehouse')[k % 5]
            for side in ((1, -1) if k % 2 == 0 else (-1, 1)):
                done = False
                for reach in (13.0, 22.0, 32.0):
                    if P.at_node('trackside', asset, node, side * (P.edge(node) + reach), along=along, face='road', ground=True, y=0.0, extra_yaw=((k * 29) % 9 - 4) * .04):
                        done = True
                        break
                if done:
                    break
            k += 1


def valley(P, ctx):
    """The works below the road: where the chase camera looks over the gorge, groups of cooling towers, tank farms, flare stacks, warehouses and containers stand on the valley floor."""
    k = 0
    for zone, pitch, far in (('climb', 96.0, 54.0), ('bridge', 90.0, 62.0), ('cliff', 84.0, 70.0), ('forge', 92.0, 64.0), ('drop', 88.0, 60.0), ('hammer', 96.0, 58.0),
                             ('tunnel', 110.0, 60.0), ('thunder', 100.0, 64.0)):
        lo, hi = ctx.zone(zone)
        for node, along in stations(ctx, lo + 1, hi - 1, pitch, first=pitch / 3):
            asset = ('tf-cooling-tower', 'tf-tank-farm', 'tf-warehouse', 'tf-container-stack-a', 'tf-flare-stack', 'tf-pipe-rack', 'tf-container-stack-b')[k % 7]
            placed = None
            for reach in (0.0, 24.0, 48.0, 72.0):                   # the loops of the road leave room only here and there: try further out before giving up
                for side in (P.outside(node), -P.outside(node)):
                    placed = P.at_node('works', asset, node, side * (P.edge(node) + far + reach + (k % 3) * 8.0), along=along, face='road', ground=True, y=0.0, extra_yaw=(k % 4) * .2)
                    if placed:
                        break
                if placed:
                    break
            if placed:
                p = placed['position']
                if asset == 'tf-flare-stack':
                    P.flames.append((p['x'], p['y'] + 36.0, p['z'], 2.4))
                elif asset == 'tf-cooling-tower':
                    P.smoke.append((p['x'], p['y'] + 44.0, p['z'], 3.2))
            k += 1


def ground(P, ctx):
    """Slag and wet concrete plates under the works (visual only, no collision, never closer to a road than their own half size)."""
    k = 0
    for item in [i for i in P.items if i['id'].startswith(('warehouse', 'works', 'containers'))]:
        p = item['position']
        if p['y'] > .5 or main_distance(P.track, p['x'], p['z']) < 62.0:
            continue
        P.put('works_ground', ('tf-ground-slag-a', 'tf-ground-wet-a', 'tf-ground-slag-b', 'tf-ground-wet-b')[k % 4], p['x'], p['z'], (k % 4) * math.pi / 2, y=0.0, spans=True, claim=False)
        k += 1


def windsocks(P, ctx):
    """Windsocks on steel poles at the barrier: the storm is easiest to read from them. Away from the road, one every ~110 m, alternating sides.
    The first one stands past the end of the main grandstand (Sprint 6 T04-T04), not in front of its people."""
    k = 0
    for zone, pitch in (('start', 164.0), ('climb', 100.0), ('bridge', 110.0), ('cliff', 100.0), ('drop', 110.0), ('hammer', 110.0), ('thunder', 100.0), ('pit', 80.0)):
        lo, hi = ctx.zone(zone)
        for node, along in stations(ctx, lo + 1, hi - 1, pitch, first=pitch / 2):
            side = 1 if k % 2 == 0 else -1
            P.flag_at_node('tf-windsock', node, side * (P.edge(node) + 1.2), along=along, face='forward' if side > 0 else 'back')
            k += 2 if zone == 'start' else 1        # the start has room on the left only (the pit exit is on the right); the sides of the others stay as they are


DECK_TOP = 6.0                 # height of the slab of tf-deck-support (the crowd terrace stands on it)
SECTORS = ('climb', 'bridge', 'cliff', 'forge', 'drop', 'hammer', 'tunnel', 'thunder')       # SECTOR 1 ... 8 of the lap (the grid is the start and the end of it)


def observation_decks(P, ctx):
    """Observation decks: a work crew cheers from a steel trestle 6 m up over the places where the road is at the ground (the viaduct and the cliffs have no ground to stand on): the outside of the
    first climb bend and of the last corner, where the camera looks across the bend. The crowd is reserved first (a life entry that jumps when the kart passes, see `cheer`), the trestle then
    stands under it. Both lie beyond the barrier, nothing here has a collider."""
    m = ctx.marks
    lo, _ = ctx.zone('climb')
    for base, node, along in (('deck_climb', lo + 3, 0.0), ('deck_finale', ctx.node_before(m['last_corner'], 40.0), 0.0)):
        side = P.outside(node)
        for reach in (16.0, 24.0, 32.0):
            lateral = side * (P.edge(node) + reach)
            ident = P.spot_at_node(base, 'crowd-tf-b' if base == 'deck_finale' else 'crowd-tf-a', node, lateral, along=along, face='road', y=DECK_TOP, ground=True)
            if ident is None:
                continue
            x, z, heading = at(ctx.nodes, node, along, lateral)
            P.put(base + '_trestle', 'tf-deck-support', x, z, face_yaw(heading, side, 'road'), 0.0, spans=True)
            break


def sector_signs(P, ctx):
    """The SECTOR boards: one on the right (or, where that is taken, the left) of the road a few metres into each of the eight sections, facing the oncoming driver."""
    for n, zone in enumerate(SECTORS, 1):
        lo, _ = ctx.zone(zone)
        node = lo + 3
        done = False
        for side in (1, -1):
            for reach in (3.0, 4.0, 5.0):
                if P.at_node('sector_sign', f'tf-sector-sign-{n}', node, side * (P.edge(node) + reach), face='back'):
                    done = True
                    break
            if done:
                break


def dress_yard(P, ctx):
    windsocks(P, ctx)
    people.corner_posts(P, ctx, count=4)
    side_terraces(P, ctx)
    yards(P, ctx)
    trackside(P, ctx)
    valley(P, ctx)
    ground(P, ctx)
