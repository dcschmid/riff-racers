"""THE WAR HORNS AND THE TWO FIRES (Sprint 6 F05-T02): the viking folk metal language of the Frostfire Run. Frost stands on the driver's left (+), fire on the right (-, the pit side), as on the
Frostfire Gate: pairs of giant war horns at the end of the start straight and on the Valhalla Descent, a row of glowing basalt columns that stands like a sound wave before the Frostfire Leap, and small
cyan and ember lights at the edge of the road instead of one wide warm light over it.

Everything here stands still and burns steadily (no music entry, no blink): the moving lights of this track are its warnings. The horns keep behind the barrier and out of every bend, ramp, hazard window
and pit sign. The marks are the snowflake and the flame of the stands, never a letter, a rune or a cross.
"""
from layout_features import at

FROST, EMBER = [.42, .76, 1], [1, .46, .18]
GAP = 5.6                                                       # m from the barrier line to the middle of a horn's plinth (5.6 m wide); its bell reaches 7 m back toward the road, 10 m above the barrier
PAIRS = (('start', 166.0), ('arch', 1, 34.0))                   # behind the last banner of the start straight; 34 m after the second Gate of Valhalla


def arches(ctx):
    from tracks.frostfire_run_dress import stations
    from tracks.frostfire_run_dress_set import ARCH_PITCH
    lo, hi = ctx.zone('valhalla')
    return list(stations(ctx, lo + 8, hi - 6, ARCH_PITCH, first=57.0))


def horns(P, ctx):
    from tracks.frostfire_run_dress import walk
    from tracks.frostfire_run_dress_set import plinth
    for pair in PAIRS:
        if pair[0] == 'start':
            node, along = walk(ctx, 1, pair[1])
        else:
            nd, a = arches(ctx)[pair[1]]
            node, along = walk(ctx, nd, a + pair[2])
        for side, asset in ((1, 'ff-horn-frost'), (-1, 'ff-horn-fire')):
            lateral = side * (P.edge(node) + GAP)
            item = P.at_node('war_horn', asset, node, lateral, along=along, face='back', spans=True)
            if item is not None:
                x, z, yaw = at(ctx.nodes, node, along, lateral)
                plinth(P, x, z, P.node_y(node, along), 8.0, 7.0, yaw)


def ember_wave(P, ctx):
    """The basalt columns on the left of the run-up to the Frostfire Leap (the leap forks off to the right), turned a little toward the oncoming driver."""
    from tracks.frostfire_run_dress import walk
    from tracks.frostfire_run_dress_set import plinth
    node, along = walk(ctx, ctx.node_before(ctx.marks['leap_entry'], 34.0), 0.0)
    lateral = P.edge(node) + 7.0
    item = P.at_node('ember_wave', 'ff-ember-wave', node, lateral, along=along, face='road', spans=True)
    if item is not None:
        x, z, _ = at(ctx.nodes, node, along, lateral)
        plinth(P, x, z, P.node_y(node, along), 25.0, 5.0, item['yaw'])


def story_pools(P, ctx):
    """Steady pools beside the road: cyan on the left and ember on the right at the Frostfire Gate and at each Gate of Valhalla, and two cold ones before the Dragon's Maw, where the frost ends."""
    out = []

    def pool(node, along, lateral, lift, color, radius, intensity, priority):
        x, z, _ = at(ctx.nodes, node, along, lateral)
        out.append(dict(position=[round(x, 2), round(P.node_y(node, along) + lift, 2), round(z, 2)], color=color, radius=radius, intensity=intensity, priority=priority))
    for side, color in ((1, FROST), (-1, EMBER)):
        pool(1, 0.0, side * 22.0, 8.0, color, 22, 1.3, 2.2)
        for node, along in arches(ctx):
            pool(node, along, side * 22.0, 10.0, color, 24, 1.4, 2.4)
    node = ctx.node_before(ctx.marks['maw_entry'], 2.0)
    for side in (1, -1):
        pool(node, 0.0, side * 17.0, 9.0, FROST, 20, 1.4, 2.4)
    return out
