#!/usr/bin/env python3
"""Sprint 3 / AP-08: stills of the tyre effects on dry, wet and snowy road and beside the road, from the real game, at exact moments.

Same method as tools/vfx_drift_capture.py (the game's own capture setup: boot_mode=race, seed 731, the media director game/main/devcap.lua, ffmpeg x11grab 60 fps on the PRIVATE nested display,
one camera cut found by scene detection to tie the game's wall clock to the video), with scripted scenarios:

  * review scenarios: the player's kart alone on a straight (racing.review_node / review_speed / review_input, game/main/review.lua), steered by a list of `name:from-to` windows in race
    seconds, so the same pedals happen at the same race second in every build; frames are cut at race seconds (the 10 Hz CAP samples give race time -> wall time);
  * field scenarios: the full field of twelve AI karts (seed 731), the camera follows one kart, frames are cut around its events (`land`, `jump`, `drift_start` from CAPEV).

  tools/vfx_surface_capture.py list
  tools/vfx_surface_capture.py capture --scenario dry_brake --label new --out DIR
  tools/vfx_surface_capture.py sheet --scenario dry_brake --old DIR_OLD --new DIR_NEW --out FILE.jpg [--rows 5.4,5.8,6.4]

Output of `capture`: DIR/<scenario>_<label>.mp4, .json (sync, events, frames), DIR/<scenario>_<label>_<ms>.png. Exit code 2 = BLOCKED.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json  # noqa: E402
from dev_lib.capture_studio import BASE, grab_command, sh  # noqa: E402
from vfx_drift_capture import FPS, LINE, cut_frame, cut_times  # noqa: E402

REVIEW = ['racing.autoplay=0', 'racing.boot_mode=race', 'racing.race_seed=731', 'racing.devtools=1', 'racing.preferences=dev-capture']
SCENARIOS = {
    'dry_brake': dict(
        title='dry road: a hard brake locks the wheels (tyre smoke, Iron Chorus straight)', track='iron_chorus', seconds=16, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=156', 'racing.review_speed=26', 'racing.review_input=throttle:0-60,brake:5-6.5'], frames=[5.1, 5.3, 5.6, 6.0, 6.5, 6.8, 7.3, 8.0]),
    'wet_spray': dict(
        title='wet road: wheel spray (Iron Chorus straight, wet_road preset)', track='iron_chorus', seconds=16, kart=1, rig='rear34', weather=['racing.weather_preset=wet_road'],
        review=['racing.review_node=156', 'racing.review_speed=22', 'racing.review_input=throttle:0-60'], frames=[1.0, 2.0, 3.0, 4.0]),
    'snow_spray': dict(
        title='snow: powder (Frostfire Run straight, snow_road preset)', track='frostfire_run', seconds=16, kart=1, rig='rear34', weather=['racing.weather_preset=snow_road'],
        review=['racing.review_node=329', 'racing.review_speed=22', 'racing.review_input=throttle:0-60'], frames=[1.0, 2.0, 3.0, 4.0]),
    'dust': dict(
        title='ground beside a flat run: the dust of the track (Iron Chorus flat straight, node 362, the kart runs 11 m from the centre line: 2 m beside the road edge, 2 m from the barrier)',
        track='iron_chorus', seconds=14, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=362', 'racing.review_speed=22', 'racing.review_lane=11', 'racing.review_input=throttle:0-60'], frames=[1.0, 1.8, 2.6, 3.4, 4.2, 5.0]),
    'dust_deck': dict(
        title='shoulder deck of an elevated run: hard, no dust (Iron Chorus elevated straight, node 156, 9.4 m from the centre line)',
        track='iron_chorus', seconds=14, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=156', 'racing.review_speed=22', 'racing.review_lane=9.4', 'racing.review_input=throttle:0-60'], frames=[1.0, 1.8, 2.6, 3.4, 4.2, 5.0]),
    'dust_cathedral': dict(
        title='shoulder deck of Into the Cathedral: a light grit (elevated straight, node 1, 13.2 m from the centre line, 2.2 m beyond the road edge)',
        track='cathedral_of_ash', seconds=14, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=1', 'racing.review_speed=22', 'racing.review_lane=13.2', 'racing.review_input=throttle:0-60'], frames=[1.0, 1.8, 2.6, 3.4]),
    'dust_snow': dict(
        title='the floor of Frostfire Run is pale snow: its dust colour (flat straight, node 327, 17.5 m from the centre line: on the ground, 2.5 to 3 m beyond the road edge; the kerb ends 0.5 m beyond it)',
        track='frostfire_run', seconds=14, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=327', 'racing.review_speed=22', 'racing.review_lane=17.5', 'racing.review_input=throttle:0-60'], frames=[1.0, 1.8, 2.6, 3.4, 4.2, 5.0]),
    'spark_wall': dict(
        title='wall hit: the kart steers into the roadside barrier (Iron Chorus flat straight, node 362, 22 m/s, left from 1.0 s)',
        track='iron_chorus', seconds=12, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=362', 'racing.review_speed=22', 'racing.review_lane=0', 'racing.review_input=throttle:0-60,left:1.0-2.2'], spark=True,
        offsets=[-0.1, 0.0, 0.08, 0.2, 0.4], episodes=2),
    'spark_ice': dict(
        title='wall hit on Frostfire Run: the barrier is snow and ice blocks, the chips are pale ice (flat straight, node 327, 22 m/s, left from 1.0 s)',
        track='frostfire_run', seconds=12, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=327', 'racing.review_speed=22', 'racing.review_lane=0', 'racing.review_input=throttle:0-60,left:1.0-3.2'], spark=True,
        offsets=[-0.1, 0.0, 0.08, 0.2, 0.4], episodes=1),
    'spark_stone': dict(
        title='wall hit on the stone stretch of the Cathedral: chips of stone (node 125, nodes 98 to 147 are stone, 22 m/s, left from 1.0 s)',
        track='cathedral_of_ash', seconds=12, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=125', 'racing.review_speed=22', 'racing.review_lane=0', 'racing.review_input=throttle:0-60,left:1.0-3.0'], spark=True,
        offsets=[-0.1, 0.0, 0.08, 0.2, 0.4], episodes=1),
    'spark_graze': dict(
        title='graze along the barrier: a short steer, then straight on (Iron Chorus flat straight, node 362)',
        track='iron_chorus', seconds=12, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=362', 'racing.review_speed=22', 'racing.review_lane=8', 'racing.review_input=throttle:0-60,left:1.0-1.5'], spark=True,
        offsets=[-0.1, 0.0, 0.1, 0.25, 0.5], episodes=2),
    'spark_razor': dict(
        title='wall hit on Razorline Riot: the metal barrier (flat straight, node 366, 22 m/s, left from 1.0 s)',
        track='razorline_riot', seconds=12, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=366', 'racing.review_speed=22', 'racing.review_lane=0', 'racing.review_input=throttle:0-60,left:1.0-2.6'], spark=True,
        offsets=[-0.1, 0.0, 0.08, 0.2, 0.4], episodes=1),
    'spark_forge': dict(
        title='wall hit on Thunderforge: the metal barrier (flat straight, node 261, 22 m/s, left from 1.0 s)',
        track='machine_reign', seconds=12, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=261', 'racing.review_speed=22', 'racing.review_lane=0', 'racing.review_input=throttle:0-60,left:1.0-2.6'], spark=True,
        offsets=[-0.1, 0.0, 0.08, 0.2, 0.4], episodes=1),
    'spark_coop': dict(
        title='wall hit in local co-op (split screen, two human karts; Iron Chorus flat straight, node 362, kart 1 steers into the barrier)',
        track='iron_chorus', seconds=12, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=362', 'racing.review_speed=22', 'racing.review_lane=0', 'racing.review_input=throttle:0-60,left:1.0-2.2', 'racing.review_coop=1'], spark=True, coop=True,
        offsets=[-0.1, 0.0, 0.08, 0.2, 0.4], episodes=1),
    # AP-10: a controlled jump: the player's kart is put on the racing line before a ramp (racing.review_node / review_lane) and drives straight at it. `events` names the game events whose moments are cut
    # (jump = take-off, land = touch-down) with the offsets (s) around each; the lane picks the ramp (the normal lane lands at 9 to 11 m/s, the risk lane at 12.5 to 16).
    'jump_razor_normal': dict(
        title='jump: Razorline Riot, kicker normal lane (node 21, lane -5), 22 m/s, throttle only',
        track='razorline_riot', seconds=14, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=12', 'racing.review_speed=22', 'racing.review_lane=-5', 'racing.review_input=throttle:0-60'],
        events={'jump': [-0.15, 0.0, 0.1, 0.25, 0.5], 'land': [-0.15, 0.0, 0.1, 0.25, 0.5, 0.9]}),
    'jump_razor_risk': dict(
        title='jump: Razorline Riot, kicker risk lane (node 21, lane 4.9), 22 m/s, throttle only',
        track='razorline_riot', seconds=14, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=12', 'racing.review_speed=22', 'racing.review_lane=4.9', 'racing.review_input=throttle:0-60'],
        events={'jump': [-0.15, 0.0, 0.1, 0.25, 0.5], 'land': [-0.15, 0.0, 0.1, 0.25, 0.5, 0.9]}),
    'jump_iron': dict(
        title='jump: Iron Chorus, speaker ramp normal lane (node 329, lane -5), 22 m/s, throttle only',
        track='iron_chorus', seconds=14, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=320', 'racing.review_speed=22', 'racing.review_lane=-5', 'racing.review_input=throttle:0-60'],
        events={'jump': [-0.15, 0.0, 0.1, 0.25, 0.5], 'land': [-0.15, 0.0, 0.1, 0.25, 0.5, 0.9]}),
    'jump_ice': dict(
        title='jump: Frostfire Run, valhalla ramp normal lane (node 283, lane -5.5), 22 m/s, throttle only, dry',
        track='frostfire_run', seconds=14, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=280', 'racing.review_speed=22', 'racing.review_lane=-5.5', 'racing.review_input=throttle:0-60'],
        events={'jump': [-0.15, 0.0, 0.1, 0.25, 0.5], 'land': [-0.15, 0.0, 0.1, 0.25, 0.5, 0.9]}),
    'jump_cath': dict(
        title='jump: Into the Cathedral, gap ramp normal lane (node 274, lane -5), 22 m/s, throttle only',
        track='cathedral_of_ash', seconds=14, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=265', 'racing.review_speed=22', 'racing.review_lane=-5', 'racing.review_input=throttle:0-60'],
        events={'jump': [-0.15, 0.0, 0.1, 0.25, 0.5], 'land': [-0.15, 0.0, 0.1, 0.25, 0.5, 0.9]}),
    'jump_forge': dict(
        title='jump: Thunderforge, hammer ramp normal lane (node 188, lane -5.5), 22 m/s, throttle only',
        track='machine_reign', seconds=14, kart=1, rig='rear34', weather=['racing.weather=off'],
        review=['racing.review_node=184', 'racing.review_speed=22', 'racing.review_lane=-5.5', 'racing.review_input=throttle:0-60'],
        events={'jump': [-0.15, 0.0, 0.1, 0.25, 0.5], 'land': [-0.15, 0.0, 0.1, 0.25, 0.5, 0.9]}),
    'spark_field': dict(
        title='twelve AI karts, dry (Razorline Riot, camera on kart 1): the contact sparks of the field',
        track='razorline_riot', seconds=90, kart=1, rig='rear34', weather=['racing.weather=off'],
        field=True, spark=True, offsets=[0.0, 0.1, 0.25, 0.5], episodes=3),
    'jump_field': dict(
        title='twelve AI karts, dry (Razorline Riot, camera on kart 1: the followed kart decides which landings ask for a puff): the touch-down puffs of the field', track='razorline_riot', seconds=90, kart=1, rig='rear34', weather=['racing.weather=off'],
        field=True, event='land', offsets=[-0.1, 0.0, 0.1, 0.25, 0.5, 1.0], episodes=2),
    'wet_field': dict(
        title='wet road, twelve AI karts (Razorline Riot, wet_road preset, camera on kart 2): landings', track='razorline_riot', seconds=90, kart=2, rig='rear34', weather=['racing.weather_preset=wet_road'],
        field=True, event='land', offsets=[0.0, 0.1, 0.25, 0.5, 1.0], episodes=3),
    'snow_field': dict(
        title='snow, twelve AI karts (Frostfire Run, snow_road preset, camera on kart 10): landings', track='frostfire_run', seconds=90, kart=10, rig='rear34', weather=['racing.weather_preset=snow_road'],
        field=True, event='land', offsets=[0.0, 0.1, 0.25, 0.5, 1.0], episodes=2),
}


def parse(text, kart):
    events, cams, samples = [], [], []
    for line in text.splitlines():
        found = LINE.search(line)
        if not found:
            continue
        try:
            data = json.loads(found.group(2))
        except ValueError:
            continue
        tag = found.group(1)
        if tag == 'CAPEV':
            events.append({'e': data.get('e'), 'driver': data.get('driver_id'), 't': data.get('t'), 'w': data.get('w'), 'airtime': data.get('airtime')})
        elif tag == 'CAPSPARK':
            events.append({'e': 'spark_' + data.get('k', ''), 'driver': data.get('d'), 't': data.get('t'), 'w': data.get('w'), 'airtime': None, 'n': data.get('n'), 'metal': data.get('metal'), 'i': data.get('i')})
        elif tag == 'CAPJUMP':
            events.append({'e': 'puff_' + data.get('k', ''), 'driver': data.get('d'), 't': data.get('t'), 'w': data.get('w'), 'airtime': None, 'a': data.get('a'), 'm': data.get('m')})
        elif tag == 'CAPCAM':
            cams.append(data)
        elif tag == 'CAP':
            samples.append({'t': data['t'], 'w': data['w']})
    return events, cams, samples


def race_to_wall(samples, t):
    """Linear interpolation of the 10 Hz CAP samples: race second -> wall clock second."""
    for a, b in zip(samples, samples[1:]):
        if a['t'] <= t <= b['t'] and b['t'] > a['t']:
            return a['w'] + (b['w'] - a['w']) * (t - a['t']) / (b['t'] - a['t'])
    return None


def capture(args):
    spec = dict(SCENARIOS[args.scenario])
    if args.kart:
        spec['kart'] = args.kart
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = '%s_%s' % (args.scenario, args.label)
    cut_at = spec['seconds'] - 6 if spec.get('field') else spec['seconds'] - 5
    plan = '0:@%d:%s;%d:@%d:wide;%d:@%d:%s' % (spec['kart'], spec['rig'], cut_at, spec['kart'], cut_at + 1.5, spec['kart'], spec['rig'])
    if spec.get('field'):             # a long take drifts between the game's wall clock and the video: one calibration cut at the start, one at the end, and a line through both
        plan = '0:@%d:%s;3:@%d:v7;3.6:@%d:%s;%d:@%d:wide;%d:@%d:%s' % (spec['kart'], spec['rig'], spec['kart'], spec['kart'], spec['rig'], cut_at, spec['kart'], cut_at + 1.5, spec['kart'], spec['rig'])
    if spec.get('field'):
        configs = [*BASE, 'racing.track=' + spec['track'], 'racing.difficulty=headliner', 'racing.cap_plan=' + plan, 'racing.cap_log=1', *spec['weather']]
    else:
        configs = [*REVIEW, 'racing.track=' + spec['track'], 'racing.difficulty=headliner', 'racing.cap_plan=' + plan, 'racing.cap_log=1', *spec['weather'], *spec['review']]
    result = {'scenario': args.scenario, 'title': spec['title'], 'label': args.label, 'plan': plan, 'configs': configs, 'host': host_facts()}
    size = (1280, 720)
    video = out / (stem + '.mp4')
    if args.reuse:
        old = json.loads((out / (stem + '.json')).read_text())
        t0, log = old['ffmpeg']['grab_started'], (out / (stem + '-engine.log')).read_text(errors='replace')
        result['ffmpeg'] = old['ffmpeg']
    else:
        with Engine(out, configs=configs, size=size, backend=args.backend) as engine:
            engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"racing"', 240, 'racing phase')
            time.sleep(.2 if not spec.get('field') else 1)
            t0 = time.time()
            run = sh(*grab_command(engine.x.display, size, FPS, spec['seconds'], video))
            result['ffmpeg'] = {'returncode': run.returncode, 'stderr': run.stderr[:300], 'wall_s': round(time.time() - t0, 2), 'grab_started': round(t0, 3)}
            log = engine.log()
        (out / (stem + '-engine.log')).write_text(log)
        result['backend'] = args.backend
        result['gpu_line'] = next((line for line in log.splitlines() if 'Vulkan device selected' in line or 'GL_RENDERER' in line or 'OpenGL' in line and 'INFO' in line), 'NOT FOUND')
    events, cams, samples = parse(log, spec['kart'])
    wides = [c['w'] for c in cams if str(c.get('mode', '')).endswith(('wide', 'v7'))]
    cut_w = wides[-1] if wides else None
    cuts = cut_times(video)
    for threshold in (0.12, 0.06):            # a snow scene hardly changes in a cut: look again with a lower threshold
        if any(abs(c - (cut_w - t0)) < 2 for c in cuts) if cut_w else True:
            break
        cuts = cut_times(video, threshold)
    result['scene_cuts_s'] = cuts
    if (cut_w is None or not cuts) and not spec.get('coop'):
        result['status'] = 'BLOCKED: no camera cut found'
        write_json(out / (stem + '.json'), result)
        raise Blocked(result['status'])
    if not cuts:
        # split screen: the camera plan cuts only kart 1's half of the window, which no whole-frame cut detector sees. The wall clock is used with the typical grab latency of the single-screen takes of
        # the same engine (measured: -0.11 to -0.12 s); a 12 s take does not drift measurably (slope 1.0 in every take of this tool)
        slope, offset, pairs = 1.0, -0.115, []
        result['sync'] = {'offset': offset, 'slope': slope, 'calibration_cuts': 0, 'note': 'ASSUMED: typical grab latency of the single-screen takes (no full-frame cut in split screen)'}
    else:
        # every calibration cut: the scene cut nearest to where the wall clock says it should be
        pairs = []
        for w in wides:
            near = min(cuts, key=lambda c: abs(c - (w - t0)))
            if abs(near - (w - t0)) < 3:
                pairs.append((w, near))
        cut_v = pairs[-1][1] if pairs else min(cuts, key=lambda c: abs(c - (cut_w - t0)))
        slope = 1.0
        if len(pairs) >= 2 and pairs[-1][0] - pairs[0][0] > 20:
            slope = (pairs[-1][1] - pairs[0][1]) / (pairs[-1][0] - pairs[0][0])
        offset = cut_v - slope * (cut_w - t0)             # video time = slope * (wall time - grab start) + offset
        result['sync'] = {'cut_wall': cut_w, 'cut_video_s': cut_v, 'offset': round(offset, 4), 'slope': round(slope, 6), 'calibration_cuts': len(pairs), 'grab_latency_s': round(cut_v - (cut_w - t0), 3)}
        if args.latency is not None:             # the scene-cut detector can latch on another cut (seen once: +0.36 s against -0.11 s in every other take): a latency measured in the same engine and setup overrides it
            result['sync']['detected_offset'] = result['sync']['offset']
            offset, slope = args.latency, 1.0
            result['sync'].update({'offset': offset, 'slope': slope, 'note': 'OVERRIDDEN with --latency (the detected cut gave %.3f s)' % result['sync']['detected_offset']})
    result['events'] = {e: sum(1 for x in events if x['e'] == e) for e in sorted({x['e'] for x in events})}
    jobs = []
    if spec.get('spark'):             # frames around the moments a contact really threw sparks (the CAPSPARK lines of game/main/devcap.lua)
        mine = [x for x in events if x['e'].startswith('spark_') and x['driver'] == spec['kart'] and x['t'] < cut_at - 1]
        # one anchor per burst: sparks of the same kind within .5 s are one moment
        anchors = []
        for x in mine:
            if not anchors or x['w'] - anchors[-1]['w'] > .5:
                anchors.append(dict(x, kinds=[x['e']]))
            elif x['e'] not in anchors[-1]['kinds']:
                anchors[-1]['kinds'].append(x['e'])
        result['anchor_events'] = anchors
        result['spark_events'] = {e: sum(1 for x in mine if x['e'] == e) for e in sorted({x['e'] for x in mine})}
        for index, ev in enumerate(anchors[:spec['episodes']]):
            for off in spec['offsets']:
                jobs.append(('e%d_%04d' % (index + 1, int(round((off + 1) * 1000))), ev['w'] + off, '%s +%.2f s (race %.2f s)' % ('+'.join(k.replace('spark_', '') for k in ev['kinds']), off, ev['t'])))
    elif spec.get('events'):          # a controlled jump: the first take-off and the first touch-down of the camera's kart
        anchors = []
        for name, offsets in spec['events'].items():
            hit = next((x for x in events if x['e'] == name and x['driver'] == spec['kart'] and x['t'] < cut_at - 1), None)
            if hit:
                anchors.append(dict(hit, offsets=offsets))
        result['anchor_events'] = anchors
        for index, ev in enumerate(anchors):
            for off in ev['offsets']:
                jobs.append(('%s_%+04d' % (ev['e'], int(round(off * 100))), ev['w'] + off, '%s %+.2f s (race %.2f s%s)' % (ev['e'], off, ev['t'], ', flight %.2f s' % ev['airtime'] if ev.get('airtime') else '')))
    elif spec.get('field'):
        mine = [x for x in events if x['e'] == spec['event'] and x['driver'] == spec['kart'] and x['t'] < cut_at - 2 and (x.get('airtime') or 1) >= .2]
        result['anchor_events'] = mine
        for index, ev in enumerate(mine[:spec['episodes']]):
            for off in spec['offsets']:
                jobs.append(('e%d_%04d' % (index + 1, int(round(off * 1000))), ev['w'] + off, '%s +%.2f s (race %.2f s)' % (spec['event'], off, ev['t'])))
    else:
        for t in spec['frames']:
            wall = race_to_wall(samples, t)
            if wall is not None:
                jobs.append(('t%05d' % int(round(t * 1000)), wall, 'race second %.2f' % t))
    result['frames'] = []
    for name, wall, note in jobs:
        vt = slope * (wall - t0) + offset
        png = out / ('%s_%s.png' % (stem, name))
        ok = cut_frame(video, vt, png) if 0 <= vt <= spec['seconds'] else False
        result['frames'].append({'name': name, 'video_s': round(vt, 3), 'note': note, 'file': png.name, 'ok': ok})
    write_json(out / (stem + '.json'), result)
    print(json.dumps({k: result[k] for k in ('sync', 'events')}, indent=1))
    print('%s: %d frames' % (stem, len([f for f in result['frames'] if f['ok']])))
    return 0


def sheet(args):
    from PIL import Image, ImageDraw
    old = json.loads((Path(args.old) / ('%s_%s.json' % (args.scenario, args.old_label))).read_text())
    new = json.loads((Path(args.new) / ('%s_%s.json' % (args.scenario, args.new_label))).read_text())
    names = args.rows.split(',') if args.rows else [f['name'] for f in new['frames'] if f['ok']]
    w, h = args.width, int(args.width * 9 / 16)
    canvas = Image.new('RGB', (2 * w + 3 * 8, len(names) * (h + 22) + 8), (18, 18, 20))
    draw = ImageDraw.Draw(canvas)
    for i, name in enumerate(names):
        y = 8 + i * (h + 22)
        fn = next((f for f in new['frames'] if f['name'] == name), None)
        draw.text((8, y), '%s    before (left)  |  after (right)' % (fn['note'] if fn else name), fill=(230, 230, 230))
        for col, (doc, folder) in enumerate(((old, args.old), (new, args.new))):
            f = next((x for x in doc['frames'] if x['name'] == name and x['ok']), None)
            if f and (Path(folder) / f['file']).is_file():
                canvas.paste(Image.open(Path(folder) / f['file']).convert('RGB').resize((w, h), Image.LANCZOS), (8 + col * (w + 8), y + 14))
    canvas.save(args.out, quality=90) if str(args.out).lower().endswith(('.jpg', '.jpeg')) else canvas.save(args.out)
    print('wrote', args.out, canvas.size)
    return 0


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'list':
        for name, spec in SCENARIOS.items():
            print('%-12s %s' % (name, spec['title']))
        return 0
    ensure_private_netns([sys.executable, *sys.argv])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('capture')
    c.add_argument('--scenario', required=True, choices=sorted(SCENARIOS))
    c.add_argument('--label', required=True)
    c.add_argument('--out', required=True)
    c.add_argument('--reuse', action='store_true')
    c.add_argument('--backend', choices=('vulkan', 'opengl'), default='vulkan', help='graphics adapter of the engine (the combined engine carries both)')
    c.add_argument('--latency', type=float, default=None, help='video time = wall time - grab start + LATENCY, instead of the detected camera cut (typical here: -0.115)')
    c.add_argument('--kart', type=int, default=0, help='the kart the camera follows (default: the scenario\'s)')
    s = sub.add_parser('sheet')
    s.add_argument('--scenario', required=True, choices=sorted(SCENARIOS))
    s.add_argument('--old', required=True)
    s.add_argument('--new', required=True)
    s.add_argument('--out', required=True)
    s.add_argument('--rows', default='')
    s.add_argument('--old-label', default='old')
    s.add_argument('--new-label', default='new')
    s.add_argument('--width', type=int, default=620)
    args = ap.parse_args()
    try:
        return capture(args) if args.cmd == 'capture' else sheet(args)
    except Blocked as exc:
        print('BLOCKED:', exc)
        return 2


if __name__ == '__main__':
    sys.exit(main())
