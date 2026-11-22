#!/usr/bin/env python3
"""Sprint 3 / AP-21: the visibility matrix of the five Metal tracks. It turns the real data of a track (track.json: points, ramps, landing zones, shortcuts, pit lane, timed hazards, boost pads) and the
keep-clear census (tools/vfx_visibility_census.lua) into the list of PLACES a player has to be able to read, takes one picture at each of them with the game's own capture setup
(tools/vfx_razor_look.py: the twelve-kart field races, the player's kart is driven by autoplay, the chase camera, the HUD is part of every picture) and builds contact sheets for reading.

  tools/vfx_visibility_matrix.py spots TRACK [--census FILE]                       the places (name, lap metre, why) and the plan string for vfx_razor_look.py
  tools/vfx_visibility_matrix.py run --out DIR [--tracks a,b] [--sizes 1280x720,1280x800] [--modes std,reduced] [--set lap|field|weather] [--resume]
  tools/vfx_visibility_matrix.py stale --root DIR [--retake]                        pictures that repeat the one before (the display did not repaint while the race went on: the picture is older than its race clock),
                                                                                    with --retake they are shot again in a short run and replaced
  tools/vfx_visibility_matrix.py sheet --run DIR --out FILE.jpg [--cols 3] [--width 1920]    contact sheet of one run (every shot named with its place)
  tools/vfx_visibility_matrix.py pair --a DIR --b DIR --out FILE.jpg [--names ...]         the same places of two runs side by side (e.g. standard against reduced)

Sets: `route` = the review start on every shortcut route that has a ramp of its own (racing.review_route, the player on the deck 6 m along the route at 22 m/s: mouth, kicker, gap, landing); `pit` = the review start in the pit lane
(racing.review_pit, the lane from its mouth); `lap` = every place of the track in the first lap (the densest field, the player leads it); `field` = the grid, GO and the first corner from the middle of the field (kart 8) with the swell of the
arena at its peak; `weather` = the developer weather preset of the track (heavy rain; heavy snow on Frostfire Run) at the places of `lap`.
Modes: `std` = the settings as they are, `reduced` = REDUCED STAGE FLASHES and REDUCED MOTION both on (the game's own `racing.menu_probe=1 racing.menu_reduced=3`, the development path of Sprint 2).
Every picture is exactly what the player sees (HUD included). Keys and files go to the PRIVATE nested display only (tools/vfx_razor_look.py).
"""
import argparse
import json
import math
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']
TRACK_JSON = {'iron_chorus': 'game/worlds/metal/track.json'}
WET = {'iron_chorus': 'heavy_rain', 'razorline_riot': 'heavy_rain', 'machine_reign': 'heavy_rain', 'cathedral_of_ash': 'light_rain', 'frostfire_run': 'heavy_snow'}      # the developer presets of game/app/race_options.lua (Cathedral allows no heavy rain: its profile ends at rain: a heavy_rain preset gave a dry race with haze)


def track_data(track):
    return json.loads((ROOT / TRACK_JSON.get(track, 'game/worlds/metal/%s/track.json' % track)).read_text())


def cumulative(points):
    cum = [0.0]
    for a, b in zip(points, points[1:]):
        cum.append(cum[-1] + math.hypot(b['x'] - a['x'], b['z'] - a['z']))
    return cum


def corners(points, cum, window=40.0, minimum=55.0, spacing=150.0, limit=3):
    """The sharpest turns: the heading change over +-`window` metres, local maxima of at least `minimum` degrees, `spacing` metres apart, the sharpest `limit` (the first one after the start is always kept)."""
    n = len(points)

    def heading(i, j):
        return math.atan2(points[j]['x'] - points[i]['x'], points[j]['z'] - points[i]['z'])

    def at(metre):
        lo, hi = 0, n - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if cum[mid] < metre:
                lo = mid + 1
            else:
                hi = mid
        return lo
    turns = []
    for i in range(n):
        a, b = at(max(0.0, cum[i] - window)), at(min(cum[-1], cum[i] + window))
        if a == i or b == i:
            continue
        d = heading(i, b) - heading(a, i)
        d = (d + math.pi) % (2 * math.pi) - math.pi
        turns.append((abs(math.degrees(d)), cum[i]))
    peaks = [(t, m) for k, (t, m) in enumerate(turns) if t >= minimum and all(t >= turns[j][0] for j in range(max(0, k - 12), min(len(turns), k + 13)))]
    chosen = []
    for t, m in sorted(peaks, reverse=True):
        if all(abs(m - c[1]) >= spacing for c in chosen) and 80 < m < cum[-1] - 120:
            chosen.append((t, m))
    first = next(((t, m) for t, m in sorted(peaks, key=lambda p: p[1]) if m > 80), None)
    result = chosen[:limit]
    if first and all(abs(first[1] - c[1]) >= spacing for c in result):
        result = result[:limit - 1] + [first]
    return sorted(result, key=lambda c: c[1])


def spots(track, census=None):
    """The places (name, lap metre, why), ascending along the lap. `metre` is where the picture is taken: the player's kart is about there."""
    d = track_data(track)
    pts = d['points']
    cum = cumulative(pts)

    def m(node):
        return cum[max(1, min(len(cum), node)) - 1]
    found = [('start', 20.0, 'the field of twelve just after the line, the swell of the arena')]
    for turn, metre in corners(pts, cum):
        found.append(('corner_%d' % round(metre), max(0.0, metre - 30), 'a sharp turn (%d degrees over 80 m) seen from 30 m before its apex' % turn))
    seen = set()
    for r in d.get('ramps', []):
        if r.get('node') and r['node'] not in seen:
            seen.add(r['node'])
            found.append(('ramp_' + r['id'].replace('_normal', '').replace('_risk', ''), m(r['node']) - 30, 'take-off of the jump, approach'))
    for z in d.get('landing_zones', []):
        if z.get('node') and ('land', z['node']) not in seen:
            seen.add(('land', z['node']))
            found.append(('landing_' + z['id'].replace('_risk_landing', '').replace('_normal_landing', ''), m(z['node']) + min(zz['start'] for zz in d['landing_zones'] if zz.get('node') == z['node']) - 6, 'landing zone of the jump'))
    for s in d.get('shortcuts', []):
        if s.get('node'):
            found.append(('shortcut_' + s['id'], m(s['node']) - 28, 'the mouth of the shortcut %s' % s.get('name', s['id'])))
    pit = d.get('pitlane')
    if pit:
        found.append(('pit_entry', m(pit['entry_node']) - 35, 'the mouth of the pit lane'))
        found.append(('pit_exit', max(0.0, m(pit['exit_node']) - 8), 'where the pit lane rejoins the track'))
    firsts = {}
    for h in d.get('timed_hazards', []):
        firsts.setdefault(h['kind'], h)
    for kind, h in firsts.items():
        found.append(('hazard_%s_%s' % (kind, h['id']), m(h['node']) - 30, 'timed hazard %s (its lamp / beacon is a warning)' % h['id']))
    pads = [b for b in d.get('boost_pads', []) if b.get('kind') == 'fire'][:1] or d.get('boost_pads', [])[:1]
    for b in pads:
        found.append(('boost_' + b['id'], m(b['node']) - 25, 'a boost pad'))
    if census:
        close = [c for c in census.get('close', []) if c['clearance'] < 0 and c['kind'] in ('motes', 'embers', 'smoke', 'sparks', 'fire')]
        picked = []
        for c in close:
            if all(abs(c['metre'] - p) > 200 for p in picked):
                picked.append(c['metre'])
                found.append(('over_%s_%d' % (c['kind'], round(c['metre'])), max(0.0, c['metre'] - 25), 'an effect source that stands over the road (%s, %.1f m up, %.1f m inside the edge)' % (c['source'], c['height'], -c['clearance'])))
    found.sort(key=lambda s: s[1])
    merged = []
    for name, metre, why in found:
        if merged and metre - merged[-1][1] < 12:
            merged[-1] = (merged[-1][0] + '+' + name, merged[-1][1], merged[-1][2] + '; ' + why)
        else:
            merged.append((name, metre, why))
    return merged


def load_census(track):
    path = ROOT / 'build' / 'ap23' / 'census.jsonl'
    if not path.exists():
        return None
    for line in path.read_text().splitlines():
        o = json.loads(line)
        if o['id'] == track:
            return o
    return None


def plan_for(track, kind, census=None):
    if kind == 'field':
        d = spots(track, census)
        first = next((s for s in d if s[0].startswith('corner_')), None)
        shots = ['t:1', 't:3', 't:5'] + (['d:%d' % round(first[1])] if first else [])
        return ','.join(shots)
    return ','.join('d:%d' % round(s[1]) for s in spots(track, census))


def screen_ok():
    """The nested game windows run at 60 fps only while the screen is on and not locked (a locked or powered-off screen throttles them to 1 fps and a timed run is then invalid)."""
    try:
        if Path('/sys/class/drm/card1-eDP-1/dpms').read_text().strip() != 'On':
            return False
    except OSError:
        pass
    ps = subprocess.run(['ps', '-eo', 'args'], capture_output=True, text=True).stdout
    return not any(line.startswith('/usr/libexec/kscreenlocker_greet') for line in ps.splitlines())


def wait_for_screen(need=3):
    good = 0
    while good < need:
        if screen_ok():
            good += 1
            time.sleep(2)
        else:
            good = 0
            print(time.strftime('%T'), 'screen locked or off, waiting', flush=True)
            time.sleep(20)


def valid(out, kind, census_track):
    """A run counts only when every shot was taken (`ok`), the player was inside the window of its place (laps 0, the distance within the 250 m the tool allows) and the race clock kept running."""
    try:
        data = json.loads((out / 'e.json').read_text())
    except (OSError, ValueError):
        return False, 'no e.json'
    if data.get('errors'):
        return False, 'engine errors: %s' % data['errors'][:1]
    shots = data['shots']
    if not shots or not all(s.get('ok') for s in shots):
        return False, 'a shot failed: %s' % [s['name'] for s in shots if not s.get('ok')]
    times = [s['race_t'] for s in shots if s.get('race_t') is not None]
    if any(b < a for a, b in zip(times, times[1:])):
        return False, 'the race clock went backwards'
    if kind != 'field':
        for s in shots:
            if s['kind'] == 'd' and not (s['value'] <= (s.get('distance') or -1) <= s['value'] + 250):
                return False, '%s: the kart was at %s m, not near %d m' % (s['name'], s.get('distance'), s['value'])
    return True, 'ok'


def run_one(track, size, mode, kind, out, extra_weather, kart):
    plan = plan_for(track, kind, load_census(track))
    cmd = [sys.executable, str(ROOT / 'tools' / 'vfx_razor_look.py'), 'run', '--out', str(out), '--label', 'e', '--track', track, '--size', size, '--plan', plan, '--kart', str(kart)]
    extra = ['racing.cap_comfort=1'] + (['racing.menu_probe=1', 'racing.menu_reduced=3'] if mode == 'reduced' else []) + extra_weather
    cmd += ['--extra', *extra]
    if extra_weather:
        cmd += ['--weather', 'on']              # (tools/vfx_razor_look.py puts racing.weather=off first and the first of two settings of a key wins)
    for attempt in (1, 2, 3):
        wait_for_screen()
        print('attempt %d:' % attempt, ' '.join(cmd[2:7]), flush=True)
        began = time.time()
        proc = subprocess.Popen(cmd, cwd=ROOT)
        tainted = False
        while proc.poll() is None:
            time.sleep(2)
            if not screen_ok():
                tainted = True
            # a lap of 2.6 km at the AI's pace is about 130 s of race; a run that needs more than 12 minutes of wall time has stalled
            if time.time() - began > 720:
                proc.send_signal(signal.SIGINT)          # (the Engine context manager takes its display and its engine down on an interrupt)
                try:
                    proc.wait(30)
                except subprocess.TimeoutExpired:
                    proc.kill()
                tainted = True
                break
        ok, why = valid(Path(out), kind, track)
        print('RESULT %s attempt %d exit %s tainted=%s valid=%s (%s)' % (out, attempt, proc.returncode, tainted, ok, why), flush=True)
        if ok and not tainted:
            return 0
        shutil.rmtree(out, ignore_errors=True)
    return 1


ROUTE_RAMPS = {'razorline_riot': 'catwalk_cut', 'cathedral_of_ash': 'broken_gallery', 'machine_reign': 'broken_bridge', 'frostfire_run': 'hellfire_leap'}
REVIEW_OFFSETS = {'route': [0.4, 0.9, 1.4, 1.8, 2.2, 2.7, 3.3, 4.2], 'pit': [0.4, 1.5, 3.0, 4.5, 6.0, 8.0, 10.0, 12.0]}


def review_run(track, size, mode, kind, out):
    """A review start (the game's own, game/main/review.lua): the race is running from the first frame, the player is on the shortcut route (or in the pit lane) and drives on; one picture per
    offset after the first race clock reading. The shots are named `<kind>_<seconds>`."""
    sys.path.insert(0, str(ROOT / 'tools'))
    from dev_lib.common import Blocked, Engine, ensure_private_netns, write_json
    from dev_lib.capture_studio import BASE, screenshot
    import vfx_razor_look as look
    ensure_private_netns([sys.executable, *sys.argv])
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    size_t = tuple(int(v) for v in size.split('x'))
    start = ['racing.review_route=%s:6' % ROUTE_RAMPS[track], 'racing.review_speed=22'] if kind == 'route' else ['racing.review_pit=10', 'racing.review_speed=18']
    configs = [*BASE, 'racing.track=' + track, 'racing.difficulty=warm_up', 'racing.weather=off', 'racing.cap_log=1', 'racing.cap_plan=0:chase', 'racing.cap_comfort=1', *start]
    if mode == 'reduced':
        configs += ['racing.menu_probe=1', 'racing.menu_reduced=3']
    shots = []
    with Engine(out, configs=configs, size=size_t) as engine:
        engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"racing"', 240, 'the review start')
        t0 = None
        deadline = time.time() + 60
        while t0 is None and time.time() < deadline:
            cap = look.newest_cap(engine.log())
            if cap and cap.get('t') is not None:
                t0 = cap['t']
            time.sleep(.02)
        for offset in REVIEW_OFFSETS[kind]:
            deadline = time.time() + 60
            while time.time() < deadline:
                cap = look.newest_cap(engine.log())
                if cap and cap.get('t', 0) >= (t0 or 0) + offset:
                    break
                time.sleep(.02)
            png = out / ('e_%s_%s.png' % (kind, ('%g' % offset).replace('.', 'p')))
            ok = screenshot(engine, png, size_t)
            cap = look.newest_cap(engine.log())
            row = cap['k'][0] if cap else None
            shots.append({'name': png.stem, 'kind': kind, 'value': offset, 'ok': ok, 'race_t': cap and cap.get('t'), 'distance': row and row[3], 'laps': row and row[2]})
            print(png.stem, ok, shots[-1]['race_t'], flush=True)
        log = engine.log()
    (out / 'e-engine.log').write_text(log)
    errors = [l for l in log.splitlines() if l.startswith('ERROR:') and 'SOCKET: Unknown result code 19' not in l][:5]
    write_json(out / 'e.json', {'label': 'e', 'track': track, 'size': list(size_t), 'configs': configs, 'shots': shots, 'errors': errors})
    return 0


def review_one(track, size, mode, kind, out):
    for attempt in (1, 2, 3):
        wait_for_screen()
        print('attempt %d: %s %s %s %s' % (attempt, kind, track, size, mode), flush=True)
        cmd = [sys.executable, str(Path(__file__).resolve()), '_review', '--track', track, '--size', size, '--mode', mode, '--kind', kind, '--out', str(out)]
        began = time.time()
        proc = subprocess.Popen(cmd, cwd=ROOT)
        tainted = False
        while proc.poll() is None:
            time.sleep(2)
            tainted = tainted or not screen_ok()
            if time.time() - began > 300:
                proc.send_signal(signal.SIGINT)
                try:
                    proc.wait(30)
                except subprocess.TimeoutExpired:
                    proc.kill()
                tainted = True
                break
        ok, why = valid(Path(out), 'field', track)
        print('RESULT %s attempt %d exit %s tainted=%s valid=%s (%s)' % (out, attempt, proc.returncode, tainted, ok, why), flush=True)
        if ok and not tainted:
            return 0
        shutil.rmtree(out, ignore_errors=True)
    return 1


def run(args):
    out = Path(args.out)
    for track in args.tracks.split(','):
        for size in args.sizes.split(','):
            for mode in args.modes.split(','):
                for kind in args.set.split(','):
                    if kind in ('route', 'pit') and kind == 'route' and track not in ROUTE_RAMPS:
                        continue
                    weather = ['racing.weather_preset=' + WET[track]] if kind == 'weather' else []
                    name = '%s/%s_%s_%s' % (track, kind, size.split('x')[1] + 'p', mode)
                    target = out / name
                    if args.resume and (target / 'e.json').exists() and valid(target, kind, track)[0]:
                        print('skip (done)', name)
                        continue
                    shutil.rmtree(target, ignore_errors=True)
                    if kind in ('route', 'pit'):
                        code = review_one(track, size, mode, kind, target)
                        print('DONE', name, code, flush=True)
                        continue
                    code = run_one(track, size, mode, 'lap' if kind == 'weather' else kind, target, weather, 8 if kind == 'field' else 1)
                    print('DONE', name, code, flush=True)
    return 0


def stale_in(run_dir):
    """The shots of a run whose picture is (nearly) the one before although the race clock moved on by a second or more: the nested window was not repainted for a while. A mean absolute difference of
    the 160 x 90 grey pictures below 17 (of 255) with a clock step above 1.0 s: moving 25 m between two pictures changes a scene by 25 and more, a repeated picture by 0 to 16."""
    import numpy as np
    from PIL import Image
    data = json.loads((Path(run_dir) / 'e.json').read_text())
    previous, found = None, []
    for s in data['shots']:
        if not s.get('ok'):
            continue
        image = np.asarray(Image.open(Path(run_dir) / (s['name'] + '.png')).convert('L').resize((160, 90)), dtype=np.float32)
        if previous is not None and s['kind'] == 'd' and (s['race_t'] or 0) - (previous[0] or 0) > 1.0 and float(np.abs(image - previous[1]).mean()) < 17:
            found.append(s)
        previous = (s['race_t'], image)
    return found


def stale(args):
    root = Path(args.root)
    total = 0
    for e in sorted(root.rglob('e.json')):
        d = json.loads(e.read_text())
        if d.get('retaken'):
            continue
        bad = stale_in(e.parent)
        if not bad:
            continue
        total += len(bad)
        print('%s: %s' % (e.parent.relative_to(root), [s['name'][2:] for s in bad]))
        if args.retake:
            parts = e.parent.name.split('_')                       # kind_720p_mode
            size = '1280x%s' % parts[1].rstrip('p')
            mode = parts[2]
            track = d['track']
            plan = ','.join('d:%d' % round(s['value']) for s in bad)
            tmp = e.parent.with_name(e.parent.name + '_retake')
            shutil.rmtree(tmp, ignore_errors=True)
            cmd = [sys.executable, str(ROOT / 'tools' / 'vfx_razor_look.py'), 'run', '--out', str(tmp), '--label', 'e', '--track', track, '--size', size, '--plan', plan, '--kart', '1',
                   '--extra', 'racing.cap_comfort=1', *(['racing.menu_probe=1', 'racing.menu_reduced=3'] if mode == 'reduced' else []), *[c for c in d['configs'] if c.startswith('racing.weather_preset=')]]
            if any(c.startswith('racing.weather_preset=') for c in d['configs']):
                cmd += ['--weather', 'on']
            wait_for_screen()
            subprocess.run(cmd, cwd=ROOT)
            try:
                new = {(s['kind'], round(s['value'])): s for s in json.loads((tmp / 'e.json').read_text())['shots'] if s.get('ok')}
            except (OSError, ValueError):
                new = {}
            for s in bad:
                key = (s['kind'], round(s['value']))
                if key in new:
                    shutil.copy(tmp / (new[key]['name'] + '.png'), e.parent / (s['name'] + '.png'))
                    s.update({k: new[key][k] for k in ('race_t', 'distance', 'laps')})
            for s in d['shots']:
                for b in bad:
                    if s['name'] == b['name']:
                        s.update({k: b[k] for k in ('race_t', 'distance', 'laps')})
            d['retaken'] = [s['name'] for s in bad]
            e.write_text(json.dumps(d, indent=1))
            shutil.rmtree(tmp, ignore_errors=True)
            print('  retaken:', d['retaken'])
    print('%d repeated pictures' % total)
    return 0


def font(size):
    from PIL import ImageFont
    for path in ('/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf', '/usr/share/fonts/liberation-sans-fonts/LiberationSans-Regular.ttf'):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def shots_of(run_dir):
    data = json.loads((Path(run_dir) / 'e.json').read_text())
    return [s for s in data['shots'] if s.get('ok')], data


def sheet(args):
    from PIL import Image, ImageDraw
    shots, data = shots_of(args.run)
    names = {}
    census = load_census(data['track'])
    for s in spots(data['track'], census):
        names['d:%d' % round(s[1])] = s[0]
    cols = args.cols
    cell = args.width // cols
    first = Image.open(Path(args.run) / (shots[0]['name'] + '.png'))
    ratio = first.height / first.width
    h = int(cell * ratio)
    rows = math.ceil(len(shots) / cols)
    img = Image.new('RGB', (cols * cell, rows * h), (20, 20, 20))
    draw = ImageDraw.Draw(img)
    f = font(max(11, cell // 45))
    for i, s in enumerate(shots):
        tile = Image.open(Path(args.run) / (s['name'] + '.png')).convert('RGB').resize((cell, h), Image.LANCZOS)
        x, y = (i % cols) * cell, (i // cols) * h
        img.paste(tile, (x, y))
        label = '%s  %s  %sm' % (s['name'].split('_', 1)[1], names.get('%s:%d' % (s['kind'], round(s['value'])), ''), '%.0f' % s['distance'] if s.get('distance') is not None else '?')
        draw.rectangle([x, y, x + cell, y + f.size + 6], fill=(0, 0, 0))
        draw.text((x + 4, y + 2), label[:90], fill=(255, 255, 255), font=f)
    img.save(args.out, quality=82)
    print(args.out, img.size)
    return 0


def pair(args):
    from PIL import Image, ImageDraw
    a, da = shots_of(args.a)
    b, db = shots_of(args.b)
    index = {(s['kind'], round(s['value'])): s for s in b}
    pairs = [(s, index[(s['kind'], round(s['value']))]) for s in a if (s['kind'], round(s['value'])) in index]
    if args.names:
        wanted = set(args.names.split(','))
        pairs = [p for p in pairs if p[0]['name'].split('_', 1)[1] in wanted]
    cell = args.width // 2
    first = Image.open(Path(args.a) / (pairs[0][0]['name'] + '.png'))
    h = int(cell * first.height / first.width)
    img = Image.new('RGB', (cell * 2, h * len(pairs)), (20, 20, 20))
    draw = ImageDraw.Draw(img)
    f = font(max(11, cell // 45))
    for i, (sa, sb) in enumerate(pairs):
        for k, (s, root) in enumerate(((sa, args.a), (sb, args.b))):
            tile = Image.open(Path(root) / (s['name'] + '.png')).convert('RGB').resize((cell, h), Image.LANCZOS)
            img.paste(tile, (k * cell, i * h))
            draw.rectangle([k * cell, i * h, k * cell + cell, i * h + f.size + 6], fill=(0, 0, 0))
            draw.text((k * cell + 4, i * h + 2), '%s %s %.0f m' % ('A' if k == 0 else 'B', s['name'].split('_', 1)[1], s.get('distance') or -1), fill=(255, 255, 255), font=f)
    img.save(args.out, quality=82)
    print(args.out, img.size)
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('spots')
    p.add_argument('track')
    p.add_argument('--census')
    r = sub.add_parser('run')
    r.add_argument('--out', required=True)
    r.add_argument('--tracks', default=','.join(TRACKS))
    r.add_argument('--sizes', default='1280x720,1280x800')
    r.add_argument('--modes', default='std,reduced')
    r.add_argument('--set', default='lap')
    r.add_argument('--resume', action='store_true')
    h = sub.add_parser('_review')
    h.add_argument('--track', required=True)
    h.add_argument('--size', required=True)
    h.add_argument('--mode', required=True)
    h.add_argument('--kind', required=True)
    h.add_argument('--out', required=True)
    t = sub.add_parser('stale')
    t.add_argument('--root', required=True)
    t.add_argument('--retake', action='store_true')
    s = sub.add_parser('sheet')
    s.add_argument('--run', required=True)
    s.add_argument('--out', required=True)
    s.add_argument('--cols', type=int, default=3)
    s.add_argument('--width', type=int, default=1920)
    q = sub.add_parser('pair')
    q.add_argument('--a', required=True)
    q.add_argument('--b', required=True)
    q.add_argument('--out', required=True)
    q.add_argument('--names')
    q.add_argument('--width', type=int, default=1920)
    args = ap.parse_args(argv)
    if args.cmd == 'spots':
        census = load_census(args.track)
        for name, metre, why in spots(args.track, census):
            print('%-44s %7.0f m  %s' % (name, metre, why))
        print('plan:', plan_for(args.track, 'lap', census))
        return 0
    if args.cmd == '_review':
        return review_run(args.track, args.size, args.mode, args.kind, args.out)
    return {'run': run, 'sheet': sheet, 'pair': pair, 'stale': stale}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
