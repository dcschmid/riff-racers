"""THE AUDIENCE OF THE FORGE (Sprint 6 T04-T04): the main grandstand on its steel plateau, the panorama gallery over the gorge and the fans on the two platforms beside the Forge Stage.

* The main grandstand stands on the driver's left of the line (the pit lane and the small terraces are on the right), where 130 m of road had nothing but dark ground: four segments along the grid,
  three after the gate, opposite the pit halls. Hammer and shield take turns on the roofs, as on the masts.
* The panorama gallery stands on two lattice towers outside the bend of the bridge plateau. Its fans look over the gorge at the jump of the Broken Bridge; the driver has them ahead from the end of
  the climb. The deck is 6 m above the road, so the yellow bend boards stand in front of the dark towers and not in front of a moving crowd.
* The people are life entries (layout_life.stand_people), each moves alone. Nothing here has a collider, everything is behind the barrier by more than a kart's length and far from steam, arc and rock fall
  (tests/thunderforge_circuit.lua).
Placed last of all: the filler rules draw from seeded streams, a claim made before them would move rocks on the whole track.
"""
import math
from layout_features import at
from layout_life import stand_people
from tracks.machine_reign_dress_stage import SCALE

PITCH, SETBACK = 20.85, 8.9              # metres from segment to segment (the roofs are 20.8 m wide and never share a plane, the bodies 20); from the barrier line to the middle of a stand (its front is 4.5 m behind the barrier)
MAIN = ((-18.2, -1, 4), (18.2, 1, 3))    # (metres from the line to the middle of the first segment, direction, how many)
GALLERY_NODE, GALLERY_GAP, GALLERY_DECK = 68, 23.0, 28.5         # node of the plateau bend, metres from the barrier line to the middle of the gallery, height of its deck (the legs of the module are as long)
GALLERY_TURN, GALLERY_HALF = 6.0, 11.0   # each half turns this many degrees toward the bend; half the distance of the two middles (the front corners just clear each other)
DECK_Y = 8.0                            # the platform of tf-shield-arch, before SCALE
PEOPLE = {'tf-stand-a': ('crowd-tf-stand-a', 'crowd-tf-stand-b', 'crowd-tf-stand-c', 'crowd-tf-stand-d'), 'tf-stand-b': ('crowd-tf-stand-c', 'crowd-tf-stand-d', 'crowd-tf-stand-a', 'crowd-tf-stand-b'),
          'tf-gallery': ('crowd-tf-gallery-a', 'crowd-tf-gallery-b')}


def main_stand(P, ctx):
    from tracks.machine_reign_dress import walk
    k = 0
    lap = sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(ctx.nodes, ctx.nodes[1:] + ctx.nodes[:1]))
    for first, way, count in MAIN:
        for i in range(count):
            node, along = walk(ctx, 1, (first + way * i * PITCH) % lap)
            P.at_node('main_stand', 'tf-stand-' + 'ab'[k % 2], node, P.edge(node) + SETBACK, along=along, face='road', y=0.0, ground=True, spans=True)
            k += 1


def gallery(P, ctx):
    """Two segments in a shallow arc round the outside of the plateau bend."""
    node = GALLERY_NODE
    side = P.outside(node)
    x, z, heading = at(ctx.nodes, node, 0.0, side * (P.edge(node) + GALLERY_GAP))
    yaw = heading - side * math.pi / 2                           # the front to the road
    for half in (-1, 1):
        turn = yaw - half * math.radians(GALLERY_TURN)
        px, pz = x + half * GALLERY_HALF * math.cos(yaw), z - half * GALLERY_HALF * math.sin(yaw)
        P.put('panorama_gallery', 'tf-gallery', px, pz, turn, GALLERY_DECK, spans=True)


def stands(P, ctx):
    main_stand(P, ctx)
    gallery(P, ctx)


def people(P):
    """The life entries: the people of the stands and the fans on the platforms of the shield arches (T04-T03 left them empty)."""
    out = stand_people(P, PEOPLE)
    for k, arch in enumerate(i for i in P.items if i['id'].startswith('shield_arch')):
        p = arch['position']
        out.append(dict(id=arch['id'] + '_people', asset='crowd-tf-deck-' + 'ab'[k % 2], position=[p['x'], round(p['y'] + DECK_Y * SCALE, 3), p['z']], yaw=arch['yaw']))
    return out
