"""NAVE: the start straight between the arcades. Half-piers and pointed arches with lancet windows of stained glass on both sides, rib arches with chandeliers
over the road, torch stands along the barrier, braziers at the portal. The pit lane (west) and the grandstands (east) own the first 90 m."""
from tracks.cathedral_dress import place, flame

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
