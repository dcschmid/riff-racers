#!/usr/bin/env python3
"""Sprint 3 / AP-03: reproducible VFX baseline (screens, engine counters, load time, frame times) on the Radeon 890M.

Read-only against the game: it starts DEBUG engines with documented `racing.*` development switches (seed 731, autoplay, dry unless a
weather preset is named) and never writes a race state. Nothing here edits game.project; no override of it is passed.
It reuses what the project already has: tools/dev_lib (private nested Xwayland, one engine at a time, private network namespace) and
benchmarks/defold-1.14.1/run-benchmark.py (RENDER_BENCHMARK frame times, RSS/PSS, amdgpu fdinfo of the engine process, host contamination).

  tools/vfx_baseline.py facts    --out DIR                         commit, engine, archive, game.project values, host, GPUs
  tools/vfx_baseline.py stills   --out DIR [--tracks a,b] [--scenes grid,drive,...]
  tools/vfx_baseline.py profile  --out DIR [--reps 2]              engine profiler frames (draw calls, particles, component counters)
  tools/vfx_baseline.py loadtime --out DIR [--reps 3]              process start -> world built -> racing
  tools/vfx_baseline.py perf     --out DIR [--only BL-P01,...] [--reps N]   frame-time scenarios (waits for a quiet machine)
  tools/vfx_baseline.py report   --out DIR --csv FILE              one CSV row per valid perf run
  tools/vfx_baseline.py ab       --out DIR --before-root DIR [--only ..] [--reps N]   (AP-22) the SAME scenarios on two game trees, interleaved: before A, after B, then after, before ...
  tools/vfx_baseline.py abfacts  --out DIR --before-root DIR [--before-commit SHA]   (AP-22) both arms: commit, archive, engine, game.project, host, GPUs
  tools/vfx_baseline.py seconds  --out DIR --scenario VFX-03 [--min-ms 0.8]   (AP-22) per race second: where the after arm is slower (needs the per_second data of the benchmark module)
  tools/vfx_baseline.py arms     --out DIR --scenario VFX-01 --before-root DIR [--arms before,after,no_arena,...] [--reps 4]   (AP-22) effect variants of the after tree against before and after
  tools/vfx_baseline.py armsreport --out DIR --scenario VFX-01
  tools/vfx_baseline.py pool     --scenario VFX-01 --series DIR,DIR,... [--a before --b after]   (AP-22) all paired differences of several series, median with a bootstrap interval
  tools/vfx_baseline.py compare  --out DIR --csv FILE [--json FILE]   (AP-22) per scenario: median and P99 of the runs of each arm, the deltas, the warning thresholds, spikes, memory
  tools/vfx_baseline.py assemble --out DIR --images DIR            JPEG reference images + manifest (PNG originals stay under build/)

Every engine command runs inside `unshare -rn` (a debug engine's service listens on every interface). Exit 2 = BLOCKED.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, git, host_facts, sha256_file, write_json  # noqa: E402
from dev_lib.capture_studio import screenshot  # noqa: E402

ENGINE = ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'
BENCH = ROOT / 'benchmarks/defold-1.14.1/run-benchmark.py'
SEED = '731'
TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']
TRACK_NAMES = {'iron_chorus': 'Iron Chorus', 'razorline_riot': 'Razorline Riot', 'cathedral_of_ash': 'Into the Cathedral', 'machine_reign': 'Thunderforge', 'frostfire_run': 'Frostfire Run'}
# strongest precipitation each track allows (its weather profile has no heavy_rain on Cathedral): a preset, or a weather state where no preset exists
WEATHER = {'iron_chorus': 'racing.weather_preset=heavy_rain', 'razorline_riot': 'racing.weather_preset=heavy_rain', 'cathedral_of_ash': 'racing.weather_state=rain',
           'machine_reign': 'racing.weather_preset=heavy_rain', 'frostfire_run': 'racing.weather_preset=heavy_snow'}
COMMON = ['racing.race_seed=' + SEED, 'racing.difficulty=headliner']          # 12 drivers; the same seed makes the grid and the AI field identical in every run
# Frame-time scenarios. BL = baseline. 5 runs for the representative reference scene, 3 for the rest (AP-03: at least 3, preferably 5).
PERF = [
    dict(id='BL-P01', track='iron_chorus', res='1280x800', reps=5, title='Iron Chorus dry (reference scene)'),
    dict(id='BL-P02', track='razorline_riot', res='1280x800', reps=3, title='Razorline Riot dry'),
    dict(id='BL-P03', track='cathedral_of_ash', res='1280x800', reps=3, title='Into the Cathedral dry'),
    dict(id='BL-P04', track='machine_reign', res='1280x800', reps=3, title='Thunderforge dry'),
    dict(id='BL-P05', track='frostfire_run', res='1280x800', reps=3, title='Frostfire Run dry, 12 drivers incl. Imani'),
    dict(id='BL-P06', track='iron_chorus', res='1280x720', reps=3, title='Iron Chorus dry 1280x720'),
    dict(id='BL-P07', track='frostfire_run', res='1280x720', reps=3, title='Frostfire Run dry 1280x720'),
    dict(id='BL-P08', track='frostfire_run', res='1280x800', reps=3, title='Frostfire Run heavy snow', configs=['racing.weather_preset=heavy_snow', 'racing.weather_log=1']),
    dict(id='BL-P09', track='machine_reign', res='1280x800', reps=3, title='Thunderforge heavy rain', configs=['racing.weather_preset=heavy_rain', 'racing.weather_log=1']),
    dict(id='BL-P10', track='iron_chorus', res='1280x800', reps=3, title='Iron Chorus heavy rain', configs=['racing.weather_preset=heavy_rain', 'racing.weather_log=1']),
    dict(id='BL-P11', track='iron_chorus', res='1280x800', reps=3, title='Iron Chorus grid of 12, static (no racing)', static=True),
]


def utc_stamp():
    return time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())


def machine_state():
    """Lock / idle state and load. A locked or sleeping desktop throttles the nested Xwayland (feedback_screen_lock_throttles_nested_xwayland)."""
    state = {}
    user = os.environ.get('USER') or os.environ.get('LOGNAME') or ''
    rows = [line.split() for line in subprocess.run(['loginctl', '--no-legend', 'list-sessions'], capture_output=True, text=True).stdout.splitlines()]
    session = next((row[0] for row in rows if user and user in row), None)
    if session:
        out = subprocess.run(['loginctl', 'show-session', session, '-p', 'LockedHint', '-p', 'IdleHint'], capture_output=True, text=True).stdout
        state.update(dict(line.split('=', 1) for line in out.split() if '=' in line))
    greeter = False
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit():
            try:
                if (entry / 'comm').read_text().startswith('kscreenlocker_g'):
                    greeter = True
            except OSError:
                pass
    state['greeter_running'] = greeter
    state['load1'] = float(Path('/proc/loadavg').read_text().split()[0])
    state['screen_ok'] = state.get('LockedHint') != 'yes' and not greeter
    return state


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT, **kw)


def game_project_values():
    """Read-only: the capacity-relevant keys of game.project as committed (never written by this tool)."""
    keep = {('display', k) for k in ('width', 'height', 'fullscreen', 'vsync', 'swap_interval', 'samples')} | {
        ('particle_fx', 'max_count'), ('particle_fx', 'max_particle_count'), ('particle_fx', 'max_emitter_count'), ('model', 'max_count'), ('factory', 'max_count'),
        ('collection', 'max_instances'), ('resource', 'max_resources'), ('light', 'max_count'), ('collection_proxy', 'max_count'), ('engine', 'fixed_update_frequency'),
        ('physics', 'max_collision_object_count'), ('sound', 'max_component_count'), ('sound', 'max_sound_instances')}
    values, section = {}, None
    for line in (ROOT / 'game.project').read_text().splitlines():
        head = re.match(r'\[(\w+)\]', line)
        if head:
            section = head[1]
        elif '=' in line and section:
            key, value = [s.strip() for s in line.split('=', 1)]
            if (section, key) in keep:
                values['%s.%s' % (section, key)] = value
    values['particle_fx.max_emitter_count'] = values.get('particle_fx.max_emitter_count', 'not set (engine default 64)')
    return values


def facts(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    gpus = run(['sh', '-c', 'lspci | grep -i -E "vga|display|3d"']).stdout.strip().splitlines()
    vk = run(['sh', '-c', 'vulkaninfo --summary 2>/dev/null | grep -E "deviceName|driverInfo|apiVersion"']).stdout.strip().splitlines()
    cpu = {}
    for key in ('scaling_governor', 'scaling_max_freq', 'energy_performance_preference'):
        path = Path('/sys/devices/system/cpu/cpu0/cpufreq/' + key)
        cpu[key] = path.read_text().strip() if path.exists() else 'NOT MEASURED'
    default = run(['sh', '-c', "glxinfo -B 2>/dev/null | grep -E 'Device:|Version:|Accelerated:'"]).stdout.strip().splitlines()
    status = git('status', '--porcelain')
    data = dict(
        stamp=utc_stamp(), commit=git('rev-parse', 'HEAD'), subject=git('log', '-1', '--format=%s'), branch=git('branch', '--show-current'), working_tree_clean=status == '',
        tracked_changes=status.splitlines()[:10],
        defold=json.loads((ROOT / 'tools/defold-version.json').read_text()),
        engine=dict(path=str(ENGINE.relative_to(ROOT)), sha256=sha256_file(ENGINE), mtime=time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(ENGINE.stat().st_mtime))),
        archive=dict(arcd_sha256=sha256_file(ROOT / 'build/default/game.arcd'), dmanifest_sha256=sha256_file(ROOT / 'build/default/game.dmanifest'),
                     projectc_sha256=sha256_file(ROOT / 'build/default/game.projectc'),
                     mtime=time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime((ROOT / 'build/default/game.arcd').stat().st_mtime))),
        game_project_sha256=sha256_file(ROOT / 'game.project'), game_project_matches_head=run(['git', 'diff', '--quiet', 'HEAD', '--', 'game.project']).returncode == 0,
        game_project_values=game_project_values(), host=host_facts(), cpu=cpu, gpus_lspci=gpus, vulkan_devices=vk, default_gl_renderer=default,
        session=dict(type=os.environ.get('XDG_SESSION_TYPE'), machine_state=machine_state()),
        notes=['vsync/frame limit of the perf scenarios: set OFF by tools/render_audit/benchmark.py (display.vsync=0, racing.vsync=0, racing.frame_limit=0)',
               'quality tier HIGH, dynamic resolution OFF (benchmark.py defaults); stills run with the player profile defaults of racing.preferences=dev-baseline'])
    write_json(out / 'environment.json', data)
    print(json.dumps({k: data[k] for k in ('commit', 'working_tree_clean', 'game_project_matches_head')}), flush=True)


# --- stills ---------------------------------------------------------------------------------------------------------------------------------

def pick_nodes(track):
    """Racing-line node next to the first crowd entry of the track, a node just before the finish line, from the committed track data."""
    base = {'iron_chorus': 'game/worlds/metal', 'razorline_riot': 'game/worlds/metal/razorline_riot', 'cathedral_of_ash': 'game/worlds/metal/cathedral_of_ash',
            'machine_reign': 'game/worlds/metal/machine_reign', 'frostfire_run': 'game/worlds/metal/frostfire_run'}[track]
    points = json.loads((ROOT / base / 'track.json').read_text())['points']
    life = json.loads((ROOT / base / 'life.json').read_text())
    node, best = None, None
    for e in life:                                  # the crowd entry that stands closest to the racing line: its stands are the ones the camera can see
        if e['asset'].startswith('crowd-'):
            for i, p in enumerate(points):
                d = (p['x'] - e['position'][0]) ** 2 + (p['z'] - e['position'][2]) ** 2
                if best is None or d < best:
                    best, node = d, i
    return dict(crowd_node=node, finish_node=len(points) - 7, nodes=len(points))


class Taker:
    """Takes stills of one engine session at event-driven moments. Triggers are read from the engine log only."""

    def __init__(self, engine, out_dir, size):
        self.engine, self.out, self.size = engine, Path(out_dir), size
        self.pos = 0
        self.t_racing = None
        self.race_t = 0.0
        self.taken, self.pending, self.armed = {}, [], {}

    def feed(self):
        log = self.engine.log()
        end = log.rfind('\n') + 1                    # only complete lines: a half-written line is read on the next call
        chunk, self.pos = log[self.pos:end], max(self.pos, end)
        for line in chunk.splitlines():
            if 'RR_EV {' in line:
                try:
                    event = json.loads(line[line.index('RR_EV {') + 6:])
                except ValueError:
                    continue
                yield event
            elif 'SCRIPT: CAP {' in line:             # the keys of a CAP sample come in no fixed order: parse it
                try:
                    self.race_t = float(json.loads(line[line.index('CAP {') + 4:]).get('t', self.race_t))
                except ValueError:
                    pass

    def run(self, shots, limit_s, name):
        """shots: dict name -> ('phase', phase, delay) | ('event', kind, delay) | ('race_t', seconds)."""
        started = time.time()
        todo = dict(shots)
        while todo or self.pending:
            for event in self.feed():
                kind = event.get('event')
                for shot, spec in list(todo.items()):
                    if spec[0] == 'phase' and kind == 'phase' and event.get('phase') == spec[1]:
                        self.pending.append((time.time() + spec[2], shot)); del todo[shot]
                    elif spec[0] == 'event' and kind == spec[1] and event.get('driver_id', 1) == 1:
                        self.pending.append((time.time() + spec[2], shot)); del todo[shot]
                if kind == 'phase' and event.get('phase') == 'racing' and self.t_racing is None:
                    self.t_racing = time.time()
            for shot, spec in list(todo.items()):
                if spec[0] == 'race_t' and self.race_t >= spec[1]:
                    self.pending.append((time.time(), shot)); del todo[shot]
            for due, shot in sorted(self.pending):
                if time.time() >= due:
                    dest = self.out / ('%s.png' % shot)
                    ok = screenshot(self.engine, dest, self.size)
                    self.taken[shot] = dict(file=dest.name if ok else None, race_t=self.race_t, wall_since_racing=round(time.time() - (self.t_racing or started), 2), ok=ok)
                    self.pending.remove((due, shot))
            if not self.engine.alive():
                break
            if time.time() - started > limit_s:
                break
            time.sleep(.05)
        for shot in todo:
            self.taken[shot] = dict(file=None, ok=False, reason='trigger %r did not occur within %d s of the session' % (shots[shot], limit_s))
        return self.taken


def session(out, track, label, extra, shots, limit_s, size=(1280, 720)):
    folder = Path(out) / track / label
    folder.mkdir(parents=True, exist_ok=True)
    configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.devtools=1', 'racing.preferences=dev-baseline', 'racing.track=' + track, 'racing.cap_log=1', *COMMON, *extra]
    configs = ['%s=%s' % kv for kv in dict(c.split('=', 1) for c in configs).items()]       # Defold takes the first occurrence: let a scene override a default
    result = dict(session=label, track=track, configs=configs)
    wall0 = time.time()
    with Engine(folder, configs=configs, size=size) as engine:
        engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"(countdown|racing)"', 240, 'race start')
        taker = Taker(engine, folder, size)
        result['to_first_phase_s'] = round(time.time() - wall0, 2)
        result['shots'] = taker.run(shots, limit_s, label)
        log = engine.log()
    result['host'] = {k: host_facts(log)[k] for k in ('gpu', 'graphics_backend', 'engine_version')}
    result['weather_effective'] = re.findall(r'"weather":"(\w+)"', log)[:1] + re.findall(r'"event":"weather_change"[^}]*', log)[:3]
    result['screen_ok_after'] = machine_state()['screen_ok']
    write_json(folder / 'session.json', result)
    return result


def stills(args):
    out = Path(args.out) / 'stills'
    wanted = set(args.scenes.split(',')) if args.scenes else None
    tracks = args.tracks.split(',') if args.tracks else TRACKS
    manifest_path = Path(args.out) / 'stills-manifest.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else []       # resume: sessions that ran to their end are kept (a trigger that never came is a result)
    redo = set(args.redo.split(',')) if args.redo else set()                                  # sessions to take again although they ran
    rerun = lambda m: m['track'] in tracks and m['session'] in redo                            # only the selected tracks are touched
    done = {(m['track'], m['session']) for m in manifest if m.get('shots') and not m.get('error') and not rerun(m)}
    manifest = [m for m in manifest if (m['track'], m['session']) in done or m['track'] not in tracks]
    for track in tracks:
        nodes = pick_nodes(track)
        plans = [
            ('dry', [], {'grid': ('phase', 'countdown', 2.2), 'launch': ('phase', 'racing', 1.4), 'drive': ('race_t', 20.0), 'drift': ('event', 'drift_start', .7),
                         'jump': ('event', 'jump', .35), 'landing': ('event', 'jump_landing', .1)}, 130),
            ('weather', [WEATHER[track], 'racing.weather_log=1', 'racing.cap_plan=0:chase;24:low'], {'weather_chase': ('race_t', 18.0), 'weather_low': ('race_t', 32.0)}, 70),
            ('finish', ['racing.review_node=%d' % nodes['finish_node'], 'racing.review_speed=20'], {'finish_line': ('race_t', 1.5)}, 40),
        ]
        if nodes['crowd_node'] is not None:       # 8 nodes before the crowd, high chase camera: the stands are ahead and in view
            plans.append(('crowd', ['racing.review_node=%d' % ((nodes['crowd_node'] - 8) % nodes['nodes']), 'racing.review_speed=8', 'racing.cap_plan=0:high'], {'crowd': ('race_t', 2.5)}, 40))
        # pit lane: no autoplay (the pilot steered the parked-field review start into the wall), the kart rolls straight along the lane; weather off like every dry scene
        plans.append(('pit', ['racing.autoplay=0', 'racing.weather=off', 'racing.review_pit=40', 'racing.review_speed=5', 'racing.cap_plan=0:pit;3:pit_high'],
                      {'pit_lane': ('race_t', 1.5), 'pit_lane_high': ('race_t', 4.5)}, 40))
        for label, extra, shots, limit in plans:
            shots = {k: v for k, v in shots.items() if not wanted or k in wanted}
            if not shots or (track, label) in done:
                continue
            attempts = []
            for attempt in range(1, 4):         # the debug engine sometimes aborts while starting (profiler assertion, see 09-performance-baseline.md): start again
                state = machine_state()
                if not state['screen_ok']:
                    raise Blocked('screen locked or lock greeter running: nested Xwayland would be throttled (%s)' % state)
                try:
                    result = session(out, track, label, extra, shots, limit)
                except Exception as error:  # noqa: BLE001 - a scene that cannot be taken is a result, not a crash
                    result = dict(session=label, track=track, error=repr(error), shots={k: dict(file=None, ok=False, reason=repr(error)) for k in shots})
                attempts.append(result.get('error'))
                if not result.get('error'):
                    break
            result['attempts'] = len(attempts)
            result['attempt_errors'] = [e for e in attempts if e]
            manifest.append(result)
            print(track, label, {k: v.get('ok') for k, v in result['shots'].items()}, 'attempts', len(attempts), flush=True)
            write_json(manifest_path, manifest)


# --- engine profiler frames -------------------------------------------------------------------------------------------------------------------

PROP = re.compile(r"'(rmtp_\w+)': ([\d.]+)\s*$")
KEYS = ['rmtp_ModelIndexCount', 'rmtp_DrawCalls', 'rmtp_ParticlesAlive', 'rmtp_ParticleVertexCount', 'rmtp_ParticleFx', 'rmtp_ModelVertexCount', 'rmtp_Model', 'rmtp_Factory', 'rmtp_GOInstances',
        'rmtp_Components', 'rmtp_ComponentsAnim', 'rmtp_CollectionFactory', 'rmtp_Memory', 'rmtp_LuaMem', 'rmtp_Resource', 'rmtp_ScriptCount']


def parse_profile(log):
    frames, current = [], None
    for line in log.splitlines():
        if 'PROFILE_FRAME' in line:
            current = dict(header=line.split('PROFILE_FRAME', 1)[1].strip())
            frames.append(current)
        elif current is not None:
            if 'PROFILE_STATS' in line:
                try:
                    stats = json.loads(line[line.index('{'):])
                    current.update(process_memory_mib=round(stats['memory'] / 1048576, 1), lua_kb=round(stats['lua_kb']), cpu_usage=round(stats['cpu'], 4))
                except ValueError:
                    pass
            match = PROP.search(line)
            if match and match[1] in KEYS and match[1] not in current:
                current[match[1]] = float(match[2])
            scope = re.search(r"'(SortParticles|UpdateParticles|DrawRenderList)': time: ([\d.]+) ms", line)
            if scope and 'scope_' + scope[1] not in current:
                current['scope_' + scope[1] + '_ms'] = float(scope[2])
    return frames


def profile(args):
    out = Path(args.out) / 'profile'
    width, height = (int(v) for v in args.size.split('x'))
    wanted = [v for v in args.at.split(',') if v]        # (Sprint 6 G02) dump at these race seconds: the same moment of the seeded race in every run
    results = []
    scenes = [(t, 'dry', []) for t in TRACKS] + [('frostfire_run', 'heavy_snow', ['racing.weather_preset=heavy_snow']), ('machine_reign', 'heavy_rain', ['racing.weather_preset=heavy_rain']),
                                                 ('iron_chorus', 'heavy_rain', ['racing.weather_preset=heavy_rain'])]
    fixed = []
    if args.like_perf:        # (Sprint 6 G02) the scenes of validation/perf_baseline.py with its settings: the preference default AUTO changes what is drawn
        fixed = ['racing.graphics_quality=HIGH', 'racing.dynamic_resolution=OFF', 'racing.vsync=0', 'racing.frame_limit=0', 'racing.display_sync=0', 'display.high_dpi=0', 'display.vsync=0', 'display.swap_interval=0', 'racing.graphics_probe=1']      # the probe prints the view size into the log
        scenes = [(t, 'dry', []) for t in TRACKS] + [(t, w.split('=')[1], ['racing.weather_state=' + w.split('=')[1], 'racing.weather_seed=483927']) for t, w in WEATHER.items()]
    for track, label, extra in scenes:
        for rep in range(1, args.reps + 1):
            folder = out / ('%s_%s_r%d' % (track, label, rep))
            if not machine_state()['screen_ok']:
                raise Blocked('screen locked')
            configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.preferences=dev-baseline-profile', 'racing.track=' + track, 'racing.profile_dump=1', *COMMON, *extra, *fixed, 'display.width=%d' % width, 'display.height=%d' % height]
            if wanted:
                configs.append('racing.profile_at=' + args.at)
            row = dict(track=track, scene=label, rep=rep, size=args.size, race_seconds=wanted)
            try:
                with Engine(folder, configs=configs, size=(width, height)) as engine:
                    deadline = time.time() + 150
                    while engine.alive() and time.time() < deadline and not (wanted and engine.log().count('PROFILE_STATS') >= len(wanted)):
                        time.sleep(.5)
                    log = engine.log()
                row['frames'] = parse_profile(log)
                row['host'] = {k: host_facts(log)[k] for k in ('gpu', 'graphics_backend')}
            except Exception as error:  # noqa: BLE001
                row['error'] = repr(error)
            results.append(row)
            print(track, label, rep, len(row.get('frames', [])), 'frames', row.get('error', ''), flush=True)
            write_json(Path(args.out) / 'profile-results.json', results)


def loadtime(args):
    results = []
    for track in TRACKS:
        for rep in range(1, args.reps + 1):
            folder = Path(args.out) / 'loadtime' / ('%s_r%d' % (track, rep))
            configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.devtools=1', 'racing.preferences=dev-baseline-load', 'racing.track=' + track, *COMMON]
            t0 = time.time()
            row = dict(track=track, rep=rep)
            with Engine(folder, configs=configs, size=(1280, 720)) as engine:
                engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"racing"', 240, 'racing')
                log = engine.log()
            ev = {m[1]: float(m[2]) for m in re.finditer(r'RR_EV \{[^}]*"event":"phase","phase":"(\w+)"[^}]*"w":([\d.]+)', log)}
            row['to_countdown_s'] = round(ev['countdown'] - t0, 2) if 'countdown' in ev else None
            row['to_racing_s'] = round(ev['racing'] - t0, 2) if 'racing' in ev else None
            results.append(row)
            print(row, flush=True)
            write_json(Path(args.out) / 'loadtime-results.json', results)


# --- frame-time runs --------------------------------------------------------------------------------------------------------------------------

def foreign(mine):
    markers = (b'tools/validate', b'bob.jar', b'tools/defold', b'/tools/validation/')
    count = 0
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            argv = (entry / 'cmdline').read_bytes().split(b'\0')
            joined = b' '.join(argv)
            if any(m.encode() in joined for m in mine) or b'vfx_baseline' in joined:
                continue
            if (argv and argv[0].endswith(b'dmengine')) or any(m in joined for m in markers):
                count += 1
        except OSError:
            continue
    return count


def busy_percent(seconds=6.0):
    def snap():
        f = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:9]]
        return sum(f) - f[3] - f[4], sum(f)
    b0, t0 = snap()
    time.sleep(seconds)
    b1, t1 = snap()
    return (b1 - b0) / (t1 - t0) * 100


def quiet(max_wait=600, threshold=15.0):      # (the threshold is the system CPU load in percent of all threads; `ab --quiet-threshold` raises it)
    start = time.monotonic()
    while True:
        engines = foreign([str(ROOT)])
        busy = busy_percent() if engines == 0 else None
        if engines == 0 and busy is not None and busy < threshold:
            return dict(waited_s=round(time.monotonic() - start), quiet=True, busy_pct=round(busy, 1))
        if time.monotonic() - start > max_wait:
            return dict(waited_s=round(time.monotonic() - start), quiet=False, busy_pct=None if busy is None else round(busy, 1), foreign_engines=engines)
        time.sleep(10)


def gpu_proof(data):
    """The engine process itself must have used the Radeon 890M through Vulkan: engine log, hardware flag, amdgpu fdinfo engine time."""
    log = ' '.join(data.get('selected_device_log', []))
    return dict(vulkan='vulkan' == data.get('backend'), radeon_890m='Radeon 890M' in log, hardware=data.get('hardware') == 'hardware',
                amdgpu_fdinfo=(data.get('host') or {}).get('gpu_engine_gfx_busy_pct') is not None,
                size_ok=(data.get('width'), data.get('height')) == tuple(int(v) for v in data.get('requested_resolution', '0x0').split('x')))


def recompute_gpu_busy(csv_path, data):
    """run-benchmark.py divides the engine's drm-engine-gfx delta between the first and LAST alive sample, but the last sample is taken while the engine
    tears down and has no DRM files any more (190 of 193 rows carry the value). Use the first and last row of the measured window that have it."""
    try:
        rows = list(csv.DictReader(open(csv_path)))
        alive = [r for r in rows if r.get('proc_ticks')]
        t_end = float(alive[-1]['t'])
        window = [r for r in rows if r.get('drm_gfx_ns') and t_end - data['seconds'] <= float(r['t']) <= t_end]
        if len(window) < 3:
            return False
        span = float(window[-1]['t']) - float(window[0]['t'])
        data.setdefault('host', {})['gpu_engine_gfx_busy_pct'] = round((int(window[-1]['drm_gfx_ns']) - int(window[0]['drm_gfx_ns'])) / (span * 1e9) * 100, 2)
        data['host']['gpu_busy_source'] = 'amdgpu fdinfo drm-engine-gfx of the engine process, first/last sample row of the window that carries it (%d rows, %.1f s)' % (len(window), span)
        return True
    except (OSError, KeyError, ValueError, IndexError, TypeError):
        return False


def engine_pid(root):
    """The engine process that runs the project of `root` (argv[0] ends in dmengine, the command line names the root); the engine renames its main thread, so comm cannot be used."""
    marker = str(root).encode() + b'/build/default/game.projectc'
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit():
            try:
                argv = (entry / 'cmdline').read_bytes().split(b'\0')
                if argv and argv[0].endswith(b'dmengine') and marker in b' '.join(argv):
                    return int(entry.name)
            except OSError:
                continue
    return None


def nvidia_probe(pid):
    """AP-22: the RTX 5070 must not compute for a measurement. Three independent reads at one moment of the run: nvidia-smi utilisation / memory / state of the card, whether the engine process
    appears in the card's process list, and whether the engine process holds a /dev/nvidia* file open (the Vulkan loader may open it to enumerate; an open file alone is not use, the other two say that)."""
    probe = {}
    done = run(['nvidia-smi', '--query-gpu=utilization.gpu,memory.used,pstate,power.draw', '--format=csv,noheader,nounits'])
    probe['nvidia_smi'] = done.stdout.strip() if done.returncode == 0 else 'NOT MEASURED: ' + (done.stderr.strip() or 'exit %d' % done.returncode)[:80]
    listed = run(['nvidia-smi', '--query-compute-apps=pid', '--format=csv,noheader'])
    apps = run(['nvidia-smi', 'pmon', '-c', '1'])
    probe['engine_in_compute_list'] = bool(pid) and str(pid) in listed.stdout.split()
    probe['engine_in_pmon'] = bool(pid) and any(line.split()[1:2] == [str(pid)] for line in apps.stdout.splitlines() if line.strip() and not line.startswith('#'))
    held = []
    if pid:
        try:
            for fd in Path('/proc/%d/fd' % pid).iterdir():
                try:
                    target = os.readlink(fd)
                except OSError:
                    continue
                if '/dev/nvidia' in target:
                    held.append(target)
        except OSError:
            pass
    probe['engine_holds_nvidia_files'] = sorted(set(held))
    return probe


RADEON_ICD = '/usr/share/vulkan/icd.d/radeon_icd.x86_64.json'


def nvidia_pci():
    """The PCI device of the RTX 5070 (vendor 0x10de, display class), or None."""
    for dev in sorted(Path('/sys/bus/pci/devices').iterdir()):
        try:
            if (dev / 'vendor').read_text().strip() == '0x10de' and (dev / 'class').read_text().startswith('0x03'):
                return dev
        except OSError:
            continue
    return None


def nvidia_probe_safe(pid):
    """AP-22, the version that never talks to the NVIDIA driver: on 2026-11-21 the driver wedged (kernel `NVRM` assertions, `nvidia-smi`, the engine and two other programs stuck in os_acquire_rwlock_write) and the
    machine had to be restarted. This reads files only: the PCI runtime power state of the card from sysfs, and whether the engine process holds a /dev/nvidia* file open. With the Vulkan loader restricted to the
    Radeon's driver (`--radeon-only`) the engine must hold none; the engine log names the device it selected and the amdgpu fdinfo of its own process carries its GPU time."""
    dev = nvidia_pci()
    probe = {'nvidia_pci': dev.name if dev else None}
    if dev:
        for key in ('runtime_status', 'runtime_active_time', 'runtime_suspended_time'):
            try:
                probe[key] = (dev / 'power' / key).read_text().strip()
            except OSError:
                probe[key] = None
    held = []
    if pid:
        try:
            for fd in Path('/proc/%d/fd' % pid).iterdir():
                try:
                    target = os.readlink(fd)
                except OSError:
                    continue
                if '/dev/nvidia' in target:
                    held.append(target)
        except OSError:
            pass
    probe['engine_holds_nvidia_files'] = sorted(set(held))
    return probe


def per_second_from_log(log_text):
    """The median and the largest frame time of every race second of the window, from the engine log. A long window (an eleven-lap race) is printed in parts of 60 seconds
    (`RENDER_BENCHMARK_SECONDS_PART`, S5-35 O-146) because the engine log cuts a line at about 3.9 kB; a short one is one `RENDER_BENCHMARK_SECONDS` line. [] if neither parses."""
    parts = re.findall(r'RENDER_BENCHMARK_SECONDS_PART (\{[^\n]+\})', log_text)
    lines = parts or re.findall(r'RENDER_BENCHMARK_SECONDS (\{[^\n]+\})', log_text)[:1]
    out = []
    try:
        for line in lines:
            packed = json.loads(line)
            out += [dict(t=packed['first'] + i, median=m, max=x) for i, (m, x) in enumerate(zip(packed['median'], packed['max']))]
    except (ValueError, KeyError, TypeError):
        return []
    return out


def measure(scenario, label, root, out, display, args, status):
    """One scenario run on the game tree `root`, accepted only with the full GPU proof, a quiet machine and an unlocked screen; retried up to args.retries times."""
    done = out / (label + '.json')
    if done.exists() and json.loads(done.read_text()).get('accepted'):
        return True
    for attempt in range(1, args.retries + 2):
        state = machine_state()
        if not state['screen_ok']:
            raise Blocked('screen locked before %s: %s' % (label, state))
        gate = quiet(threshold=getattr(args, 'quiet_threshold', 15.0))
        warmup, window = (3, 30) if scenario.get('static') else (args.warmup, args.measure)
        cmd = [sys.executable, str(BENCH), '--project-root', str(root), '--engine', str(ENGINE), '--label', label, '--out', str(out), '--track', scenario['track'],
               '--resolution', scenario['res'], '--warmup', str(warmup), '--measure', str(window), '--display', display, '--tool-root', str(ROOT)]
        for c in [*COMMON, *scenario.get('configs', [])]:
            cmd += ['--config', c]
        if scenario.get('static'):
            cmd.append('--static')
        t0 = time.time()
        probes = []
        env = dict(os.environ)
        if getattr(args, 'radeon_only', False):
            env['VK_DRIVER_FILES'] = env['VK_ICD_FILENAMES'] = RADEON_ICD          # the loader sees the Radeon's driver only: the NVIDIA driver is never opened by the engine
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT, env=env)
        if getattr(args, 'radeon_only', False):
            for at in (warmup + window * .25, warmup + window * .75):
                while proc.poll() is None and time.time() - t0 < at + 8:
                    time.sleep(.5)
                if proc.poll() is not None:
                    break
                probes.append(dict(t=round(time.time() - t0, 1), **nvidia_probe_safe(engine_pid(root))))
        elif getattr(args, 'nvidia', False):
            for at in (warmup + window * .25, warmup + window * .75):                # two reads inside the measured window
                while proc.poll() is None and time.time() - t0 < at + 8:
                    time.sleep(.5)
                if proc.poll() is not None:
                    break
                probes.append(dict(t=round(time.time() - t0, 1), **nvidia_probe(engine_pid(root))))
        stdout, stderr = proc.communicate()
        data = json.loads(done.read_text()) if done.exists() else {}
        log_text = (out / (label + '.log')).read_text(errors='replace') if (out / (label + '.log')).exists() else ''
        per_second = per_second_from_log(log_text)
        if per_second:
            data['per_second'] = per_second
        recompute_gpu_busy(out / (label + '.samples.csv'), data)
        after = machine_state()
        host = data.get('host') or {}
        proof = gpu_proof(data)
        if probes:
            data['nvidia_probes'] = probes
            # the card may be used by OTHER programs of the desktop (the browser, the compositor): that is recorded (utilisation, state, power), but only the ENGINE decides acceptance: it must not appear in
            # the card's process lists (compute apps, pmon). Whether the engine ran on the Radeon is proven by the engine log and the amdgpu fdinfo of its own process.
            if getattr(args, 'radeon_only', False):
                proof['nvidia_not_used_by_engine'] = all(not p['engine_holds_nvidia_files'] for p in probes)
                data['loader'] = 'VK_DRIVER_FILES=' + RADEON_ICD
            else:
                proof['nvidia_not_used_by_engine'] = all(not p['engine_in_compute_list'] and not p['engine_in_pmon'] for p in probes)
        dirty = (not gate['quiet']) or bool(host.get('foreign_engines_max')) or (host.get('other_cpu_pct') or 0) > args.max_other_cpu or not after['screen_ok']
        data.update(scenario_id=scenario['id'], scenario_title=scenario['title'], rep=rep_of(label), attempt=attempt, gate=gate, gpu_proof=proof, screen_after=after['screen_ok'],
                    contaminated=dirty, accepted=bool(data.get('valid')) and all(proof.values()) and not dirty, project_root=str(root))
        done.write_text(json.dumps(data, indent=2) + '\n')
        with status.open('a') as f:
            f.write(json.dumps(dict(label=label, attempt=attempt, valid=data.get('valid'), accepted=data['accepted'], fps=data.get('fps'), other_cpu=host.get('other_cpu_pct'),
                                    gpu_proof=all(proof.values()), seconds=round(time.time() - t0))) + '\n')
        print(label, 'attempt', attempt, 'accepted' if data['accepted'] else 'REJECTED', data.get('fps'), flush=True)
        if data['accepted']:
            return True
        done.rename(out / (label + '.rejected-attempt%d.json' % attempt))
        if proc.returncode and (data.get('wall_seconds') or 99) < 5:
            # AP-03 B-01: the debug engine now and then aborts in profiler_basic.cpp (ScopeEnd assertion) before its first frame. It is counted (`start_crashes` in ab-status.jsonl) and the run is repeated.
            with status.open('a') as f:
                f.write(json.dumps(dict(label=label, attempt=attempt, start_crash=True)) + '\n')
            time.sleep(5)
    return False


def rep_of(label):
    m = re.search(r'_r(\d+)$', label)
    return int(m[1]) if m else None


def nested_display():
    n = 90
    while Path('/tmp/.X11-unix/X%d' % n).exists() or Path('/tmp/.X%d-lock' % n).exists():
        n += 1
    display = ':%d' % n
    xway = subprocess.Popen(['Xwayland', display, '-geometry', '1280x800', '-noreset', '-ac'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(100):
        if Path('/tmp/.X11-unix/X%d' % n).exists():
            break
        time.sleep(.1)
    if xway.poll() is not None:
        raise Blocked('nested Xwayland did not start')
    time.sleep(2.0)          # (S5-35) the socket file exists before the server accepts: an engine started at once could not open the display
    return display, xway


def tree_facts(root, commit):
    arc = root / 'build/default'
    return dict(root=str(root), commit=commit, subject=git('log', '-1', '--format=%s', commit), commit_date=git('log', '-1', '--format=%cI', commit),
                arcd_sha256=sha256_file(arc / 'game.arcd'), dmanifest_sha256=sha256_file(arc / 'game.dmanifest'), projectc_sha256=sha256_file(arc / 'game.projectc'),
                arcd_mtime=time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime((arc / 'game.arcd').stat().st_mtime)), game_project_sha256=sha256_file(root / 'game.project'),
                benchmark_module_sha256=sha256_file(root / 'game/main/render_benchmark.lua'),
                game_project_equals_commit=run(['git', 'show', '%s:game.project' % commit]).stdout == (root / 'game.project').read_text())


def abfacts(args):
    """AP-22: what was measured. Both arms run the SAME engine binary and the SAME benchmark module (game/main/render_benchmark.lua of the working tree: additive result fields); everything else of the
    before arm is the tree of the baseline commit, everything else of the after arm is the working tree (HEAD plus the tracked changes listed here). It reads files and git only: no vulkaninfo, no glxinfo, no
    nvidia-smi (they initialise the NVIDIA driver, which wedged during a series on 2026-11-21); the Radeon is named by the engine log of the runs."""
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    before_root = Path(args.before_root).resolve()
    status = git('status', '--porcelain')
    cpu = {}
    for key in ('scaling_governor', 'scaling_max_freq', 'energy_performance_preference'):
        path = Path('/sys/devices/system/cpu/cpu0/cpufreq/' + key)
        cpu[key] = path.read_text().strip() if path.exists() else 'NOT MEASURED'
    gpus = run(['sh', '-c', 'lspci | grep -i -E "vga|display|3d"']).stdout.strip().splitlines()
    selected = ''
    for path in sorted(Path(args.series).glob('ab/*.json')) if args.series else []:
        try:
            selected = (json.loads(path.read_text()).get('selected_device_log') or [''])[0:2]
            break
        except ValueError:
            continue
    mesa = run(['sh', '-c', 'rpm -q mesa-vulkan-drivers 2>/dev/null | head -1']).stdout.strip()
    data = dict(
        stamp=utc_stamp(), before=tree_facts(before_root, args.before_commit), after=dict(tree_facts(ROOT, git('rev-parse', 'HEAD')), tracked_changes=status.splitlines()[:20], working_tree_clean=status == ''),
        before_overlay=dict(file='game/main/render_benchmark.lua', note='the baseline tree carries the benchmark module of the after tree (additive result fields over_20_ms, over_25_ms, over_33_ms, p999_ms, worst and the line RENDER_BENCHMARK_SECONDS); '
                            'the way frame times are collected is unchanged between the two commits (tests/test_vfx_perf_compare.py pins that)',
                            identical_to_after=sha256_file(before_root / 'game/main/render_benchmark.lua') == sha256_file(ROOT / 'game/main/render_benchmark.lua'),
                            files_changed_since_baseline=run(['git', 'diff', '--name-only', args.before_commit, 'HEAD', '--', 'game', 'assets', 'game.project']).stdout.split()),
        engine=dict(path=str(ENGINE.relative_to(ROOT)), sha256=sha256_file(ENGINE), note='one binary for both arms (--engine); the debug engine of build/engines/debug/combined'),
        defold=json.loads((ROOT / 'tools/defold-version.json').read_text()), host=host_facts(), cpu=cpu, gpus_lspci=gpus, selected_device_log=selected, mesa_package=mesa,
        game_project_values=game_project_values(),
        settings=dict(vsync='off (display.vsync=0, racing.vsync=0)', frame_limit=0, quality='HIGH, dynamic resolution off, render scale 1', seed=SEED, difficulty='headliner', drivers=12,
                      weather='off unless named by the scenario', warmup_s=30, window_s=60, static_scenario='3 s warm-up, 30 s window', debug_engine=True, graphics_adapter='vulkan',
                      loader='series 1 to 3: the default Vulkan loader (all drivers visible); series 4 on: VK_DRIVER_FILES restricted to the Radeon driver (--radeon-only)'))
    write_json(out / 'environment-ab.json', data)
    print(json.dumps({'stamp': data['stamp']}), 'before', data['before']['arcd_sha256'][:12], 'after', data['after']['arcd_sha256'][:12], flush=True)


def ab(args):
    """AP-22: before / after on the SAME machine in the SAME session. The two game trees run the same scenario in turn (before, after, after, before, ...: a drift of the machine - heat, a background
    service, the clock - lands on both arms alike), each run in a fresh engine with the SAME engine binary (`ENGINE`), the same configuration, seed and window, and the same benchmark module
    (the measuring file is identical in both trees)."""
    out = Path(args.out) / 'ab'
    out.mkdir(parents=True, exist_ok=True)
    roots = {'before': Path(args.before_root).resolve(), 'after': ROOT}
    for name, root in roots.items():
        if not (root / 'build/default/game.projectc').is_file():
            raise Blocked('no archive of the %s tree: %s' % (name, root / 'build/default/game.projectc'))
    only = set(args.only.split(',')) if args.only else None
    status = out / 'ab-status.jsonl'
    display, xway = nested_display()
    try:
        for scenario in PERF:
            if only and scenario['id'] not in only and scenario['id'].replace('BL-P', 'VFX-') not in only:
                continue
            reps = args.reps or scenario['reps']
            for rep in range(1, reps + 1):
                order = ('before', 'after') if rep % 2 else ('after', 'before')
                for arm in order:
                    label = '%s_%s_r%d' % (scenario['id'].replace('BL-P', 'VFX-'), arm, rep)
                    measure(scenario, label, roots[arm], out, display, args, status)
    finally:
        xway.terminate()
        try:
            xway.wait(timeout=5)
        except subprocess.TimeoutExpired:
            xway.kill()


def perf(args):
    out = Path(args.out) / 'perf'
    out.mkdir(parents=True, exist_ok=True)
    only = set(args.only.split(',')) if args.only else None
    n = 90
    while Path('/tmp/.X11-unix/X%d' % n).exists() or Path('/tmp/.X%d-lock' % n).exists():
        n += 1
    display = ':%d' % n
    xway = subprocess.Popen(['Xwayland', display, '-geometry', '1280x800', '-noreset', '-ac'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(100):
        if Path('/tmp/.X11-unix/X%d' % n).exists():
            break
        time.sleep(.1)
    if xway.poll() is not None:
        raise Blocked('nested Xwayland did not start')
    status = out / 'perf-status.jsonl'
    try:
        for scenario in PERF:
            if only and scenario['id'] not in only:
                continue
            reps = args.reps or scenario['reps']
            for rep in range(1, reps + 1):
                label = '%s_r%d' % (scenario['id'], rep)
                done = out / (label + '.json')
                if done.exists() and json.loads(done.read_text()).get('accepted'):
                    continue
                for attempt in range(1, args.retries + 2):
                    state = machine_state()
                    if not state['screen_ok']:
                        raise Blocked('screen locked before %s: %s' % (label, state))
                    gate = quiet()
                    cmd = [sys.executable, str(BENCH), '--project-root', str(ROOT), '--engine', str(ENGINE), '--label', label, '--out', str(out), '--track', scenario['track'],
                           '--resolution', scenario['res'], '--warmup', '3' if scenario.get('static') else str(args.warmup), '--measure', '30' if scenario.get('static') else str(args.measure),
                           '--display', display, '--tool-root', str(ROOT)]
                    for c in [*COMMON, *scenario.get('configs', [])]:
                        cmd += ['--config', c]
                    if scenario.get('static'):
                        cmd.append('--static')
                    t0 = time.time()
                    result = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
                    data = json.loads(done.read_text()) if done.exists() else {}
                    recompute_gpu_busy(out / (label + '.samples.csv'), data)
                    after = machine_state()
                    host = data.get('host') or {}
                    proof = gpu_proof(data)
                    dirty = (not gate['quiet']) or bool(host.get('foreign_engines_max')) or (host.get('other_cpu_pct') or 0) > args.max_other_cpu or not after['screen_ok']
                    data.update(scenario_id=scenario['id'], scenario_title=scenario['title'], rep=rep, attempt=attempt, gate=gate, gpu_proof=proof, screen_after=after['screen_ok'],
                                contaminated=dirty, accepted=bool(data.get('valid')) and all(proof.values()) and not dirty)
                    done.write_text(json.dumps(data, indent=2) + '\n')
                    with status.open('a') as f:
                        f.write(json.dumps(dict(label=label, attempt=attempt, valid=data.get('valid'), accepted=data['accepted'], fps=data.get('fps'), other_cpu=host.get('other_cpu_pct'),
                                                gpu_proof=all(proof.values()), seconds=round(time.time() - t0))) + '\n')
                    print(label, 'attempt', attempt, 'accepted' if data['accepted'] else 'REJECTED', data.get('fps'), flush=True)
                    if data['accepted']:
                        break
                    done.rename(out / (label + '.rejected-attempt%d.json' % attempt))
                    if result.returncode and (data.get('wall_seconds') or 99) < 5:
                        raise SystemExit('run %s failed at once: %s' % (label, data.get('runner_stdout_tail')))
    finally:
        xway.terminate()
        try:
            xway.wait(timeout=5)
        except subprocess.TimeoutExpired:
            xway.kill()


def report(args):
    rows = []
    for path in sorted((Path(args.out) / 'perf').glob('BL-P*_r*.json')):
        if '.rejected' in path.name:
            continue
        d = json.loads(path.read_text())
        h = d.get('host') or {}
        mib = lambda kb: round(kb / 1024, 1) if kb is not None else ''
        rows.append(dict(scenario=d.get('scenario_id'), title=d.get('scenario_title'), track=d.get('track'), resolution='%sx%s' % (d.get('width'), d.get('height')), rep=d.get('rep'),
                         accepted=d.get('accepted'), static=d.get('static'), racers=d.get('racers'), frames=d.get('frames'), seconds=round(d.get('seconds') or 0, 2),
                         fps=round(d.get('fps') or 0, 2), median_ms=round(d.get('median_ms') or 0, 2), p95_ms=round(d.get('p95_ms') or 0, 2), p99_ms=round(d.get('p99_ms') or 0, 2),
                         max_ms=round(d.get('max_ms') or 0, 2), rss_mean_mib=mib(h.get('rss_kb_mean')), rss_max_mib=mib(h.get('rss_kb_max')), pss_mean_mib=mib(h.get('pss_kb_mean')),
                         rss_slope_mib_per_min=round((h.get('rss_slope_kb_per_min') or 0) / 1024, 2), proc_cpu_pct=h.get('proc_cpu_pct'), other_cpu_pct=h.get('other_cpu_pct'),
                         gpu_engine_gfx_busy_pct=h.get('gpu_engine_gfx_busy_pct'), gpu_busy_sys_pct_mean=h.get('gpu_busy_sys_pct_mean'), vram_mib=mib(h.get('drm_vram_kib_max')),
                         gtt_mib=mib(h.get('drm_gtt_kib_max')), cpu_mhz=h.get('cpu_mhz_mean'), cpu_temp_c=h.get('cpu_temp_c_max'), gpu_temp_c=h.get('gpu_temp_c_max'),
                         gpu_power_w=h.get('gpu_power_w_mean'), quality=d.get('tier'), backend=d.get('backend'), engine=d.get('engine'), label=d.get('label'),
                         gpu=(d.get('selected_device_log') or [''])[0].replace('INFO:GRAPHICS: ', '')))
    if not rows:
        raise SystemExit('no perf results in ' + str(Path(args.out) / 'perf'))
    with open(args.csv, 'w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print('rows', len(rows), '->', args.csv)
    by = {}
    for r in rows:
        if r['accepted']:
            by.setdefault(r['scenario'], []).append(r)
    for scenario, group in sorted(by.items()):
        med = lambda key: round(statistics.median(g[key] for g in group), 2)
        print(scenario, 'n=%d' % len(group), 'fps', med('fps'), 'median_ms', med('median_ms'), 'p95', med('p95_ms'), 'p99', med('p99_ms'), 'rss', med('rss_mean_mib'))


# AP-22 warning thresholds (the package): a regression is flagged when the median frame time rises by more than 5 % or the P99 by more than 10 %
MEDIAN_LIMIT, P99_LIMIT = 5.0, 10.0
# memory: the package names the growth of memory without a number; flagged here at +5 % of the resident set or +5 MiB/min more growth in the window (a choice, documented in 09-performance.md)
RSS_LIMIT, SLOPE_LIMIT = 5.0, 5.0


def mean_or_none(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def pct(after, before):
    return None if not before or after is None else round((after - before) / before * 100, 2)


def compare(args):
    rows = []
    for path in sorted((Path(args.out) / 'ab').glob('VFX-*_r*.json')):
        if '.rejected' in path.name or '.samples' in path.name:
            continue
        d = json.loads(path.read_text())
        if not d.get('accepted'):
            continue
        h = d.get('host') or {}
        mib = lambda kb: round(kb / 1024, 1) if kb is not None else None
        arm = 'before' if '_before_' in path.name else 'after'
        rows.append(dict(scenario=d['scenario_id'].replace('BL-P', 'VFX-'), title=d.get('scenario_title'), arm=arm, rep=d.get('rep'), track=d.get('track'), resolution='%sx%s' % (d.get('width'), d.get('height')),
                         static=bool(d.get('static')), frames=d.get('frames'), seconds=round(d.get('seconds') or 0, 2), fps=round(d.get('fps') or 0, 2), median_ms=round(d.get('median_ms') or 0, 3),
                         p95_ms=round(d.get('p95_ms') or 0, 3), p99_ms=round(d.get('p99_ms') or 0, 3), p999_ms=d.get('p999_ms'), max_ms=round(d.get('max_ms') or 0, 2), over_20_ms=d.get('over_20_ms'),
                         over_25_ms=d.get('over_25_ms'), over_33_ms=d.get('over_33_ms'), worst=json.dumps(d.get('worst')) if d.get('worst') else '', rss_mean_mib=mib(h.get('rss_kb_mean')),
                         rss_max_mib=mib(h.get('rss_kb_max')), pss_mean_mib=mib(h.get('pss_kb_mean')), rss_slope_mib_per_min=round((h.get('rss_slope_kb_per_min') or 0) / 1024, 2),
                         proc_cpu_pct=h.get('proc_cpu_pct'), other_cpu_pct=h.get('other_cpu_pct'), gpu_engine_gfx_busy_pct=h.get('gpu_engine_gfx_busy_pct'), vram_mib=mib(h.get('drm_vram_kib_max')),
                         gtt_mib=mib(h.get('drm_gtt_kib_max')), cpu_mhz=h.get('cpu_mhz_mean'), cpu_temp_c=h.get('cpu_temp_c_max'), gpu_temp_c=h.get('gpu_temp_c_max'), gpu_power_w=h.get('gpu_power_w_mean'),
                         nvidia_not_used_by_engine=(d.get('gpu_proof') or {}).get('nvidia_not_used_by_engine'), nvidia_probes=json.dumps(d.get('nvidia_probes')) if d.get('nvidia_probes') else '',
                         gpu=(d.get('selected_device_log') or [''])[0].replace('INFO:GRAPHICS: ', ''), race_t=[d.get('race_elapsed_start'), d.get('race_elapsed_end')], label=d.get('label')))
    if not rows:
        raise SystemExit('no accepted A/B runs in ' + str(Path(args.out) / 'ab'))
    if args.runs_csv:
        with open(args.runs_csv, 'w', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    summary = []
    for scenario in sorted({r['scenario'] for r in rows}):
        by = {arm: [r for r in rows if r['scenario'] == scenario and r['arm'] == arm] for arm in ('before', 'after')}
        item = dict(scenario=scenario, title=by['after'][0]['title'] if by['after'] else by['before'][0]['title'], n_before=len(by['before']), n_after=len(by['after']))
        for arm, group in by.items():
            for key in ('fps', 'median_ms', 'p95_ms', 'p99_ms', 'max_ms', 'over_20_ms', 'over_25_ms', 'over_33_ms', 'rss_mean_mib', 'pss_mean_mib', 'rss_slope_mib_per_min', 'proc_cpu_pct',
                        'gpu_engine_gfx_busy_pct', 'cpu_mhz', 'gpu_temp_c', 'gpu_power_w', 'vram_mib', 'gtt_mib', 'rss_max_mib', 'other_cpu_pct'):
                item['%s_%s' % (key, arm)] = mean_or_none([g[key] for g in group])
            # RSS counts every page the process maps (shared libraries, the driver's and the GPU's mappings of the APU's one memory) in full; PSS divides a shared page among the processes that map it: RSS - PSS is the share of the resident set that
            # the engine does not own alone. VRAM and GTT are the driver's categories of the SAME DRAM on this APU: never added to RSS.
            item['shared_mib_%s' % arm] = mean_or_none([round(g['rss_mean_mib'] - g['pss_mean_mib'], 1) for g in group if g['rss_mean_mib'] is not None and g['pss_mean_mib'] is not None])
            medians = [g['median_ms'] for g in group]
            p99s = [g['p99_ms'] for g in group]
            item['median_range_%s' % arm] = [min(medians), max(medians)] if medians else None
            item['p99_range_%s' % arm] = [min(p99s), max(p99s)] if p99s else None
            item['spread_median_pct_%s' % arm] = round((max(medians) - min(medians)) / statistics.median(medians) * 100, 1) if len(medians) > 1 else None
        # PAIRED: before and after of the same repetition ran one after the other (the order reverses every second repetition), so a drift of the machine between repetitions (heat, a background service) cancels
        # inside a pair. The paired delta is the median over the repetitions of (after - before) / before; `after_slower_pairs` counts the repetitions in which the after run was slower.
        pairs = [(b_['median_ms'], a_['median_ms'], b_['p99_ms'], a_['p99_ms']) for b_ in by['before'] for a_ in by['after'] if b_['rep'] == a_['rep']]
        item['pairs'] = len(pairs)
        item['paired_median_pct'] = round(statistics.median((a_ - b_) / b_ * 100 for b_, a_, _, _ in pairs), 2) if pairs else None
        item['paired_p99_pct'] = round(statistics.median((a_ - b_) / b_ * 100 for _, _, b_, a_ in pairs), 2) if pairs else None
        item['after_slower_pairs'] = sum(1 for b_, a_, _, _ in pairs if a_ > b_)
        item['after_slower_pairs_p99'] = sum(1 for _, _, b_, a_ in pairs if a_ > b_)
        item['delta_median_pct'] = pct(item['median_ms_after'], item['median_ms_before'])
        item['delta_p95_pct'] = pct(item['p95_ms_after'], item['p95_ms_before'])
        item['delta_p99_pct'] = pct(item['p99_ms_after'], item['p99_ms_before'])
        item['delta_fps_pct'] = pct(item['fps_after'], item['fps_before'])
        item['delta_rss_pct'] = pct(item['rss_mean_mib_after'], item['rss_mean_mib_before'])
        item['delta_rss_mib'] = round(item['rss_mean_mib_after'] - item['rss_mean_mib_before'], 1) if item['rss_mean_mib_after'] and item['rss_mean_mib_before'] else None
        item['delta_pss_mib'] = round(item['pss_mean_mib_after'] - item['pss_mean_mib_before'], 1) if item['pss_mean_mib_after'] and item['pss_mean_mib_before'] else None
        item['delta_gtt_mib'] = round(item['gtt_mib_after'] - item['gtt_mib_before'], 1) if item['gtt_mib_after'] is not None and item['gtt_mib_before'] is not None else None
        item['delta_slope_mib_per_min'] = round(item['rss_slope_mib_per_min_after'] - item['rss_slope_mib_per_min_before'], 2) if item['rss_slope_mib_per_min_after'] is not None and item['rss_slope_mib_per_min_before'] is not None else None
        # reproducible = the ranges of the two arms do not overlap (every run of the slower arm is slower than every run of the faster one)
        for key in ('median', 'p99'):
            b, a = item['%s_range_before' % key], item['%s_range_after' % key]
            item['%s_separated' % key] = None if not a or not b else ('after slower' if a[0] > b[1] else 'after faster' if a[1] < b[0] else 'overlap')
        # a WARNING (the package's thresholds) when the delta of the medians of the arms OR the paired delta (median over the repetitions of after against before of the same repetition) exceeds the limit;
        # it is CONFIRMED when, besides, the after run was slower than the before run in at least 80 % of the pairs (a drift of the machine does not make every pair point the same way)
        def over(key, limit):
            return any(item[k] is not None and item[k] > limit for k in (key, 'paired_' + key.replace('delta_', '').replace('_pct', '') + '_pct'))
        item['flag_median'] = over('delta_median_pct', MEDIAN_LIMIT)
        item['flag_p99'] = over('delta_p99_pct', P99_LIMIT)
        need = -(-4 * item['pairs'] // 5) if item['pairs'] else None
        item['confirmed_median'] = bool(item['flag_median'] and need and item['after_slower_pairs'] >= need)
        item['confirmed_p99'] = bool(item['flag_p99'] and need and item['after_slower_pairs_p99'] >= need)
        item['flag_memory'] = (item['delta_rss_pct'] is not None and item['delta_rss_pct'] > RSS_LIMIT) or (item['delta_slope_mib_per_min'] is not None and item['delta_slope_mib_per_min'] > SLOPE_LIMIT)
        # spikes: the race seconds in which the slowest frames of a run lie; a second that comes back in at least two thirds of the runs of an arm is a reproducible spike of the scene
        for arm, group in by.items():
            buckets = {}
            for g in group:
                seconds = {int(w['race_t']) for w in (json.loads(g['worst']) if g['worst'] else []) if w.get('race_t') is not None}
                for sec in seconds:
                    buckets[sec] = buckets.get(sec, 0) + 1
            need = max(2, -(-2 * len(group) // 3))
            item['spike_seconds_%s' % arm] = sorted(sec for sec, count in buckets.items() if count >= need)
        summary.append(item)
    with open(args.csv, 'w', newline='') as handle:
        flat = [{k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in i.items()} for i in summary]
        writer = csv.DictWriter(handle, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
    if args.json:
        write_json(Path(args.json), summary)
    print('%-7s %-5s %9s %9s %8s %8s %9s %9s %8s %8s %-13s %-13s %-6s %s' % ('id', 'n b/a', 'med b', 'med a', 'd med %', 'paired %', 'p99 b', 'p99 a', 'd p99 %', 'paired %', 'median', 'p99', 'flags', 'slower pairs (median, p99)'))
    print('(flags: W = warning over the limit, C = confirmed by >= 80 % of the pairs; M median, P p99, R memory)')
    for i in summary:
        if not (i['n_before'] and i['n_after']):
            print('%-7s %d/%-3d (one arm only: no comparison)' % (i['scenario'], i['n_before'], i['n_after']))
            continue
        mark = lambda flag, confirmed: ('C' if confirmed else 'W') if flag else '-'
        print('%-7s %d/%-3d %9.3f %9.3f %+8.2f %+8.2f %9.3f %9.3f %+8.2f %+8.2f %-13s %-13s %s%s%s    %d/%d %d/%d' % (i['scenario'], i['n_before'], i['n_after'], i['median_ms_before'], i['median_ms_after'], i['delta_median_pct'],
              i['paired_median_pct'] if i['paired_median_pct'] is not None else float('nan'), i['p99_ms_before'], i['p99_ms_after'], i['delta_p99_pct'], i['paired_p99_pct'] if i['paired_p99_pct'] is not None else float('nan'),
              i['median_separated'], i['p99_separated'], mark(i['flag_median'], i['confirmed_median']), mark(i['flag_p99'], i['confirmed_p99']), 'R' if i['flag_memory'] else '-', i['after_slower_pairs'], i['pairs'],
              i['after_slower_pairs_p99'], i['pairs']))


def seconds_report(args):
    """AP-22: WHERE in the race the after arm is slower. For every whole race second of the measured window: the median of the per-run second-medians of each arm, the difference, and how many of the runs of the
    after arm are slower than the slowest run of the before arm in that second. The race is seeded: a second where the after arm is slower in every run is a place of the scene, not noise."""
    runs = {'before': {}, 'after': {}}
    for path in sorted((Path(args.out) / 'ab').glob('%s_*_r*.json' % args.scenario)):
        if '.rejected' in path.name:
            continue
        d = json.loads(path.read_text())
        if not d.get('accepted') or not d.get('per_second'):
            continue
        arm = 'before' if '_before_' in path.name else 'after'
        runs[arm][path.stem] = {p['t']: p for p in d['per_second']}
    if not runs['before'] or not runs['after']:
        raise SystemExit('need per_second data of both arms in %s/ab (%s)' % (args.out, args.scenario))
    seconds = sorted(set.intersection(*[set(r) for arm in runs.values() for r in arm.values()]))
    rows = []
    for t in seconds:
        b = [r[t]['median'] for r in runs['before'].values()]
        a = [r[t]['median'] for r in runs['after'].values()]
        rows.append(dict(t=t, before=round(statistics.median(b), 3), after=round(statistics.median(a), 3), delta_ms=round(statistics.median(a) - statistics.median(b), 3),
                         delta_pct=pct(statistics.median(a), statistics.median(b)), after_slower_runs=sum(1 for x in a if x > max(b)), runs_after=len(a),
                         before_range=[round(min(b), 2), round(max(b), 2)], after_range=[round(min(a), 2), round(max(a), 2)]))
    whole_b = statistics.median(r['before'] for r in rows)
    whole_a = statistics.median(r['after'] for r in rows)
    print('%s: %d seconds, %d before runs, %d after runs; median of the second-medians: before %.3f ms, after %.3f ms' % (args.scenario, len(rows), len(runs['before']), len(runs['after']), whole_b, whole_a))
    print('%4s %8s %8s %8s %8s %6s' % ('t', 'before', 'after', 'd ms', 'd %', 'slower'))
    for r in rows:
        if abs(r['delta_ms']) >= args.min_ms:
            print('%4d %8.3f %8.3f %+8.3f %+8.1f %3d/%d' % (r['t'], r['before'], r['after'], r['delta_ms'], r['delta_pct'], r['after_slower_runs'], r['runs_after']))
    write_json(Path(args.out) / ('seconds-%s.json' % args.scenario), rows)


# AP-22 effect variants of the AFTER tree: one group of the Sprint 3 effects off in the SAME build through the game's own development switches (inert in a release build), the benchmark of the scenario unchanged
ARM_CONFIGS = {
    'after': [],
    'no_arena': ['racing.cap_fx_arena_off=1'],            # atmosphere parts of AP-12..AP-17: arena swell, crowd groups, steam and ash puffs, motes, accents (game/core/environment/depth.lua `part`)
    'no_stage': ['racing.cap_stage_off=1'],               # AP-18: the pass swell and the banners' flutter
    'lod_hard': ['racing.cap_lod_hard=1'],                # AP-19: the hard edge of the classed props instead of the soft band
    'no_crowd': ['racing.quality_override=crowd=0'],      # the tribunes (class crowd)
    'no_fx': ['racing.quality_override=smoke=0,sparks=0,particles=0'],        # smoke, spark and particle emitters of fx.lua, the tyre smoke and spray share
    'no_fire': ['racing.quality_override=fire=0'],        # the flame models and their ember sources
    'no_deco': ['racing.quality_override=deco=0'],
    'before_no_fx': ['racing.quality_override=smoke=0,sparks=0,particles=0'],       # the BEFORE tree with the same three groups off: the arm that says whether the regression lies inside them (no_fx of the after tree also removes what the baseline always had)
    'noop_override': ['racing.quality_override=particles=1,smoke=1,sparks=1'],     # CONTROL: the override path with the values the HIGH tier already has (nothing changes but the path)
    'no_particles': ['racing.quality_override=particles=0'],      # the start smoke, the confetti, the density of the tyre smoke and the wheel spray (their field never goes below 0.45)
    'no_sparks': ['racing.quality_override=sparks=0'],            # the contact sparks and the spark emitters
    'no_smoke': ['racing.quality_override=smoke=0'],              # the smoke emitters of fx.lua
    'telemetry_on': ['racing.ai_telemetry=1', 'racing.cap_log=1'],      # (S5-35, T-414) the debug telemetry: per-driver counters and the CAP time series (a line per kart about every 0.1 s race time); the after tree with it on against `after` with it off
}


def arms(args):
    """AP-22: the effect variants. `before` is the baseline tree; every other arm is the after tree with the switches above; the arms alternate inside one repetition (the order reverses every second one)."""
    out = Path(args.out) / 'arms'
    out.mkdir(parents=True, exist_ok=True)
    scenario = next(sc for sc in PERF if sc['id'].replace('BL-P', 'VFX-') == args.scenario or sc['id'] == args.scenario)
    names = args.arms.split(',')
    before_root = Path(args.before_root).resolve()
    status = out / 'arms-status.jsonl'
    display, xway = nested_display()
    try:
        for rep in range(1, args.reps + 1):
            for arm in (names if rep % 2 else names[::-1]):
                variant = dict(scenario, configs=[*scenario.get('configs', []), *ARM_CONFIGS.get(arm, [])])
                label = '%s_%s_r%d' % (args.scenario, arm, rep)
                if arm.startswith('at_'):                                      # `at_<sha>`: the tree of that commit (git archive + the benchmark module + ./tools/defold build in build/ap22/tree_<sha>)
                    root = Path(args.trees) / ('tree_' + arm[3:])
                    if not (root / 'build/default/game.projectc').is_file():
                        raise Blocked('no archive of %s: %s' % (arm, root))
                else:
                    root = before_root if arm.startswith('before') else ROOT       # `before_b` = a second arm of the same tree: the A/A control
                measure(variant, label, root, out, display, args, status)
    finally:
        xway.terminate()
        try:
            xway.wait(timeout=5)
        except subprocess.TimeoutExpired:
            xway.kill()


def arms_report(args):
    rows = {}
    for path in sorted((Path(args.out) / 'arms').glob('%s_*_r*.json' % args.scenario)):
        if '.rejected' in path.name:
            continue
        d = json.loads(path.read_text())
        if not d.get('accepted'):
            continue
        arm = path.stem[len(args.scenario) + 1:].rsplit('_r', 1)[0]
        h = d.get('host') or {}
        rows.setdefault(arm, []).append(dict(rep=d.get('rep'), median=d['median_ms'], p99=d['p99_ms'], p95=d['p95_ms'], fps=d['fps'], over33=d.get('over_33_ms'), rss=(h.get('rss_kb_mean') or 0) / 1024, mhz=h.get('cpu_mhz_mean'), other=h.get('other_cpu_pct')))
    ref = rows.get('after')
    base = rows.get('before')
    print('%-9s %2s %9s %9s %9s %9s %9s %9s %9s %8s %6s' % ('arm', 'n', 'median', 'p99', 'd med vs', 'paired vs', 'd med vs', 'paired vs', 'd p99 vs', 'range', 'MHz'))
    print('%-9s %2s %9s %9s %9s %9s %9s %9s %9s' % ('', '', 'ms', 'ms', 'after %', 'after %', 'before %', 'before %', 'after %'))
    out = []
    for arm in sorted(rows, key=lambda a: (a != 'before', a != 'after', a)):
        r = rows[arm]
        med = statistics.median(x['median'] for x in r)
        p99 = statistics.median(x['p99'] for x in r)
        d_after = pct(med, statistics.median(x['median'] for x in ref)) if ref else None
        d_before = pct(med, statistics.median(x['median'] for x in base)) if base else None
        d_p99 = pct(p99, statistics.median(x['p99'] for x in ref)) if ref else None
        # paired against `after` / `before` of the same repetition (the arms of one repetition run one after the other)
        def paired(other):
            if not other:
                return None, 0
            diffs = [(x['median'] - y['median']) / y['median'] * 100 for x in r for y in other if x['rep'] == y['rep']]
            return (round(statistics.median(diffs), 2) if diffs else None), len(diffs)
        p_after, n_after = paired(ref)
        p_before, n_before = paired(base)
        rng = (min(x['median'] for x in r), max(x['median'] for x in r))
        mhz = statistics.median(x['mhz'] for x in r if x['mhz']) if any(x['mhz'] for x in r) else None
        out.append(dict(arm=arm, n=len(r), median_ms=round(med, 3), p99_ms=round(p99, 3), delta_vs_after_pct=d_after, delta_vs_before_pct=d_before, paired_vs_after_pct=p_after, paired_vs_before_pct=p_before, pairs_after=n_after, pairs_before=n_before, delta_p99_vs_after_pct=d_p99, median_range=[round(rng[0], 2), round(rng[1], 2)], cpu_mhz=mhz))
        fmt = lambda v: '-' if v is None else '%+.1f' % v
        print('%-9s %2d %9.3f %9.3f %9s %9s %9s %9s %9s %4.1f-%-4.1f %6s' % (arm, len(r), med, p99, fmt(d_after), fmt(p_after), fmt(d_before), fmt(p_before), fmt(d_p99), rng[0], rng[1], '-' if mhz is None else '%.0f' % mhz))
    write_json(Path(args.out) / ('arms-%s.json' % args.scenario), out)


def pool_pairs(series, scenario, a, b, metric='median_ms'):
    """All paired relative differences (b - a) / a of `metric` between arm `a` and arm `b` of one scenario over several series folders (each with `ab/` or `arms/` result files named
    <scenario>_<arm>_r<rep>.json). A pair is the same repetition of the same series: the two runs came one after the other, so a drift of the machine between repetitions cancels inside it."""
    pairs = []
    for folder in series:
        found = {}
        for sub in ('ab', 'arms'):
            for path in sorted((Path(folder) / sub).glob('%s_*_r*.json' % scenario)):
                if '.rejected' in path.name:
                    continue
                d = json.loads(path.read_text())
                if not d.get('accepted'):
                    continue
                arm = path.stem[len(scenario) + 1:].rsplit('_r', 1)[0]
                found[(arm, d.get('rep'))] = d
        for (arm, rep), da in sorted(found.items(), key=lambda kv: (kv[0][0], kv[0][1] or 0)):
            if arm != a or (b, rep) not in found:
                continue
            pairs.append(dict(series=Path(folder).name, rep=rep, a=da[metric], b=found[(b, rep)][metric], pct=(found[(b, rep)][metric] - da[metric]) / da[metric] * 100))
    return pairs


def bootstrap_median(values, seed=20261121, rounds=10000, alpha=.05):
    """The median of `values` and a percentile interval of it (resampling with replacement, a fixed seed: the same data give the same interval)."""
    import random
    rng = random.Random(seed)
    meds = sorted(statistics.median(rng.choices(values, k=len(values))) for _ in range(rounds))
    return statistics.median(values), meds[int(rounds * alpha / 2)], meds[int(rounds * (1 - alpha / 2)) - 1]


def pool(args):
    series = args.series.split(',')
    out = []
    for metric in ('median_ms', 'p99_ms'):
        pairs = pool_pairs(series, args.scenario, args.a, args.b, metric)
        if len(pairs) < 3:
            print('%s: %d pairs, not enough' % (metric, len(pairs)))
            continue
        values = [p['pct'] for p in pairs]
        med, lo, hi = bootstrap_median(values)
        slower = sum(1 for v in values if v > 0)
        print('%s %s -> %s: %d pairs in %d series, median %+.1f %% (95 %% interval %+.1f .. %+.1f), slower in %d of %d' % (metric, args.a, args.b, len(pairs), len({p['series'] for p in pairs}), med, lo, hi, slower, len(pairs)))
        out.append(dict(scenario=args.scenario, a=args.a, b=args.b, metric=metric, pairs=len(pairs), series=sorted({p['series'] for p in pairs}), median_pct=round(med, 2), lo_pct=round(lo, 2), hi_pct=round(hi, 2),
                        b_slower=slower, per_pair=[round(v, 2) for v in values]))
    if args.json:
        write_json(Path(args.json), out)


def assemble(args):
    """Committable reference images: the PNG originals stay under build/ (ignored, SHA-256 in the manifest), 1280x720 JPEGs go next to the docs."""
    src, dest = (Path(args.out) / 'stills').resolve(), Path(args.images).resolve()
    manifest = []
    for sess in json.loads((Path(args.out) / 'stills-manifest.json').read_text()):
        for scene, info in sess.get('shots', {}).items():
            entry = dict(track=sess['track'], session=sess['session'], scene=scene, ok=bool(info.get('ok')), race_t=info.get('race_t'), reason=info.get('reason'),
                         configs=sess.get('configs'), weather=sess.get('weather_effective'))
            png = src / sess['track'] / sess['session'] / (info.get('file') or '')
            if info.get('ok') and png.is_file():
                target = dest / sess['track'] / ('%s_%s.jpg' % (sess['track'], scene))
                target.parent.mkdir(parents=True, exist_ok=True)
                done = subprocess.run(['convert', str(png), '-quality', '90', str(target)], capture_output=True, text=True)
                if done.returncode == 0:
                    entry.update(image=str(target.relative_to(dest.parent)), png_sha256=sha256_file(png), png_path=str(png.relative_to(ROOT)), jpg_sha256=sha256_file(target),
                                 jpg_bytes=target.stat().st_size)
                else:
                    entry.update(ok=False, reason='convert failed: ' + done.stderr[:120])
            manifest.append(entry)
    write_json(dest / 'manifest.json', manifest)
    print(sum(1 for m in manifest if m['ok']), 'of', len(manifest), 'images ->', dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('facts', 'stills', 'profile', 'loadtime', 'perf', 'report', 'assemble', 'ab', 'abfacts', 'compare', 'seconds', 'arms', 'armsreport', 'pool'):
        p = sub.add_parser(name)
        p.add_argument('--out', required=name != 'pool')
        if name == 'stills':
            p.add_argument('--tracks')
            p.add_argument('--scenes')
            p.add_argument('--redo', help='session names to take again, e.g. pit,crowd')
        if name in ('profile', 'loadtime'):
            p.add_argument('--reps', type=int, default=2 if name == 'profile' else 3)
        if name == 'profile':
            p.add_argument('--size', default='1280x720')
            p.add_argument('--like-perf', action='store_true', help='scenes and graphics settings of validation/perf_baseline.py (HIGH, dynamic resolution off, dry and weather)')
            p.add_argument('--at', default='', help='race seconds to dump at, e.g. 10,20,30,40 (default: wall-clock seconds as in AP-03)')
        if name == 'ab':
            p.add_argument('--before-root', required=True, help='a tree with the archive of the BEFORE code in build/default (git archive of the baseline commit, built with ./tools/defold build)')
            p.add_argument('--only')
            p.add_argument('--reps', type=int, default=0, help='override the repetitions of every scenario (default: the scenario list, 5 for the reference scene, 3 for the rest)')
            p.add_argument('--warmup', type=int, default=30)
            p.add_argument('--measure', type=int, default=60)
            p.add_argument('--retries', type=int, default=3)
            p.add_argument('--max-other-cpu', type=float, default=8.0, help='percent of all threads that programs other than the engine may use during the window (AP-03: 8)')
            p.add_argument('--quiet-threshold', type=float, default=15.0, help='system load in percent below which a run may start (AP-03: 15)')
            p.add_argument('--nvidia', action='store_true', help='two reads of the RTX 5070 with nvidia-smi (utilisation, process list, open files) inside every measured window; NOT recommended: it can wedge the NVIDIA driver (2026-11-21)')
            p.add_argument('--radeon-only', action='store_true', help='restrict the Vulkan loader to the Radeon driver (VK_DRIVER_FILES) and read only sysfs and /proc about the RTX 5070: the engine must hold no /dev/nvidia* file')
        if name == 'arms':
            p.add_argument('--scenario', required=True)
            p.add_argument('--before-root', required=True)
            p.add_argument('--arms', default='before,after,no_arena,no_stage,lod_hard,no_crowd,no_fx', help='before, after, before_b, an effect variant (ARM_CONFIGS) or at_<sha> (a tree of that commit under --trees)')
            p.add_argument('--trees', default=str(ROOT / 'build/ap22'), help='the folder with the trees tree_<sha> of the at_<sha> arms')
            p.add_argument('--reps', type=int, default=4)
            p.add_argument('--warmup', type=int, default=30)
            p.add_argument('--measure', type=int, default=60)
            p.add_argument('--retries', type=int, default=4)
            p.add_argument('--max-other-cpu', type=float, default=20.0)
            p.add_argument('--quiet-threshold', type=float, default=30.0)
            p.add_argument('--nvidia', action='store_true')
            p.add_argument('--radeon-only', action='store_true')
        if name == 'armsreport':
            p.add_argument('--scenario', required=True)
        if name == 'pool':
            p.add_argument('--scenario', required=True)
            p.add_argument('--series', required=True, help='comma separated series folders (each with ab/ or arms/)')
            p.add_argument('--a', default='before')
            p.add_argument('--b', default='after')
            p.add_argument('--json')
        if name == 'seconds':
            p.add_argument('--scenario', required=True, help='VFX-03, ...')
            p.add_argument('--min-ms', type=float, default=0.8)
        if name == 'abfacts':
            p.add_argument('--before-root', required=True)
            p.add_argument('--before-commit', default='f4e953f')
            p.add_argument('--series', help='a series folder whose runs name the selected Vulkan device (build/ap22/run)')
        if name == 'compare':
            p.add_argument('--csv', required=True)
            p.add_argument('--json')
            p.add_argument('--runs-csv')
        if name == 'perf':
            p.add_argument('--only')
            p.add_argument('--reps', type=int, default=0, help='override the repetitions of every scenario')
            p.add_argument('--warmup', type=int, default=30)
            p.add_argument('--measure', type=int, default=60)
            p.add_argument('--retries', type=int, default=3)
            p.add_argument('--max-other-cpu', type=float, default=8.0)
        if name == 'report':
            p.add_argument('--csv', required=True)
        if name == 'assemble':
            p.add_argument('--images', required=True, help='target folder for the JPEGs, e.g. docs/engineering/vfx-sprint-3/baseline/images')
    args = parser.parse_args()
    try:
        if args.command not in ('facts', 'report', 'assemble', 'compare', 'seconds', 'armsreport', 'pool'):
            ensure_private_netns([sys.executable, *sys.argv])
        {'facts': facts, 'stills': stills, 'profile': profile, 'loadtime': loadtime, 'perf': perf, 'report': report, 'assemble': assemble, 'ab': ab, 'abfacts': abfacts, 'compare': compare, 'seconds': seconds_report, 'arms': arms, 'armsreport': arms_report, 'pool': pool}[args.command](args)
    except Blocked as blocked:
        print('BLOCKED:', blocked)
        sys.exit(2)


if __name__ == '__main__':
    main()
