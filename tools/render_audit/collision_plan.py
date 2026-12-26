#!/usr/bin/env python3
"""Zoomed plan view of what a kart can actually touch: the generated collision boxes, the road and its barrier line, shortcut routes, ramps, hazards and the footprint of every prop.

  python3 tools/render_audit/collision_plan.py cathedral_of_ash out.png --region 80,120,140,190 [--scale 12] [--level 4.9]

`--region x0,z0,x1,z1` is in world metres (north, +z, is up and +x is right, like track_plan.py; the game camera mirrors this plan). `--level` keeps only things
within 2.5 m of that height (so the road under a viaduct is not mixed with the road on it). Colours: road pale, barrier walls red, route decks green / magenta, ramps orange,
decks under the shoulders dark grey, prop collision boxes yellow, prop footprints (the 0.25-3.3 m slab ghost_colliders measures) cyan when a box covers them and magenta when nothing does,
hazard footprints at full reach in red hatching.
"""
import argparse
import json
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import track_paths                                  # noqa: E402
import ghost_colliders                              # noqa: E402
from track_geometry import geometry, route_geometry, route_walls, deck_geometry, pit_road, pit_walls, deck_gap_walls, landmark_geometry, segments   # noqa: E402


def corners(x, z, w, d, yaw):
    s, c = math.sin(yaw), math.cos(yaw)
    return [(x + c * a + s * b, z - s * a + c * b) for a, b in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('track')
    p.add_argument('out')
    p.add_argument('--region', required=True)
    p.add_argument('--scale', type=float, default=10.0)
    p.add_argument('--level', type=float, default=None)
    a = p.parse_args()
    track = json.loads((ROOT / track_paths.for_id(a.track).track_json).read_text())
    x0, z0, x1, z1 = (float(v) for v in a.region.split(','))
    sc = a.scale
    img = Image.new('RGB', (int((x1 - x0) * sc), int((z1 - z0) * sc)), (24, 24, 30))
    dr = ImageDraw.Draw(img, 'RGBA')

    def at(x, z):
        return ((x - x0) * sc, (z1 - z) * sc)

    def keep(y, tol=2.5):
        return a.level is None or abs(y - a.level) <= tol

    def poly(pts, fill=None, outline=None):
        dr.polygon([at(x, z) for x, z in pts], fill=fill, outline=outline)

    # the road (asphalt) per segment and the shoulder band up to the barrier line
    for s in segments(track):
        y = s['p'].get('y', 0)
        if not keep(y):
            continue
        p0, q0 = s['p'], s['q']
        yaw = s['yaw']
        nx, nz = math.cos(yaw), -math.sin(yaw)
        for half, col in ((s['width'] / 2 + s['shoulder'], (50, 50, 66, 255)), (s['width'] / 2, (140, 142, 160, 255))):
            poly([(p0['x'] - nx * half, p0['z'] - nz * half), (p0['x'] + nx * half, p0['z'] + nz * half),
                  (q0['x'] + nx * half, q0['z'] + nz * half), (q0['x'] - nx * half, q0['z'] - nz * half)], fill=col)
    road, walls, ramps = geometry(track)
    walls = walls + route_walls(track) + pit_walls(track) + deck_gap_walls(track)
    for pieces, fill, outline in ((deck_geometry(track), (70, 70, 80, 90), None), (pit_road(track), (200, 200, 230, 120), None), (route_geometry(track), (60, 200, 110, 150), (60, 255, 120, 255))):
        for x, y, z, w, h, d, yaw, pitch in pieces:
            if keep(y):
                poly(corners(x, z, w, d, yaw), fill=fill, outline=outline)
    for route in track.get('shortcuts', []):
        for q0, q1 in zip(route['points'], route['points'][1:]):
            col = (255, 80, 220, 255) if route['kind'] == 'bridge' else (90, 255, 120, 255)
            if q0.get('air'):
                col = (120, 200, 255, 255)
            dr.line([at(q0['x'], q0['z']), at(q1['x'], q1['z'])], fill=col, width=2)
    for x, y, z, w, h, d, yaw, pitch in ramps:
        poly(corners(x, z, w, d, yaw), fill=(255, 150, 30, 190), outline=(255, 220, 90, 255))
    for x, y, z, w, h, d, yaw, pitch in walls:
        if keep(y - .65):
            poly(corners(x, z, w, d, yaw), fill=(235, 50, 50, 210))
    # props: footprint of the solid slab (cyan if boxed, magenta if not) and the collision boxes
    boxed = {item['id'] for item in track['landmarks'] if item.get('collision_boxes')}
    for item in track['landmarks']:
        pos = item['position']
        if not keep(pos.get('y', 0), 3.5) or not (x0 - 40 < pos['x'] < x1 + 40 and z0 - 40 < pos['z'] < z1 + 40):
            continue
        try:
            boxes = ghost_colliders.local_boxes(item)
        except Exception:
            continue
        yaw = item['yaw']
        s_, c_ = math.sin(yaw), math.cos(yaw)
        for _, bx, bz, w, d in boxes:
            wx, wz = pos['x'] + c_ * bx + s_ * bz, pos['z'] - s_ * bx + c_ * bz
            poly(corners(wx, wz, w, d, yaw), outline=(80, 230, 255, 255) if item['id'] in boxed else (255, 60, 255, 255))
    for name, x, y, z, w, h, d, yaw, pitch in landmark_geometry(track):
        poly(corners(x, z, w, d, yaw), fill=(255, 230, 40, 120), outline=(255, 240, 80, 255))
    pts = track['points']
    for h in track.get('timed_hazards', []):
        pt = pts[h['node'] - 1]
        q = pts[h['node'] % len(pts)]
        yaw = math.atan2(q['x'] - pt['x'], q['z'] - pt['z'])
        half = pt.get('width', track['width']) / 2 + pt.get('shoulder', track['shoulder']) - .25
        lat = h['side'] * (half - h['reach'] / 2)
        if h.get('route'):                                   # a field on a shortcut deck has its own frame (Thunderforge, T04-T06)
            pt, yaw, lat = h, h['yaw'], 0.0
        s_, c_ = math.sin(yaw), math.cos(yaw)
        cx, cz = pt['x'] + c_ * lat, pt['z'] - s_ * lat
        poly(corners(cx, cz, h['reach'], h['length'], yaw), fill=(255, 40, 40, 90), outline=(255, 120, 120, 255))
    for i, n in enumerate(pts, 1):
        if x0 <= n['x'] <= x1 and z0 <= n['z'] <= z1 and (i % 2 == 0 or sc > 6) and keep(n.get('y', 0)):
            x, y = at(n['x'], n['z'])
            dr.text((x + 2, y - 4), str(i), fill=(255, 255, 255, 255))
            dr.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=(255, 255, 255, 255))
    img.save(a.out)
    print('wrote', a.out, img.size)


main()
