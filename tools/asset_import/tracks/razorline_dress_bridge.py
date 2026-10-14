"""RAZOR BRIDGE hero dressing: the structure that makes the raised deck read as a steel bridge from far away and from the chase camera.

Layers (all node-relative, nothing hand-placed): parapet trusses along both deck edges, cable-stayed arches, the entrance gate with its
razor blades, steel piers under the deck. Heights follow the deck (`P.node_y`).
"""
import math
from layout_features import at
from layout_props import SIZE
from track_geometry import main_distance
from ghost_colliders import local_boxes, HIGH
from tracks.iron_chorus_dress import along

SIZE.update({'razor-bridge-truss': (20.0, 1.0), 'razor-bridge-gate': (24.0, 2.0), 'razor-bridge-gate-exit': (24.0, 2.0),
             'razor-bridge-stays': (18.0, 70.0), 'razor-bridge-bent': (24.2, 3.4), 'razor-bridge-catwalk': (20.0, 2.0)})
ARCH_ASSET = 'assets/processed/metal/razor-bridge-arch.glb'
TRUSS_LENGTH = 20.0          # as built; modules are spaced a little tighter than that so bends close without gaps
BRIDGE_PIER_SCALE = 24.2     # width of the W-pier / bent as built (scaled to the deck width)
DECK_MIN = 1.1               # the parapet starts where the deck is more than this above the terrain
GATE_INNER = 8.0                                         # inner face of the gate blades; the gate is widened to clear the deck edge
GATE_TIPS = {'razor-bridge-gate': ((-11.4, 28.4, 1.6), (11.3, 20.3, 1.2)),
             'razor-bridge-gate-exit': ((11.0, 26.0, 1.5), (-10.4, 17.3, 1.1))}      # brazier tops (lateral, height, flame scale)


def outset(P, node, side, lateral):
    """Extra metres a 20 m truss module must stand out so that neither of its ends reaches into the barrier line. A module is a tangent: on the inside of a bend (and across the start of an arc) its ends
    leave the curved barrier line toward the road by L^2 * curvature / 8. Found by measurement: the first outset (in 25 cm steps) at which both ends are clear of the barrier's nearest node."""
    track = P.track
    for extra in [k * .25 for k in range(9)]:
        x0, z0, heading = at(P.nodes, node, 0, side * (lateral + extra))
        clear = True
        for sign in (-1, 1):
            x, z = x0 + math.sin(heading) * sign * (TRUSS_LENGTH / 2 - .5), z0 + math.cos(heading) * sign * (TRUSS_LENGTH / 2 - .5)
            near = min(P.nodes, key=lambda n: math.hypot(n['x'] - x, n['z'] - z))
            if main_distance(track, x, z) < near.get('shoulder', track['shoulder']) + .3:
                clear = False
        if clear:
            return extra
    return 2.0


def truss_run(P, ctx, lo, hi):
    """Parapet truss on both deck edges, only where the road is really raised; where a bend would bring an end into the barrier line the module stands out (outset)."""
    for side in (-1, 1):
        for node in along(ctx, lo, hi, TRUSS_LENGTH - 1.6):
            if P.node_y(node) < DECK_MIN:
                continue
            lateral = P.edge(node) + .55
            P.at_node('bridge_truss', 'razor-bridge-truss', node, side * (lateral + outset(P, node, side, lateral)), face='road', spans=True)


def arch_boxes(P, node):
    """Collision boxes for the legs and struts of a bridge arch: they stand on the deck shoulder, beside the barrier (the arch is a hero structure at the deck edge and a kart used to drive through
    it). Measured from the module (ghost_colliders.local_boxes) and trimmed to the shoulder: the asphalt stays free (0.15 m beyond its edge), the part beyond the barrier is not needed."""
    half = P.nodes[node - 1].get('width', 12) / 2
    outer = P.edge(node) + .25
    boxes = []
    for k, (_, bx, bz, w, d) in enumerate(local_boxes(dict(asset=ARCH_ASSET))):
        sign = 1 if bx >= 0 else -1
        lo, hi = max(abs(bx) - w / 2, half + .15), min(abs(bx) + w / 2, outer)
        if hi - lo >= .3:
            boxes.append(dict(id=f'arch{k}', position=dict(x=round(sign * (lo + hi) / 2, 3), y=round(HIGH / 2, 3), z=round(bz, 3)), size=[round(hi - lo, 3), HIGH, round(d, 3)]))
    return boxes


def gate(P, ctx, node, asset, base):
    """A razor-blade gate: its front faces the racers; a brazier burns on each blade tip. Widened so the blades stand outside the deck edge."""
    k = round((P.edge(node) + .7) / GATE_INNER, 3)
    item = P.at_node(base, asset, node, 0, face='back', spans=True, scale=[k, 1.0, 1.0])
    if item:
        yaw, pos = item['yaw'], item['position']
        for lateral, height, flame in GATE_TIPS[asset]:            # model x -> world (cos yaw, -sin yaw), the same rotation the builder applies
            lateral *= k
            P.flames.append((pos['x'] + math.cos(yaw) * lateral, pos['y'] + height, pos['z'] - math.sin(yaw) * lateral, flame, True))


def piers(P, ctx, lo, hi):
    """Steel supports under the raised deck: the W-pier and, on every third bay, the heavier portal bent with its service catwalk."""
    track = P.track
    for k, node in enumerate(along(ctx, lo, hi, 20)):
        top = P.node_y(node) - .7
        if top <= 1.4 or not P.clear_below(*at(P.nodes, node)[:2], P.node_y(node)):
            continue
        n = P.nodes[node - 1]
        deck = n.get('width', track['width']) + 2 * n.get('shoulder', track['shoulder'])
        bent = k % 3 == 2
        asset, built = ('razor-bridge-bent', 10.26) if bent else ('razor-bridge-pier', 10.05)
        P.at_node('bridge_bent' if bent else 'bridge_pier', asset, node, 0, face='forward', ground=True, spans=True,
                  scale=[round(deck / BRIDGE_PIER_SCALE + .1, 3), round(top / built, 3), 1.0])


def catwalks(P, ctx, lo, hi):
    """Hanging service walkways under the deck edge, alternating sides; they only show from the side and from below, which is the point."""
    for k, node in enumerate(along(ctx, lo, hi, 44)):
        if P.node_y(node) > 4.5:
            side = 1 if k % 2 == 0 else -1
            P.at_node('bridge_catwalk', 'razor-bridge-catwalk', node, side * (P.edge(node) - 2.0), face='forward', y=-2.8, spans=True)


def arches(P, ctx, nodes):
    """The three A-frame arches over the deck: legs and struts carry collision boxes (arch_boxes)."""
    for node in nodes:
        P.at_node('bridge_arch', 'razor-bridge-arch', node, 0, face='back', spans=True, boxes=arch_boxes(P, node))


def stays(P, ctx, nodes):
    for node in nodes:
        P.at_node('bridge_stays', 'razor-bridge-stays', node, 0, face='back', spans=True)


def bridge(P, ctx):
    m = ctx.marks
    truss_run(P, ctx, m['bridge_start'] - 4, m['bridge_end'] - 3)
    catwalks(P, ctx, m['bridge_start'] + 8, m['bridge_descent'] - 6)
    gate(P, ctx, m['bridge_start'] + 3, 'razor-bridge-gate', 'bridge_gate')
    gate(P, ctx, m['bridge_descent'] + 4, 'razor-bridge-gate-exit', 'bridge_exit')
    stays(P, ctx, (m['bridge_top'] + 3, m['razor_neck'] + 2, m['bridge_descent'] - 2))
