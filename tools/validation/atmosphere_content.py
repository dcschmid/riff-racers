"""Atmosphere data and local-bank safety, called by the existing weather validator."""
import math


def critical_points(track):
    points = track['points']
    out = []
    for key in ('ramps', 'timed_hazards', 'boost_pads'):
        for item in track.get(key, []):
            if 'node' in item:
                out.append(points[item['node'] - 1])
            elif 'frame' in item:
                out.append(item['frame'])
    for item in track.get('landing_zones', []):
        p = points[item['node'] - 1]
        q = points[item['node'] % len(points)]
        yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
        for distance in (item['start'], item['finish']):
            out.append(dict(x=p['x'] + math.sin(yaw)*distance, z=p['z'] + math.cos(yaw)*distance))
    for item in track.get('shortcuts', []):
        out.extend(item.get('points', []))
    out.extend(points[:14])
    out.extend(points[-12:])
    return out


def centre(track, zone):
    points = track['points']
    p = points[zone['node'] - 1]
    q = points[zone['node'] % len(points)]
    yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
    return p['x'] + math.cos(yaw)*zone['lateral'], p['z'] - math.sin(yaw)*zone['lateral']


def validate(data, tracks):
    errors = []

    def need(ok, message):
        if not ok:
            errors.append('atmosphere: ' + message)

    def num(x, low, high):
        return type(x) in (float, int) and math.isfinite(x) and low <= x <= high

    block = data.get('atmosphere', {})
    scenarios = block.get('scenarios', {})
    safety = block.get('safety', {})
    need(bool(scenarios) and 'no_fog' in scenarios, 'a clear atmosphere must exist')
    need(num(safety.get('maximum_speed'), 38, 100) and num(safety.get('reaction_seconds'), 2, 5)
         and num(safety.get('camera_allowance'), 24, 60), 'reaction distance must cover boost speed and camera offset')
    need(num(safety.get('minimum_contrast'), .35, .8), 'reaction distance must retain readable contrast')
    need(num(safety.get('near_clear'), 14, 24) and num(safety.get('local_cap'), .1, .52), 'near-field and local-bank safety')
    need(num(block.get('bank_extinction'), .01, .3), 'bounded bank extinction')
    near = safety.get('near_clear') if num(safety.get('near_clear'), 14, 24) else 18
    for name, s in scenarios.items():
        need(s.get('envelope') in ('hold', 'morning', 'in', 'out', 'event'), name + ': unknown envelope')
        for key in ('density', 'ground', 'haze', 'gust'):
            need(num(s.get(key), 0, 1), name + ': ' + key + ' must be 0..1')
        need(num(s.get('start'), near, 500) and num(s.get('finish'), 50, 1200)
             and s.get('finish', 0) >= s.get('start', 0)+30, name + ': fog range must preserve the clear near-field')
        need(num(s.get('height'), .1, 30) and num(s.get('falloff'), .001, 1), name + ': height/falloff')
    for tid, profile in data['profiles'].items():
        cfg = profile.get('atmosphere', {})
        need(isinstance(cfg.get('color'), list) and len(cfg['color']) == 3 and all(num(c, 0, 1) for c in cfg['color']), tid + ': fog colour')
        wind = cfg.get('wind', [])
        need(len(wind) == 2 and all(num(c, 0, 8) for c in wind) and wind[0] <= wind[1], tid + ': wind range')
        families = {'dry', 'snow' if profile['ladder'] == 'snow' else 'rain'}
        need(set(cfg.get('scenarios', {})) == families, tid + ': atmosphere families must match precipitation')
        for family, weights in cfg.get('scenarios', {}).items():
            need(bool(weights) and all(name in scenarios and num(v, 0, 1) for name, v in weights.items()) and abs(sum(weights.values())-1) < 1e-6, tid + ': scenario weights')
            need(weights.get('no_fog', 0) >= .25, tid + ': clear races must remain common')
            need(not any(v > 0 and (name.startswith('rain_') and family != 'rain' or name.startswith('snow_') and family != 'snow') for name, v in weights.items()), tid + ': incompatible precipitation combination')
        zones = cfg.get('zones', [])
        need(len(zones) <= 4, tid + ': at most four local banks')
        track = tracks.get(tid)
        for zone in zones:
            valid = track and type(zone.get('node')) is int and 1 <= zone['node'] <= len(track['points'])
            need(valid, tid + ': unknown fog node')
            bounded = all(num(zone.get(k), *bounds) for k, bounds in {'radius': (8, 40), 'height': (.5, 5), 'drift': (0, 4), 'lateral': (-40, 40)}.items())
            need(bounded, tid + ': bounded soft-bank dimensions')
            if valid and bounded:
                x, z = centre(track, zone)
                clearance = zone['radius'] + zone['drift'] + 18
                need(all(math.hypot(x-p['x'], z-p['z']) > clearance for p in critical_points(track)), tid + ': bank overlaps a jump, hazard, route or grid safety area at node ' + str(zone['node']))
    return errors
