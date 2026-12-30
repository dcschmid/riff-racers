"""THE GLACIER SHELF HOP (jump J2, Sprint 6 F05-T08): the crevasse in the summit road, the glacier it belongs to, the name board and the painted landing fields. The measures are in frostfire_run.HOP.

All five modules are modelled in the frame of the lip of the risk ramp (node `summit`, on the deck, +Z = the direction of the ramps, +X = the driver's left), so they fit this place only."""
import math
from tracks import frostfire_run

GONE = ('snow_bank_60', 'torch_4', 'rune_post_77',            # they stood where the ice of the glacier comes up behind the barrier
        'summit_banner_4',                                    # where the name board stands
        'pennants_7')                                         # a pennant line 8.2 m over the road, 18 m behind the lip: the camera of a kart in the air flew through it
BOARD = (17.6, 1.0, .2)                                       # the foot of the name board (metres to the left, metres behind the lip) and its turn towards the approach: behind the barrier, at the height of the camera


def shelf_hop(P, ctx):
    frostfire_run.respace_summit(P.track)
    P.items[:] = [i for i in P.items if i['id'] not in GONE]
    pts, lip = P.track['points'], P.track['marks']['summit']
    a, b = pts[lip - 2], pts[lip - 1]
    yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])

    def put(ident, asset, x=0.0, z=0.0, turn=0.0):
        P.put(ident, asset, b['x'] + math.cos(yaw) * x + math.sin(yaw) * z, b['z'] - math.sin(yaw) * x + math.cos(yaw) * z, yaw + turn, b['y'], spans=True)
    put('hop_crevasse', 'ff-shelf-crevasse')
    put('hop_glacier', 'ff-shelf-glacier')
    put('hop_sign', 'ff-sign-hop', *BOARD)
    put('landing_mark', 'ff-landing-frost')                   # `landing_mark_*` replaces the generic strips of circuit_features.landing_strips
    put('landing_mark', 'ff-landing-safe')
