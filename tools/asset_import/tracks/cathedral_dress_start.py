"""START / NAVE landmarks: the RIFF RACERS gantry over the line, the grandstands with their pilgrim crowd on the east side, the Great Rose Wall dead ahead where
the nave ends (the road bends left in front of it). Sized for the chase camera: the wall is 61 m tall at 8 / 10 scale and first appears 260 m from the grid."""
import math
from tracks.cathedral_dress import place, flame

WALL_SCALE = .8
WALL_LATERAL, WALL_ALONG = 38.0, 44.0           # east of the nave axis and past the end of the straight, measured from the `nave_end` node
WALL_TURN = .158                                 # radians: the facade is turned toward the start grid


def start(P, ctx):
    m = ctx.marks
    P.at_node('start_gantry', 'cath-start-gantry', 1, 0, face='back', spans=True)
    # grandstands on the east side, from 40 m before the line to 60 m after it
    before = ctx.node_before(1, 48.0)
    for k, s in enumerate((12.0, 36.0, 60.0, 84.0, 108.0)):
        place(P, ctx, 'stand', 'cath-stand-a' if k % 2 == 0 else 'cath-stand-b', before, s, P.edge(1) + 10.5, face='road')
    # the facade at the end of the nave
    P.at_node('rose_wall', 'cath-rose-wall', m['nave_end'], WALL_LATERAL, along=WALL_ALONG, face='back', extra_yaw=WALL_TURN, scale=[WALL_SCALE] * 3)
