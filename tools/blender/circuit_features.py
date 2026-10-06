"""Procedural circuit features driven by track.json: jump landing strips, pulse lanes, corridor
surface, mosh arena and tunnel floor lights. Uses build.py's cube/cylinder helpers."""
import math

CYAN = (.1, .7, .88)
CREAM = (.82, .82, .84)
ORANGE = (.95, .30, .06)
DARK = (.08, .09, .13)


def node_frame(track, node, along=0.0, lateral=0.0):
    pts = track['points']
    p, q = pts[node - 1], pts[node % len(pts)]
    yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
    return (p['x'] + math.sin(yaw) * along + math.cos(yaw) * lateral,
            p['z'] + math.cos(yaw) * along - math.sin(yaw) * lateral, yaw)


def landing_strips(track, cube):
    """Perfect landings glow cyan with chevrons; clean-landing zones get discreet cream bounds."""
    for zone in track.get('landing_zones', []):
        length = zone['finish'] - zone['start']
        x, z, yaw = node_frame(track, zone['node'], (zone['start'] + zone['finish']) / 2, zone['offset'])
        if zone['boost_strength'] > 0:
            cube('landing-platform', x, .045, z, zone['width'], .06, length, CYAN, yaw)
            for k in range(4):
                cx, cz, _ = node_frame(track, zone['node'], zone['start'] + 3 + k * (length - 6) / 3, zone['offset'])
                for sign in (-1, 1):
                    ox, oz = math.cos(yaw) * sign * .9, -math.sin(yaw) * sign * .9
                    cube('boost-chevron', cx + ox, .09, cz + oz, 2.2, .035, .22, CREAM, yaw + sign * .45)
        else:
            for edge in (zone['start'], zone['finish']):
                cx, cz, _ = node_frame(track, zone['node'], edge, zone['offset'])
                cube('landing-bound', cx, .035, cz, zone['width'], .03, .3, CREAM, yaw)


def pulse_lanes(track, cube):
    """Dark base plates with cyan rails; the timed lane-lamp life objects light them on the beat."""
    for lane in track.get('pulse_lanes', []):
        x, z, yaw = node_frame(track, lane['node'], 0, lane['offset'])
        cube('lane-plate', x, .035, z, lane['width'] + .5, .05, lane['length'] + .4, (.06, .075, .11), yaw)
        for sign in (-1, 1):
            ox, oz = math.cos(yaw) * sign * (lane['width'] / 2 + .15), -math.sin(yaw) * sign * (lane['width'] / 2 + .15)
            cube('lane-rail', x + ox, .075, z + oz, .12, .04, lane['length'] + .4, CYAN, yaw)


def corridors(track, cube):
    """Ground-level shortcut: asphalt strip with hazard-striped kerbs (walls come from the generator)."""
    for route in track.get('shortcuts', []):
        if route.get('kind') != 'corridor':
            continue
        for a, b in zip(route['points'], route['points'][1:]):
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            length = math.hypot(dx, dz)
            yaw = math.atan2(dx, dz)
            mx, mz = (a['x'] + b['x']) / 2, (a['z'] + b['z']) / 2
            base = (a.get('y', 0) + b.get('y', 0)) / 2
            cube('corridor-asphalt', mx, base - .115 if base else -.115, mz, route['width'], .24, length + .4, (.13, .135, .155), yaw)
            for sign in (-1, 1):
                off = sign * (route['width'] / 2 - .2)
                for k in range(max(1, int(length // 2))):
                    t = (k + .5) * 2 / length
                    if t > 1:
                        break
                    cube('corridor-hazard', a['x'] + dx * t + math.cos(yaw) * off, base + .02 if base else .02, a['z'] + dz * t - math.sin(yaw) * off,
                         .3, .03, 1.0, ORANGE if k % 2 == 0 else DARK, yaw)


def mosh_arena(track, cube, cylinder):
    zone = next((z for z in track['art_zones'] if z['id'] == 'mosh'), None)
    if zone is None:
        return
    a, b = track['points'][zone['nodes'][0] - 1], track['points'][zone['nodes'][1] - 1]
    cx, cz = (a['x'] + b['x']) / 2, (a['z'] + b['z']) / 2
    cylinder('arena-floor', cx, .1, cz, 15.0, .2, (.10, .045, .06), vertices=32)
    cylinder('arena-inner', cx, .24, cz, 11.0, .12, (.07, .075, .11), vertices=32)
    cylinder('arena-dais', cx, .65, cz, 2.6, 1.0, (.24, .28, .34), vertices=16)
    cylinder('arena-dais-cap', cx, 1.2, cz, 2.3, .12, (.54, .59, .66), vertices=16)
    for k in range(28):
        ang = k * math.tau / 28
        cube('arena-light', cx + math.sin(ang) * 13.2, .22, cz + math.cos(ang) * 13.2, .5, .08, .5,
             (1, .38, .055) if k % 2 == 0 else (1, .12, .65), -ang)


def tunnel_floor(track, cube):
    """Light strips along the enclosed tunnel floor give a strong speed cue and lane read."""
    pts = track['points']
    zone = next((z for z in track['art_zones'] if z['id'] == 'tunnel'), None)
    if zone is None:
        return
    for node in range(zone['nodes'][0], zone['nodes'][1]):
        p, q = pts[node - 1], pts[node]
        length = math.hypot(q['x'] - p['x'], q['z'] - p['z'])
        x, z, yaw = node_frame(track, node, length / 2, 0)
        half = p.get('width', 12) / 2 - .35
        for sign in (-1, 1):
            cube('tunnel-light-floor', x + math.cos(yaw) * sign * half, .03, z - math.sin(yaw) * sign * half,
                 .22, .04, length * .62, (1.0, .80, .48), yaw)
