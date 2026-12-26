"""NAVE: the start straight between the arcades. Half-piers and pointed arches with lancet windows of stained glass on both sides, rib arches with chandeliers
over the road, torch stands along the barrier, braziers at the portal. The pit lane (west) and the grandstands (east) own the first 90 m."""
from tracks.cathedral_dress import place, flame, walk

BAY = 14.0                       # arcade bay pitch along the road
LEFT_FROM, RIGHT_FROM = 110.0, 82.0
NAVE_END = 214.0                 # the last pier line; the road bends left in front of the facade after it
VARIANTS = ('cath-nave-bay-a', 'cath-nave-bay-a', 'cath-nave-bay-b', 'cath-nave-bay-a', 'cath-nave-bay-c', 'cath-nave-bay-a', 'cath-nave-bay-b', 'cath-nave-bay-c')


def nave(P, ctx):
    m = ctx.marks
    lo, hi = ctx.zone('nave')
    edge = P.edge(m['nave_portal'])
    k = 0
    for side, start in ((1, RIGHT_FROM), (-1, LEFT_FROM)):
        s, j = start + BAY / 2, 0
        while s + BAY / 2 <= NAVE_END:
            place(P, ctx, 'nave_bay', VARIANTS[(j + (0 if side > 0 else 3)) % len(VARIANTS)], 1, s, side * (edge + 3.4), face='road')
            s += BAY
            j += 1
    # heraldic banners hang in front of every second pier, alternating sides
    for side, start in ((1, RIGHT_FROM), (-1, LEFT_FROM + BAY)):
        s = start
        while s <= NAVE_END - BAY:
            place(P, ctx, 'nave_banner', 'cath-banner-a', 1, s, side * (edge + 1.0), face='road', y=6.5, spans=True)
            s += 2 * BAY
    # rib arches over the road at every pier line where both arcades stand
    s = LEFT_FROM
    while s <= NAVE_END:
        place(P, ctx, 'nave_arch', 'cath-nave-arch', 1, s, 0, face='forward', spans=True)
        s += BAY
    # torch stands along both barrier lines, braziers on both sides of the portal
    P.line('torch', ['cath-torch'], range(lo + 2, m['nave_portal'] + 1, 3), 0, 1.9)
    for side in (-1, 1):
        item = place(P, ctx, 'portal_brazier', 'cath-brazier', 1, 66.0, side * (P.edge(13) + 3.2), face='road')
        flame(P, item, 3.1, 1.1)


ARCADE_CROWD = ('cath-stand-arcade-a', 'cath-stand-arcade-b', 'cath-stand-arcade-c')
ARCADE_DEPTH = 7.8               # metres beyond the barrier line: the terrace stands just behind the arcade piers (their back face is at +5.3)


def arcade_crowd(P, ctx):
    """C03-T04: a pilgrim terrace (`cath-stand-arcade-a/-b/-c`, the stone baked, its people a life entry: layout_life.stand_people) behind two of every three arcade bays, seen through the pointed arches as a crowd against the
    nave's glow. The third bay stays empty, so the arcade keeps its see-through rhythm; the crowd stands 8 m and more from the barrier, never between the road and the piers."""
    edge = P.edge(ctx.marks['nave_portal'])
    k = 0
    for side, start in ((1, RIGHT_FROM), (-1, LEFT_FROM)):
        s, j = start + BAY / 2, 0
        while s + BAY / 2 <= NAVE_END:
            if j % 3 != 2:
                # `spans`: the Placer's circles (r = .75 x half the diagonal) of the terrace and of the bay in front of it overlap although the stone does not; the pit lane check still applies.
                # The footprint is claimed by hand so the filler rules keep out.
                item = place(P, ctx, 'arcade_crowd', ARCADE_CROWD[(k + (0 if side > 0 else 1)) % 3], 1, s, side * (edge + ARCADE_DEPTH), face='road', spans=True)
                if item:
                    P.occupied.append((item['position']['x'], item['position']['z'], 6.0))
                    k += 1
            s += BAY
            j += 1


ORGAN_SCALE = 1.7                # 7.4 x 5.7 m at 1:1; the chase camera needs the frame as tall as an arcade bay
ORGAN_BANKS = (34.0, 58.0, 82.0)  # metres after the finale chicane mark (16 m straight, then the 128-degree corner), on the outside of the last corner
ORGAN_GAP = 9.0                  # metres beyond the barrier line


def organ(P, ctx):
    """C03-T01: the "Orgel-Haarnadel" as scenery only. Three A07 organ banks (`cath-organ-shutter-frame` with the `cath-organ-shutter` pipes standing in the opening, 0.85 m in front of the posts)
    on the outside of the last corner, facing the road. The road itself is unchanged; H3 (the sliding shutters as a hazard) is a later package, so there is no collision box and no motion here."""
    m = ctx.marks
    for k, meters in enumerate(ORGAN_BANKS):
        node, along = walk(ctx, m['finale_chicane'], meters)
        side = P.outside(node)
        lateral = side * (P.edge(node) + ORGAN_GAP)
        frame = P.at_node(f'organ_frame_{k}', 'cath-organ-shutter-frame', node, lateral, along=along, face='road', scale=[ORGAN_SCALE] * 3)
        if frame is not None:                                  # the pipes stand inside the frame: `spans` skips the overlap check against the frame they belong to
            P.at_node(f'organ_pipes_{k}', 'cath-organ-shutter', node, lateral - side * .85 * ORGAN_SCALE, along=along, face='road', scale=[ORGAN_SCALE] * 3, spans=True)
