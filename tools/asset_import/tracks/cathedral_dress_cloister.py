"""CLOISTER: the courtyard between the narrow cut and the ring road. Arcade bays face the ring from inside, a well stands in the middle with trees and flowering bushes
around it, and a narrow pointed gate with guiding chevrons marks each mouth of the Cloister Cut (display name CRYPT PASSAGE since Sprint 6 C03-T05; between the two gates the passage
is a row of low vault ribs, `crypt_ribs`). The courtyard centre is derived from the ring itself."""
import math
from tracks.cathedral_dress import place
from track_geometry import clear_route_spot, main_distance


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
    crypt_ribs(P, route)


RIB_STEP = 2.5          # the ridge beam of a rib is 2.5 m long: neighbours meet on a straight leg


def crypt_ribs(P, route):
    """Sprint 6 C03-T05: the CRYPT PASSAGE (route cloister_cut) between its two gates is a vaulted service passage: stone ribs (`cath-crypt-rib`: pilasters on the corridor walls, a pointed
    arch of 12 voussoirs per side with a stepped soffit ring 5.5 m over the floor, a keystone, a ridge beam 2.5 m long under the crown and a candle lens on a hanger) stand every 2.5 m along
    the legs of the S, so the ridge beams of neighbouring ribs meet in one line: the bends read from far, the passage looks low and narrow and the candle lenses draw a golden line through
    it. Scenery only: no collision box (the pilasters stand in the wall line), no ceiling (the chase camera stays free; the lowest part, the lens, hangs 4.5 m over the floor). A rib keeps
    1.4 m from every kink (the walls meet in a mitre there), 2.6 m from a gate, stands between the two gates (C03-T15: the S moved 1.7 m towards the exit gate), and stays where both pilasters are 5 m beyond the road edge (the main barrier stands 4 m beyond it): the
    corridor only leaves the ring road's barrier about 30 m after the fork, so the vaulted stretch is the clear middle of the cut."""
    gates = [clear_route_spot(P.track, route, e) for e in (False, True)]
    if None in gates:
        return
    (gx, gz), (ex, ez) = gates[0][:2], gates[1][:2]
    reach = (route['width'] / 2 + .35) / 2.95                       # the rib's pilasters stand 2.95 m off its centre: onto the wall centre lines
    for a, b in zip(route['points'], route['points'][1:]):
        length = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
        d = 1.4
        while d <= length - 1.4 + 1e-6:
            t = d / length
            x, z = a['x'] + (b['x'] - a['x']) * t, a['z'] + (b['z'] - a['z']) * t
            d += RIB_STEP
            legs = [main_distance(P.track, x + math.cos(yaw) * s * 3.4, z - math.sin(yaw) * s * 3.4) for s in (-1, 1)]
            inside = 0 < ((x - gx) * (ex - gx) + (z - gz) * (ez - gz)) / ((ex - gx) ** 2 + (ez - gz) ** 2) < 1
            if not inside or min(legs) < 5.0 or any(math.hypot(x - g[0], z - g[1]) < 2.6 for g in gates):
                continue
            P.put('crypt_rib', 'cath-crypt-rib', x, z, yaw, y=a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * t, spans=True, scale=[round(reach, 3), 1, 1])
