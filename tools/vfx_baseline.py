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
KEYS = ['rmtp_DrawCalls', 'rmtp_ParticlesAlive', 'rmtp_ParticleVertexCount', 'rmtp_ParticleFx', 'rmtp_ModelVertexCount', 'rmtp_Model', 'rmtp_Factory', 'rmtp_GOInstances',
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
    results = []
    scenes = [(t, 'dry', []) for t in TRACKS] + [('frostfire_run', 'heavy_snow', ['racing.weather_preset=heavy_snow']), ('machine_reign', 'heavy_rain', ['racing.weather_preset=heavy_rain']),
                                                 ('iron_chorus', 'heavy_rain', ['racing.weather_preset=heavy_rain'])]
    for track, label, extra in scenes:
        for rep in range(1, args.reps + 1):
            folder = out / ('%s_%s_r%d' % (track, label, rep))
            if not machine_state()['screen_ok']:
                raise Blocked('screen locked')
            configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.preferences=dev-baseline-profile', 'racing.track=' + track, 'racing.profile_dump=1', *COMMON, *extra]
            row = dict(track=track, scene=label, rep=rep)
            try:
                with Engine(folder, configs=configs, size=(1280, 720)) as engine:
                    deadline = time.time() + 150
                    while engine.alive() and time.time() < deadline:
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


def quiet(max_wait=600, threshold=15.0):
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
    for name in ('facts', 'stills', 'profile', 'loadtime', 'perf', 'report', 'assemble'):
        p = sub.add_parser(name)
        p.add_argument('--out', required=True)
        if name == 'stills':
            p.add_argument('--tracks')
            p.add_argument('--scenes')
            p.add_argument('--redo', help='session names to take again, e.g. pit,crowd')
        if name in ('profile', 'loadtime'):
            p.add_argument('--reps', type=int, default=2 if name == 'profile' else 3)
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
        if args.command not in ('facts', 'report', 'assemble'):
            ensure_private_netns([sys.executable, *sys.argv])
        {'facts': facts, 'stills': stills, 'profile': profile, 'loadtime': loadtime, 'perf': perf, 'report': report, 'assemble': assemble}[args.command](args)
    except Blocked as blocked:
        print('BLOCKED:', blocked)
        sys.exit(2)


if __name__ == '__main__':
    main()
