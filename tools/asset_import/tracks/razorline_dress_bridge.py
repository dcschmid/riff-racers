"""RAZOR BRIDGE hero dressing: the structure that makes the raised deck read as a steel bridge from far away and from the chase camera.

Layers (all node-relative, nothing hand-placed): parapet trusses along both deck edges, cable-stayed arches, the entrance gate with its
razor blades, steel piers under the deck. Heights follow the deck (`P.node_y`).
"""
import math
from layout_features import at
from layout_props import SIZE
from tracks.iron_chorus_dress import along

SIZE.update({'razor-bridge-truss': (20.0, 1.0), 'razor-bridge-gate': (24.0, 2.0), 'razor-bridge-gate-exit': (24.0, 2.0),
             'razor-bridge-stays': (18.0, 70.0), 'razor-bridge-bent': (24.2, 3.4), 'razor-bridge-catwalk': (20.0, 2.0)})
TRUSS_LENGTH = 20.0          # as built; modules are spaced a little tighter than that so bends close without gaps
BRIDGE_PIER_SCALE = 24.2     # width of the W-pier / bent as built (scaled to the deck width)
DECK_MIN = 1.1               # the parapet starts where the deck is more than this above the terrain
GATE_INNER = 8.0                                         # inner face of the gate blades; the gate is widened to clear the deck edge
GATE_TIPS = {'razor-bridge-gate': ((-11.4, 28.4, 1.6), (11.3, 20.3, 1.2)),
             'razor-bridge-gate-exit': ((11.0, 26.0, 1.5), (-10.4, 17.3, 1.1))}      # brazier tops (lateral, height, flame scale)


def truss_run(P, ctx, lo, hi):
    """Parapet truss on both deck edges, only where the road is really raised."""
    for side in (-1, 1):
        for node in along(ctx, lo, hi, TRUSS_LENGTH - 1.6):
            if P.node_y(node) < DECK_MIN:
                continue
            P.at_node('bridge_truss', 'razor-bridge-truss', node, side * (P.edge(node) + .55), face='road', spans=True)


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
