"""START / FINISH: the THUNDERFORGE gate over the line (towers outside the barrier line, the lettering faces the oncoming grid)."""


def start(P, ctx):
    P.at_node('start_gate', 'tf-start-gate', 1, 0, face='back', spans=True)
