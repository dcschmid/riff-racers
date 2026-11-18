#!/usr/bin/env python3
"""UI baseline measurements for Sprint 2 / package 00 (docs/engineering/ui-ux-sprint-2/10-performance.md).

    ui_baseline.py race --track iron_chorus --size 1280x800 --name R1 --out DIR [--seconds 60]
    ui_baseline.py menu --size 1280x800 --name M1 --out DIR [--dwell 22] [--reps 5]

Runs a DEBUG engine inside the private nested Xwayland and the private network namespace of ./tools/dev (tools/dev_lib), exactly like
`./tools/dev perf`. Frame times come from the in-game RR_PERF sampler (racing.devtools_perf=1, wall-clock deltas between update() calls, 5 s
windows, percentiles = medians over windows). Shell states, node counts and input acknowledgements come from the racing.menu_probe=1 markers.
Latency = monotonic clock at X key-down (XTest) to the first moment the poller (2 ms) sees the marker line in the engine log file: the
logic latency of the state machine, NOT the time to the last pixel of an animation (animations have their own, designed durations).
"""
import argparse
import json
import os
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path('/home/danielschmid/dev/github/riff-racers')
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib import perf                                                         # noqa: E402
from dev_lib.common import Engine, ensure_private_netns, write_json, host_facts  # noqa: E402
from dev_lib.xkeys import XSession                                               # noqa: E402

DEV = ['racing.devtools=1', 'racing.devtools_perf=1']
BINDING = {'Return': 'start', 'Escape': 'back', 'Down': 'brake', 'Up': 'throttle', 'space': 'drift', 'Right': 'right', 'Left': 'left'}


def conditions():
    out = {'loadavg': Path('/proc/loadavg').read_text().split()[:3]}
    for key, path in (('governor', 'cpu0/cpufreq/scaling_governor'), ('max_khz', 'cpu0/cpufreq/scaling_max_freq')):
        try:
            out[key] = Path('/sys/devices/system/cpu/' + path).read_text().strip()
        except OSError:
            out[key] = None
    try:
        import subprocess
        sensors = subprocess.run(['sensors'], capture_output=True, text=True, timeout=5).stdout
        match = re.search(r'Tctl:\s+\+([\d.]+)', sensors)
        out['tctl_c'] = float(match[1]) if match else None
        fans = re.findall(r'fan\d+:\s+(\d+) RPM', sensors)
        out['fan_rpm'] = [int(v) for v in fans]
    except Exception:  # noqa: BLE001 - sensors are optional context
        out['tctl_c'] = None
    return out


# ---------------------------------------------------------------- race
def race(args):
    size = tuple(int(v) for v in args.size.split('x'))
    out = Path(args.out)
    result = {'mode': 'race', 'size': args.size, 'track': args.track, 'before': conditions()}
    result['run'] = perf.measure(out, args.name, configs=DEV, seconds=args.seconds, track=args.track, size=size)
    result['after'] = conditions()
    write_json(out / (args.name + '.json'), result)
    frames = result['run'].get('frames', {})
    print(args.name, args.track, args.size, json.dumps({k: frames.get(k) for k in ('avg_fps', 'median_frametime_ms', 'p99_ms_median_of_windows', 'max_frame_ms')}),
          'cpu', result['run'].get('cpu_cores_total'), 'rss', result['run'].get('rss_mib_start_end'), flush=True)


# ---------------------------------------------------------------- menu journey
class Journey:
    def __init__(self, engine, xs):
        self.engine, self.xs, self.pos, self.buf, self.events = engine, xs, 0, '', []   # events: (monotonic, epoch, line)

    def poll(self):
        try:
            with open(self.engine.log_path, 'rb') as handle:
                handle.seek(self.pos)
                data = handle.read()
        except FileNotFoundError:
            return
        if not data:
            return
        self.pos += len(data)
        now, epoch = time.monotonic(), time.time()
        parts = (self.buf + data.decode(errors='replace')).split('\n')
        self.buf = parts.pop()
        self.events.extend((now, epoch, line) for line in parts)

    def mark(self):
        self.poll()
        return len(self.events)

    def find(self, pattern, since):
        rx = re.compile(pattern)
        for i in range(since, len(self.events)):
            match = rx.search(self.events[i][2])
            if match:
                return self.events[i], i, match
        return None

    def wait(self, pattern, since, timeout=30):
        deadline = time.monotonic() + timeout
        while True:
            self.poll()
            found = self.find(pattern, since)
            if found:
                return found
            if not self.engine.alive():
                raise RuntimeError('engine exited while waiting for ' + pattern)
            if time.monotonic() > deadline:
                raise TimeoutError('no log line matching ' + pattern)
            time.sleep(.002)

    def code(self, name):
        return self.xs.x.XKeysymToKeycode(self.xs.display, self.xs.x.XStringToKeysym(name.encode()))

    def down(self, name):
        self.xs.xt.XTestFakeKeyEvent(self.xs.display, self.code(name), 1, 0)
        self.xs.x.XFlush(self.xs.display)

    def up(self, name):
        self.xs.xt.XTestFakeKeyEvent(self.xs.display, self.code(name), 0, 0)
        self.xs.x.XFlush(self.xs.display)

    def press(self, key, pattern, timeout=20, settle=.35):
        """Key down -> first log line matching `pattern`. The key is released after the marker or after 0.3 s (menu key repeat starts at 0.32 s)."""
        since = self.mark()
        t0 = time.monotonic()
        self.down(key)
        hit = None
        released = False
        deadline = t0 + timeout
        while hit is None:
            self.poll()
            hit = self.find(pattern, since)
            if hit is None and not released and time.monotonic() - t0 > .30:
                self.up(key)
                released = True
            if hit is None and (not self.engine.alive() or time.monotonic() > deadline):
                if not released:
                    self.up(key)
                raise TimeoutError('%s: no marker %s' % (key, pattern))
            if hit is None:
                time.sleep(.002)
        if not released:
            self.up(key)
        latency = (hit[0][0] - t0) * 1000.0
        time.sleep(settle)
        self.poll()
        return latency, hit

    def sleep(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.poll()
            time.sleep(.1)

    def windows(self, start_epoch, end_epoch):
        rows = []
        for _, _, line in self.events:
            match = re.search(r'RR_PERF (\{.*\})', line)
            if match:
                row = json.loads(match[1])
                if row['w'] - row['span_s'] >= start_epoch and row['w'] <= end_epoch + .3:
                    rows.append(row)
        return rows

    def scene(self, name, dwell, settle=2.0):
        """Sit in the current state: settle (entrance animation, first frames), then a measured dwell window."""
        pid = self.engine.proc.pid
        self.sleep(settle)
        t_epoch, wall0, c0, d0, r0 = time.time(), time.monotonic(), perf.cpu_ticks(pid), perf.drm(pid), perf.rss_kib(pid)
        self.sleep(dwell)
        self.poll()
        t1, wall1, c1, d1, r1 = time.time(), time.monotonic(), perf.cpu_ticks(pid), perf.drm(pid), perf.rss_kib(pid)
        wall = wall1 - wall0
        out = {'scene': name, 'dwell_s': round(wall, 1), 'frames': perf.summarize_frames(self.windows(t_epoch, t1)),
               'cpu_cores_total': round((c1[0] - c0[0]) / perf.HZ / wall, 3), 'cpu_cores_main_thread': round((c1[1] - c0[1]) / perf.HZ / wall, 3),
               'rss_mib': round(r1 / 1024, 1)}
        if d0 and d1:
            out['gpu_gfx_busy_pct'] = round((d1['gfx_ns'] - d0['gfx_ns']) / 1e9 / wall * 100, 1)
        return out


def stats(values):
    values = sorted(values)
    if not values:
        return None
    return {'n': len(values), 'min_ms': round(values[0], 1), 'median_ms': round(statistics.median(values), 1),
            'p90_ms': round(values[min(len(values) - 1, int(len(values) * .9))], 1), 'max_ms': round(values[-1], 1)}


def main_focus(j, command_part):
    """Move the main-menu focus (Down presses, each timed) onto the first action whose name contains `command_part`."""
    j.poll()
    actions = [e for e in j.events if 'SHELL_MAIN_ACTIONS' in e[2]]
    focus = [e for e in j.events if re.search(r'SHELL_FOCUS MAIN_MENU \d+', e[2])]
    names = actions[-1][2].split('SHELL_MAIN_ACTIONS ', 1)[1].strip().split('|')
    index = next(i for i, n in enumerate(names) if command_part in n) + 1
    current = int(re.search(r'MAIN_MENU (\d+)', focus[-1][2])[1])
    steps = []
    for _ in range((index - current) % len(names)):
        nxt = (current % len(names)) + 1
        latency, _hit = j.press('Down', r'SHELL_FOCUS MAIN_MENU %d\b' % nxt)
        steps.append(latency)
        current = nxt
    return steps, names


def menu(args):
    size = tuple(int(v) for v in args.size.split('x'))
    out = Path(args.out)
    config = ['racing.preferences=dev-ui-baseline-%s-%d' % (args.name, os.getpid()), 'racing.menu_probe=1', 'engine.max_time_step=0.05', *DEV]
    result = {'mode': 'menu', 'size': args.size, 'configs': config, 'before': conditions(), 'scenes': [], 'latency_ms': {}, 'notes': []}
    lat = {k: [] for k in ('title_to_main_menu', 'main_menu_to_track_select', 'track_select_to_difficulty', 'difficulty_to_track_select', 'track_select_to_main_menu',
                           'main_menu_to_settings', 'settings_to_main_menu', 'focus_move_main_menu', 'intro_skip')}
    with Engine(out / args.name, configs=config, size=size) as engine:
        xs = XSession(engine.x.display)
        j = Journey(engine, xs)
        # ---- boot and intro
        first = j.wait(r'SHELL_STATE INTRO', 0, 120)
        result['boot_to_intro_s'] = round(first[0][0] - engine.started_at, 2)
        result['scenes'].append(j.scene('INTRO (first 6 s)', 0, settle=6))
        latency, _ = j.press('Escape', r'SHELL_STATE TITLE')
        lat['intro_skip'].append(latency)
        result['scenes'].append(j.scene('TITLE (3D showcase behind the logo)', args.dwell, settle=2.5))
        latency, _ = j.press('Return', r'SHELL_STATE MAIN_MENU')
        lat['title_to_main_menu'].append(latency)
        result['scenes'].append(j.scene('MAIN_MENU', args.dwell, settle=2.0))
        # ---- play path, first (cold) round with dwell
        steps, names = main_focus(j, 'play')
        lat['focus_move_main_menu'] += steps
        result['main_menu_actions'] = names
        for rep in range(args.reps):
            long = rep == 0
            latency, _ = j.press('Return', r'SHELL_VIEW TRACK_SELECT track')
            lat['main_menu_to_track_select'].append(latency)
            if long:
                result['scenes'].append(j.scene('TRACK_SELECT (stage track)', args.dwell, settle=2.0))
            else:
                j.sleep(1.2)
            latency, _ = j.press('Return', r'SHELL_STATE DIFFICULTY')
            lat['track_select_to_difficulty'].append(latency)
            if long:
                result['scenes'].append(j.scene('DIFFICULTY', args.dwell, settle=1.5))
            else:
                j.sleep(1.0)
            latency, _ = j.press('Escape', r'SHELL_VIEW TRACK_SELECT track')
            lat['difficulty_to_track_select'].append(latency)
            j.sleep(1.0)
            latency, _ = j.press('Escape', r'SHELL_STATE MAIN_MENU')
            lat['track_select_to_main_menu'].append(latency)
            j.sleep(1.0)
        # ---- settings
        steps, _ = main_focus(j, 'settings')
        lat['focus_move_main_menu'] += steps
        for rep in range(args.reps):
            if rep:  # leaving SETTINGS resets the main-menu focus to the first entry: move to SETTINGS again before Enter
                steps, _ = main_focus(j, 'settings')
                lat['focus_move_main_menu'] += steps
            latency, _ = j.press('Return', r'SHELL_STATE SETTINGS')
            lat['main_menu_to_settings'].append(latency)
            if rep == 0:
                result['scenes'].append(j.scene('SETTINGS', args.dwell, settle=2.0))
            else:
                j.sleep(1.2)
            latency, _ = j.press('Escape', r'SHELL_STATE MAIN_MENU')
            lat['settings_to_main_menu'].append(latency)
            j.sleep(1.0)
        # ---- focus moves inside the main menu (Up/Down, timed)
        for _ in range(args.reps):
            for key, step in (('Down', 1), ('Up', -1)):
                j.poll()
                focus = [e for e in j.events if re.search(r'SHELL_FOCUS MAIN_MENU \d+', e[2])]
                current = int(re.search(r'MAIN_MENU (\d+)', focus[-1][2])[1])
                nxt = (current - 1 + step) % len(names) + 1
                latency, _ = j.press(key, r'SHELL_FOCUS MAIN_MENU %d\b' % nxt)
                lat['focus_move_main_menu'].append(latency)
        # ---- race start: Quick Race -> Track Select -> Difficulty -> confirm
        steps, _ = main_focus(j, 'play')
        j.press('Return', r'SHELL_VIEW TRACK_SELECT track')
        j.sleep(1.5)
        j.press('Return', r'SHELL_STATE DIFFICULTY')
        j.sleep(1.5)
        since = j.mark()
        t_confirm = time.monotonic()
        latency, loading = j.press('Return', r'SHELL_STATE RACE_LOADING')
        result['race_start'] = {'confirm_to_RACE_LOADING_ms': round(latency, 1)}
        intro = j.wait(r'SHELL_STATE RACE_INTRO', since, 120)
        result['race_start']['confirm_to_RACE_INTRO_s'] = round(intro[0][0] - t_confirm, 3)
        result['race_start']['note'] = 'RACE_LOADING -> RACE_INTRO is the race collection load (proxy load + world build)'
        j.sleep(.8)
        t_skip = time.monotonic()
        j.press('Escape', r'SHELL_STATE RACE\Z', settle=0)
        racing = j.wait(r'SHELL_RACE_PHASE racing', since, 90)
        result['race_start']['intro_skip_to_racing_s'] = round(racing[0][0] - t_skip, 3)
        result['race_start']['confirm_to_racing_s'] = round(racing[0][0] - t_confirm, 3)
        nodes = j.find(r'HUD_NODES (\d+)', since)
        result['hud_nodes_at_race_start'] = int(nodes[2][1]) if nodes else None
        result['scenes'].append(j.scene('RACE (HUD, player kart idle on the grid, 12 racers)', args.dwell, settle=1.0))
        latency, _ = j.press('Escape', r'SHELL_STATE PAUSE')
        lat['race_to_pause'] = [latency]
        result['scenes'].append(j.scene('PAUSE (over the paused race)', args.dwell, settle=1.0))
        latency, _ = j.press('Escape', r'SHELL_STATE RACE\Z')
        lat['pause_to_race'] = [latency]
        j.sleep(2)
        j.poll()
        text = '\n'.join(e[2] for e in j.events)
        result['shell_nodes_max'] = {}
        for state, count in re.findall(r'SHELL_NODES (\w+) (\d+)', text):
            result['shell_nodes_max'][state] = max(int(count), result['shell_nodes_max'].get(state, 0))
        result['errors_in_log'] = {'ERROR:SCRIPT': text.count('ERROR:SCRIPT'), 'ERROR:RESOURCE': text.count('ERROR:RESOURCE'), 'WARNING': text.count('WARNING:')}
        result['host'] = {k: host_facts(engine.log())[k] for k in ('gpu', 'graphics_backend', 'engine_version')}
    result['latency_ms'] = {k: stats(v) for k, v in lat.items()}
    result['after'] = conditions()
    write_json(out / (args.name + '.json'), result)
    print(args.name, 'menu', args.size, 'done;', json.dumps({k: (v or {}).get('median_ms') for k, v in result['latency_ms'].items()}), flush=True)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('race', 'menu'):
        p = sub.add_parser(name)
        p.add_argument('--size', default='1280x800')
        p.add_argument('--name', required=True)
        p.add_argument('--out', required=True)
        if name == 'race':
            p.add_argument('--track', default='iron_chorus')
            p.add_argument('--seconds', type=float, default=60)
        else:
            p.add_argument('--dwell', type=float, default=22)
            p.add_argument('--reps', type=int, default=5)
    args = parser.parse_args()
    ensure_private_netns([sys.executable, os.path.abspath(__file__), *sys.argv[1:]])
    race(args) if args.command == 'race' else menu(args)


if __name__ == '__main__':
    main()
