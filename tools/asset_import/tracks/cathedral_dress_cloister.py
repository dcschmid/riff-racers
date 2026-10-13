"""CLOISTER: the courtyard between the narrow cut and the ring road. Arcade bays face the ring from inside, a well stands in the middle with trees and flowering bushes
around it, and a narrow pointed gate with guiding chevrons marks each mouth of the Cloister Cut. The courtyard centre is derived from the ring itself."""
import math
from tracks.cathedral_dress import place
from track_geometry import clear_route_spot


def courtyard(ctx):
    """(x, z, sign): the middle of the lens between the cut's chord and the ring, and the lateral side of the road the lens lies on."""
    m = ctx.marks
    a, b = ctx.nodes[m['cloister_entry'] - 1], ctx.nodes[m['cloister_exit'] - 1]
    dx, dz = b['x'] - a['x'], b['z'] - a['z']
    length = math.hypot(dx, dz)
    nx, nz = dz / length, -dx / length               # right of the chord direction
    best, side = 0.0, 1
    for i in range(m['cloister_entry'], m['cloister_exit']):
        p = ctx.nodes[i - 1]
        d = (p['x'] - a['x']) * nx + (p['z'] - a['z']) * nz
        if abs(d) > abs(best):
            best, side = d, 1 if d > 0 else -1
    return (a['x'] + b['x']) / 2 + nx * best / 2, (a['z'] + b['z']) / 2 + nz * best / 2, best


def cloister(P, ctx):
    m = ctx.marks
    cx, cz, bulge = courtyard(ctx)
    y = P.node_y(m['cloister_entry'])
    P.put('cloister_well', 'cath-well', cx, cz, 0.0, y=y)
    # arcade bays along the inside of the ring, facing the road
    for node in range(m['cloister_entry'] + 3, m['cloister_exit'] - 1, 2):
        side = -P.outside(node)
        place(P, ctx, 'cloister_bay', 'cath-cloister-bay-a' if node % 4 == 1 else 'cath-cloister-bay-b', node, 0, side * (P.edge(node) + 3.6), face='road')
    # trees and bushes around the well
    for k in range(9):
        a = k * math.tau / 9 + .4
        r = 6.5 + (k % 3) * 2.6
        P.put('cloister_tree', 'cath-tree-a' if k % 2 else 'cath-tree-b', cx + r * math.cos(a), cz + r * math.sin(a), k * 1.3, y=y)
    for k in range(7):
        a = k * math.tau / 7 + 1.1
        P.put('cloister_bush', 'cath-bush', cx + (4.6 + (k % 2) * 3.2) * math.cos(a), cz + (4.6 + (k % 2) * 3.2) * math.sin(a), k * .9, y=y)
    # the gates of the Cloister Cut: each stands where the corridor has left the road far enough that both legs (4.5 m from its middle) are beyond the barrier line, so a kart can only
    # ever meet them between the walls of the corridor, never on the road
    route = next(r for r in P.track['shortcuts'] if r['id'] == 'cloister_cut')
    for from_end in (False, True):
        spot = clear_route_spot(P.track, route, from_end)
        if spot is not None:
            x, z, heading, y = spot
            P.put('cloister_gate', 'cath-cloister-gate', x, z, heading + math.pi, y=y, spans=True)      # the entry gate faces the arriving traffic, the exit gate looks out of the corridor
