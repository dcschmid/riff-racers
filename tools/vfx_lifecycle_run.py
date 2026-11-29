#!/usr/bin/env python3
"""Sprint 3 / AP-05: the real game, one engine, the sequence race start -> drift -> pause -> restart -> track change, several times over, with the engine's own counts.

Keys go to the PRIVATE nested display only (tools/dev_lib/xkeys.py refuses :0/:1). The race is driven by the game's autoplay (racing.autoplay=1) through the real shell route
(track select -> race setup -> loading -> opening -> countdown -> race; Pause -> RETRY -> YES; Pause -> TRACK SELECT -> YES), so the restart path and the world unload/load of the collection
proxies are the production ones. Counts come from the engine: a profiler dump every few seconds (racing.profile_census, game/main/render_benchmark.lua: rmtp_ParticleFx = effects the
engine runs right now, rmtp_GOInstances, component counters) and /scene_graph of the engine service (components that exist). The driver keeps a timeline of what it did, so every
census line belongs to a step.

  tools/vfx_lifecycle_run.py run --out DIR [--tracks iron_chorus,razorline_riot,...] [--retries 2] [--census 2]
"""
import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json  # noqa: E402
from dev_lib.xkeys import XSession  # noqa: E402
from dev_lib.capture_studio import screenshot  # noqa: E402

TRACK_ORDER = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']
PROP = re.compile(r"'(rmtp_\w+)': ([\d.]+)\s*$")
KEYS = ('rmtp_ParticleFx', 'rmtp_GOInstances', 'rmtp_Model', 'rmtp_Factory', 'rmtp_DrawCalls', 'rmtp_ParticleVertexCount', 'rmtp_Memory', 'rmtp_Resource')


class Driver:
    def __init__(self, engine, out):
        self.engine, self.out = engine, Path(out)
        self.keys = XSession(engine.x.display)
        self.timeline = []
        self.mark_pos = 0

    # -- log helpers
    def text(self, since=0):
        return self.engine.log()[since:]

    def mark(self):
        return len(self.engine.log())

    def wait(self, pattern, since=0, limit=60, what=None):
        deadline = time.monotonic() + limit
        regex = re.compile(pattern)
        while time.monotonic() < deadline:
            body = self.text(since)
            if 'ERROR:SCRIPT:' in body or 'ERROR:RESOURCE:' in body:
                raise RuntimeError('engine script/resource error: ' + body[body.find('ERROR:S') if 'ERROR:SCRIPT:' in body else body.find('ERROR:R'):][:700])
            found = regex.search(body)
            if found:
                return found
            if not self.engine.alive():
                raise RuntimeError('engine exited (%s) while waiting for %s' % (self.engine.proc.returncode, what or pattern))
            time.sleep(.05)
        raise TimeoutError('timeout waiting for %s' % (what or pattern))

    def step(self, label, **facts):
        self.timeline.append(dict(t=time.time(), label=label, **facts))
        print(time.strftime('%H:%M:%S'), label, facts or '', flush=True)

    def tap(self, name, settle=.35):
        self.keys.key(name, hold=.12)
        time.sleep(settle)

    # -- game flow
    def select_track(self, track):
        """On the track stage: Right moves along the rail until the wanted track is shown (the engine's own SHELL_TRACK line says which one that is)."""
        for _ in range(6):
            shown = re.findall(r'SHELL_TRACK id=(\w+)', self.text())
            if shown and shown[-1] == track:
                return
            self.tap('Right', .6)
        raise RuntimeError('could not select ' + track)

    def route(self, track):
        """Real shell route from the track select to the opening (same keys as tools/validation/intro_pause_probe.py route()); after leaving a race the shell is on the track stage already."""
        s = self.mark()
        views = re.findall(r'SHELL_VIEW TRACK_SELECT (\w+)', self.text())
        if not views or views[-1] != 'track':
            self.tap('Return');self.wait(r'SHELL_VIEW TRACK_SELECT track', s, 20)
        self.select_track(track)
        self.tap('Return');self.wait(r'SHELL_STATE DIFFICULTY', s, 20);time.sleep(.7)
        self.tap('Down');self.tap('Return')
        self.wait(r'RACE_INTRO phase=fly', s, 90, 'the opening after loading')

    def skip_to_race(self, since):
        time.sleep(.8)
        self.tap('Escape')
        self.wait(r'RACE_INTRO phase=racing', since, 60, 'racing after the skip')

    def pause_open(self):
        s = self.mark()
        time.sleep(.5)
        self.tap('Escape')
        self.wait(r'SHELL_STATE PAUSE', s, 10, 'pause')

    def pause_focus(self, command):
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            body = self.text()
            body = body[body.rfind('SHELL_STATE PAUSE'):]
            actions = re.findall(r'SHELL_PAUSE_ACTIONS (.+)', body)
            focus = re.findall(r'SHELL_FOCUS PAUSE (\d+)', body)
            if actions and focus:
                target = actions[-1].split('|').index(command) + 1
                now = int(focus[-1])
                if now == target:
                    return
                self.tap('Down' if now < target else 'Up', .25)
            else:
                time.sleep(.05)
        raise TimeoutError('pause entry not reached: ' + command)

    def pause_command(self, command, yes_pattern):
        self.pause_focus(command)
        s = self.mark()
        self.tap('Return')
        self.wait(r'SHELL_CONFIRM ' + command, s, 8, 'confirm dialog ' + command)
        time.sleep(.4)
        self.tap('Right')
        s = self.mark()
        self.tap('Return')
        return s

    def scene_counts(self):
        raw = urllib.request.urlopen('http://127.0.0.1:%d/scene_graph' % self.engine.port, timeout=30).read()
        graph = json.loads(raw)
        counts = {}

        def walk(node):
            counts[node.get('type')] = counts.get(node.get('type'), 0) + 1
            for child in (node.get('children') or []) + (node.get('components') or []):
                walk(child)
        walk(graph)
        return {k: counts.get(k, 0) for k in ('goc', 'particlefxc', 'modelc', 'factoryc', 'collisionobjectc')}


def census_rows(log):
    rows, current = [], None
    for line in log.splitlines():
        head = re.search(r'FX_CENSUS (\d+) wall=([\d.]+) phase=(\w+) elapsed=([\d.]+) paused=(\w+)', line)
        if head:
            current = dict(n=int(head[1]), wall=float(head[2]), phase=head[3], elapsed=float(head[4]), paused=head[5])
            rows.append(current)
        elif current is not None:
            m = PROP.search(line)
            if m and m[1] in KEYS and m[1] not in current:
                current[m[1]] = float(m[2])
    return rows


def run(args):
    tracks = args.tracks.split(',') if args.tracks else TRACK_ORDER
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    configs = ['racing.boot_mode=track_select', 'racing.menu_probe=1', 'racing.intro_probe=1', 'racing.unlock_all=1', 'racing.input_debug=1', 'racing.autoplay=1', 'racing.devtools=1',
               'racing.race_seed=731', 'racing.preferences=dev-lifecycle', 'racing.profile_census=%s' % args.census, 'racing.menu_window=1280x720']
    result = dict(tracks=tracks, retries=args.retries, errors=[])
    with Engine(out, configs=configs, size=(1280, 720)) as engine:
        d = Driver(engine, out)
        try:
            d.wait(r'SHELL_STATE TRACK_SELECT', 0, 90, 'track select')
            d.step('track select reached')
            time.sleep(1.0)
            for index, track in enumerate(tracks):
                d.step('start', track=track)
                s = d.mark()
                d.route(track)
                d.step('opening', track=track)
                d.skip_to_race(s)
                d.step('racing', track=track, scene=d.scene_counts())
                try:
                    d.wait(r'"event":"drift_start"', s, args.drift_wait, 'a drift')
                    time.sleep(1.5)
                    d.step('drift', track=track)
                except TimeoutError:
                    d.step('no drift within %d s' % args.drift_wait, track=track)
                d.pause_open()
                d.step('paused', track=track)
                time.sleep(2.0)
                d.pause_focus('resume')
                d.tap('Return')                                  # RESUME RACE
                time.sleep(2.0)
                d.step('resumed', track=track)
                for retry in range(1, args.retries + 1):
                    d.pause_open()
                    s = d.pause_command('retry', None)
                    d.wait(r'RACE_INTRO phase=fly', s, 60, 'the opening after RETRY')
                    d.step('restart %d opening' % retry, track=track)
                    d.skip_to_race(s)
                    time.sleep(3.0)
                    shot = out / ('%s_restart%d.png' % (track, retry))
                    screenshot(engine, shot, (1280, 720))
                    d.step('restart %d racing' % retry, track=track, scene=d.scene_counts())
                    time.sleep(4.0)
                if index + 1 < len(tracks) or args.final_leave:
                    d.pause_open()
                    s = d.pause_command('track_select', None)
                    d.wait(r'SHELL_STATE TRACK_SELECT', s, 60, 'track select after leaving')
                    d.step('left for track select', track=track)
                    time.sleep(1.5)
            d.step('sequence done')
        except Exception as error:  # noqa: BLE001 - a step that cannot be done is a result
            result['errors'].append(repr(error))
            d.step('FAILED', error=repr(error))
        result['timeline'] = d.timeline
        time.sleep(float(args.census) + 1)
        log = engine.log()
    rows = census_rows(log)
    result['census'] = rows
    result['host'] = {k: host_facts(log)[k] for k in ('gpu', 'graphics_backend', 'engine_version')}
    result['log_problems'] = [l for l in log.splitlines() if re.match(r'(ERROR|WARNING):', l) and 'SOCKET: Unknown result code 19' not in l and 'gamepad' not in l][:20]
    write_json(out / 'lifecycle-run.json', result)
    print('census rows', len(rows), 'errors', result['errors'], 'log problems', len(result['log_problems']))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('run')
    p.add_argument('--out', required=True)
    p.add_argument('--tracks')
    p.add_argument('--retries', type=int, default=2)
    p.add_argument('--census', default='2')
    p.add_argument('--drift-wait', type=int, default=45)
    p.add_argument('--final-leave', action='store_true')
    args = parser.parse_args()
    try:
        ensure_private_netns([sys.executable, *sys.argv])
        run(args)
    except Blocked as blocked:
        print('BLOCKED:', blocked)
        sys.exit(2)


if __name__ == '__main__':
    main()
