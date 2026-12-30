"""Validation of the weather content (game/content/foundation/weather.json): ladders, states, scenarios, track profiles, tuning.

The rules mirror the design brief: weather is data per track, never a hard-coded schedule; a profile may only use states of its
own ladder; a dry race is always possible and common; winter and rain tracks never mix their precipitation; the grip, AI and
timing blocks stay inside sane bounds. Called from foundation.py (so `./tools/validate` covers it).
"""
import json, math

GROUPS = ('dry', 'light', 'front', 'intense')       # the scenario groups a track's climate is tuned in (docs/weather.md section 3)


def track_json_path(root, track_id):
    import sys
    sys.path.insert(0, str(root / 'tools/asset_import'))
    import track_paths
    return track_paths.for_id(track_id).track_json


def validate(root, track_ids):
    errors = []
    data = json.loads((root / 'game/content/foundation/weather.json').read_text())

    def need(ok, message):
        if not ok:
            errors.append('weather: ' + message)

    def num(value, low=0.0, high=1e9):
        return type(value) in (int, float) and math.isfinite(value) and low <= value <= high

    def span(value, low=0.0, high=1.0):
        return isinstance(value, list) and len(value) == 2 and all(num(v, low, high) for v in value) and value[0] <= value[1]

    need(data.get('version') == 1, 'unknown weather data version')
    states, ladders, scenarios, profiles = data['states'], data['ladders'], data['scenarios'], data['profiles']
    kinds = {'dry', 'rain', 'snow'}
    for name, s in states.items():
        need(s.get('kind') in kinds and bool(s.get('label')), 'state %s needs a kind and a label' % name)
        for key in ('cloud', 'precip', 'darkness', 'haze', 'wet_cap', 'snow_cap'):
            need(num(s.get(key), 0, 1), 'state %s: %s must be 0..1' % (name, key))
        if s.get('kind') == 'dry':
            need(s.get('precip') == 0 and s.get('wet_cap') == 0 and s.get('snow_cap') == 0, 'dry state %s has no precipitation and no surface cap' % name)
        elif s.get('kind') == 'rain':
            need(s.get('precip', 0) > 0 and s.get('wet_cap', 0) > 0 and s.get('snow_cap') == 0, 'rain state %s needs rain and a wet cap, no snow' % name)
        elif s.get('kind') == 'snow':
            need(s.get('precip', 0) > 0 and s.get('snow_cap', 0) > 0 and s.get('wet_cap') == 0, 'snow state %s needs snow and a snow cap, no wet cap' % name)
    for ladder, rungs in ladders.items():
        need(len(rungs) >= 3 and len(set(rungs)) == len(rungs) and all(r in states for r in rungs), 'ladder %s lists unknown or repeated states' % ladder)
        family = {states[r]['kind'] for r in rungs if r in states} - {'dry'}
        need(len(family) == 1, 'ladder %s must carry exactly one kind of precipitation' % ladder)
        for a, b in zip(rungs, rungs[1:]):
            if a in states and b in states:
                # darkness is not monotone on purpose: falling snow brightens the sky, so a snow rung may be lighter than the cloud before it
                need(states[b]['precip'] >= states[a]['precip'] and states[b]['cloud'] >= states[a]['cloud'],
                     'ladder %s must get cloudier and wetter rung by rung (%s -> %s)' % (ladder, a, b))
        wet = [r for r in rungs if states[r]['kind'] != 'dry']
        need(len(wet) >= 2, 'ladder %s needs at least two precipitation rungs' % ladder)
    for name, s in scenarios.items():
        need(s.get('family') in kinds and s.get('pattern') in ('hold', 'wander', 'event') and bool(s.get('label')), 'scenario %s: family, pattern, label' % name)
        need(s.get('group') in GROUPS, 'scenario %s: group must be one of %s' % (name, ', '.join(GROUPS)))
        need((s.get('group') == 'dry') == (s.get('family') == 'dry'), 'scenario %s: only a dry scenario belongs to the dry group' % name)
        for key in ('start', 'peak', 'finish'):
            weights = s.get(key, {})
            need(all(k in states and num(w, 0, 100) for k, w in weights.items()), 'scenario %s: %s names an unknown state' % (name, key))
        need(bool(s.get('start')), 'scenario %s needs a start state' % name)
        if s.get('pattern') == 'event':
            for key in ('begin', 'length', 'rise', 'hold', 'cloud_lead', 'speed', 'intensity', 'wet_start'):
                need(span(s.get(key), 0, 3), 'scenario %s: %s must be a [low, high] range' % (name, key))
            need(num(s.get('persist'), 0, 1), 'scenario %s: persist is a probability' % name)
            need(num(s.get('first_drops', 1), 1, 4), 'scenario %s: first_drops is a dwell factor of the first wet rung (1..4)' % name)
            need(bool(s.get('finish')), 'scenario %s needs finish states' % name)
        if s.get('pattern') == 'wander':
            need(span(s.get('moves'), 1, 8) and span(s.get('first')) and span(s.get('spacing')) and span(s.get('speed'), 0, 3), 'scenario %s: wander ranges' % name)
    need('stable_clear' in scenarios, 'a dry, clear race must exist as a scenario')
    default = data['default_profile']
    need(default['scenarios'] == {'stable_clear': 1.0} and default['ladder'] in ladders, 'the default profile is a dry, clear race (tracks without a profile)')
    for track, profile in profiles.items():
        need(track in track_ids, 'profile for unknown track %s' % track)
        ladder = profile.get('ladder')
        need(ladder in ladders, 'profile %s: unknown ladder' % track)
        if ladder not in ladders:
            continue
        allowed = profile.get('allowed_weather', [])
        need(bool(allowed) and all(a in ladders[ladder] for a in allowed), 'profile %s allows a state outside its ladder' % track)
        need(any(states[a]['kind'] == 'dry' for a in allowed if a in states), 'profile %s allows no dry weather' % track)
        weights = profile.get('scenarios', {})
        total = sum(w for w in weights.values() if num(w, 0, 100))
        need(total > 0 and all(num(w, 0, 100) for w in weights.values()), 'profile %s: scenario weights' % track)
        need(weights.get('stable_clear', 0) > 0, 'profile %s must allow a fully clear race' % track)
        family = {states[r]['kind'] for r in ladders[ladder]} - {'dry'}
        dry = 0.0
        for name, w in weights.items():
            need(name in scenarios, 'profile %s: unknown scenario %s' % (track, name))
            if name not in scenarios:
                continue
            fam = scenarios[name]['family']
            need(fam == 'dry' or fam in family, 'profile %s: scenario %s needs %s but the ladder is %s' % (track, name, fam, ladder))
            if fam == 'dry':
                dry += w
        # Weather is a tuning value, never an obligation: a fully clear race stays possible and common, and a track whose draw is almost always dry has no use for a profile.
        need(total > 0 and dry / total >= 0.20, 'profile %s: dry scenarios must be at least 20%% of the draw (a clear race stays common)' % track)
        need(total > 0 and dry / total <= 0.70, 'profile %s: a track that is almost never wet has no use for a profile' % track)
        need(weights.get('stable_clear', 0) / max(total, 1e-9) >= 0.06, 'profile %s: a fully clear race must stay a real possibility' % track)
        targets = profile.get('targets', {})
        need(set(targets) == set(GROUPS) and all(num(v, 0, 1) for v in targets.values()) and abs(sum(targets.values()) - 1) < 1e-6, 'profile %s: targets must name every group and sum to 1' % track)
        shares = {g: 0.0 for g in GROUPS}
        for name, w in weights.items():
            if name in scenarios and scenarios[name].get('group') in shares:
                shares[scenarios[name]['group']] += w / max(total, 1e-9)
        for g in GROUPS:
            need(abs(shares[g] - targets.get(g, 0)) < 0.005, 'profile %s: group %s weighs %.3f but its target is %.3f' % (track, g, shares[g], targets.get(g, 0)))
    # puddles: planned places on the road of a rain track (tools/asset_import/puddle_plan.py); shelter: roofed boxes
    tracks = {}
    for track in profiles:
        try:
            tracks[track] = json.loads((root / track_json_path(root, track)).read_text())
        except (OSError, KeyError, ValueError):
            tracks[track] = None
    import puddle_plan                                  # tools/asset_import is on the path (track_json_path above)
    for track, items in data.get('puddles', {}).items():
        need(track in profiles and profiles[track]['ladder'] == 'rain', 'puddles for %s: only a rain track has puddles' % track)
        t = tracks.get(track)
        if not t:
            continue
        points = t['points']
        blocked = puddle_plan.blocked_nodes(t, len(points))
        need(8 <= len(items) <= 32, 'puddles for %s: %d is not a handful' % (track, len(items)))
        seen = []
        for i, p in enumerate(items):
            ok = type(p.get('node')) is int and 1 <= p['node'] <= len(points)
            need(ok, 'puddles for %s #%d: node out of range' % (track, i))
            if not ok:
                continue
            half = (points[p['node'] - 1].get('width') or t.get('width', 16)) / 2
            need(num(p.get('radius'), 1.2, 7) and num(p.get('aspect'), 1, 3) and num(p.get('thr'), 0.15, 0.95), 'puddles for %s #%d: radius, aspect or threshold out of range' % (track, i))
            need(abs(p.get('lateral', 99)) + 0.6 * p.get('radius', 9) <= half + 0.01, 'puddles for %s #%d reaches beyond the road' % (track, i))
            # Sprint 6 I01-T14: a puddle is aquaplaning above 17 m/s, so it must stay where the planner put it for a reason: off every node the planner
            # keeps clear (grid, finish, pads, ramps, landings, hazards, route mouths, pit, pulse lanes, conveyors). A hazard or ramp added later must not
            # land on an old puddle (Iron Chorus had two: the Scaffold Sweep and the Resonance Hammers were placed on them).
            need(p['node'] not in blocked, 'puddles for %s #%d (node %d) lies where the puddle planner keeps the road clear (a hazard, ramp, landing, pad, route mouth or the pit): move or drop it' % (track, i, p['node']))
            # Sprint 6 T04-T01: water runs off a slope. A pass over the heights of a track can lift an old puddle over the planner's limit (Thunderforge 50, Iron Chorus 153).
            slope = puddle_plan.slope_at(points, p['node'] - 1)
            need(slope <= puddle_plan.MAX_SLOPE, 'puddles for %s #%d (node %d) stands on a %.1f %% slope, the puddle planner allows %.0f %%: move or drop it' % (track, i, p['node'], slope * 100, puddle_plan.MAX_SLOPE * 100))
            seen.append(p['node'])
        need(len(set(seen)) == len(seen), 'puddles for %s: two puddles on one node' % track)
    for track, boxes in data.get('shelter', {}).items():
        need(track in profiles, 'shelter for unknown track %s' % track)
        for i, b in enumerate(boxes):
            need(all(num(b.get(k), -2000, 2000) for k in ('x', 'z', 'yaw', 'ymin', 'ymax')) and num(b.get('length'), 4, 600) and num(b.get('width'), 4, 200) and num(b.get('fade', 6), 0, 60) and b['ymin'] < b['ymax'],
                 'shelter for %s #%d: a box needs a place, a size and a height range' % (track, i))
    puddle = data.get('puddle', {})
    need(all(num(puddle.get(k), 0, 1) for k in ('fill_span', 'grip_loss', 'slide_loss', 'brake_loss', 'splash_depth')) and num(puddle.get('splash_speed'), 1, 30), 'puddle physics block')
    need(puddle.get('grip_loss', 1) <= 0.2, 'a puddle costs a little grip below the aquaplaning speed (grip_loss <= 0.2)')
    hy = puddle.get('hydro', {})
    need(num(hy.get('speed_from'), 8, 40) and num(hy.get('speed_to'), 8, 60) and hy.get('speed_from', 99) < hy.get('speed_to', 0), 'puddle.hydro: aquaplaning starts at a speed and is complete at a higher one')
    need(all(num(hy.get(k), 0, 0.9) for k in ('grip', 'steer', 'brake', 'lateral')) and num(hy.get('kick'), 0, 8) and num(hy.get('side'), 0.3, 1.5) and num(hy.get('event'), 0.05, 1), 'puddle.hydro: losses below 90 %, a kick, the wheel offset and the event threshold')
    grip = data['grip']
    for kind in ('rain', 'snow'):
        g = grip[kind]
        for key in ('surface_loss', 'direct_loss', 'slide_loss', 'exit_loss', 'brake_loss', 'traction_loss', 'steer_loss', 'drift_steer_gain'):
            need(num(g.get(key), 0, 0.6), 'grip.%s.%s must be 0..0.6' % (kind, key))
        need(num(g.get('surface_curve'), 0.5, 3) and num(g.get('exit_time_gain'), 0, 2), 'grip.%s curves' % kind)
        need(g['surface_loss'] > 0 and g['direct_loss'] <= g['surface_loss'], 'grip.%s: the road matters more than the sky' % kind)
    need(grip['snow']['surface_loss'] > grip['rain']['surface_loss'], 'snow is slipperier than rain')
    # the kinds of snow cover: packed snow (driven flat) and slush (snow and water): the same numbers as loose snow, and an order between them
    for kind in ('packed', 'slush'):
        g = grip[kind]
        for key in ('surface_loss', 'slide_loss', 'exit_loss', 'brake_loss', 'traction_loss', 'steer_loss', 'drift_steer_gain'):
            need(num(g.get(key), 0, 0.6), 'grip.%s.%s must be 0..0.6' % (kind, key))
        need(num(g.get('exit_time_gain'), 0, 2), 'grip.%s.exit_time_gain' % kind)
    need(grip['packed']['surface_loss'] > grip['snow']['surface_loss'] and grip['packed']['slide_loss'] > grip['snow']['slide_loss'], 'packed snow is slipperier than loose snow')
    need(grip['packed']['traction_loss'] < grip['snow']['traction_loss'] < grip['slush']['traction_loss'], 'packed snow does not dig in, slush digs in the most (traction)')
    need(grip['snow']['surface_loss'] > grip['slush']['surface_loss'] and grip['slush']['surface_loss'] > grip['rain']['surface_loss'], 'slush grips better than loose snow and worse than a wet road')
    need(num(grip['wet_snow'].get('from'), 0, 1) and num(grip['wet_snow'].get('to'), 0, 1) and grip['wet_snow']['from'] < grip['wet_snow']['to'] and num(grip['wet_snow'].get('cover'), 0.01, 1), 'grip.wet_snow: when snow turns to slush')
    for kind in ('rain', 'snow', 'packed', 'slush'):
        need(num(grip[kind].get('speed_loss'), 0, 0.2), 'grip.%s.speed_loss: the road may drag a few percent off the top speed, no more' % kind)
    need(num(grip['cornering'].get('headroom'), 0.8, 1.6) and num(grip['cornering'].get('blend'), 0.01, 0.4), 'grip.cornering: the headroom over the AI\'s own belief and the blend from the dry kart')
    need(num(grip.get('severity_span'), 0.05, 1), 'grip.severity_span')
    surface = data['surface']
    for key, value in surface.items():
        need(num(value, 0, 10), 'surface.%s' % key)
    need(surface['wet_gain'] > surface['wet_dry_rate'] and surface['snow_gain'] > surface['snow_melt_rate'], 'a surface wets / whitens faster than it dries / melts')
    need(surface['pack_gain'] > 0 and surface['pack_buried'] > surface['pack_gain'] and 0 < surface['pack_min'] < 1, 'snow is packed slowly and a heavy fall buries it faster than traffic packs it')
    need(surface['thaw_melt'] > 0 and surface['thaw_water'] > 1 and 0 < surface['thaw_floor'] < 1 and 0 < surface['warm_speed'] < 3 and 0.3 <= surface['thaw_cap'] <= 0.9, 'a thaw melts the cover and the melt wets the road (but does not flood it)')
    thaws = [(name, s['thaw']) for name, s in scenarios.items() if 'thaw' in s]
    thaws.append(('timing.thaw_default', data['timing']['thaw_default']))
    for name, th in thaws:
        need(num(th.get('chance'), 0, 1) and span(th.get('onset'), 0, 1) and span(th.get('span'), 0.05, 0.9) and span(th.get('warm'), 0.3, 1), 'thaw of %s: chance, onset, span and warmth' % name)
        need(name == 'timing.thaw_default' or scenarios[name].get('family') == 'snow', 'only a snow scenario thaws (%s)' % name)
    timing = data['timing']
    need(num(timing.get('min_step_seconds'), 3, 120) and num(timing.get('level_speed'), 0.01, 1) and num(timing.get('end_margin'), 0.5, 1), 'timing')
    classes = timing['length_classes']
    need([c['max_laps'] for c in classes] == sorted(c['max_laps'] for c in classes) and classes[-1]['max_laps'] >= 11, 'length classes cover every race length (3 to 11 laps)')
    need(all(type(c.get('max_climb')) is int and 1 <= c['max_climb'] <= 5 for c in classes) and [c['max_climb'] for c in classes] == sorted(c['max_climb'] for c in classes),
         'a longer race may climb at least as far as a shorter one (max_climb)')
    need(num(data['records'].get('max_wetness'), 0, 1) and num(data['records'].get('max_snow'), 0, 1), 'records: the wetness and snow a timed lap may carry and still count')
    visual = data['visual']
    for key in ('dry_sheen', 'wet_sheen', 'wet_darken', 'ripple', 'snow_cover_road', 'cloud_shadow', 'haze_pull', 'haze_gain', 'sky_dim', 'sky_grey', 'overcast_desaturate', 'storm_from', 'storm_span'):
        need(num(visual.get(key), 0, 3), 'visual.%s' % key)
    need(num(visual.get('puddle_scale'), 0.005, 1) and isinstance(visual.get('snow_color'), list) and len(visual['snow_color']) == 3 and all(num(c, 0, 1) for c in visual['snow_color']), 'visual puddle scale and snow colour')
    need(visual['wet_sheen'] >= 1 > visual['dry_sheen'] > 0, 'a wet road shines more than the authored look, a dry one less')
    ai = data['ai']
    for block, values in ai.items():
        for key, value in values.items():
            if isinstance(value, bool):
                continue                                          # a switch (ai.puddle.enabled)
            if isinstance(value, dict):                           # a per-track table (ai.puddle.tracks): a switch per track id
                need(all(isinstance(v, bool) for v in value.values()) and all(k in profiles for k in value), 'ai.%s.%s: one switch per track with a weather profile' % (block, key))
                continue
            if block == 'puddle':
                continue                                          # checked as a whole below (distances in metres, not 0..20)
            need(num(value, 0, 20), 'ai.%s.%s' % (block, key))
    need(num(ai.get('corner', {}).get('reserve'), 0.5, 1), 'ai.corner.reserve: the share of the lateral limit of a wet road the AI plans with (0.5 to 1)')
    sk = ai['skill']
    need(all(num(sk.get(k), 0, 3) for k in ('span', 'cruise', 'margin', 'mistake', 'drift', 'calm', 'pace', 'unsure')) and sk['unsure'] <= 0.1 and sk['span'] * 0.5 < 1, 'ai.skill: a master reads the road truly (the temperament bias never flips sign), the neutral driver is exactly as before')
    pud = ai['puddle']
    need(num(pud['min_fill'], 0.05, 1) and num(pud['horizon'], 0.5, 6) and num(pud['margin'], 0, 2) and num(pud['core'], 0.3, 1.2) and num(pud['max_shift'], 0.5, 8)
         and num(pud['boldness'], 0, 1) and num(pud['corner_curve'], 0.005, 0.5) and num(pud['max_bias'], 0.5, 6) and num(pud['hold'], 0, 2) and num(pud['chain'], 0, 150) and num(pud['hold_reach'], 60, 400) and num(pud['pace'], 0, 1.5) and num(pud['pace_floor'], 0, 1) and num(pud['lead'], 0, 1.5) and num(pud['lead_tau'], 0.05, 5), 'ai.puddle: how a driver steers round standing water')
    need(pud['max_shift'] * (1 - pud['boldness']) > 0.3, 'ai.puddle: even the boldest driver steps out of a puddle that costs it almost nothing')
    need(0 < ai['control']['pivot'] < 1 and all(0 <= ai[k]['relief'] <= 1 for k in ('margin', 'cruise', 'brake')), 'control pivot and relief shares')
    need(ai['cruise']['base'] + ai['cruise']['boldness'] * ai['cruise']['pivot'] < 0.1, 'the AI never lifts more than a few percent of its cruise speed')
    import atmosphere_content
    errors.extend(atmosphere_content.validate(data, tracks))
    return errors
