"""THE LIGHT AXES (Sprint 6 T04-T02): the power metal language of the pit halls on the road. The storm and the forge stand opposite each other: the gold war hammer on the driver's left (+), the
storm-blue kite shield on the right (-, the pit side), as pairs of masts across the start straight and the grid straight, and as a crest on the two pillars of the forge portal.

The masts stand still and carry a steady light (overlay.lua rules, no music entry, no blink): red and orange mean danger on this track, yellow a shortcut, blue the safe route, so the masts keep
behind the barrier, out of every bend, ramp and hazard window. The ornaments are the plain shapes of `tf-garage` (diamond, hourglass, bars, chevrons), never letters or runes, and no bolt on a shield: a
bolt in a round field is a fascist sign of the 1930s.
"""
from layout_features import at

GOLD, STORM = [1, .70, .30], [.42, .64, 1]
GAP = 3.3                                                       # m from the barrier line to the middle of a mast (3 m wide)
PAIRS = (('last_corner', 55.0), ('last_corner', 120.0), ('start', 77.0), ('start', 178.0))   # (mark, metres after it): between the terraces of the grid straight, then of the start straight


def axes(P, ctx):
    """The mast pairs: after the terraces (they keep their ground), before the lamps, the yards and the filler rules."""
    from tracks.machine_reign_dress import walk
    for mark, meters in PAIRS:
        node, along = walk(ctx, 1 if mark == 'start' else ctx.marks[mark], meters)
        for side, asset in ((1, 'tf-axis-hammer'), (-1, 'tf-axis-shield')):
            P.at_node('axis_mast', asset, node, side * (P.edge(node) + GAP), along=along, face='back')


def crest(P):
    """The hammer and the shield on the pillars of the forge portal and the ornaments along its arch: one module in the portal's own frame."""
    for item in [i for i in P.items if i['id'].startswith('forge_portal')]:
        p = item['position']
        P.put('forge_crest', 'tf-forge-crest', p['x'], p['z'], item['yaw'], p['y'], item.get('scale'), spans=True)


def story_pools(P, ctx):
    """Four steady pools beside the road, never over a line, an arrow, a landing or a hazard window: storm blue on the rock at the foot of the climb and outside the last corner, gold and blue
    on the two pillars of the forge portal."""
    m, out = ctx.marks, []

    def pool(node, lateral, lift, color, radius, intensity, priority, along=0.0):
        x, z, _ = at(ctx.nodes, node, along, lateral)
        out.append(dict(position=[round(x, 2), round(P.node_y(node, along) + lift, 2), round(z, 2)], color=color, radius=radius, intensity=intensity, priority=priority))
    climb = m['start_end'] + 1
    pool(climb, -(P.edge(climb) + 5.0), 10.0, STORM, 17, 1.6, 2.0)               # Entrance: the rock wall the first bend turns around
    portal = ctx.node_before(m['furnace_entry'], 18.0)
    for side, color in ((1, GOLD), (-1, STORM)):                                 # Mid-race: in front of the crest of each pillar
        pool(portal, side * 19.0, 14.0, color, 14, 1.4, 2.4, along=-6.0)
    corner = ctx.node_before(m['last_corner'], 40.0)
    pool(corner, P.outside(corner) * (P.edge(corner) + 6.0), 8.0, STORM, 22, 1.5, 2.0)   # Finish: outside the last corner
    return out
