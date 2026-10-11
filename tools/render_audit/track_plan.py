#!/usr/bin/env python3
"""Plan view PNG of a generated track: road centre line (shaded by height), node numbers, marks, shortcuts, pit lane, ramps, gates and every landmark.

  python3 tools/render_audit/track_plan.py game/worlds/metal/cathedral_of_ash/track.json out.png [pixels per metre, default 1.6]

North (+z) is up, +x is right. The game camera mirrors this plan (the driver's left is +lateral), so a prop that sits on the "right" of the road here appears on
the left on screen. Use it to find free ground for a landmark before running the layout tool.

Layers: road colour runs from pale (ground level) to gold (highest road); shortcut routes are green (corridor), magenta (bridge) or cyan (drop) with their air legs dashed;
the pit lane is white with its bays; ramps are orange boxes, gates short white ticks (G<order>), boost pads blue. Pass a fourth argument `plain` for the old
road-and-landmarks view.
"""
import json
import math
import sys
from PIL import Image, ImageDraw, ImageFont

COLOURS = {'rock': (90, 50, 40), 'stand': (80, 120, 200), 'tower': (200, 200, 80), 'banner': (220, 120, 40), 'flame': (255, 120, 20), 'torch': (255, 120, 20)}
ROUTE = {'corridor': (90, 230, 120), 'bridge': (255, 80, 220), 'drop': (80, 220, 255)}


def height_colour(y, top):
    t = max(0.0, min(1.0, y / top)) if top else 0.0
    return (int(200 + 50 * t), int(205 - 5 * t), int(215 - 155 * t))


def main(track_path, out, scale=1.6, plain=False):
    track = json.load(open(track_path))
    points = track['points']
    pad = 120
    x0, x1 = min(p['x'] for p in points) - pad, max(p['x'] for p in points) + pad
    z0, z1 = min(p['z'] for p in points) - pad, max(p['z'] for p in points) + pad
    image = Image.new('RGB', (int((x1 - x0) * scale), int((z1 - z0) * scale)), (30, 30, 36))
    draw = ImageDraw.Draw(image)
    top = max(p.get('y', 0) for p in points)

    def at(x, z):
        return ((x - x0) * scale, (z1 - z) * scale)
    for item in track['landmarks']:
        colour = next((c for key, c in COLOURS.items() if key in item['id']), (110, 110, 120))
        x, y = at(item['position']['x'], item['position']['z'])
        draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=colour)
    pit = None if plain else track.get('pitlane')
    if pit:
        for a, b in zip(pit['points'], pit['points'][1:]):
            draw.line([at(a['x'], a['z']), at(b['x'], b['z'])], fill=(235, 235, 245), width=max(2, int((a['left'] + a['right']) * scale * .5)))
        for bay in pit['bays']:
            x, y = at(bay['x'], bay['z'])
            draw.rectangle([x - 2, y - 2, x + 2, y + 2], fill=(250, 140, 40))
    for i, a in enumerate(points):
        b = points[(i + 1) % len(points)]
        colour = height_colour(a.get('y', 0), top) if not plain else ((250, 200, 60) if a.get('y', 0) > 1 else (200, 200, 210))
        draw.line([at(a['x'], a['z']), at(b['x'], b['z'])], fill=colour, width=max(2, int(a['width'] * scale * .5)))
    if not plain:
        for route in track.get('shortcuts', []):
            colour = ROUTE.get(route.get('kind'), (255, 255, 255))
            for a, b in zip(route['points'], route['points'][1:]):
                if a.get('air'):
                    for t in range(0, 10, 2):
                        u0, u1 = t / 10, (t + 1) / 10
                        draw.line([at(a['x'] + (b['x'] - a['x']) * u0, a['z'] + (b['z'] - a['z']) * u0), at(a['x'] + (b['x'] - a['x']) * u1, a['z'] + (b['z'] - a['z']) * u1)], fill=colour, width=3)
                else:
                    draw.line([at(a['x'], a['z']), at(b['x'], b['z'])], fill=colour, width=max(2, int(route['width'] * scale * .5)))
        for ramp in track.get('ramps', []):
            if ramp.get('route'):
                route = next(r for r in track['shortcuts'] if r['id'] == ramp['route'])
                a, b = route['points'][ramp['point']], route['points'][ramp['point'] + 1]
                yaw, px, pz = math.atan2(b['x'] - a['x'], b['z'] - a['z']), a['x'], a['z']
            else:
                p, q = points[ramp['node'] - 1], points[ramp['node'] % len(points)]
                yaw, px, pz = math.atan2(q['x'] - p['x'], q['z'] - p['z']), p['x'], p['z']
            px, pz = px + math.cos(yaw) * ramp.get('offset', 0), pz - math.sin(yaw) * ramp.get('offset', 0)
            corners = []
            for dx, dz in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                lx, lz = dx * ramp['width'] / 2, dz * ramp['length']
                corners.append(at(px + math.cos(yaw) * lx + math.sin(yaw) * lz, pz - math.sin(yaw) * lx + math.cos(yaw) * lz))
            draw.polygon(corners, fill=(255, 150, 30) if ramp.get('variant') == 'risk' else (255, 220, 120))
        for pad_ in track.get('boost_pads', []):
            if 'node' in pad_:
                p = points[pad_['node'] - 1]
                x, y = at(p['x'], p['z'])
                draw.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(60, 160, 255))
        for gate in track.get('checkpoints', []):
            p = points[gate['node'] - 1]
            q = points[gate['node'] % len(points)]
            yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
            half = p['width'] / 2 + 1
            draw.line([at(p['x'] - math.cos(yaw) * half, p['z'] + math.sin(yaw) * half), at(p['x'] + math.cos(yaw) * half, p['z'] - math.sin(yaw) * half)], fill=(255, 255, 255), width=1)
    font = ImageFont.load_default()
    for i in range(0, len(points), 10):
        x, y = at(points[i]['x'], points[i]['z'])
        draw.text((x + 4, y + 4), str(i + 1), fill=(255, 255, 255), font=font)
    for name, node in track.get('marks', {}).items():
        x, y = at(points[node - 1]['x'], points[node - 1]['z'])
        draw.text((x + 6, y - 12), name, fill=(120, 255, 160), font=font)
    image.save(out)
    print(out, image.size, 'x', round(x0), round(x1), 'z', round(z0), round(z1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 1.6, len(sys.argv) > 4 and sys.argv[4] == 'plain')
