"""Camera framing for the track screenshots: reads the real track data and computes orthographic overview / isometric cameras.

Pure geometry (no engine): a camera looks along `d` (yaw = heading of the view on the ground like a kart's yaw: forward = (sin yaw, cos yaw);
pitch = angle below the horizon, 90 = straight down). The orthographic zoom is in window pixels per world metre. The engine's sun shadow map is
centred 0.42 * shadow_distance ahead of the camera, so the camera is placed that far behind the point it frames and the shadow map lands on the track.
"""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import track_paths


def load(track_id):
    return json.loads((ROOT / track_paths.for_id(track_id).track_json).read_text())


def track_points(data, lift=26.0):
    """Every point that must be inside an overview: the road, shortcuts, pit lane, with a vertical allowance for what stands beside the road."""
    pts = []
    for p in data['points']:
        y = p.get('y', 0.0)
        w = p.get('width', data['width']) / 2 + data.get('shoulder', 4)
        pts += [(p['x'], y, p['z'], w), (p['x'], y + lift, p['z'], w)]
    for s in data.get('shortcuts', []):
        for p in s['points']:
            pts.append((p['x'], p.get('y', 0.0), p['z'], s['width'] / 2 + 2))
    pit = data.get('pitlane')
    if pit:
        for p in pit['points']:
            pts.append((p['x'], 0.0, p['z'], 8))
    return pts


def basis(yaw, pitch):
    """Camera axes (view direction, right, up) for a view heading `yaw` with `pitch` degrees below the horizon."""
    f = (math.sin(math.radians(yaw)), math.cos(math.radians(yaw)))
    p = math.radians(pitch)
    d = (f[0] * math.cos(p), -math.sin(p), f[1] * math.cos(p))
    if pitch >= 89.9:                                     # straight down: screen up is the heading itself
        up_hint = (f[0], 0.0, f[1])
    else:
        up_hint = (0.0, 1.0, 0.0)
    right = _norm(_cross(d, up_hint))
    up = _cross(right, d)
    return d, right, up, f


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    l = math.sqrt(sum(v * v for v in a))
    return tuple(v / l for v in a)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def ortho_frame(points, size, yaw, pitch, margin=0.07, shadow_size=4096, extra_points=(), min_h=140.0, max_h=900.0):
    """Returns (photo_spec, quality_override, info) for an orthographic camera that frames `points` (x, y, z, radius) in a WxH picture."""
    width, height = size
    d, right, up, f = basis(yaw, pitch)
    allp = list(points) + [tuple(p) + (0.0,) if len(p) == 3 else tuple(p) for p in extra_points]
    # extents in camera space (radius widens x/y: the road has width)
    xs, ys = [], []
    for x, y, z, r in allp:
        sx, sy = _dot((x, y, z), right), _dot((x, y, z), up)
        xs += [sx - r, sx + r]
        ys += [sy - r, sy + r]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    zoom = min(width * (1 - 2 * margin) / (x1 - x0), height * (1 - 2 * margin) / (y1 - y0))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    # the framed centre point on the ground plane (y = 0): any point of the view ray works, take the one at the mean height of the road
    mean_y = sum(p[1] for p in allp) / len(allp)
    # point on the optical axis at height mean_y: right*cx + up*cy + d*t, choose t so the y component is mean_y
    # (right has no y component for pitch < 90; up has)
    base = [right[i] * cx + up[i] * cy for i in range(3)]
    t = (mean_y - base[1]) / d[1] if abs(d[1]) > 1e-6 else 0.0
    target = tuple(base[i] + d[i] * t for i in range(3))
    # horizontal radius around the target that the shadow map has to cover
    radius = max(math.hypot(x - target[0], z - target[2]) + r for x, y, z, r in allp)
    cosp = math.cos(math.radians(pitch))
    if pitch >= 89.9:
        # straight down: the engine centres the shadow map 0.42 h towards -z of the camera; cover the +z side with 0.58 h
        extent_plus = max(z - target[2] + r for x, y, z, r in allp)
        extent_minus = max(target[2] - z + r for x, y, z, r in allp)
        extent_x = max(abs(x - target[0]) + r for x, y, z, r in allp)
        h = max(extent_plus / 0.58, extent_minus / 1.42, extent_x) + 20
        dist = 1400.0
        pos = (target[0], target[1] + dist, target[2])
    else:
        h = radius + 25
        L = 0.42 * h / cosp
        pos = tuple(target[i] - d[i] * L for i in range(3))
        dist = L
    h = max(min_h, min(max_h, h))
    far = dist + 1200
    near = 1.0 if pitch < 89.9 else dist - 400
    haze = 'haze=90000,100000,0'
    spec = 'pos=%.2f,%.2f,%.2f;look=%.2f,%.2f,%.2f;up=%.4f,%.4f,%.4f;near=%.1f;far=%.1f;ortho=%.4f;%s;freeze=-1' % (
        *pos, *target, *(up if pitch < 89.9 else (f[0], 0.0, f[1])), near, far, zoom, haze)
    shadow_size = shadow_size if h <= 520 else 6144       # keep the shadow texels near 0.25 m on the big circuits
    quality = 'shadow_distance=%d,shadow_size=%d,prop_distance=10' % (math.ceil(h), shadow_size)
    info = dict(zoom=zoom, h=h, target=target, pos=pos, ground_width_m=width / zoom, ground_height_m=height / zoom)
    return spec, quality, info


def node_pose(data, node, lane=0.0):
    """World position (x, y, z) and yaw of a racing-line node (1-based), lane offset to the left of travel positive like the review starts."""
    pts = data['points']
    a = pts[node - 1]
    b = pts[min(node, len(pts) - 1)] if node < len(pts) else pts[0]
    if node >= len(pts):
        a, b = pts[-2], pts[-1]
    yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    # left of travel: rotate heading by +90 degrees (kart frame x axis = left)
    lx, lz = math.cos(yaw), -math.sin(yaw)
    return (a['x'] + lx * lane, a.get('y', 0.0), a['z'] + lz * lane), yaw


CANVASES = ((4, 3), (3, 2), (16, 9))


def choose_canvas(points, yaw, pitch, scale=1.0, budget=3840 * 2160):
    """The picture size (about one 4K frame worth of pixels) whose aspect ratio fits the framed track best: 4:3, 3:2 or 16:9."""
    d, right, up, f = basis(yaw, pitch)
    xs, ys = [], []
    for x, y, z, r in points:
        sx, sy = _dot((x, y, z), right), _dot((x, y, z), up)
        xs += [sx - r, sx + r]
        ys += [sy - r, sy + r]
    aspect = (max(xs) - min(xs)) / (max(ys) - min(ys))
    a, b = min(CANVASES, key=lambda c: abs(math.log(c[0] / c[1] / aspect)))
    height = math.sqrt(budget * b / a) * math.sqrt(scale * scale)
    width = height * a / b
    return int(round(width / 8.0) * 8), int(round(height / 8.0) * 8)


def ground_rect(data):
    g = data['ground']
    return (g['x'] - g['width'] / 2, g['x'] + g['width'] / 2, g['z'] - g['depth'] / 2, g['z'] + g['depth'] / 2)


def void_fraction(info, size, yaw, pitch, rect, samples=(48, 28)):
    """Share of a framed picture whose rays miss the ground plate of the track (nothing is modelled there: the sky colour would show)."""
    d, right, up, f = basis(yaw, pitch)
    width, height = size
    zoom = info['zoom']
    t0 = info['target']
    outside = 0
    nx, ny = samples
    for i in range(nx):
        for j in range(ny):
            sx = ((i + 0.5) / nx - 0.5) * width / zoom
            sy = (0.5 - (j + 0.5) / ny) * height / zoom
            o = [t0[k] + right[k] * sx + up[k] * sy for k in range(3)]
            if abs(d[1]) < 1e-6:
                continue
            t = -o[1] / d[1]
            x, z = o[0] + d[0] * t, o[2] + d[2] * t
            if not (rect[0] <= x <= rect[1] and rect[2] <= z <= rect[3]):
                outside += 1
    return outside / float(nx * ny)


def best_isometric(data, pts, scale=1.0, yaws=range(180, 281, 5), pitches=(38, 42, 46, 50), margin=0.04, preferred_yaw=225, preferred_pitch=42):
    """The diagonal view (yaw / pitch) of the whole circuit that shows the least empty space beyond the ground plate."""
    x0, x1, z0, z1 = ground_rect(data)
    shrink = 0.05                       # the modelled ground reaches a little less far than its nominal plate: score against a smaller one
    rect = (x0 + (x1 - x0) * shrink, x1 - (x1 - x0) * shrink, z0 + (z1 - z0) * shrink, z1 - (z1 - z0) * shrink)
    best = None
    for yaw in yaws:
        for pitch in pitches:
            size = choose_canvas(pts, yaw, pitch, scale)
            spec, quality, info = ortho_frame(pts, size, yaw, pitch, margin=margin)
            void = void_fraction(info, size, yaw, pitch, rect)
            score = void + 0.002 * abs(yaw - preferred_yaw) + 0.002 * abs(pitch - preferred_pitch)
            if best is None or score < best[0]:
                best = (score, yaw, pitch, size, spec, quality, info, void)
    return best
