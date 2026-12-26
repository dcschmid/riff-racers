"""Racing-line builder for track layouts: straights and arcs -> nodes, plus checks and a plot.

Heading is clockwise degrees from +Z (north): 0 north, 90 east, 180 south. Positive arc
angles turn right. Everything is metres and matches track.json (x east, z north).
"""
import math


def lerp(a, b, t):
    return a + (b - a) * t


def pair(value):
    return value if isinstance(value, (tuple, list)) else (value, value)


EASES = {'linear': lambda t: t, 'smooth': lambda t: t * t * (3 - 2 * t),
         'in': lambda t: t * t, 'out': lambda t: 1 - (1 - t) ** 2}


class Path:
    def __init__(self, x, z, heading, section, elevation=False):
        self.x, self.z, self.heading = x, z, math.radians(heading)
        self.nodes = []
        self.marks = {}
        self.section = section
        self.elevation = elevation      # tracks that use `rise` emit a height `y` on every node
        self.y = 0.0

    def start(self, **attrs):
        node = dict(x=self.x, z=self.z, section=self.section, **attrs)
        if self.elevation:
            node['y'] = round(self.y, 3)
        self.nodes.append(node)
        return len(self.nodes)

    def height(self, rise, t, ease):
        return round(self.y + (rise or 0) * EASES[ease](t), 3)

    def mark(self, name, offset=0):
        """Name the most recently added node (1-based), optionally offset."""
        self.marks[name] = len(self.nodes) + offset

    def _emit(self, count, move, width, speed, drift, section, rise=None, ease='linear'):
        if section:
            self.section = section
        w0, w1 = pair(width)
        v0, v1 = pair(speed)
        for i in range(1, count + 1):
            t = i / count
            x, z = move(t)
            node = dict(x=x, z=z, width=round(lerp(w0, w1, t), 2), speed=round(lerp(v0, v1, t), 1),
                        section=self.section)
            if self.elevation:
                node['y'] = self.height(rise, t, ease)
            if drift:
                node['drift'] = True
            self.nodes.append(node)
        self.y += rise or 0

    def straight(self, length, width, speed, step=6.0, drift=False, section=None, rise=None, ease='linear'):
        count = max(1, round(length / step))
        x0, z0, h = self.x, self.z, self.heading
        dx, dz = math.sin(h), math.cos(h)
        self._emit(count, lambda t: (x0 + dx * length * t, z0 + dz * length * t), width, speed, drift, section, rise, ease)
        self.x, self.z = x0 + dx * length, z0 + dz * length

    def arc(self, angle, radius, width, speed, step=4.8, drift=False, section=None, radius_end=None,
            rise=None, ease='linear'):
        """Turn by angle degrees (+right). radius_end makes a spiral (linear radius change)."""
        sign = 1 if angle >= 0 else -1
        total = math.radians(abs(angle))
        r0, r1 = radius, radius_end or radius
        # Integrate numerically so spirals stay smooth: arc length = integral of r dtheta.
        length = (r0 + r1) / 2 * total
        count = max(1, round(length / step))
        x, z, h = self.x, self.z, self.heading
        pts = []
        theta_done = 0.0
        for i in range(1, count + 1):
            t_target = i / count
            # Choose dtheta so that integral of r(theta) dtheta equals length*t_target.
            # r(theta)=r0+(r1-r0)*theta/total -> arclength s(theta)=r0*theta+(r1-r0)*theta^2/(2*total)
            s = length * t_target
            a, b = (r1 - r0) / (2 * total), r0
            theta = s / b if abs(a) < 1e-9 else (-b + math.sqrt(b * b + 4 * a * s)) / (2 * a)
            dtheta = theta - theta_done
            r_mid = r0 + (r1 - r0) * (theta_done + dtheta / 2) / total
            # Chord step along the circle of local radius, heading advances by dtheta.
            chord = 2 * r_mid * math.sin(dtheta / 2)
            mid_heading = h + sign * dtheta / 2
            x += math.sin(mid_heading) * chord
            z += math.cos(mid_heading) * chord
            h += sign * dtheta
            theta_done = theta
            pts.append((x, z))
        if section:
            self.section = section
        w0, w1 = pair(width)
        v0, v1 = pair(speed)
        for i, (px, pz) in enumerate(pts, 1):
            t = i / count
            node = dict(x=px, z=pz, width=round(lerp(w0, w1, t), 2), speed=round(lerp(v0, v1, t), 1),
                        section=self.section)
            if self.elevation:
                node['y'] = self.height(rise, t, ease)
            if drift:
                node['drift'] = True
            self.nodes.append(node)
        self.y += rise or 0
        self.x, self.z, self.heading = x, z, h

    @property
    def heading_deg(self):
        return math.degrees(self.heading) % 360


def ease_grade(nodes, total, ramp):
    """Re-profile the heights of a climb or descent between nodes[0] and nodes[-1] (`total` = top minus foot, negative for a climb): grade 0 -> G over `ramp` m, constant G, G -> 0 over `ramp` m (G = total / (length - ramp)).
    `ramp` may be a pair (first, last) where the nodes at one end stand farther apart. Only `y` changes; node positions, counts and numbers stay as they were."""
    lead, tail = pair(ramp)
    cumulative = [0.0]
    for a, b in zip(nodes, nodes[1:]):
        cumulative.append(cumulative[-1] + math.hypot(b['x'] - a['x'], b['z'] - a['z']))
    length = cumulative[-1]
    grade = total / (length - (lead + tail) / 2)
    top = nodes[0]['y']
    for node, s in zip(nodes[1:-1], cumulative[1:-1]):
        if s < lead:
            drop = grade * s * s / (2 * lead)
        elif s <= length - tail:
            drop = grade * lead / 2 + grade * (s - lead)
        else:
            drop = total - grade * (length - s) ** 2 / (2 * tail)
        node['y'] = round(top - drop, 3)


def distance(a, b):
    return math.hypot(a['x'] - b['x'], a['z'] - b['z'])


def length_between(nodes, a, b):
    """Path length from node index a to b (1-based, inclusive of the closing wrap)."""
    total, n = 0.0, len(nodes)
    i = a
    while i != b:
        total += distance(nodes[i - 1], nodes[i % n])
        i = i % n + 1
    return total


def total_length(nodes):
    return sum(distance(nodes[i], nodes[(i + 1) % len(nodes)]) for i in range(len(nodes)))


LEVEL_SEPARATION = 6.0       # road surfaces this far apart vertically do not count as overlapping


def clearance_report(nodes, minimum, skip=20):
    """Smallest centre-line gap between nodes that are far apart along the lap."""
    n = len(nodes)
    cumulative, run = [], 0.0
    for i in range(n):
        cumulative.append(run)
        run += distance(nodes[i], nodes[(i + 1) % n])
    lap = run
    worst = []
    for i in range(n):
        for j in range(i + 1, n):
            along = min(cumulative[j] - cumulative[i], lap - (cumulative[j] - cumulative[i]))
            if along < 60:
                continue
            if abs(nodes[i].get('y', 0) - nodes[j].get('y', 0)) >= LEVEL_SEPARATION:
                continue                                # an overpass: the two roads are on different levels
            gap = distance(nodes[i], nodes[j]) - (nodes[i].get('width', 12) + nodes[j].get('width', 12)) / 2
            if gap < minimum:
                worst.append((gap, i + 1, j + 1))
    return sorted(worst)[:8]


def svg(nodes, out, extras=(), title=''):
    xs = [p['x'] for p in nodes] + [e[0] for e in extras if len(e) > 2 and e[2] == 'pt']
    zs = [p['z'] for p in nodes]
    pad = 40
    x0, x1, z0, z1 = min(xs) - pad, max(xs) + pad, min(zs) - pad, max(zs) + pad
    scale = 3.0
    w, h = (x1 - x0) * scale, (z1 - z0) * scale

    def tx(x): return (x - x0) * scale
    def ty(z): return (z1 - z) * scale

    palette = {}
    colors = ['#d8663a', '#e0a030', '#4a9fd8', '#9a6ad8', '#d84a9a', '#58b868', '#c8c848', '#48c8c8', '#d87a58', '#8a8ad8', '#a8d848', '#d8a8a8']
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {w:.0f} {h:.0f}">',
             f'<rect width="100%" height="100%" fill="#14161f"/>']
    for gx in range(int(x0 // 50 * 50), int(x1) + 50, 50):
        lines.append(f'<line x1="{tx(gx):.0f}" y1="0" x2="{tx(gx):.0f}" y2="{h:.0f}" stroke="#262a38" stroke-width="1"/>')
        lines.append(f'<text x="{tx(gx)+2:.0f}" y="12" fill="#556" font-size="11">{gx}</text>')
    for gz in range(int(z0 // 50 * 50), int(z1) + 50, 50):
        lines.append(f'<line x1="0" y1="{ty(gz):.0f}" x2="{w:.0f}" y2="{ty(gz):.0f}" stroke="#262a38" stroke-width="1"/>')
        lines.append(f'<text x="2" y="{ty(gz)-2:.0f}" fill="#556" font-size="11">{gz}</text>')
    n = len(nodes)
    for i, p in enumerate(nodes):
        q = nodes[(i + 1) % n]
        color = palette.setdefault(p['section'], colors[len(palette) % len(colors)])
        lines.append(f'<line x1="{tx(p["x"]):.1f}" y1="{ty(p["z"]):.1f}" x2="{tx(q["x"]):.1f}" y2="{ty(q["z"]):.1f}" '
                     f'stroke="{color}" stroke-opacity="0.55" stroke-width="{p.get("width", 12) * scale:.1f}" stroke-linecap="round"/>')
    for i, p in enumerate(nodes):
        q = nodes[(i + 1) % n]
        color = palette[p['section']]
        lines.append(f'<line x1="{tx(p["x"]):.1f}" y1="{ty(p["z"]):.1f}" x2="{tx(q["x"]):.1f}" y2="{ty(q["z"]):.1f}" stroke="{color}" stroke-width="1.5"/>')
        if (i + 1) % 10 == 0:
            lines.append(f'<text x="{tx(p["x"])+3:.0f}" y="{ty(p["z"])-3:.0f}" fill="#9aa" font-size="9">{i+1}</text>')
    for e in extras:
        kind = e[0]
        if kind == 'line':
            _, pts, color, width = e
            d = ' '.join(f'{tx(a):.1f},{ty(b):.1f}' for a, b in pts)
            lines.append(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{width * scale:.1f}" stroke-opacity="0.8" stroke-linejoin="round"/>')
        elif kind == 'box':
            _, x, z, wd, dp, yaw, color = e
            c, s = math.cos(yaw), math.sin(yaw)
            corners = [(x + c * a + s * b, z - s * a + c * b) for a, b in
                       [(-wd / 2, -dp / 2), (wd / 2, -dp / 2), (wd / 2, dp / 2), (-wd / 2, dp / 2)]]
            d = ' '.join(f'{tx(a):.1f},{ty(b):.1f}' for a, b in corners)
            lines.append(f'<polygon points="{d}" fill="{color}" fill-opacity="0.75" stroke="#fff" stroke-width="0.6"/>')
        elif kind == 'text':
            _, x, z, label, color = e
            lines.append(f'<text x="{tx(x):.0f}" y="{ty(z):.0f}" fill="{color}" font-size="12" font-weight="bold">{label}</text>')
    legend_y = 30
    for name, color in palette.items():
        lines.append(f'<rect x="{w-170:.0f}" y="{legend_y-10}" width="12" height="12" fill="{color}"/>')
        lines.append(f'<text x="{w-152:.0f}" y="{legend_y}" fill="#ccd" font-size="12">{name}</text>')
        legend_y += 16
    if title:
        lines.append(f'<text x="14" y="{h-14:.0f}" fill="#ccd" font-size="14">{title}</text>')
    lines.append('</svg>')
    out.write_text('\n'.join(lines))
