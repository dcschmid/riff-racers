"""Validation of the weather content (game/content/foundation/weather.json): ladders, states, scenarios, track profiles, tuning.

The rules mirror the design brief: weather is data per track, never a hard-coded schedule; a profile may only use states of its
own ladder; a dry race is always possible and common; winter and rain tracks never mix their precipitation; the grip, AI and
timing blocks stay inside sane bounds. Called from foundation.py (so `./tools/validate` covers it).
"""
import json, math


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
        for key in ('start', 'peak', 'finish'):
            weights = s.get(key, {})
            need(all(k in states and num(w, 0, 100) for k, w in weights.items()), 'scenario %s: %s names an unknown state' % (name, key))
        need(bool(s.get('start')), 'scenario %s needs a start state' % name)
        if s.get('pattern') == 'event':
            for key in ('begin', 'length', 'rise', 'hold', 'cloud_lead', 'speed', 'intensity', 'wet_start'):
                need(span(s.get(key), 0, 3), 'scenario %s: %s must be a [low, high] range' % (name, key))
            need(num(s.get('persist'), 0, 1), 'scenario %s: persist is a probability' % name)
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
        need(total > 0 and dry / total >= 0.45, 'profile %s: dry scenarios must be at least 45%% of the draw (weather is not mandatory)' % track)
        need(total > 0 and dry / total <= 0.9, 'profile %s: a track that never gets weather has no use for a profile' % track)
    grip = data['grip']
    for kind in ('rain', 'snow'):
        g = grip[kind]
        for key in ('surface_loss', 'direct_loss', 'slide_loss', 'exit_loss', 'brake_loss', 'traction_loss', 'steer_loss', 'drift_steer_gain'):
            need(num(g.get(key), 0, 0.6), 'grip.%s.%s must be 0..0.6' % (kind, key))
        need(num(g.get('surface_curve'), 0.5, 3) and num(g.get('exit_time_gain'), 0, 2), 'grip.%s curves' % kind)
        need(g['surface_loss'] > 0 and g['direct_loss'] <= g['surface_loss'], 'grip.%s: the road matters more than the sky' % kind)
    need(grip['snow']['surface_loss'] > grip['rain']['surface_loss'], 'snow is slipperier than rain')
    need(num(grip.get('severity_span'), 0.05, 1), 'grip.severity_span')
    surface = data['surface']
    for key, value in surface.items():
        need(num(value, 0, 10), 'surface.%s' % key)
    need(surface['wet_gain'] > surface['wet_dry_rate'] and surface['snow_gain'] > surface['snow_melt_rate'], 'a surface wets / whitens faster than it dries / melts')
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
            need(num(value, 0, 20), 'ai.%s.%s' % (block, key))
    need(0 < ai['control']['pivot'] < 1 and all(0 <= ai[k]['relief'] <= 1 for k in ('margin', 'cruise', 'brake')), 'control pivot and relief shares')
    need(ai['cruise']['base'] + ai['cruise']['boldness'] * ai['cruise']['pivot'] < 0.1, 'the AI never lifts more than a few percent of its cruise speed')
    return errors
