"""Schema and fairness checks for the expanded circuit (respawns, gimmicks, jump, chunks, budgets)."""
import math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))


HAZARD_KINDS = (None, 'piston', 'gate', 'doom', 'press', 'swing', 'burst', 'grate', 'sweep')
BURST_CUES = (None, 'steam', 'arc', 'flame')
ROUTE_KINDS = ('bridge', 'corridor', 'drop')
PAD_KINDS = (None, 'boost', 'fire')
MAX_GRADE = .12


def smooth(f):
    return f * f * (3 - 2 * f)


def hazard_phase(h, t):
    """Python twin of gimmicks.piston (extension 0..1 of the reach) for fairness sampling."""
    creep = h.get('creep', 0) / h['reach']
    idle = h['period'] - h['telegraph'] - h['strike'] - h['extended'] - h['retract']
    u = (t - h.get('offset', 0)) % h['period']
    if u < idle:
        return 0.0
    u -= idle
    if u < h['telegraph']:
        return creep * (u / h['telegraph'])
    u -= h['telegraph']
    if u < h['strike']:
        return creep + (1 - creep) * smooth(u / h['strike'])
    u -= h['strike']
    if u < h['extended']:
        return 1.0
    u -= h['extended']
    return smooth(1 - u / h['retract'])


def hazard_stage(h, t):
    """Python twin of gimmicks.stage: (stage name, progress 0..1)."""
    u = (t - h.get('offset', 0)) % h['period']
    idle = h['period'] - h['telegraph'] - h['strike'] - h['extended'] - h['retract']
    if u < idle:
        return 'idle', u / idle
    u -= idle
    for name in ('telegraph', 'strike', 'extended'):
        if u < h[name]:
            return name, u / h[name]
        u -= h[name]
    return 'retract', min(1.0, u / h['retract'])


def sweep_angle(h, t):
    """Python twin of gimmicks.sweep_angle (Sprint 6 I01-T11): the truss's angle from its parked line along the barrier."""
    stage, u = hazard_stage(h, t)
    creep = h.get('creep', 0)
    if stage == 'idle':
        return 0.0
    if stage == 'telegraph':
        return creep * smooth(u)
    if stage == 'strike':
        return creep + (h['open'] - creep) * smooth(u)
    if stage == 'extended':
        return h['open']
    return h['open'] * smooth(1 - u)


def hazard_extent(h, t):
    if h.get('kind') == 'sweep':
        if hazard_stage(h, t)[0] in ('idle', 'telegraph'):
            return 0.0
        return h['hub_in'] + h['arm'] * math.sin(sweep_angle(h, t) + h.get('park', 0)) + max(h['radius'], h.get('head', 0))
    e = hazard_phase(h, t)
    if h.get('kind') in ('press', 'burst', 'grate'):
        return h['reach'] if e >= h.get('solid', .7) else 0.0
    return e * h['reach'] if e > h.get('creep', 0) / h['reach'] + .02 else 0.0


def swing_angle(h, t):
    """Python twin of gimmicks.swing_angle: a free pendulum, or a held hammer (a swing with a telegraph) that hangs cocked, winds up and makes one full swing."""
    if not h.get('telegraph'):
        return h['amplitude'] * math.sin((t - h.get('offset', 0)) / h['period'] * math.tau)
    idle = h['period'] - h['telegraph'] - h['strike'] - h['extended'] - h['retract']
    u = (t - h.get('offset', 0)) % h['period']
    if u < idle:
        return h['amplitude']
    u -= idle
    if u < h['telegraph']:
        return h['amplitude'] + h.get('windup', 0) * math.sin(u / h['telegraph'] * math.pi)
    u -= h['telegraph']
    return h['amplitude'] * math.cos(u / (h['strike'] + h['extended'] + h['retract']) * math.tau)


def swing_state(h, t):
    """Python twin of gimmicks.swing_state: (metres along the road from the pivot line, rim height above the road)."""
    angle = swing_angle(h, t)
    return h['arm'] * math.sin(angle), h['pivot'] - h['arm'] * math.cos(angle) - h['drop']


def check_swing(h, track, points, count, need):
    """A pendulum: swings for ever, so fairness is geometric: only the middle of the arc is low, a free lane remains, and every cycle has a window to pass."""
    name = h.get('id')
    keys = ('period', 'amplitude', 'arm', 'pivot', 'drop', 'radius', 'reach', 'length')
    need(all(isinstance(h.get(k), (int, float)) and h[k] > 0 for k in keys) and isinstance(h.get('lateral'), (int, float)), f'{name}: invalid swing data')
    if not all(isinstance(h.get(k), (int, float)) for k in keys):
        return
    need(h['period'] >= 2.4, f'{name}: a pendulum needs a period of at least 2.4 s (a kart must be able to read it)')
    need(math.radians(20) <= h['amplitude'] <= math.radians(60), f'{name}: swing amplitude outside 20-60 degrees')
    clear = h.get('clear', 1.4)
    low = sum(1 for k in range(400) if swing_state(h, h['period'] * k / 400)[1] < clear) / 400
    need(.1 <= low <= .5, f'{name}: the bell hangs low {low * 100:.0f} % of the time (design range 10-50 %)')
    if h.get('telegraph'):
        # a held hammer: the press cycle's timing rules, the hammer is high while it is cocked and winds up, and its swing reaches the karts
        parts = ('telegraph', 'strike', 'extended', 'retract')
        need(all(isinstance(h.get(k), (int, float)) and h[k] > 0 for k in parts), f'{name}: invalid held swing timing')
        if not all(isinstance(h.get(k), (int, float)) and h[k] > 0 for k in parts):
            return
        need(sum(h[k] for k in parts) < h['period'] - .5, f'{name}: a held swing needs >= 0.5 s idle time per cycle')
        need(h['telegraph'] >= 1.0, f'{name}: a held swing needs a telegraph of at least 1.0 s')
        need(0 <= h.get('windup', 0) <= .3, f'{name}: wind-up outside 0-0.3 rad')
        start = h.get('offset', 0) + h['period'] - sum(h[k] for k in parts)
        warn = next((k / 200 for k in range(int(h['period'] * 200)) if swing_state(h, start + k / 200)[1] < clear), None)
        need(warn is not None and warn >= 1.0, f'{name}: a held swing must stay above the karts for at least 1 s after its lamp lights')
    else:
        need(swing_state(h, h.get('offset', 0))[1] < clear, f'{name}: the lowest point of the arc must be below the kart clearance ({clear} m) or the bell is decoration')
    # the longest span the bell stays above the kart clearance must let a kart through: arc length of the low zone plus kart and bell, at 18 m/s
    ts = [h['period'] * k / 800 for k in range(800)]
    run = best = 0
    for t in ts + ts:
        run = run + 1 if swing_state(h, t)[1] >= clear else 0
        best = max(best, run)
    window = best * h['period'] / 800
    zone = 2 * h['arm'] * math.sin(math.acos(max(-1, min(1, (h['pivot'] - h['drop'] - clear) / h['arm'])))) + 2 * h['radius'] + 1.7
    need(window >= .55 and zone / 18 <= window + .6, f'{name}: safe window {window:.2f} s is too short for a {zone:.1f} m danger zone')
    if 1 <= h.get('node', 0) <= count:
        p = points[h['node'] - 1]
        width = p.get('width', track['width'])
        wall = width / 2 + p.get('shoulder', track['shoulder']) - .25
        inner = wall - (abs(h['lateral']) - h['radius'])               # metres from the wall to the inner edge of the bell's lane
        need(abs(h['reach'] - inner) < .6, f'{name}: reach {h["reach"]} does not match the bell lane (inner edge {inner:.1f} m from the wall)')
        free = width - max(0, h['reach'] - (wall - width / 2)) - 0
        need(free >= 4.4, f'{name}: the bell lane leaves only {free:.1f} m free (need >= 4.4 m)')
        need(h['lateral'] * h['side'] > 0 and abs(h['lateral']) + h['radius'] <= wall, f'{name}: the bell must hang over its own side of the road, inside the wall')


def check_sweep(h, track, points, count, need):
    """A scaffold sweep (Sprint 6 I01-T11): a truss on a hub in the shoulder that turns out across one side lane on the press cycle. Fair when it warns like a press, parks on the
    shoulder (off the asphalt, with room for a kart between it and the wall), stays off the asphalt while it warns, never takes more than the side lane, and `reach`/`length`
    describe the arc it really sweeps (the AI and the painted footprint use them). A hammer sweeper (T04-T11) has a `head`, wider than its handle, and may `park` along the curve of a bend, and may lie `ahead` of its hub (down the road): the
    distances are taken from the bent line of the road, not from the straight line of the node's segment."""
    name = h.get('id')
    parts = ('telegraph', 'strike', 'extended', 'retract')
    keys = parts + ('period', 'open', 'arm', 'radius', 'hub', 'hub_in', 'reach', 'length', 'top')
    number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    valid = all(number(h.get(k)) and h[k] > 0 for k in keys) and all(number(h.get(k)) for k in ('lateral', 'along')) and all(number(h.get(k, 0)) for k in ('head', 'park', 'creep'))
    need(valid, f'{name}: invalid sweep data')
    if not valid:
        return
    head, park = max(h['radius'], h.get('head', 0)), h.get('park', 0)
    need(sum(h[k] for k in parts) < h['period'] - .5, f'{name}: a sweep needs >= 0.5 s idle time per cycle')
    need(h['telegraph'] >= 1.0, f'{name}: a sweep needs a telegraph of at least 1.0 s')
    need(math.radians(30) <= h['open'] <= math.radians(100) and h['open'] + park <= math.radians(90), f'{name}: sweep angle outside 30-90 degrees')
    need(0 <= h.get('creep', 0) <= .15, f'{name}: sweep creep outside 0-0.15 rad (the warning must not reach the asphalt)')
    need(abs(park) <= .2, f'{name}: park outside 0.2 rad (the parked line follows the curve of the wall, no more)')
    need(h['strike'] >= .4, f'{name}: a sweep needs at least 0.4 s to swing out (a kart beside it must be pushed, not knocked)')
    need(h['top'] <= 1.5, f'{name}: a sweep truss higher than 1.5 m is decoration')
    live = sum(1 for k in range(int(h['period'] * 50)) if hazard_extent(h, k / 50 + h.get('offset', 0)) > 0) / 50
    need(live <= .5 * h['period'], f'{name}: a sweep is out {live:.2f} s of a {h["period"]:.2f} s cycle (at most half)')
    if 1 <= h.get('node', 0) <= count:
        p, q = points[h['node'] - 1], points[h['node'] % count]
        width, shoulder = p.get('width', track['width']), p.get('shoulder', track['shoulder'])
        wall = width / 2 + shoulder - .25
        road = shoulder - .25                                            # metres from the wall face to the edge of the asphalt
        need(h['lateral'] * h['side'] > 0 and abs(abs(h['lateral']) - (wall - h['hub_in'])) < .05, f'{name}: the hub must stand hub_in from its own wall')
        yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])

        def from_wall(angle, out):
            """Metres from the wall face to the point `out` metres along the truss turned by `angle`: the wall and the edge of the road keep their distance to the bent middle line."""
            along, lateral = h['along'] + (1 if h.get('ahead') else -1) * math.cos(angle) * out, h['lateral'] - h['side'] * math.sin(angle) * out
            x, z = p['x'] + math.sin(yaw) * along + math.cos(yaw) * lateral, p['z'] + math.cos(yaw) * along - math.sin(yaw) * lateral
            best = math.inf
            for k in range(h['node'] - 4, h['node'] + 4):
                a, b = points[(k - 1) % count], points[k % count]
                dx, dz = b['x'] - a['x'], b['z'] - a['z']
                u = max(0.0, min(1.0, ((x - a['x']) * dx + (z - a['z']) * dz) / max(1e-9, dx * dx + dz * dz)))
                best = min(best, math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u))
            return wall - best
        parked = [(from_wall(park, 0), max(h['hub'], h['radius']))] + [(from_wall(park, h['arm'] * k / 8), h['radius']) for k in range(1, 8)] + [(from_wall(park, h['arm']), head)]
        need(all(d + r <= road + .05 for d, r in parked), f'{name}: the hub and the parked truss must stay on the shoulder')
        need(all(d - r >= 2 * .85 + .2 for d, r in parked), f'{name}: a kart must fit between the parked truss and the wall')
        need(from_wall(park + h.get('creep', 0), h['arm']) + head <= road + .05, f'{name}: the creeping truss reaches the asphalt during the warning')
        reach = h['hub_in'] + h['arm'] * math.sin(h['open'] + park) + head
        need(abs(h['reach'] - reach) < .05, f'{name}: reach {h["reach"]} does not match the swept arc ({reach:.2f} m from the wall)')
        tip = h['along'] * (-1 if h.get('ahead') else 1)                 # how far the hub stands from the node on its own side of the arc
        need(h['length'] / 2 + .05 >= max(h['arm'] + head - tip, tip + h['hub']), f'{name}: length {h["length"]} does not cover the swept arc around the node')
        free = width - max(0, h['reach'] - road)
        need(free >= 4.4, f'{name}: the swept lane leaves only {free:.1f} m free (need >= 4.4 m)')


def check_wind(h, track, need):
    """A crosswind (a grate with cue `wind`, Sprint 6 T04-T06) carries a kart sideways and touches nothing else. It may only stand on the deck of a shortcut, in its own frame and clear of the main road:
    the road beside it is the free lane, so whoever takes the wind has chosen it."""
    name = h.get('id')
    numbers = ('x', 'y', 'z', 'yaw', 'width', 'length', 'carry', 'reach')
    if not all(isinstance(h.get(k), (int, float)) and not isinstance(h.get(k), bool) and math.isfinite(h[k]) for k in numbers):
        need(False, f'{name}: a wind needs its own frame (x, y, z, yaw, width, length) and a carry')
        return
    need(all(h.get(k) is None for k in ('grip', 'traction', 'steer', 'speed', 'lat', 'charge')), f'{name}: a wind only carries the kart: grip, traction, steering, speed and drift stay the driver\'s')
    need(1 <= h['carry'] <= 6, f'{name}: wind carry must be 1-6 m/s (a kart must be able to steer against it)')
    route = next((r for r in track.get('shortcuts', []) if r['id'] == h.get('route')), None)
    need(route is not None, f'{name}: a wind stands on the deck of a shortcut (`route`)')
    if route is None:
        return
    need(h['width'] == h['reach'] and h['width'] <= route['width'] + .01, f'{name}: the wind is as wide as the deck at most (width = reach)')
    fx, fz = math.sin(h['yaw']), math.cos(h['yaw'])
    for along in (-h['length'] / 2, 0, h['length'] / 2):
        x, z, y = h['x'] + fx * along, h['z'] + fz * along, h['y']
        off, deck, air = min(route_distance(route, x, z))
        need(off <= .8 and not air, f'{name}: the wind field leaves the deck of {route["id"]}')
        need(abs(deck - y) <= 1.2, f'{name}: the wind field is not at the height of the deck')
        for side in (-1, 1):
            need(road_distance(track, x + fz * side * h['width'] / 2, z - fx * side * h['width'] / 2) >= 1.5, f'{name}: the wind reaches the main road')
    need(all(r.get('route') != route['id'] or math.hypot(route['points'][r['point']]['x'] - h['x'], route['points'][r['point']]['z'] - h['z']) >= (r['length'] + h['length']) / 2 + 10 for r in track.get('ramps', [])),
         f'{name}: the wind ends at least 10 m before the ramp of its route (with 4 m a kart that steered against the gust took off sideways and missed the landing, Sprint 6 T04-T12)')


def check_icewind(h, track, need):
    """A gust over one half of an open bridge (a grate with cue `icewind`, the Ice Bridge Winds of Frostfire Run, Sprint 6 F05-T10). It pushes toward the open edge and the blown ice takes some grip, so four things keep it fair: the
    windward half of the deck is never in it (3.5 m and more for a kart 1.7 m wide), it leaves the driver what he needs to come back (steering, top speed, side force), it ends 10 m before the deck turns or jumps, and it never
    reaches the main road, which is the free way for whoever does not want the bridge."""
    name = h.get('id')
    numbers = ('x', 'y', 'z', 'yaw', 'width', 'length', 'carry', 'reach')
    if not all(isinstance(h.get(k), (int, float)) and not isinstance(h.get(k), bool) and math.isfinite(h[k]) for k in numbers):
        need(False, f'{name}: a gust needs its own frame (x, y, z, yaw, width, length) and a carry')
        return
    need(all(h.get(k) is None for k in ('steer', 'speed', 'lat', 'charge')), f'{name}: a gust leaves the steering, the top speed, the side force and the drift to the driver')
    need(1 <= h['carry'] <= 6, f'{name}: gust carry must be 1-6 m/s (a kart must be able to steer against it)')
    need(isinstance(h.get('grip'), (int, float)) and h['grip'] >= .6 and isinstance(h.get('traction'), (int, float)) and h['traction'] >= .7, f'{name}: grip from .6 and traction from .7: on less a kart cannot steer against the push')
    route = next((r for r in track.get('shortcuts', []) if r['id'] == h.get('route')), None)
    need(route is not None and route.get('kind') == 'bridge', f'{name}: a gust stands on the deck of a bridge (`route`)')
    if route is None:
        return
    need(h['width'] == h['reach'], f'{name}: a gust is as wide as it reaches (width = reach)')
    fx, fz = math.sin(h['yaw']), math.cos(h['yaw'])
    for along in (-h['length'] / 2, 0, h['length'] / 2):
        x, z = h['x'] + fx * along, h['z'] + fz * along
        off, deck, air = min(route_distance(route, x, z))
        need(not air and abs(deck - h['y']) <= 1.4, f'{name}: the gust is not on the deck of {route["id"]}')
        need(route['width'] / 2 + off - h['width'] / 2 >= 4.0, f'{name}: beside the gust {route["id"]} leaves less than 4 m of its deck calm')
        far = min(route_distance(route, x + fz * -h['side'] * .5, z - fx * -h['side'] * .5))[0]
        need(far > off, f'{name}: the gust lies on the lee half (it carries away from the calm one)')
        for side in (-1, 1):
            need(road_distance(track, x + fz * side * h['width'] / 2, z - fx * side * h['width'] / 2) >= 1.5, f'{name}: the gust reaches the main road')
    points = route['points']
    for a, b, c in zip(points, points[1:], points[2:]):
        turn = abs((math.atan2(c['x'] - b['x'], c['z'] - b['z']) - math.atan2(b['x'] - a['x'], b['z'] - a['z']) + math.pi) % (2 * math.pi) - math.pi)
        ahead = (b['x'] - h['x']) * fx + (b['z'] - h['z']) * fz - h['length'] / 2
        need(turn < math.radians(12) or not -h['length'] < ahead < 10, f'{name}: the deck turns {math.degrees(turn):.0f} degrees {ahead:.1f} m behind the gust (need >= 10 m to come back)')
    need(all(r.get('route') != route['id'] for r in track.get('ramps', [])), f'{name}: no gust on a bridge with a ramp')


def check_thermal(h, track, need):
    """A field of a heat wave (Frostfire Run, Sprint 6 F05-T09). It covers one half of the road from 1 m beside the middle to the barrier, so three things keep it fair: the middle is never hot, the field across the road on
    the same node is never hot at the same time, and its wave reaches the next row of the same half later, not earlier (the driver sees it run away from him, never toward him)."""
    name, node = h.get('id'), track['points'][h['node'] - 1]
    wall = node.get('width', track['width']) / 2 + node.get('shoulder', track['shoulder']) - .25
    need(wall - h['reach'] >= 1.0, f'{name}: a heat wave leaves at least 1 m on each side of the middle of the road free')
    wave = [o for o in track['timed_hazards'] if o.get('cue') == 'thermal']
    clock = [t / 50 for t in range(int(h['period'] * 50))]
    for o in wave:
        if o['node'] == h['node'] and o.get('side') == -h['side']:
            need(not any(hazard_extent(h, t) > 0 and hazard_extent(o, t) > 0 for t in clock), f"{name}: never hot together with {o['id']} across the road")
        if o['node'] > h['node'] and o.get('side') == h['side']:
            lag = (o.get('offset', 0) - h.get('offset', 0)) % h['period']
            need(0 < lag < h['period'] / 2, f"{name}: the wave runs down the road, {o['id']} follows it")
    need(any(o['node'] == h['node'] and o.get('side') == -h['side'] for o in wave), f'{name}: a heat wave has a field on each half of the road')


def check_icefall(h, track, need):
    """An icefall (a grate with cue `icefall`, Frostfire Run, Sprint 6 F05-T11) is the only grate that hits: it is brittle, the first kart smashes it and loses speed once. It takes no grip and pushes nobody. Its practice zone
    (`verge`) never reaches the asphalt: whoever stays on the road meets the signals there and never the ice."""
    name, node = h.get('id'), track['points'][h['node'] - 1]
    need(h.get('brittle') is True and h.get('push') is None and h.get('carry') is None, f'{name}: an icefall is brittle: smashed by the first kart, no push, no carry')
    need(isinstance(h.get('penalty'), (int, float)) and .3 <= h['penalty'] <= .8, f'{name}: an icefall leaves a kart .3-.8 of its speed (a cost, never a stop)')
    need(all(h.get(k) is None for k in ('grip', 'traction', 'steer', 'lat', 'speed', 'charge')), f'{name}: an icefall changes no surface')
    if h.get('verge'):
        need(h['reach'] + .43 <= node.get('shoulder', track['shoulder']) - .25 + .01, f'{name}: a practice zone stays on the shoulder')          # .43: half a kart radius, the margin of gimmicks.on_floor


def check_heat(h, track, need):
    """A heat field (a grate with cue `heat`, Sprint 6 F05-T06) stands on a walled shortcut in its own frame, covers one side of the lane from the wall on and leaves the other side free: its price is high (`speed` down to
    .5), so there must always be a way past it, 3 m and more for a kart 1.7 m wide. It never reaches the main road."""
    name = h.get('id')
    numbers = ('x', 'y', 'z', 'yaw', 'width', 'length', 'reach')
    if not all(isinstance(h.get(k), (int, float)) and not isinstance(h.get(k), bool) and math.isfinite(h[k]) for k in numbers):
        need(False, f'{name}: a heat field needs its own frame (x, y, z, yaw, width, length)')
        return
    need(h.get('carry') is None, f'{name}: a heat field carries nobody')
    route = next((r for r in track.get('shortcuts', []) if r['id'] == h.get('route')), None)
    need(route is not None, f'{name}: a heat field stands on a shortcut (`route`)')
    if route is None:
        return
    fx, fz = math.sin(h['yaw']), math.cos(h['yaw'])
    need(h['width'] == h['reach'], f'{name}: a heat field is as wide as it reaches (width = reach)')
    for along in (-h['length'] / 2, 0, h['length'] / 2):
        x, z = h['x'] + fx * along, h['z'] + fz * along
        off, deck, air = min(route_distance(route, x, z))
        need(not air and route['width'] / 2 + off - h['width'] / 2 >= 3.0, f'{name}: beside the heat field {route["id"]} leaves less than 3 m of its lane free')
        need(route['width'] / 2 - off - h['width'] / 2 <= .85, f'{name}: between the heat field and the wall of {route["id"]} there is room to slip past on the wrong side')
        need(abs(deck - h['y']) <= .5, f'{name}: the heat field is not at the height of the lane')
        for side in (-1, 1):
            need(road_distance(track, x + fz * side * h['width'] / 2, z - fx * side * h['width'] / 2) >= 1.5, f'{name}: the heat field reaches the main road')


CINDER_FREE = 12.0           # metres of road beside a drift that stay clear, always: the line through the bend, a kart beside it and one more
CINDER_LANDING = 50.0        # metres between the end of a jump and the first drift: a kart that lands at 34 m/s has 1.5 s on its wheels before it


def check_cinder(h, track, need):
    """A Cinder Drift (Sprint 6 F05-T12, Frostfire Run): hot ash on the outside of a bend. It takes side grip only (no speed, no traction, no steering), it pays a drift, the warning stays on the shoulder and the racing line stays free;
    nobody can land in it from a jump."""
    name, points = h['id'], track['points']
    count = len(points)
    if not 1 <= h['node'] <= count:
        return
    p, q, r = points[(h['node'] - 4) % count], points[h['node'] - 1], points[(h['node'] + 2) % count]
    turn = math.remainder(math.atan2(r['x'] - q['x'], r['z'] - q['z']) - math.atan2(q['x'] - p['x'], q['z'] - p['z']), math.tau)
    need(abs(turn) >= .1 and (turn > 0) == (h['side'] < 0), f'{name}: a cinder drift lies on the outside of a bend')
    need(h.get('traction', 1) == 1 and h.get('speed', 1) == 1 and h.get('steer', 1) == 1, f'{name}: a cinder drift takes side grip only: traction, speed and steer 1')
    need(h.get('lat') is not None and h.get('charge', 1) > 1, f'{name}: a cinder drift needs a lateral limit (a kart runs wide) and pays a drift (charge above 1)')
    width = q.get('width', track['width'])
    verge = q.get('shoulder', track['shoulder']) - .25
    need(h.get('creep', 0) <= verge - .85, f'{name}: the warning creeps onto the road')
    need(width - (h['reach'] - verge) >= CINDER_FREE, f'{name}: a cinder drift leaves less than {CINDER_FREE:g} m of the road clear')
    for jump in [r_ for r_ in track.get('shortcuts', []) if any(p_.get('air') for p_ in r_['points'])]:
        x, z = jump['points'][-1]['x'], jump['points'][-1]['z']
        behind = (h['node'] - jump['exit_node']) % count
        need(behind > count // 2 or math.hypot(q['x'] - x, q['z'] - z) - h['length'] / 2 >= CINDER_LANDING, f'{name}: a cinder drift lies in the landing of {jump["id"]}')


def route_distance(route, x, z):
    """[(distance, deck height, airborne)] of a point to every segment of a route."""
    for a, b in zip(route['points'], route['points'][1:]):
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
        yield math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u), a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u, bool(a.get('air'))


def road_distance(track, x, z):
    """Metres from a point to the edge of the asphalt of the main road."""
    best = math.inf
    for p, q in zip(track['points'], track['points'][1:] + track['points'][:1]):
        dx, dz = q['x'] - p['x'], q['z'] - p['z']
        u = max(0, min(1, ((x - p['x']) * dx + (z - p['z']) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(x - p['x'] - dx * u, z - p['z'] - dz * u) - p.get('width', track['width']) / 2)
    return best


def lap_length(points):
    return sum(math.hypot(points[(i + 1) % len(points)]['x'] - p['x'], points[(i + 1) % len(points)]['z'] - p['z'])
               for i, p in enumerate(points))


def check(track, collider_count=None):
    errors = []
    def need(ok, message):
        if not ok: errors.append(message)
    points, gates = track.get('points', []), track.get('checkpoints', [])
    count = len(points)
    if not count:
        return ['no racing line']
    need(900 <= lap_length(points) <= 2600 if points else False, 'lap length outside the 900-2600 m design range')
    # Respawns: ascending nodes, one at every gate, always inside their validated gate interval.
    spawns = track.get('respawns', [])
    nodes = [r.get('node', 0) for r in spawns]
    need(bool(spawns) and nodes == sorted(set(nodes)), 'respawns must be unique and ascending')
    need(all(isinstance(n, int) and 1 <= n <= count for n in nodes), 'invalid respawn node')
    need(all(g['node'] in nodes for g in gates), 'every gate needs a respawn point at its node')
    for i, g in enumerate(gates):
        nxt = gates[(i + 1) % len(gates)]['node']
        span = (nxt - g['node']) % count
        need(any(0 <= (n - g['node']) % count < span or n == g['node'] for n in nodes), f'no respawn in gate interval {g.get("id")}')
        inside = [n for n in nodes if 0 < (n - g['node']) % count < span]
        if span > 14:
            need(bool(inside), f'gate interval {g.get("id")} is long with no mid respawn')
    # Pistons: periodic, telegraphed, a free lane remains.
    ids = set()
    for h in track.get('timed_hazards', []):
        name = h.get('id'); need(bool(name) and name not in ids, 'duplicate/missing hazard id'); ids.add(name)
        need(isinstance(h.get('node'), int) and 1 <= h.get('node', 0) <= count and h.get('side') in (-1, 1), f'{name}: invalid hazard node/side')
        need(h.get('penalty') is None or (isinstance(h['penalty'], (int, float)) and .3 <= h['penalty'] <= 1), f'{name}: invalid hit penalty (a speed factor of .3-1)')
        if h.get('kind') == 'swing':
            check_swing(h, track, points, count, need)
            continue
        if h.get('kind') == 'sweep':
            check_sweep(h, track, points, count, need)
            need(h.get('penalty') is not None, f'{name}: a sweep is solid and needs a hit penalty')
        parts = ('telegraph', 'strike', 'extended', 'retract')
        need(all(isinstance(h.get(k), (int, float)) and h[k] > 0 for k in parts + ('period', 'reach', 'length')), f'{name}: invalid hazard timing')
        if all(isinstance(h.get(k), (int, float)) for k in parts + ('period',)):
            need(sum(h[k] for k in parts) < h['period'] - .5, f'{name}: hazard needs >= 0.5 s idle time per cycle')
            need(h['telegraph'] >= .6, f'{name}: hazard needs a telegraph of at least 0.6 s')
        need(h.get('kind') in HAZARD_KINDS, f'{name}: unknown hazard kind')
        need(isinstance(h.get('solid', .7), (int, float)) and .5 <= h.get('solid', .7) <= .98, f'{name}: invalid press solid threshold')
        if h.get('kind') == 'burst':
            # a burst is not solid, so its fairness is about time: a long telegraph, a short live window, a real pause, a cost that is a speed loss and never a stop
            need(h.get('cue') in BURST_CUES, f'{name}: unknown burst cue')
            need(isinstance(h.get('penalty'), (int, float)) and isinstance(h.get('push', 0), (int, float)) and 0 <= h.get('push', 0) <= 6, f'{name}: a burst needs a penalty and a push of 0-6 m/s')
            if all(isinstance(h.get(k), (int, float)) for k in parts + ('period', 'reach')) and h['reach'] > 0 and h['strike'] > 0 and h['retract'] > 0:
                live = [t / 50 for t in range(int(h['period'] * 50)) if hazard_extent(h, t / 50 + h.get('offset', 0)) > 0]
                need(.6 <= len(live) / 50 <= 2.0, f'{name}: a burst is live {len(live) / 50:.2f} s per cycle (design range 0.6-2.0 s)')
                need(h['telegraph'] >= 1.0, f'{name}: a burst needs a telegraph of at least 1.0 s (a kart at 25 m/s reads a lamp 25 m ahead)')
                need(h['period'] - len(live) / 50 - h['telegraph'] >= 1.2, f'{name}: a burst needs at least 1.2 s of quiet per cycle')
        if h.get('kind') == 'grate':
            # a hot grate (Sprint 6 I01-T10) is a surface, never a solid or a hit: its cost is a grip and traction loss while it is live (a forge grate's, I01-T12: a steering lock), so its fairness is the burst's timing
            # and multipliers that leave a kart drivable (no stop, no reset)
            icefall = h.get('cue') == 'icefall'
            need(icefall or h.get('penalty') is None and h.get('push') is None and not h.get('brittle'), f'{name}: a grate is a surface: no penalty, no push (only an icefall is smashed)')
            need(icefall or not h.get('verge'), f'{name}: only an icefall has a practice zone (`verge`)')
            need(h.get('cue') in (None, 'forge', 'gravel', 'rivets', 'fog', 'drips', 'wind', 'steam', 'heat', 'thermal', 'icewind', 'icefall', 'cinder'), f'{name}: unknown grate cue (cinder = hot ash that the wind lays over the outside of a bend, icefall = a falling mass of ice that the first kart smashes, icewind = a gust over one half of a bridge, heat = a hot field on a shortcut, none = a hot grate, forge = a forge grate, gravel = a gravel field, rivets = a field of deck seams, fog = a bank of stage fog, drips = wet flagstones, steam = the wet edge under a steam vent, wind = a crosswind on a shortcut, thermal = a field of a heat wave)')
            need((h.get('cue') in ('wind', 'heat', 'icewind')) == bool(h.get('route')), f'{name}: only a wind, a gust and a heat field stand on a route')
            if h.get('cue') == 'icewind':
                check_icewind(h, track, need)
            if h.get('cue') == 'heat':
                check_heat(h, track, need)
            if h.get('cue') == 'thermal':
                check_thermal(h, track, need)
            if h.get('cue') == 'cinder':
                check_cinder(h, track, need)
            if h.get('cue') == 'wind':
                check_wind(h, track, need)
            elif icefall:
                check_icefall(h, track, need)
            elif h.get('cue') == 'forge':
                # a forge grate (Sprint 6 I01-T12) shakes: a steering lock and a drag, no slide. Grip, traction and drift stay, the steering keeps enough to hold a line
                # (at .3 a kart at 25 m/s still turns 0.4 rad/s, the radius of a 60 m bend) and the bend must stay drivable without it, so no lateral limit either
                need(h.get('grip', 1) == 1 and h.get('traction', 1) == 1 and h.get('charge', 1) == 1 and h.get('lat') is None,
                     f'{name}: a forge grate only locks the steering and drags: grip, traction, charge 1 and no lateral limit')
                need(isinstance(h.get('steer'), (int, float)) and .3 <= h['steer'] <= .7, f'{name}: forge grate steer must be .3-.7 (a lock that still holds a line)')
            else:
                need(isinstance(h.get('grip'), (int, float)) and .5 <= h['grip'] < 1, f'{name}: grate grip must be .5-<1 (a kart on it must stay drivable)')
                least = .25 if h.get('cue') == 'heat' else .5        # a heat field lies on a shortcut nobody has to take and leaves half of its lane free (check_heat): it may cost more than a grate on the road, which everybody meets
                need(isinstance(h.get('traction'), (int, float)) and least <= h['traction'] <= 1, f'{name}: grate traction must be .5-1 (.25-1 for a heat field)')
                need(isinstance(h.get('steer', 1), (int, float)) and .8 <= h.get('steer', 1) <= 1.25, f'{name}: grate steer must be .8-1.25')
            need(h.get('lat') is None or (isinstance(h['lat'], (int, float)) and (3.5 if h.get('cue') == 'heat' else 5) <= h['lat'] <= 12), f'{name}: grate lateral limit must be 5-12 m/s^2 (a kart must still take the bend), 3.5-12 for a heat field')
            need(isinstance(h.get('speed', 1), (int, float)) and (.5 if h.get('cue') in ('heat', 'thermal') else .8) <= h.get('speed', 1) <= 1, f'{name}: grate speed (top speed scrub) must be .8-1 (a slush-like drag, never a stop), .5-1 for a heat field and a field of a heat wave, which leave half of the lane or the road free')
            if h.get('cue') == 'rivets':
                # deck seams (Sprint 6 R02-T12, Razorline Riot's finale) tax the DRIFT: grip, steering and the drift charge (.25-<1: a drift across them still builds a little mini-turbo), while the speed and the
                # traction stay the driver's (no drag, no lateral cap). The other grates only ever reward the charge.
                need(isinstance(h.get('charge'), (int, float)) and .25 <= h['charge'] < 1, f'{name}: a deck seam field cuts the drift charge to .25-<1 (a tax, never a lock)')
                need(h.get('speed', 1) == 1 and h.get('traction', 1) == 1 and h.get('lat') is None, f'{name}: deck seams never drag: speed, traction 1 and no lateral limit')
            else:
                need(isinstance(h.get('charge', 1), (int, float)) and 1 <= h.get('charge', 1) <= 2, f'{name}: grate drift charge must be 1-2 (a reward, never a loss)')
            if all(isinstance(h.get(k), (int, float)) for k in parts + ('period', 'reach')) and h['reach'] > 0 and h['strike'] > 0 and h['retract'] > 0:
                live = [t / 50 for t in range(int(h['period'] * 50)) if hazard_extent(h, t / 50 + h.get('offset', 0)) > 0]
                need(.6 <= len(live) / 50 <= 2.0, f'{name}: a grate is live {len(live) / 50:.2f} s per cycle (design range 0.6-2.0 s)')
                need(h['telegraph'] >= 1.0, f'{name}: a grate needs a telegraph of at least 1.0 s')
                need(h['period'] - len(live) / 50 - h['telegraph'] >= 1.2, f'{name}: a grate needs at least 1.2 s of quiet per cycle')
        if not h.get('route') and 1 <= h.get('node', 0) <= count and isinstance(h.get('reach'), (int, float)):
            p = points[h['node'] - 1]
            width = p.get('width', track['width'])
            wall = width / 2 + p.get('shoulder', track['shoulder']) - .25
            free = width - max(0, h['reach'] - (wall - width / 2))
            need(free >= 4.4, f'{name}: extended piston leaves only {free:.1f} m free (need >= 4.4 m)')
    # Opposite hazards in the same row may close together only while a free corridor remains.
    hazards = [h for h in track.get('timed_hazards', []) if not h.get('route') and all(isinstance(h.get(k), (int, float)) for k in ('period', 'reach', 'telegraph', 'strike', 'extended', 'retract')) and h['period'] > 0 and h['retract'] > 0 and h['telegraph'] > 0 and h['strike'] > 0]
    for i, a in enumerate(hazards):
        for b in hazards[i + 1:]:
            if abs(a['node'] - b['node']) > 1 or a.get('side') == b.get('side') or not 1 <= a['node'] <= count:
                continue
            p = points[a['node'] - 1]
            width = p.get('width', track['width'])
            gap = p.get('shoulder', track['shoulder']) - .25
            worst = min(width - max(0, hazard_extent(a, t / 20) - gap) - max(0, hazard_extent(b, t / 20) - gap) for t in range(0, 1200))
            need(worst >= 4.4, f'{a["id"]}/{b["id"]}: closing together leaves only {worst:.1f} m free (need >= 4.4 m)')
    for lane in track.get('pulse_lanes', []):
        name = lane.get('id'); need(bool(name) and name not in ids, 'duplicate/missing lane id'); ids.add(name)
        need(all(isinstance(lane.get(k), (int, float)) for k in ('period', 'phase', 'duty', 'strength', 'duration', 'width', 'length', 'offset')) and
             .2 <= lane.get('duty', 0) <= .8 and lane.get('period', 0) > 0, f'{name}: invalid pulse lane timing (duty must be .2-.8)')
    # Ramps and landing zones.
    ramp_ids = {r['id'] for r in track.get('ramps', [])}
    for r in track.get('ramps', []):
        need(all(isinstance(r.get(k), (int, float)) for k in ('length', 'width', 'height', 'impulse')), f'{r.get("id")}: invalid ramp')
        if 1 <= r.get('node', 0) <= count:
            half = points[r['node'] - 1].get('width', track['width']) / 2
            need(abs(r.get('offset', 0)) + r['width'] / 2 <= half + .01, f'{r["id"]}: ramp leaves the road')
    for z in track.get('landing_zones', []):
        need(z.get('ramp') in ramp_ids and z.get('start', 0) < z.get('finish', 0), f'{z.get("id")}: invalid landing zone')
        need(z.get('quality') in ('perfect', 'clean'), f'{z.get("id")}: unknown landing quality')
    check_elevation(track, need)
    check_deck_gaps(track, need)
    for pad in track.get('boost_pads', []):
        name = pad.get('id')
        need(pad.get('kind') in PAD_KINDS, f'{name}: unknown boost pad kind')
        if 'length' in pad:
            need(all(isinstance(pad.get(k), (int, float)) and pad[k] > 0 for k in ('length', 'width')), f'{name}: invalid rectangular pad')
            need('yaw' in pad or 'node' in pad, f'{name}: pad needs a node or an explicit frame')
        need(0 < pad.get('strength', 0) <= 14 and 0 < pad.get('duration', 0) <= 3, f'{name}: invalid pad strength/duration')
    for zone in track.get('grip_zones', []):
        name = zone.get('id'); need(bool(name) and name not in ids, 'duplicate/missing zone id'); ids.add(name)
        need(zone.get('kind') == 'frost', f'{name}: unknown grip zone kind')
        ok = all(isinstance(zone.get(k), int) for k in ('from', 'to')) and 1 <= zone.get('from', 0) <= zone.get('to', 0) <= count
        need(ok, f'{name}: invalid grip zone node span')
        need(isinstance(zone.get('width'), (int, float)) and 1 <= zone.get('width', 0), f'{name}: invalid grip zone width')
        need(.25 <= zone.get('grip', 0) <= 1 and .8 <= zone.get('steer', 0) <= 1.5 and 1 <= zone.get('charge', 1) <= 2, f'{name}: grip zone multipliers out of range')
        if ok:
            half = min(points[n - 1].get('width', track['width']) for n in range(zone['from'], zone['to'] + 1)) / 2
            need(abs(zone.get('offset', 0)) + zone['width'] / 2 <= half + .01, f'{name}: grip zone leaves the road')
    for belt in track.get('conveyors', []):
        name = belt.get('id'); need(bool(name) and name not in ids, 'duplicate/missing conveyor id'); ids.add(name)
        need(all(isinstance(belt.get(k), (int, float)) and belt[k] > 0 for k in ('length', 'width')) and 1 <= belt.get('push', 0) <= 20, f'{name}: invalid conveyor')
        need('yaw' in belt or 'node' in belt, f'{name}: conveyor needs a node or an explicit frame')
        if 'yaw' in belt and all(isinstance(belt.get(k), (int, float)) for k in ('x', 'z', 'length')):
            from track_geometry import main_distance
            near_route = any(point_to_segment_min(belt, r) <= r['width'] / 2 + .6 for r in track.get('shortcuts', []))
            need(near_route or main_distance(track, belt['x'], belt['z']) <= .5, f'{name}: conveyor is not on a road or route')
    # Routes: kind, reward key, openings, AI speeds.
    for route in track.get('shortcuts', []):
        name = route.get('id')
        need(route.get('kind') in ROUTE_KINDS, f'{name}: route kind must be bridge, corridor or drop')
        launched = any(r.get('route') == name for r in track.get('ramps', []))          # a bridge with a route ramp is a jump (Razorline's Catwalk Cut)
        need(route.get('kind') == 'drop' or launched or not any(p.get('air') for p in route.get('points', [])), f'{name}: only a drop route may have airborne legs (or a bridge with a route ramp)')
        if launched:
            need(any(p.get('air') for p in route.get('points', [])), f'{name}: a route ramp needs an airborne leg to fly over')
        if route.get('kind') == 'drop':
            need(any(p.get('air') for p in route['points']), f'{name}: drop route needs an airborne leg')
        penalty = route.get('wall_penalty')
        if penalty is not None:
            need(isinstance(penalty, dict) and 0 < penalty.get('min_severity', 0) <= 20 and .2 <= penalty.get('speed_factor', 0) < 1, f'{name}: invalid wall penalty')
            fast = penalty.get('fast')                            # a lower limit for a kart that rubs along the wall without having braked
            need(fast is None or isinstance(fast, dict) and 10 <= fast.get('speed', 0) <= 30 and 0 < fast.get('severity', 0) <= penalty['min_severity'], f'{name}: invalid wall penalty for a fast touch')
        need(isinstance(route.get('label', ''), str), f'{name}: invalid route label')
        entry_width = route.get('entry_width', route.get('width', 0))
        need(isinstance(entry_width, (int, float)) and route.get('width', 0) <= entry_width <= 14, f'{name}: invalid route entry width')
        need(isinstance(route.get('entry_u', .22), (int, float)) and .1 <= route.get('entry_u', .22) <= .95, f'{name}: invalid route entry position')
        need(all(isinstance(p.get('speed'), (int, float)) for p in route.get('points', [])), f'{name}: route points need AI speeds')
        ice = route.get('ice')                                    # an ice floor on the route (game/core/track/zones.lua M.ice)
        if ice is not None:
            taken = {z.get('id') for z in track.get('grip_zones', [])} | {q['ice'].get('id') for q in track['shortcuts'] if isinstance(q.get('ice'), dict) and q is not route}
            need(isinstance(ice, dict) and isinstance(ice.get('id'), str) and ice['id'] not in taken, f'{name}: the ice needs an id of its own')
            need(all(isinstance(ice.get(k), int) for k in ('from', 'to')) and 1 <= ice['from'] < ice['to'] <= len(route['points']), f'{name}: the ice lies between two points of the route')
            need(route.get('width', 0) <= ice.get('width', 0) <= route.get('width', 0) + .7, f'{name}: the ice covers the lane from wall to wall and nothing beside it')
            need(all(lo <= ice.get(k, 1) <= hi for k, lo, hi in (('grip', .25, 1), ('traction', .25, 1), ('steer', .8, 1.5), ('charge', 1, 2), ('lat', 6, 25))), f'{name}: ice values out of range')
        fall = route.get('fall_node')
        if fall is not None and not (route['node'] < fall < route['exit_node'] and any(route['node'] <= r['node'] <= fall for r in track.get('respawns', []))):
            errors.append(f"shortcut {route['id']}: fall_node {fall} must lie on the bypassed road with a respawn between the fork and it")
        confirm = route.get('confirm_gate')
        need(confirm is None or (isinstance(confirm, int) and not isinstance(confirm, bool) and 3 <= confirm < len(route.get('points', []))), f'{name}: invalid route entry confirmation gate')
        if route.get('kind') == 'corridor':
            flat = [track['points'][route['node'] - 1].get('y', 0), track['points'][route['exit_node'] - 1].get('y', 0)]
            need(all(abs(p.get('y', 0) - flat[0]) < .01 for p in route['points']) and abs(flat[0] - flat[1]) < .01, f'{name}: corridor must stay at ground level')
            need(len(route.get('openings', [])) >= 2, f'{name}: corridor needs an entry and an exit opening')
        for o in route.get('openings', []):
            need(o.get('side') in (-1, 1) and o.get('from', 0) <= o.get('to', -1), f'{name}: invalid wall opening')
    import pitlane
    pitlane.check(track, need)
    # Chunks cover every node exactly once.
    covered = []
    for c in track.get('chunks', []):
        if c.get('nodes'): covered.extend(range(c['nodes'][0], c['nodes'][1] + 1))
    if track.get('chunks'):
        need(sorted(covered) == list(range(1, count + 1)), 'visual chunks must cover the lap exactly once')
        need(len({c['id'] for c in track['chunks']}) == len(track['chunks']), 'duplicate chunk id')
    for zone in track.get('barrier_zones', []):                    # barrier variants by stretch (a track opts in with a `barrier-<style>` entry of its visual kit)
        span = zone.get('nodes')
        need(isinstance(span, list) and len(span) == 2 and 1 <= span[0] <= span[1] <= count, f'invalid barrier zone span {span}')
        need('barrier-' + str(zone.get('style')) in track.get('visual_kit', {}), f'barrier zone style {zone.get("style")} is not in the visual kit')
    need('corner_miter' not in track or isinstance(track['corner_miter'], bool), 'corner_miter must be a boolean')
    need('true_slope' not in track or isinstance(track['true_slope'], bool), 'true_slope must be a boolean')
    if collider_count is not None:
        need(collider_count <= 1400, f'{collider_count} colliders exceed the 1400 budget (engine cap 1536)')
    for zone in track.get('art_zones', []):
        need(bool(zone.get('name')), f'{zone.get("id")}: section needs a display name')
    return errors


def point_to_segment_min(belt, route):
    best = math.inf
    for a, b in zip(route['points'], route['points'][1:]):
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        u = max(0, min(1, ((belt['x'] - a['x']) * dx + (belt['z'] - a['z']) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(belt['x'] - a['x'] - dx * u, belt['z'] - a['z'] - dz * u))
    return best


def check_deck_gaps(track, need):
    """A deck gap (Sprint 6 I01-T07, track_geometry.deck_gap) must be a real pit that only a ramp leads across: its deck stands at least 3.2 m above the ground (a kart
    in the pit counts as off the road, query.surface, and the off-track watchdog recovers it), its ramp lies on the gap's side with the lip at the first node of the
    gap and covers the lane from `inner` to the road edge, the funnel ends before the gap, and the ramp's landing zones begin beyond the far end of the pit."""
    from track_geometry import deck_slabs
    points, count = track['points'], len(track['points'])
    ramps = {r['id']: r for r in track.get('ramps', [])}
    for g in track.get('deck_gaps', []):
        name = g.get('id')
        ok = all(isinstance(g.get(k), int) for k in ('from_node', 'to_node')) and 1 <= g['from_node'] < g['to_node'] <= count and g.get('side') in (-1, 1)
        need(ok, f'{name}: invalid deck gap nodes / side')
        if not ok:
            continue
        nodes = range(g['from_node'], g['to_node'] + 1)
        need(min(points[n - 1].get('y', 0) for n in nodes) - g.get('floor', 0) >= 3.2, f'{name}: the deck over a gap must stand at least 3.2 m above the floor of the pit (a kart in the pit is off the road)')
        need(all(0 < g.get('inner', 0) < points[n - 1].get('width', track['width']) / 2 - 2 for n in nodes), f'{name}: the safe bridge must end inside the road')
        r = ramps.get(g.get('ramp'))
        need(r is not None and r.get('node'), f'{name}: a deck gap needs its launch ramp')
        if not r or not r.get('node'):
            continue
        half = points[r['node'] - 1].get('width', track['width']) / 2
        inner_edge, outer_edge = g['side'] * r.get('offset', 0) - r['width'] / 2, g['side'] * r.get('offset', 0) + r['width'] / 2
        need(abs(inner_edge - g['inner']) <= .05 and outer_edge >= half - .05, f'{name}: the ramp must cover the lane from `inner` to the road edge (nothing passes beside it into the pit)')
        frame = points[r['node'] - 1]
        lip = math.hypot(points[g['from_node'] - 1]['x'] - frame['x'], points[g['from_node'] - 1]['z'] - frame['z'])
        need(abs(lip - r['length'] / 2) <= .5, f'{name}: the gap must begin at the lip of {r["id"]}')
        # the far edge of the pit in the lane of the ramp: where the deck slab of `to_node` begins (in a bend its edge runs across the lane at an angle)
        ahead, turn = points[r['node'] % count], next((piece for piece, group, *_ in deck_slabs(track) if group[0]['node'] == g['to_node']), None)
        need(turn is not None, f'{name}: no deck slab begins at the far edge of the gap')
        if turn is None:
            continue
        yaw = math.atan2(ahead['x'] - frame['x'], ahead['z'] - frame['z'])
        ex, ez = (turn[k] - (math.sin, math.cos)[k // 2](turn[6]) * turn[5] / 2 * math.cos(turn[7]) for k in (0, 2))
        dx, dz, tilt = ex - frame['x'], ez - frame['z'], turn[6] - yaw
        far = dx * math.sin(yaw) + dz * math.cos(yaw) - (r.get('offset', 0) - dx * math.cos(yaw) + dz * math.sin(yaw)) * math.tan(tilt)
        for z in track.get('landing_zones', []):
            if z.get('ramp') == r['id']:
                need(z.get('start', 0) >= far, f'{name}: landing zone {z.get("id")} begins inside the pit')
        f = g.get('funnel')
        need(f is None or (f.get('start', 0) < f.get('full', 0) <= g['from_node'] and f.get('full', 0) <= r['node']), f'{name}: the funnel must close before the ramp')


def check_elevation(track, need):
    """Main-road height rules: gentle grade, flat ramp/pad nodes, and no overlapping levels in plan view."""
    points = track['points']
    if not any('y' in p for p in points):
        return
    count = len(points)
    need(all(isinstance(p.get('y', 0), (int, float)) and math.isfinite(p.get('y', 0)) for p in points), 'invalid node height')
    grades = []
    for i, p in enumerate(points):
        q = points[(i + 1) % count]
        run = math.hypot(q['x'] - p['x'], q['z'] - p['z'])
        grades.append((q.get('y', 0) - p.get('y', 0)) / run if run else 0)
    need(max(abs(g) for g in grades) <= MAX_GRADE, f'road grade {max(abs(g) for g in grades) * 100:.1f}% exceeds {MAX_GRADE * 100:.0f}%')
    need(abs(points[0].get('y', 0)) < .01, 'finish line must sit at height 0')
    for r in track.get('ramps', []):
        if 1 <= r.get('node', 0) <= count and not r.get('route'):
            need(abs(grades[r['node'] - 1]) <= .03, f'{r["id"]}: ramps need a flat approach')
    for pad in track.get('boost_pads', []):
        if 1 <= pad.get('node', 0) <= count and 'yaw' not in pad:
            need(abs(grades[pad['node'] - 1]) <= .05, f'{pad["id"]}: boost pads need a near-flat road')
    # Plan-view separation: far-apart road stretches may not overlap unless a declared overpass (track.crossings) separates the
    # two levels by the deck clearance; the runtime matches karts to a level only inside those node ranges.
    from tracklayout import DECK_THICKNESS, OVERPASS_CLEARANCE
    crossings = track.get('crossings', [])
    for c in crossings:
        need(c.get('clearance', 0) >= OVERPASS_CLEARANCE, f'{c.get("id")}: overpass clearance below {OVERPASS_CLEARANCE} m')
        for key in ('upper', 'lower'):
            r = c.get(key, [])
            need(len(r) == 2 and 1 <= r[0] <= r[1] <= count, f'{c.get("id")}: invalid {key} node range')

    def separated(i, j):
        hi, lo = (i, j) if points[i].get('y', 0) >= points[j].get('y', 0) else (j, i)
        if points[hi].get('y', 0) - points[lo].get('y', 0) < OVERPASS_CLEARANCE + DECK_THICKNESS:
            return False
        return any(c['upper'][0] <= hi + 1 <= c['upper'][1] and c['lower'][0] <= lo + 1 <= c['lower'][1] for c in crossings)
    cumulative, run = [], 0.0
    for i in range(count):
        cumulative.append(run)
        run += math.hypot(points[(i + 1) % count]['x'] - points[i]['x'], points[(i + 1) % count]['z'] - points[i]['z'])
    lap = run
    worst = None
    for i in range(count):
        for j in range(i + 1, count):
            along = min(cumulative[j] - cumulative[i], lap - (cumulative[j] - cumulative[i]))
            if along < 60:
                continue
            gap = math.hypot(points[i]['x'] - points[j]['x'], points[i]['z'] - points[j]['z'])
            need_gap = sum(points[k].get('width', track['width']) / 2 + points[k].get('shoulder', track['shoulder']) for k in (i, j)) + 1
            if gap < need_gap and not separated(i, j) and (worst is None or gap - need_gap < worst[0]):
                worst = (gap - need_gap, i + 1, j + 1)
    need(worst is None, f'road levels overlap in plan view without a declared overpass near nodes {worst[1] if worst else 0} and {worst[2] if worst else 0}')


def layout_sync(track, paths):
    """The checked-in track must equal what its layout spec generates (tools/asset_import/tracks/<id>.py through tracklayout.py)."""
    import json
    import tracklayout
    built, life = tracklayout.assemble(paths.id)
    found = [] if json.loads(json.dumps(life)) == json.loads((ROOT / paths.life_json).read_text()) else [f'life.json is stale: run python3 tools/asset_import/layout.py --track {paths.id} --write, then ./tools/assets data']
    return found + [] if json.loads(json.dumps(built)) == track else found + [f'track.json is stale: run python3 tools/asset_import/layout.py --track {paths.id} --write, then ./tools/assets build --track {paths.id}']
