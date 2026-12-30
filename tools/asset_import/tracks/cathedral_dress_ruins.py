"""RUINS: the broken side halls of the transepts, the viaduct arches under every raised road, the Bell Tower, the flooded yards under the Ruin Gap and the Broken Gallery,
and the torches that light the raised road. Everything is placed from the lap (node frames, route frames, marks)."""
import math
from tracks.cathedral_dress import place, flame, stations
from tracks import cathedral_cuts as cuts

VIADUCT_H = (5, 8, 11, 14, 17)


def viaduct(P, ctx, first, last, pitch=12.0):
    """Barrel arches under the deck of a raised stretch: one bay per `pitch` metres, the variant and its vertical scale follow the road height."""
    for node, along in stations(ctx, first, last, pitch, first=0.0):
        y = P.node_y(node, along)
        if y > 2.6:
            deck = y - .68                           # the generated deck is .6 m thick under the road surface
            h = min((v for v in VIADUCT_H if v >= deck - 1.2), default=VIADUCT_H[-1])
            P.at_node('viaduct', 'cath-viaduct-%02d' % h, node, 0, along=along, face='forward', extra_yaw=-math.pi / 2, ground=True, spans=True, scale=[1.0, deck / h, 1.0])


ARCH_SCALE = (1.3, 1.0, 1.0)      # across the deck only: the plinths of the 1.0 model (2.5 to 4.0 m off the centre line) stood on the kerbs (2.9 m)


def choir_arches(P, ctx):
    """Sprint 6 C03-T06, the CHOIR GALLERY (route broken_gallery): pointed stone arches (`cath-choir-arch`: two clustered piers 6.7 m apart with a column down to the ground, a ring of 20
    voussoirs, a keystone, a gable wall with an amethyst lancet and two cobalt lancets, candle-gold pinnacles) stand astride the deck at `GALLERY['arches']`: three on the climb, one at the end of the
    landing platform. Scenery only, no collision box: the model is stretched 1.3 times across the deck (`ARCH_SCALE`), which puts the inner plinth faces 3.25 m off the centre line, clear of the
    kerbs (2.9 m; the collision audit keeps 0.3 m more) and the piers 4.2 m out, so the opening is the deck. None stands over the descent (the merge with the road stays in view) or within 14 m of
    the lip (the gap must read from the climb)."""
    entry = P.node_y(ctx.marks['gallery_entry'])
    for s in cuts.GALLERY['arches']:
        x, z, yaw = cuts.frame(ctx, 'gallery_entry', 'gallery_exit', s, 0.0)
        P.put('choir_arch', 'cath-choir-arch', x, z, yaw, y=round(entry + cuts.deck_y(ctx, s), 3), scale=ARCH_SCALE, spans=True)


def ruins(P, ctx):
    m = ctx.marks
    # the north transept: broken walls and piers on the outside of the bends, two arch gates over the road
    lo, hi = ctx.zone('north_transept')
    for k, (node, along) in enumerate(stations(ctx, lo + 1, hi - 1, 14.4, first=0.0)):
        side = P.outside(node)
        if k % 2 == 0:
            P.at_node('ruin_wall', ('cath-ruin-wall-a', 'cath-ruin-wall-b', 'cath-ruin-wall-c')[k % 3], node, side * (P.edge(node) + 7.5), along=along, face='road')
        else:
            P.at_node('ruin_pier', ('cath-ruin-pier-a', 'cath-ruin-pier-b', 'cath-ruin-pier-c')[k % 3], node, side * (P.edge(node) + 6.5), along=along, face='road')
    P.at_node('arch_gate', 'cath-arch-gate-a', m['nave_end'] + 12, 0, face='forward', spans=True)
    P.at_node('arch_gate', 'cath-arch-gate-b', m['transept_end'] - 9, 0, face='forward', spans=True)
    # the south transept: half-collapsed vaults
    lo, hi = ctx.zone('south_transept')
    for k, (node, along) in enumerate(stations(ctx, lo + 2, hi - 1, 22.0, first=0.0)):
        side = P.outside(node)
        P.at_node('ruin_wall', ('cath-ruin-wall-b', 'cath-ruin-wall-c', 'cath-ruin-wall-a')[k % 3], node, side * (P.edge(node) + 7.0), along=along, face='road')
    place(P, ctx, 'arch_gate', 'cath-arch-gate-b', lo, 66.0, 0, face='forward', spans=True)
    # raised roads sit on arches
    for zone in ('grand_apse', 'south_transept', 'ruined_gallery', 'bell_tower'):
        lo, hi = ctx.zone(zone)
        viaduct(P, ctx, lo, hi)
    lo, hi = ctx.zone('final_nave')
    viaduct(P, ctx, lo, lo + 14)
    # the Bell Tower stands where the dive ends: outside of the right-hand bend at the foot of the east straight, so it is dead ahead from the plateau (320 m up the road),
    # grows through the drop and the leap, and the road wraps around its foot
    P.at_node('bell_tower', 'cath-bell-tower', m['jump_landing'] + 5, -38.0, along=34.0, face='road', ground=True, y=0.0)
    # flooded yards: under the Ruin Gap (to the east of the flank), under the gap of the Broken Gallery, a canal along the final run
    P.at_node('gap_pool', 'cath-water-a', m['gap_ramp'], -34.0, along=28.0, face='forward', ground=True, y=.0)
    x, z, yaw = cuts.frame(ctx, 'gallery_entry', 'gallery_exit', 72.0, 0.0)
    P.put('gallery_pool', 'cath-water-a', x, z, yaw, y=0.0, spans=True)
    for right, left in ((52.0, 30.0), (100.0, 100.0)):      # not at 30 on the right: the road bulges towards the chord there and the pier stood 3 m on the asphalt; at 52 it carries the broken edge, 14 m beside it
        x, z, yaw = cuts.frame(ctx, 'gallery_entry', 'gallery_exit', right, 5.2)
        P.put('gallery_pier', 'cath-ruin-pier-b', x, z, yaw, y=0.0, spans=True)
        x, z, yaw = cuts.frame(ctx, 'gallery_entry', 'gallery_exit', left, -5.2)
        P.put('gallery_pier', 'cath-ruin-pier-c', x, z, yaw, y=0.0, spans=True)
    choir_arches(P, ctx)
    P.at_node('canal', 'cath-water-b', ctx.node_before(m['finale_chicane'], 150.0), 36.0, face='forward', ground=True, y=.0)
    # torches on the raised roads, braziers at the hero stretches
    pit_run = ctx.node_before(m['finale_chicane'], 130.0)
    for zone, pitch in (('grand_apse', 24.0), ('ruined_gallery', 30.0), ('bell_tower', 24.0), ('final_nave', 30.0), ('south_transept', 28.0), ('north_transept', 24.0)):
        lo, hi = ctx.zone(zone)
        for k, (node, along) in enumerate(stations(ctx, lo + 2, hi - 2, pitch, first=0.0)):
            side = 1 if k % 2 == 0 else -1
            if zone == 'final_nave' and node > pit_run:
                continue
            item = P.at_node('torch', 'cath-torch', node, side * (P.edge(node) - .4), along=along, face='road', y=1.35, spans=True)
            if item is not None and k % 4 == 0:
                flame(P, item, 3.9, .75)
