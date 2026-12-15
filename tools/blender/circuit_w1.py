"""Track extras for generated Metal World 1 circuits (everything except the legacy Iron Chorus build).

Uses build.py's cube/cylinder/beam helpers. All features are driven by track.json: finish line, fire/boost
pad decals, frost grip zones, conveyor belts, hazard warning stripes, elevated piers, service compounds and
authored landmarks. Colours come from the track's optional `palette` through `col(name, default)`.
"""
import math
from circuit_features import node_frame, CREAM, ORANGE, DARK
from metal_props import place_landmarks, service_hall
from track_geometry import deck_geometry
from deck_piers import under_road

EMBER = (1.0, .42, .08)
EMBER_BASE = (.30, .06, .03)
ICE = (.55, .82, 1.0)
ICE_BASE = (.10, .20, .30)
CYAN = (.1, .7, .88)
BELT = (.055, .06, .075)


def node_y(track, node):
    return track['points'][node - 1].get('y', 0)


def lateral(yaw, offset):
    return math.cos(yaw) * offset, -math.sin(yaw) * offset


def frame_of(track, item, along=0.0):
    """(x, z, yaw, y) of a zone/pad/belt: explicit frame (x, z, yaw[, y]) or its node frame; `along` shifts forward."""
    if 'yaw' in item:
        yaw = item['yaw']
        return (item['x'] + math.sin(yaw) * along + math.cos(yaw) * item.get('offset', 0),
                item['z'] + math.cos(yaw) * along - math.sin(yaw) * item.get('offset', 0), yaw, item.get('y', 0))
    x, z, yaw = node_frame(track, item['node'], along, item.get('offset', 0))
    return x, z, yaw, node_y(track, item['node'])


def pad_decal(track, pad, cube):
    """Rectangular boost pad: a plate with forward chevrons. kind 'fire' is the strong ember pad."""
    x, z, yaw, y = frame_of(track, pad)
    length, width = pad.get('length', 6.0), pad.get('width', 6.0)
    fire = pad.get('kind') == 'fire'
    base, glow = (EMBER_BASE, EMBER) if fire else (CYAN, CREAM)
    cube('boost-platform', x, y + .04, z, width, .06, length, base, yaw)
    rows = max(2, int(length // 2.4))
    for r in range(rows):
        forward = -length / 2 + (r + .5) * length / rows
        cx, cz, _, _ = frame_of(track, pad, forward)
        for sign in (-1, 1):
            ox, oz = lateral(yaw, sign * width * .2)
            cube('boost-chevron', cx + ox, y + .08, cz + oz, width * .36, .035, .22, glow, yaw + sign * .45)
    if fire:                     # ember rails keep the fire lane readable at speed
        for sign in (-1, 1):
            ox, oz = lateral(yaw, sign * (width / 2 - .12))
            cube('fire-rail', x + ox, y + .075, z + oz, .16, .04, length, EMBER, yaw)


def blend(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def frost_patch(track, zone, cube):
    """A patch of frost on the asphalt (palette.frost_blend): the plates fade in from the colour of the road over the first and last 14 m (the grip of the zone applies to its full width, so only the colour
    fades), so there is no rectangle with a hard edge across the road. Faint rails and cracks only where the frost is dense."""
    pal = track.get('palette', {})
    road = tuple(pal.get('asphalt', (.19, .21, .27)))
    core = tuple(pal.get('frost_core', (.22, .33, .46)))
    rail = tuple(pal.get('frost_rail', (.46, .66, .84)))
    pts = track['points']
    nodes = list(range(zone['from'], zone['to'] + 1))
    lengths = [math.hypot(pts[n % len(pts)]['x'] - pts[n - 1]['x'], pts[n % len(pts)]['z'] - pts[n - 1]['z']) for n in nodes]
    total = sum(lengths)
    walked = 0.0
    for k, node in enumerate(nodes):
        a, b = pts[node - 1], pts[node % len(pts)]
        length = lengths[k]
        mid = walked + length / 2
        walked += length
        fade = min(mid, total - mid) / 14.0
        t = max(0.0, min(1.0, fade)) ** 2 * (3 - 2 * max(0.0, min(1.0, fade)))
        if t < .04:
            continue
        width = zone['width'] * (1 + .03 * math.sin(node * 2.3))                 # the zone's grip applies to its full width: only the colour fades, never the extent
        x, z, yaw = node_frame(track, node, length / 2, zone.get('offset', 0))
        y = (a.get('y', 0) + b.get('y', 0)) / 2
        pitch = -math.atan2(b.get('y', 0) - a.get('y', 0), length) if b.get('y', 0) != a.get('y', 0) else 0
        cube('frost-plate', x, y + .03, z, width, .04, length + .15, blend(road, core, t), yaw, pitch)
        if t > .55:
            for sign in (-1, 1):
                ox, oz = lateral(yaw, sign * (width / 2 - .1))
                cube('frost-rail', x + ox, y + .058, z + oz, .1, .03, length + .1, blend(road, rail, (t - .55) / .45 * .8), yaw, pitch)
            if node % 3 == 0:
                for sign in (-1, 1):
                    ox, oz = lateral(yaw, sign * width * .18)
                    cube('frost-slash', x + ox, y + .06, z + oz, width * .22, .025, .09, blend(road, rail, .7), yaw + sign * .7, pitch)


def grip_zone_decal(track, zone, cube):
    """Frost grip zone: pale ice plates follow the road node by node, with cool rails and crystalline slashes."""
    if track.get('palette', {}).get('frost_blend'):
        return frost_patch(track, zone, cube)
    pts = track['points']
    for node in range(zone['from'], zone['to'] + 1):
        a, b = pts[node - 1], pts[node % len(pts)]
        length = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        x, z, yaw = node_frame(track, node, length / 2, zone.get('offset', 0))
        y = (a.get('y', 0) + b.get('y', 0)) / 2
        pitch = -math.atan2(b.get('y', 0) - a.get('y', 0), length) if b.get('y', 0) != a.get('y', 0) else 0
        cube('frost-plate', x, y + .035, z, zone['width'], .05, length + .15, ICE_BASE, yaw, pitch)
        for sign in (-1, 1):
            ox, oz = lateral(yaw, sign * (zone['width'] / 2 - .1))
            cube('frost-rail', x + ox, y + .07, z + oz, .14, .04, length + .1, ICE, yaw, pitch)
        if node % 2 == 0:
            for sign in (-1, 1):
                ox, oz = lateral(yaw, sign * zone['width'] * .18)
                cube('frost-slash', x + ox, y + .075, z + oz, zone['width'] * .26, .03, .12, ICE, yaw + sign * .7, pitch)


def conveyor_belt(track, belt, cube):
    """Dark rubber belt with amber direction chevrons; the push itself is gameplay data."""
    x, z, yaw, y = frame_of(track, belt)
    length, width = belt['length'], belt['width']
    cube('conveyor-belt', x, y + .05, z, width, .08, length, BELT, yaw)
    for sign in (-1, 1):
        ox, oz = lateral(yaw, sign * (width / 2 - .12))
        cube('conveyor-rail', x + ox, y + .1, z + oz, .2, .08, length, ORANGE if belt.get('rail') != 'steel' else (.4, .44, .5), yaw)
    rows = max(2, int(length // 2.2))
    for r in range(rows):
        forward = -length / 2 + (r + .5) * length / rows
        cx, cz, _, _ = frame_of(track, belt, forward)
        for sign in (-1, 1):
            ox, oz = lateral(yaw, sign * width * .2)
            cube('conveyor-chevron', cx + ox, y + .1, cz + oz, width * .38, .03, .16, (1, .62, .12), yaw + sign * .5)


def hazard_stripes(track, hazard, cube):
    """Warning stripes on the road where a timed hazard can extend (reads before the telegraph starts)."""
    p = track['points'][hazard['node'] - 1]
    width = p.get('width', track['width'])
    x, z, yaw = node_frame(track, hazard['node'], 0, 0)
    y = node_y(track, hazard['node'])
    reach = min(hazard['reach'], width)
    side = hazard['side']
    length = hazard['length']
    cx, cz, _ = node_frame(track, hazard['node'], 0, side * (width / 2 - reach / 2))
    for k in range(max(2, int(reach // 1.0))):
        t = -reach / 2 + (k + .5) * reach / max(2, int(reach // 1.0))
        ox, oz = lateral(yaw, side * -t)
        cube('hazard-stripe', cx + ox, y + .03, cz + oz, .5, .03, length + .6, (1, .85, .1) if k % 2 == 0 else DARK, yaw)


def finish_line(track, cube, col):
    p = track['points'][0]
    x, z, yaw = node_frame(track, 1, 0, 0)
    y = p.get('y', 0)
    width = p.get('width', track['width'])
    cells = int(width // .9)
    cell = width / cells
    for row in range(2):
        for k in range(cells):
            lx = -width / 2 + (k + .5) * cell
            ox, oz = lateral(yaw, lx)
            fx, fz = math.sin(yaw) * (row - .5) * .9, math.cos(yaw) * (row - .5) * .9
            cube('finish-check', x + ox + fx, y + .03, z + oz + fz, cell, .04, .9, CREAM if (k + row) % 2 else DARK, yaw)


def piers(track, cube, col):
    """Visual supports under elevated runs (purely cosmetic; falling is handled by recovery). No collision, so never one over a road below (tools/asset_import/deck_piers.py)."""
    steel = col('pier', (.18, .2, .26))
    for k, (x, y, z, w, h, d, yaw, pitch) in enumerate(deck_geometry(track)):
        if k % 2 or y < 1.6:
            continue
        top = y - h / 2
        for sign in (-1, 1):
            ox, oz = lateral(yaw, sign * (w / 2 - .9))
            if under_road(track, x + ox, z + oz, top):
                continue
            cube('deck-pier', x + ox, top / 2 - .05, z + oz, 1.1, top + .1, 1.1, steel, yaw)
        cube('deck-fascia', x, top + .12, z, w + .2, .3, d * .96, col('fascia', (.07, .075, .1)), yaw, pitch)


def track_extras(track, cube, cylinder, beam, col):
    finish_line(track, cube, col)
    for zone in track.get('grip_zones', []):
        grip_zone_decal(track, zone, cube)
    for belt in track.get('conveyors', []):
        conveyor_belt(track, belt, cube)
    for hazard in ([] if track.get('palette', {}).get('masonry') else track.get('timed_hazards', [])):      # a masonry track paints exact footprints (circuit_masonry.hazard_marks)
        hazard_stripes(track, hazard, cube)
    piers(track, cube, col)
    steel = (.33, .38, .45); light = (.54, .59, .66); amber = (1, .38, .055)
    for n, hall in enumerate(track.get('skyline_compounds', [])):
        service_hall(n, hall, cube, cylinder, beam, steel, light, amber)
    place_landmarks(track)
