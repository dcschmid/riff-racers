"""CROWDS AND BALCONIES: the pilgrims of the Cathedral Circuit watch where something happens. On the raised roads a stone balcony on pillars (the pillars run down to the
paving) carries an animated crowd terrace beside the barrier: both jumps, the mouth of the Broken Gallery and the plateau between them. In the courtyard and on the last
straight the terraces stand on the paving. Spots are given in metres from a mark, never in node counts, so retuning the lap moves them with it."""
from tracks.cathedral_dress import place, stations

DECK = .68                       # the generated deck is .6 m thick under the road surface: a balcony top is level with its underside
OFFSET = 3.6                     # balcony centre beyond the barrier line (its inner edge touches the barrier at +.3)

# (mark, metres along the lap from the mark, side: +1 right / -1 left, balcony variant, crowd variant)
BALCONIES = (
    ('gap_ramp', -86.0, 1, 'a', 'a'), ('gap_ramp', -86.0, -1, 'b', 'b'), ('gap_ramp', -50.0, -1, 'a', 'a'), ('gap_ramp', -50.0, 1, 'b', 'b'),
    ('gap_end', 18.0, 1, 'a', 'b'), ('gap_end', 18.0, -1, 'b', 'a'),
    ('jump_ramp', -80.0, -1, 'a', 'a'), ('jump_ramp', -80.0, 1, 'b', 'b'), ('jump_ramp', -44.0, 1, 'a', 'a'), ('jump_ramp', -44.0, -1, 'b', 'b'),
    ('jump_landing', 24.0, 1, 'a', 'b'), ('jump_landing', 24.0, -1, 'b', 'a'),
    ('gallery_entry', -60.0, 1, 'a', 'a'), ('gallery_entry', -60.0, -1, 'b', 'b'),
)
# On the ground: terraces behind the barrier where the road is at paving level (the last straight beside the pit lane exit and the courtyard)
GROUND = (
    ('cloister_entry', 20.0, -1, 'a'), ('cloister_entry', 20.0, 1, 'b'),
    ('finale_chicane', -150.0, -1, 'b'), ('finale_chicane', -150.0, 1, 'a'),
)


def crowds(P, ctx):
    m = ctx.marks
    for k, (mark, meters, side, balcony, crowd) in enumerate(BALCONIES):
        node = m[mark]
        lateral = side * (P.edge(node) + OFFSET)
        stand = P.spot_at_node('crowd', 'crowd-cath-' + crowd, node, lateral, along=meters, face='road', y=-DECK + .03)
        if stand:
            P.at_node('balcony', 'cath-balcony-' + balcony, node, lateral, along=meters, face='road', y=-DECK, spans=True)
    for mark, meters, side, crowd in GROUND:
        node = m[mark]
        P.spot_at_node('crowd', 'crowd-cath-' + crowd, node, side * (P.edge(node) + 4.2), along=meters, face='road', ground=True, y=0.0)


def flags(P, ctx):
    """Gothic banners on tall iron poles at the barrier, sweeping in the wind; the cloth always points away from the road."""
    k = 0
    for zone, pitch in (('nave', 44.0), ('north_transept', 52.0), ('ruined_gallery', 46.0), ('bell_tower', 44.0), ('final_nave', 48.0)):
        lo, hi = ctx.zone(zone)
        for node, along in stations(ctx, lo + 2, hi - 2, pitch, first=pitch / 2):
            side = 1 if k % 2 == 0 else -1
            P.flag_at_node('cath-flag-' + 'ab'[(k // 2) % 2], node, side * (P.edge(node) + .9), along=along, face='forward' if side > 0 else 'back')
            k += 1


def plateau(P, ctx):
    """The long plateau stood on ruins of its own: broken piers of different heights rise from the paving on both sides (they start 15 m below the road and end above or below it), and
    two arch gates frame the road before the Ruin Gap. Nothing stands in the windows of the jumps."""
    m = ctx.marks
    lo, hi = m['gallery_exit'] + 4, m['gap_start'] - 8
    for k, (node, along) in enumerate(stations(ctx, lo, hi, 27.0, first=10.0)):
        side = 1 if k % 2 == 0 else -1
        for reach in (8.5, 15.0, 22.0):
            asset = ('cath-ruin-pier-a', 'cath-ruin-pier-c', 'cath-ruin-pier-b')[(k + int(reach)) % 3]
            if P.at_node('plateau_pier', asset, node, side * (P.edge(node) + reach), along=along, face='road', ground=True, y=0.0, extra_yaw=k * 1.3):
                break
    for k, (node, along) in enumerate(stations(ctx, lo + 4, hi - 12, 120.0, first=30.0)):
        P.at_node('plateau_gate', 'cath-arch-gate-a' if k % 2 == 0 else 'cath-arch-gate-b', node, 0, along=along, face='forward', ground=True, y=0.0, spans=True)
    lo, hi = m['jump_landing'] + 10, m['finale_chicane'] - 130
    for k, (node, along) in enumerate(stations(ctx, lo, hi, 30.0, first=12.0)):
        side = 1 if k % 2 == 0 else -1
        for reach in (8.5, 16.0, 24.0):
            asset = ('cath-ruin-pier-b', 'cath-ruin-pier-a', 'cath-ruin-pier-c')[(k + int(reach)) % 3]
            if P.at_node('plateau_pier', asset, node, side * (P.edge(node) + reach), along=along, face='road', ground=True, y=0.0, extra_yaw=k * 1.7):
                break
