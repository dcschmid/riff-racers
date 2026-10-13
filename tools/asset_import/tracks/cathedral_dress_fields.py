"""RUIN FIELDS: the paving below and beside the raised roads is the ruined city the circuit runs through. Broken walls, arcade fragments, piers, trees and braziers stand in groups 24-60 m
from the road on the paving, so a driver on a viaduct looks down on a place, not on a flat plain. Spots come from the lap (zones, metres from the road edge); a spot without room is
skipped by the Placer, and every prop stands on the terrain (`ground=True`), never on the road level."""
from tracks.cathedral_dress import stations, flame

# (zone, spacing in metres, first station): the long raised stretches carry most of the fields
ZONES = (('south_transept', 34.0, 12.0), ('cloister', 40.0, 20.0), ('ruined_gallery', 24.0, 10.0), ('bell_tower', 26.0, 8.0), ('final_nave', 30.0, 14.0), ('grand_apse', 44.0, 20.0))
REACH = (24.0, 34.0, 46.0, 58.0)
WALLS = ('cath-ruin-wall-a', 'cath-ruin-wall-b', 'cath-ruin-wall-c')
PIERS = ('cath-ruin-pier-b', 'cath-ruin-pier-a', 'cath-ruin-pier-c')
BAYS = ('cath-nave-bay-a', 'cath-nave-bay-b', 'cath-nave-bay-c')


def pick(k):
    """What stands at station k: mostly walls and piers, a tree or bush between them, an arcade fragment every seventh station, a brazier every ninth."""
    if k % 9 == 8:
        return 'brazier', 'cath-brazier'
    if k % 7 == 6:
        return 'ruin_bay', BAYS[k % 3]
    if k % 3 == 2:
        return 'ruin_tree', ('cath-tree-a', 'cath-tree-b', 'cath-bush')[(k // 3) % 3]
    return ('ruin_wall', WALLS[k % 3]) if k % 2 == 0 else ('ruin_pier', PIERS[k % 3])


def fields(P, ctx):
    k = 0
    for zone, pitch, first in ZONES:
        lo, hi = ctx.zone(zone)
        for node, along in stations(ctx, lo + 1, hi - 1, pitch, first=first):
            side = 1 if k % 2 == 0 else -1
            base, asset = pick(k)
            for reach in REACH:
                item = P.at_node(base, asset, node, side * (P.edge(node) + reach + (k % 4) * 3.0), along=along, face='road', ground=True, y=0.0, extra_yaw=((k * 37) % 11 - 5) * .06)
                if item:
                    if base == 'brazier':
                        flame(P, item, 3.1, 1.2)
                    break
            k += 1
