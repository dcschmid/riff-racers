"""Static scenery placement for the expanded Iron Chorus: node-relative rules, no hand coordinates.

Every placement is checked for clearance from all driving surfaces (road + shoulder + barrier,
route decks, corridors) and from previously placed props, so retuning the lap moves scenery
with it instead of leaving props on the road. Lateral offsets are right-positive.
"""
import math
from layout_features import at, frame
from track_geometry import main_distance, pit_clearance

KIT = 'assets/processed/metal/'
# (width across the facing, depth) footprints in metres, from the kit README / module reports.
SIZE = {'speaker-tower': (2.8, 2.4), 'equipment-case-stack': (2.8, 1.5), 'track-light': (1.1, 1.2),
        'furnace-module': (5.3, 4.0), 'pipe-module': (5.8, 1.3), 'stage-truss': (6.2, 1.0),
        'final-riff-arch': (24.2, 1.7), 'solo-route-gate': (7.2, 1.3), 'piston-housing': (4.4, 8.4),
        'furnace-gantry': (32, 2.4), 'main-stage': (34, 22), 'stage-portal': (32, 3), 'led-screen': (13, 1.8),
        'spotlight-tower': (2.6, 2.6), 'crowd-silhouettes': (8, 3.6), 'amp-tunnel-segment': (19, 8),
        'amp-tunnel-portal': (19, 2.4), 'maintenance-door': (12.6, 1.8), 'maintenance-block': (14, 22),
        'distant-rig': (6, 6),
        'crowd-cath-a': (16.4, 3.8), 'crowd-cath-b': (16.4, 3.8), 'crowd-tf-a': (16.4, 3.8), 'crowd-tf-b': (16.4, 3.8),
        'crowd-ff-a': (16.4, 3.8), 'crowd-ff-b': (16.4, 3.8), 'crowd-ff-c': (16.4, 3.8), 'crowd-ff-d': (16.4, 3.8), 'crowd-riot-a': (16.4, 3.8), 'crowd-riot-b': (16.4, 3.8)}


def turn_at(nodes, i):
    """Heading change at node i (radians, + right). Outside of a bend is the opposite side."""
    _, _, a = frame(nodes, i - 1 if i > 1 else len(nodes))
    _, _, b = frame(nodes, i)
    return (b - a + math.pi) % (2 * math.pi) - math.pi


def face_yaw(heading, lateral, face):
    s = 1 if lateral >= 0 else -1
    return {'road': heading - s * math.pi / 2, 'out': heading + s * math.pi / 2,
            'forward': heading, 'back': heading + math.pi}[face] if isinstance(face, str) else heading + face


class Placer:
    PIT_MARGIN = 2.5

    def __init__(self, track, nodes, marks):
        self.track, self.nodes, self.marks = track, nodes, marks
        self.pit = False             # True while the pit dressing itself places props
        self.items, self.skipped = [], 0
        self.spots = []          # animated life props (crowd terraces): (id, asset, x, y, z, yaw), turned into life entries by layout_life.crowd_entries
        self.flags = []          # moving props at the barrier (flags, windsocks): (asset, x, y, z, yaw), turned into life entries by layout_life.flag_entries
        self.skips = {}          # prop base name -> placements rejected for lack of clearance
        self.occupied = []   # (x, z, radius)
        self.ids = {}
        self.zones = {z['id']: z['nodes'] for z in track['art_zones']}
        self.elev = any('y' in n for n in nodes)     # props follow node height only on elevated tracks
        for item in track['landmarks']:
            self.ids[item['id']] = 1
            p = item['position']
            self.occupied.append((p['x'], p['z'], 6))

    def name(self, base):
        self.ids[base] = self.ids.get(base, 0) + 1
        return f'{base}_{self.ids[base]}'

    def free(self, x, z, radius, spans=False, half=1.5):
        # The pit lane footprint (lane plus bay apron) is reserved for the pit dressing: nothing else stands in or right beside it.
        if not self.pit and pit_clearance(self.track, x, z) < min(half, 4.0) + self.PIT_MARGIN:
            return False
        if not spans:
            # Clear of the barrier line by half the prop's smaller side plus a margin.
            if main_distance(self.track, x, z) < half + 1.3 + self.track['shoulder']:
                return False
            for r in self.track.get('shortcuts', []):
                for a, b in zip(r['points'], r['points'][1:]):
                    dx, dz = b['x'] - a['x'], b['z'] - a['z']
                    u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
                    if math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u) < half + r['width'] / 2 + 2.5:
                        return False
            for ox, oz, orad in self.occupied:
                if math.hypot(x - ox, z - oz) < radius + orad - 1.0:
                    return False
        return True

    def put(self, base, asset, x, z, yaw, y=0.0, scale=None, boxes=None, spans=False, claim=True):
        w, d = SIZE.get(asset, (3, 3))
        k = max(scale) if scale else 1
        radius = math.hypot(w, d) / 2 * k * .75
        if not self.free(x, z, radius, spans, min(w, d) / 2 * k):
            self.skipped += 1
            self.skips[base] = self.skips.get(base, 0) + 1
            return None
        item = dict(id=self.name(base), asset=KIT + asset + '.glb',
                    position=dict(x=round(x, 3), y=round(y, 3), z=round(z, 3)), yaw=round(yaw, 4))
        if scale:
            item['scale'] = list(scale)
        if boxes:
            item['collision_boxes'] = boxes
        self.items.append(item)
        if claim and not spans:
            self.occupied.append((x, z, radius))
        return item

    def spot(self, base, asset, x, z, yaw, y=0.0):
        """Reserve ground for an animated life prop (a crowd terrace) with the clearance rules of `put`; returns its id or None when there is no room."""
        w, d = SIZE.get(asset, (3, 3))
        radius = math.hypot(w, d) / 2 * .75
        if not self.free(x, z, radius, False, min(w, d) / 2):
            self.skipped += 1
            self.skips[base] = self.skips.get(base, 0) + 1
            return None
        ident = self.name(base)
        self.spots.append((ident, asset, x, round(y, 3), z, yaw))
        self.occupied.append((x, z, radius))
        return ident

    def spot_at_node(self, base, asset, node, lateral, along=0.0, face='road', y=0.0, extra_yaw=0.0, ground=False):
        """`spot` at a node frame (same conventions as `at_node`)."""
        x, z, heading = at(self.nodes, node, along, lateral)
        if self.elev and not ground:
            y = y + self.node_y(node, along)
        return self.spot(base, asset, x, z, face_yaw(heading, lateral, face) + extra_yaw, y)

    def flag_at_node(self, asset, node, lateral, along=0.0, face='forward', ground=False, y=0.0, extra_yaw=0.0):
        """A flag or windsock (a life prop that sweeps in the wind) at a node frame; like a spanning prop it may stand at the barrier line, so only the pit lane footprint is kept clear."""
        x, z, heading = at(self.nodes, node, along, lateral)
        if self.elev and not ground:
            y = y + self.node_y(node, along)
        on_route = any(math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u) < r['width'] / 2 + 1.5
                       for r in self.track.get('shortcuts', []) for a, b in zip(r['points'], r['points'][1:])
                       for dx, dz in [(b['x'] - a['x'], b['z'] - a['z'])] if dx or dz
                       for u in [max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))])
        if on_route or not self.free(x, z, 1.0, True):
            self.skipped += 1
            self.skips['flag'] = self.skips.get('flag', 0) + 1
            return None
        self.flags.append((asset, x, round(y, 3), z, face_yaw(heading, lateral, face) + extra_yaw))
        return len(self.flags)

    def clear_below(self, x, z, y, reach=1.5):
        """True when no road surface lies more than 5 m under height `y` at (x, z): a pier may stand here (overpass-safe)."""
        for n in self.nodes:
            if n.get('y', 0) < y - 5 and math.hypot(n['x'] - x, n['z'] - z) < n.get('width', 12) / 2 + n.get('shoulder', self.track['shoulder']) + reach:
                return False
        return True

    def node_y(self, node, along=0.0):
        """Road height at `along` metres past a node (0 on flat tracks)."""
        n = len(self.nodes)
        p, q = self.nodes[(node - 1) % n], self.nodes[node % n]
        run = math.hypot(q['x'] - p['x'], q['z'] - p['z'])
        u = min(1.0, max(0.0, along / run)) if run else 0.0
        return p.get('y', 0) + (q.get('y', 0) - p.get('y', 0)) * u

    def at_node(self, base, asset, node, lateral, along=0.0, face='road', y=0.0, scale=None, boxes=None,
                spans=False, extra_yaw=0.0, ground=False):
        """`ground=True` puts the prop on the terrain (y absolute) instead of on the road surface."""
        x, z, heading = at(self.nodes, node, along, lateral)
        if self.elev and not ground:
            y = y + self.node_y(node, along)
        return self.put(base, asset, x, z, face_yaw(heading, lateral, face) + extra_yaw, y, scale, boxes, spans)

    def edge(self, node):
        n = self.nodes[(node - 1) % len(self.nodes)]
        return n.get('width', 12) / 2 + n.get('shoulder', self.track['shoulder'])

    def outside(self, node):
        """Lateral sign of the outside of the bend at this node (+1 right, -1 left)."""
        t = turn_at(self.nodes, node)
        return -1 if t > 0.01 else 1 if t < -0.01 else 1

    def line(self, base, assets, nodes, side, gap, **kw):
        """Props at each node, cycling through assets, `gap` metres beyond the barrier line."""
        for k, node in enumerate(nodes):
            s = side if side in (-1, 1) else (1 if k % 2 == 0 else -1)
            self.at_node(base, assets[k % len(assets)], node, s * (self.edge(node) + gap), **kw)

    def nodes_by(self, zone, fraction):
        a, b = self.zones[zone]
        return a + int((b - a) * fraction)

    def straight_middle(self, zone):
        a, b = self.zones[zone]
        best, run = (0, a), []
        for i in range(a, b + 1):
            if abs(turn_at(self.nodes, i)) < .012:
                run.append(i)
            else:
                run = []
            if len(run) > best[0]:
                best = (len(run), run[len(run) // 2])
        return best[1]

    def box_for_gate(self):
        return [dict(id='left', position=dict(x=-3.15, y=1.63, z=0), size=[.9, 5.54, 1.3]),
                dict(id='right', position=dict(x=3.15, y=1.63, z=0), size=[.9, 5.54, 1.3])]
