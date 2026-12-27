"""START / FINISH: the FROSTFIRE GATE over the line (frost tower on the driver's left, fire tower and the pit lane on the right), the stands of the grid, banners, the ice
beside the gate and the torch posts of the grid straight. The gate faces the oncoming grid (`face='back'`): its model x axis is the driver's right, the lateral axis is the opposite."""
import math
from tracks.frostfire_run_dress import stations, flame, big, walk


def local_to_world(item, lx, ly, lz):
    p, yaw = item['position'], item['yaw']
    return (p['x'] + lx * math.cos(yaw) + lz * math.sin(yaw), p['y'] + ly, p['z'] - lx * math.sin(yaw) + lz * math.cos(yaw))


def start(P, ctx):
    gate = P.at_node('start_gate', 'ff-start-gate', 1, 0, face='back', spans=True)
    if gate is not None:
        P.occupied.append((gate['position']['x'], gate['position']['z'], 36.0))
        x, y, z = local_to_world(gate, 24.5, 35.7, 0.0)               # the fire brazier on the right end of the lintel
        P.flames.append((x, y + .1, z, 2.2))
        P.sparks.append((x, y + 2.0, z))
        x, y, z = local_to_world(gate, 16.0, 31.0, 4.0)
        P.sparks.append((x, y, z))
    edge = P.edge(1)
    # the ice beside the frost tower (F05-T02: a brazier burned here on the frost side; the fire side has the pit lane, there is no room for one), the stands of the grid on the inside, banners both sides
    ice = P.at_node('gate_crystal', 'ff-crystal-c', 1, edge + 22.0, along=4.0, face='forward', spans=True)
    if ice is not None:
        P.occupied.append((ice['position']['x'], ice['position']['z'], 6.0))
    for k, along in enumerate((-100.0, -52.0, -4.0, 44.0, 92.0, 140.0)):
        node, a = walk(ctx, 1, along) if along >= 0 else (ctx.node_before(1, -along), 0.0)
        P.at_node('start_stand', 'ff-stand-a' if k % 2 == 0 else 'ff-stand-b', node, edge + 9.5, along=a, face='road', spans=True)
    for k, along in enumerate((-40.0, 28.0, 96.0, 160.0)):
        node, a = walk(ctx, 1, along) if along >= 0 else (ctx.node_before(1, -along), 0.0)
        P.at_node('start_platform', 'ff-platform-a' if k % 2 == 0 else 'ff-platform-b', node, edge + 26.0, along=a, face='road', spans=True)
    for k in range(10):
        along = -118.0 + k * 31.0
        node, a = walk(ctx, 1, along) if along >= 0 else (ctx.node_before(1, -along), 0.0)
        P.at_node('start_banner', 'ff-banner-b', node, edge + 1.6, along=a, face='road', spans=True)                  # frost on the left, fire on the right, as on the towers of the gate
        P.at_node('start_banner', 'ff-banner-a', node, -(edge + 1.6), along=a + 15.0, face='road', spans=True)
