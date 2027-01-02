#!/usr/bin/env python3
"""Sprint 4 / S4-03: reproducible audio baseline on the Radeon 890M. Read-only against the game.

It starts DEBUG engines with documented `racing.*` development switches (seed 731, autoplay or the existing audio probes, own profile, no save),
lets the game mix its REAL audio (OpenAL Soft, the sound thread runs) and records the final mix: by default with OpenAL Soft's own `wave` backend (the exact
device mix into a WAV file, no PipeWire, nothing reaches the speakers); `--capture pulse` uses an isolated PipeWire null sink instead (its monitor is
silent on this machine since the 2026-11-22 restart, see 12-performance.md). It measures what the running process and its
log can tell: frame times (RENDER_BENCHMARK, the in-game module of Sprint 3), process RAM, CPU per thread, GPU engine time of the process, managed
audio voices and audio update time (AUDIO_DEBUG), load time (RR_EV phases), audio/engine errors, and level/clipping of the recorded output.
A value that no measuring path exists for is written as null and reported as NOT MEASURED. Nothing is estimated. Nothing edits game.project.

  tools/audio_pipeline/baseline.py facts  --out DIR
  tools/audio_pipeline/baseline.py run    --out DIR [--only AB-01,AB-03] [--reps 3] [--retries 2]     (resumable: accepted runs are kept)
  tools/audio_pipeline/baseline.py report --out DIR                                                   (runs.csv, summary.csv, summary.json)
  tools/audio_pipeline/baseline.py combine --out DIR --series s1=DIR --series s2=DIR [--cpu-invalid s1]  (one table over several series + repeatability)

Run it with the QA interpreter (numpy + soundfile): .cache/ui-qa/bin/python tools/audio_pipeline/baseline.py ...
Every engine runs inside `unshare -rn` (a debug engine's service listens on every interface), one engine at a time, in a private nested Xwayland.
Exit 2 = BLOCKED.
"""
import argparse, csv, json, os, re, signal, statistics, subprocess, sys, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, git, host_facts, log_problems, sha256_file, write_json  # noqa: E402
from dev_lib import perf  # noqa: E402
import defold_output  # noqa: E402

ENGINE_BIN = ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'
RADEON_ICD = '/usr/share/vulkan/icd.d/radeon_icd.x86_64.json'
SINK = 'riff_s4_baseline'
SIZE = (1280, 720)
# S4-39: the S4-03 protocol measures in a private nested Xwayland, which a locked screen throttles to 1 fps. A series that has to run for hours while the owner is away can run inside
# `gamescope --backend headless` instead (display 'existing', no screen check); the compositor is part of the conditions then and the same for every arm (bench_ab.py --display headless).
SCREEN_CHECK = True
DISPLAY_MODE = 'nested'
HZ = os.sysconf('SC_CLK_TCK')
NCPU = os.cpu_count() or 1
AUDIO_THREAD = re.compile(r'(?i)sound|alsoft|mixer|pulse|audio|pipewire|pw-')

# ---- fixed configuration shared by every scenario (the "same conditions" of the protocol) -------------------------------------------------
COMMON = {
    'racing.boot_mode': 'race', 'racing.race_seed': '731', 'racing.difficulty': 'headliner', 'racing.preferences': 'audio-baseline',
    'racing.devtools': '1', 'racing.devtools_perf': '1', 'racing.audio_debug': '1', 'racing.graphics_quality': 'HIGH', 'racing.dynamic_resolution': 'OFF',
    'racing.display_sync': '0', 'racing.vsync': '0', 'racing.frame_limit': '0', 'display.width': str(SIZE[0]), 'display.height': str(SIZE[1]),
    'display.high_dpi': '0', 'display.vsync': '0', 'display.swap_interval': '0', 'display.fullscreen': '0',
    'engine.run_while_iconified': '1', 'profiler.port': '0',
}
BENCH = {'racing.autoplay': '1', 'racing.benchmark': '1', 'racing.benchmark_racing': '1', 'racing.benchmark_warmup': '30', 'racing.benchmark_seconds': '90'}
PROBE = {'racing.autoplay': '0', 'racing.preferences': 'audio_probe', 'physics.max_fixed_timesteps': '8', 'engine.max_time_step': '0.2'}
TRACKS = {'AB-01': ('iron_chorus', 'Iron Chorus'), 'AB-02': ('razorline_riot', 'Razorline Riot'), 'AB-03': ('cathedral_of_ash', 'Into the Cathedral'),
          'AB-04': ('machine_reign', 'Thunderforge'), 'AB-05': ('frostfire_run', 'Frostfire Run')}

SCENARIOS = [
    dict(id='AB-01', kind='bench', tier=1, track='iron_chorus', cases='volles Feld',
         title='Iron Chorus, 12-driver field (Headliner), autoplay, soundtrack + all SFX/ambience', config={}),
    dict(id='AB-06', kind='bench', tier=1, track='iron_chorus', cases='Einzelkart',
         title='Iron Chorus, ONE moving kart (field parked by the lap fixture), soundtrack + SFX', config={'racing.autoplay': '0', 'racing.lap_probe': 'normal', 'racing.lap_probe_laps': '3'}),
    dict(id='AB-07', kind='fixture', tier=1, track='iron_chorus', cases='deterministische Ereignisse, Pause/Fortsetzen',
         title='Audible fixture: 36 s of injected drift/landing/collision/remix/route/UI events, pause and resume (game/main/audio_probe.lua)',
         config={**PROBE, 'racing.autoplay': '1', 'racing.audio_probe': 'fixture', 'racing.test_music': '2'}, marker='AUDIO_FIXTURE_PASS', timeout=240),
    dict(id='AB-08', kind='music-menu', tier=1, track='iron_chorus', cases='Menüs, Neustart der Musik, Rennübergang',
         title='Menu soundtrack: track select, preview, race transition, music restart, pause/resume (game/app/music_menu_probe.lua)',
         config={**PROBE, 'racing.boot_mode': 'track_select', 'racing.audio_probe': 'music-menu', 'racing.test_music': '2', 'racing.music_probe': '1', 'racing.music_menu_probe': '1'},
         marker='MUSIC_MENU_PASS', timeout=300),
    # S4-15: twelve drivers scripted around the player (game/main/field_probe.lua), 44 s of dense fields. Tier 3: never part of the standard sets; tools/audio_pipeline/field_cost.py runs it.
    dict(id='AB-11', kind='fixture', tier=3, track='iron_chorus', cases='zwölf Fahrer, dichtes Feld (Stresstest)',
         title='Twelve-driver stress test: grid, streams, weave, burst, empty road, rivals scripted around the player (game/main/field_probe.lua)',
         config={**PROBE, 'racing.autoplay': '1', 'racing.audio_probe': 'fixture', 'racing.field_probe': 'stress', 'racing.test_music': '2'}, marker='FIELD_PROBE_PASS', timeout=240),
    # S4-39: the longest race the game offers: the top difficulty runs ELEVEN laps (game/content/foundation/difficulties.json, lap_count 11), twelve karts, the AI drives the player. The race smoke
    # (racing.smoke) is NOT usable here: it builds its own five-driver, three-lap race. The render benchmark measures a 700 s window (30 s warm-up): about eight of the eleven laps, in the racing phase
    # throughout (a leader's finish would end the phase and invalidate the window). Tier 3: about 12 minutes a run, never part of the standard sets.
    dict(id='AB-12', kind='bench', tier=3, track='iron_chorus', cases='11 Runden (längstes Rennen, ca. 8 Runden gemessen)',
         title='Eleven-lap race of the top difficulty, twelve karts, autoplay, soundtrack + all SFX/ambience; 700 s window (about eight laps)',
         config={'racing.difficulty': 'legendary_set', 'racing.benchmark_seconds': '730'}, timeout=1100),
    dict(id='AB-09', kind='music', tier=1, track='iron_chorus', cases='Final Lap',
         title='Final lap: 2 laps driven by the lap fixture (field parked), final-lap hook, finish, results music',
         config={**PROBE, 'racing.audio_probe': 'music', 'racing.test_music': '2', 'racing.music_probe': '1', 'racing.lap_probe': 'normal', 'racing.lap_probe_laps': '2'},
         # The probe's own pass marker (MUSIC_PROBE_PASS) needs the app to reach its RESULTS state, which it does not in the current build (see 12-performance.md F-02):
         # the scenario therefore ends 10 s after the results music has started, and needs the final-lap response and the results response in the log.
         marker='MUSIC_RESPONSE mode=results', also=('MUSIC_RESPONSE mode=final',), stop_after='MUSIC_RESPONSE mode=results', grace=10, timeout=420),
    dict(id='AB-10', kind='pit', tier=1, track='iron_chorus', cases='Pitstop',
         title='Human pit stop with crew (qa fixture "pitstop"): real service, music duck, pit tools (game/app/pit_audio_probe.lua)',
         config={**PROBE, 'racing.audio_probe': 'pit', 'racing.test_music': '2', 'racing.music_probe': '1', 'racing.pit_audio_probe': '1',
                 'racing.qa_scenario': 'pitstop', 'racing.cap_request': '1'}, marker='AUDIO_PIT_NATIVE_PASS', timeout=300),
]
for sid, (track, name) in TRACKS.items():
    if sid != 'AB-01':
        SCENARIOS.append(dict(id=sid, kind='bench', tier=2, track=track, cases='volles Feld', title=name + ', 12-driver field (Headliner), autoplay, soundtrack + all SFX/ambience', config={}))
SCENARIOS.sort(key=lambda s: s['id'])
BY_ID = {s['id']: s for s in SCENARIOS}


# ---- helpers -------------------------------------------------------------------------------------------------------------------------
def machine_state():
    """Lock / display state: a locked or powered-off screen throttles the nested Xwayland to 1 fps (memory: screen-lock-throttles-nested-xwayland)."""
    dpms = Path('/sys/class/drm/card1-eDP-1/dpms')
    state = {'dpms': dpms.read_text().strip() if dpms.exists() else 'unknown', 'greeter': False}
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit():
            try:
                if (entry / 'comm').read_text().startswith('kscreenlocker_g'):
                    state['greeter'] = True
                    break
            except OSError:
                pass
    state['load1'] = float(Path('/proc/loadavg').read_text().split()[0])
    state['ok'] = state['dpms'] in ('On', 'unknown') and not state['greeter']
    if not SCREEN_CHECK:
        state['ok'] = True              # a headless compositor does not care about the owner's screen; the fields above stay as a record
        state['screen_check'] = False
    return state


def system_busy():
    f = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:9]]
    return sum(f) - f[3] - f[4], sum(f)


def foreign_engines():
    count = 0
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit():
            try:
                argv = (entry / 'cmdline').read_bytes().split(b'\0')
            except OSError:
                continue
            if argv and argv[0].endswith(b'dmengine'):
                count += 1
    return count


def wait_ready(max_wait_s, threshold=12.0, note=print):
    """Start a run only when the screen is unlocked and on, no other engine runs and the machine is quiet (below `threshold` percent busy, 3 samples in a row of 5 s).
    A locked screen throttles the nested Xwayland to 1 fps and foreign CPU load changes every number: neither is ever measured through. Never inhibits the lock,
    never touches foreign processes: it waits (raises Blocked after `max_wait_s`)."""
    start, good, last_note = time.monotonic(), 0, 0
    while True:
        state, engines = machine_state(), foreign_engines()
        busy = None
        if state['ok'] and engines == 0:
            b0, t0 = system_busy()
            time.sleep(5)
            b1, t1 = system_busy()
            busy = (b1 - b0) / (t1 - t0) * 100
            good = good + 1 if busy < threshold and machine_state()['ok'] else 0
            if good >= 3:
                return {'quiet': True, 'waited_s': round(time.monotonic() - start), 'busy_pct': round(busy, 1), 'screen': state}
        else:
            good = 0
            time.sleep(5)
        if time.monotonic() - last_note > 300:
            last_note = time.monotonic()
            note('waiting for a quiet unlocked machine: screen_ok=%s greeter=%s foreign_engines=%s busy=%s%% (%d s)' % (state['ok'], state['greeter'], engines, None if busy is None else round(busy), time.monotonic() - start), flush=True)
        if time.monotonic() - start > max_wait_s:
            raise Blocked('no quiet unlocked machine within %d s (screen_ok=%s foreign_engines=%s busy=%s)' % (max_wait_s, state['ok'], engines, busy))


class Sampler(threading.Thread):
    """0.5 s samples of the engine process: RSS/HWM, CPU ticks per thread, system busy ticks, display state."""

    def __init__(self, pid):
        super().__init__(daemon=True)
        self.pid, self.rows, self.stop_flag, self.bad = pid, [], threading.Event(), []

    def run(self):
        last_check = 0
        while not self.stop_flag.is_set():
            now = time.time()
            row = {'t': now}
            try:
                status = Path('/proc/%d/status' % self.pid).read_text()
                row['rss_kib'] = int(re.search(r'VmRSS:\s+(\d+)', status)[1])
                row['hwm_kib'] = int(re.search(r'VmHWM:\s+(\d+)', status)[1])
                row['threads'] = int(re.search(r'Threads:\s+(\d+)', status)[1])
                per = {}
                for tid in os.listdir('/proc/%d/task' % self.pid):
                    try:
                        comm = Path('/proc/%d/task/%s/comm' % (self.pid, tid)).read_text().strip()
                        fields = Path('/proc/%d/task/%s/stat' % (self.pid, tid)).read_text().rsplit(')', 1)[1].split()
                    except OSError:
                        continue
                    per['%s#%s' % (comm, tid)] = int(fields[11]) + int(fields[12])
                row['ticks'] = per
                row['busy'], row['total'] = system_busy()
                row['drm'] = perf.drm(self.pid)
            except (OSError, AttributeError, TypeError):
                break
            if now - last_check > 2:
                last_check = now
                state = machine_state()
                if not state['ok']:
                    self.bad.append({'t': now, **state})
            self.rows.append(row)
            self.stop_flag.wait(.5)

    def stop(self):
        self.stop_flag.set()
        self.join(5)


def window_stats(rows, t0, t1):
    """Process statistics of the samples between t0 and t1. CPU is the sum of the increments between CONSECUTIVE samples per thread: a thread that is replaced
    in the window (the sound thread was, in series 1) neither goes negative nor drops out; a thread that exists only in the later sample counts from 0, one that
    vanished contributes nothing after its last sample. `thread_churn` counts such appearances and disappearances."""
    sel = [r for r in rows if t0 <= r['t'] <= t1 and 'ticks' in r]
    if len(sel) < 3:
        return None
    a, b = sel[0], sel[-1]
    span = b['t'] - a['t']
    by_name, churn = {}, 0
    for prev, cur in zip(sel, sel[1:]):
        churn += len(set(cur['ticks']) ^ set(prev['ticks']))
        for key, ticks in cur['ticks'].items():
            name = key.rsplit('#', 1)[0]
            by_name[name] = by_name.get(name, 0) + max(0, ticks - prev['ticks'].get(key, 0))
    by_name = {k: v / HZ / span for k, v in by_name.items()}
    total = sum(by_name.values())
    engine_share_pct = total / NCPU * 100
    busy = (b['busy'] - a['busy']) / max(1, b['total'] - a['total']) * 100
    out = {'window_s': round(span, 1), 'cpu_cores_total': round(total, 3), 'cpu_cores_audio_threads': round(sum(v for k, v in by_name.items() if AUDIO_THREAD.search(k)), 3),
           'cpu_top_threads': {k: round(v, 3) for k, v in sorted(by_name.items(), key=lambda kv: -kv[1])[:6]}, 'cpu_by_thread': {k: round(v, 4) for k, v in by_name.items()}, 'thread_churn': churn,
           'rss_mib_start': round(a['rss_kib'] / 1024, 1), 'rss_mib_end': round(b['rss_kib'] / 1024, 1), 'rss_mib_max': round(max(r['rss_kib'] for r in sel) / 1024, 1),
           'hwm_mib_end': round(b['hwm_kib'] / 1024, 1), 'threads_max': max(r['threads'] for r in sel),
           'system_busy_pct': round(busy, 1), 'other_cpu_pct': round(max(0.0, busy - engine_share_pct), 1)}
    if a.get('drm') and b.get('drm'):
        out['gpu_gfx_busy_pct'] = round((b['drm']['gfx_ns'] - a['drm']['gfx_ns']) / 1e9 / span * 100, 1)
        out['gpu_vram_mib'], out['gpu_gtt_mib'] = round(b['drm']['vram_kib'] / 1024, 1), round(b['drm']['gtt_kib'] / 1024, 1)
    return out


def save_samples(rows, path):
    """The raw 0.5 s samples (gzip CSV): time, RSS, system ticks, GPU engine ns and the CPU ticks per thread NAME, so every statistic can be recomputed."""
    import gzip
    with gzip.open(path, 'wt', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['t', 'rss_kib', 'hwm_kib', 'threads', 'sys_busy_ticks', 'sys_total_ticks', 'gpu_gfx_ns', 'ticks_by_thread'])
        for r in rows:
            if 'ticks' in r:
                w.writerow(['%.2f' % r['t'], r['rss_kib'], r['hwm_kib'], r['threads'], r['busy'], r['total'], (r.get('drm') or {}).get('gfx_ns', ''), json.dumps(r['ticks'], sort_keys=True)])


# ---- audio plumbing ------------------------------------------------------------------------------------------------------------------
class Sink:
    """An isolated PipeWire null sink: the engine's real audio goes here, never to the speakers."""

    def __enter__(self):
        for line in subprocess.run(['pactl', 'list', 'short', 'modules'], capture_output=True, text=True).stdout.splitlines():
            if 'sink_name=' + SINK in line:                       # a null sink of an earlier interrupted run of THIS tool (same name): remove it
                subprocess.run(['pactl', 'unload-module', line.split()[0]], capture_output=True)
        self.module = subprocess.check_output(['pactl', 'load-module', 'module-null-sink', 'sink_name=' + SINK, 'rate=44100', 'channels=2'], text=True).strip()
        sinks = json.loads(subprocess.run(['pactl', '--format=json', 'list', 'sinks'], capture_output=True, text=True).stdout)
        self.index = next(s['index'] for s in sinks if s['name'] == SINK)
        return self

    def __exit__(self, *exc):
        subprocess.run(['pactl', 'unload-module', self.module], check=False)

    def route(self, pid, stop):
        """Move the engine's playback streams to the sink (OpenAL may create short-lived enumeration streams)."""
        routed = set()
        while not stop.is_set():
            try:
                for item in json.loads(subprocess.run(['pactl', '--format=json', 'list', 'sink-inputs'], capture_output=True, text=True).stdout or '[]'):
                    if item.get('properties', {}).get('application.process.id') == str(pid) and item['index'] not in routed:
                        ok = item['sink'] == self.index or subprocess.run(['pactl', 'move-sink-input', str(item['index']), SINK], capture_output=True).returncode == 0
                        if ok and subprocess.run(['pactl', 'set-sink-input-volume', str(item['index']), '100%'], capture_output=True).returncode == 0:
                            routed.add(item['index'])
            except (subprocess.CalledProcessError, ValueError):
                pass
            stop.wait(.5 if not routed else 2)
        return routed


def recording_metrics(path, t_from, t_to):
    import numpy as np, soundfile as sf
    x, rate = sf.read(path)
    out = {'recorded_s': round(len(x) / rate, 1), 'rate': rate}
    if not len(x):
        return {**out, 'peak_dbfs': None, 'rms_dbfs': None, 'clipped_samples': None, 'note': 'NOT MEASURED (empty recording)'}
    mono = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    out['peak_dbfs'] = round(20 * np.log10(max(float(mono.max()), 1e-12)), 2)
    out['rms_dbfs'] = round(20 * np.log10(max(float(np.sqrt(np.mean(np.square(x)))), 1e-12)), 2)
    out['clipped_samples'] = int(np.sum(mono >= 0.999))
    out['silent'] = bool(np.sqrt(np.mean(np.square(x))) < 1e-5)
    a, b = int(max(0, t_from) * rate), int(max(0, t_to) * rate)
    seg = x[a:b]
    if len(seg) > rate:
        out['window_rms_dbfs'] = round(20 * np.log10(max(float(np.sqrt(np.mean(np.square(seg)))), 1e-12)), 2)
        out['window_peak_dbfs'] = round(20 * np.log10(max(float(np.abs(seg).max()), 1e-12)), 2)
        # silence gaps inside the window (a dropped bank would show here): longest run below -80 dBFS
        env = np.abs(seg) if seg.ndim == 1 else np.abs(seg).max(axis=1)
        quiet = env < 10 ** (-80 / 20)
        longest = run = 0
        for v in quiet[:: max(1, rate // 200)]:
            run = run + 1 if v else 0
            longest = max(longest, run)
        out['longest_silence_s'] = round(longest / 200, 2)
    ff = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-ss', str(max(0, t_from)), '-t', str(max(1, t_to - t_from)), '-i', str(path), '-af',
                         'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.search(r'Integrated loudness:\s*\n\s*I:\s*(-?[\d.]+) LUFS', ff)
    t = re.search(r'True peak:\s*\n\s*Peak:\s*(-?[\d.]+) dBFS', ff)
    out['window_integrated_lufs'] = float(m[1]) if m else None
    out['window_true_peak_dbtp'] = float(t[1]) if t else None
    return out


# ---- log parsing ---------------------------------------------------------------------------------------------------------------------
AUDIO_LINE = re.compile(r'AUDIO_DEBUG speed=\S+ low=\S+ high=\S+ pitch=\S+ surface=\S+ zone=\S+ voices=(\d+) loops=(\d+) tyre_loops=(\d+) peak=(\d+) update_ms=([\d.]+) mean_ms=([\d.]+) p95_ms=([\d.]+)')
AUDIO_NOISE = re.compile(r'(?i)sound|openal|alsoft|AL lib|audio|pulse|pipewire|mixer|voice|bank|music')


def parse_log(log, t_start):
    out = {}
    lines = [(int(m[1]), int(m[2]), int(m[3]), int(m[4]), float(m[5]), float(m[6]), float(m[7])) for m in AUDIO_LINE.finditer(log)]
    if lines:
        voices = [l[0] for l in lines]
        out['audio_debug'] = {'samples': len(lines), 'voices_median': statistics.median(voices), 'voices_max': max(voices), 'loops_max': max(l[1] for l in lines),
                              'tyre_loops_max': max(l[2] for l in lines), 'managed_peak': lines[-1][3], 'update_ms_peak': lines[-1][4], 'update_ms_mean': lines[-1][5],
                              'update_ms_p95_bucket': lines[-1][6], 'note': 'every 5 race seconds, cumulative since race start; update_ms = the audio modules of one frame'}
    else:
        out['audio_debug'] = None
    sound = re.search(r'INFO:SOUND:\s+nSamplesPerSec:\s+(\d+)', log)
    thread = re.search(r'INFO:SOUND:\s+useThread:\s+(\d+)', log)
    device = re.search(r"Initialised sound device '([^']*)'", log)
    out['sound_device'] = {'rate': int(sound[1]) if sound else None, 'thread': bool(int(thread[1])) if thread else None, 'device': device[1] if device else None}
    bench = re.search(r'RENDER_BENCHMARK (\{.*\})', log)
    out['render_benchmark'] = json.loads(bench[1]) if bench else None
    events = {m[1]: float(m[2]) for m in re.finditer(r'RR_EV \{[^}]*"event":"phase","phase":"(\w+)"[^}]*"w":([\d.]+)', log)}
    out['load_s'] = {'to_countdown': round(events['countdown'] - t_start, 2) if 'countdown' in events else None,
                     'to_racing': round(events['racing'] - t_start, 2) if 'racing' in events else None}
    problems = log_problems(log)
    out['problem_lines'] = {'total': len(problems), 'audio_related': sum(1 for l in problems if AUDIO_NOISE.search(l)), 'first': [l[:200] for l in problems[:6]]}
    out['script_errors'] = len(re.findall(r'ERROR:SCRIPT:', log))
    out['markers'] = {k: (k in log) for k in ('AUDIO_FIXTURE_PASS', 'MUSIC_MENU_PASS', 'MUSIC_PROBE_PASS', 'AUDIO_PIT_NATIVE_PASS', 'RUNTIME_SMOKE_PASS')}
    gpu = re.search(r'Vulkan device selected: (.+)', log)
    out['gpu_log'] = gpu[1].strip() if gpu else None
    return out


# ---- one run -------------------------------------------------------------------------------------------------------------------------
OVERRIDES = {}                       # tool tests only (--set key=value): stored in every run.json, so an overridden run can never pass for a protocol run


def configs_of(scenario):
    merged = {**COMMON, **(BENCH if scenario['kind'] == 'bench' else {}), **scenario['config'], 'racing.track': scenario['track'], **OVERRIDES}
    return [k + '=' + v for k, v in merged.items()]


def run_once(scenario, label, out_dir, sink, max_wait_s, capture='wave'):
    folder = out_dir / 'raw' / label
    folder.mkdir(parents=True, exist_ok=True)
    gate = wait_ready(max_wait_s) if max_wait_s else {'quiet': False, 'waited_s': 0, 'busy_pct': None, 'screen': machine_state(), 'note': 'UNGATED (tool test): never accepted'}
    state0 = gate['screen']
    result = {'label': label, 'scenario': scenario['id'], 'kind': scenario['kind'], 'track': scenario['track'], 'configs': configs_of(scenario), 'gate': gate, 'screen_before': state0}
    recording = folder / 'output.wav'
    env = {'VK_DRIVER_FILES': RADEON_ICD, 'VK_ICD_FILENAMES': RADEON_ICD, 'RIFF_NO_DIALOG': '1', 'LP_NUM_THREADS': '2'}
    rec = None
    if capture == 'wave':
        conf = folder / 'alsoft.conf'
        conf.write_text('[general]\ndrivers=wave\n[wave]\nfile=%s\n' % recording)
        env.update({'ALSOFT_DRIVERS': 'wave', 'ALSOFT_CONF': str(conf)})
    else:
        env.update({'ALSOFT_DRIVERS': 'pulse', 'PULSE_SINK': SINK})
        rec = subprocess.Popen(['parecord', '--device=%s.monitor' % SINK, '--file-format=wav', '--format=s16le', '--rate=44100', '--channels=2', str(recording)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(.5)
    t_rec0 = time.time()
    stop_route, routed = threading.Event(), set()
    t_start = time.time()
    exit_code, timed_out, ended_by_marker = None, False, False
    sampler = None
    try:
        with Engine(folder, configs=configs_of(scenario), size=SIZE, env=env, engine_bin=ENGINE_BIN, project=scenario.get('project'), display=DISPLAY_MODE) as engine:       # 'project': another build (S4-15 before/after)
            pid = engine.proc.pid
            sampler = Sampler(pid)
            sampler.start()
            if sink is not None:                                  # pulse capture only: move the engine's streams to the null sink
                threading.Thread(target=lambda: routed.update(sink.route(pid, stop_route)), daemon=True).start()
            deadline = time.monotonic() + scenario.get('timeout', 90 + 300)
            seen_at = None
            while engine.proc.poll() is None:
                if time.monotonic() > deadline:
                    timed_out = True
                    break
                if scenario.get('stop_after') and scenario['stop_after'] in engine.log():          # a probe whose own end marker is not reachable: stop `grace` s after its last response
                    seen_at = seen_at or time.monotonic()
                    if time.monotonic() - seen_at >= scenario.get('grace', 10):
                        ended_by_marker = True
                        break
                time.sleep(.5)
            t_end = time.time()
            exit_code = engine.proc.poll()
            log = engine.log()
    finally:
        stop_route.set()
        if sampler:
            sampler.stop()
        if rec:
            rec.send_signal(signal.SIGINT)
            try:
                rec.wait(10)
            except subprocess.TimeoutExpired:
                rec.kill()
    (folder / 'engine.log').write_text(log)
    if sampler:
        save_samples(sampler.rows, folder / 'samples.csv.gz')
    result.update(parse_log(log, t_start))
    result.update(exit_code=exit_code, timed_out=timed_out, wall_s=round(t_end - t_start, 1), audio_streams_routed=len(routed))
    # window: bench = the last 60 s the benchmark measured; everything else = from the race/probe start to the exit
    seconds = (result['render_benchmark'] or {}).get('seconds')
    w1 = t_end - 0.3
    w0 = w1 - 60 if scenario['kind'] == 'bench' else (t_start + result['load_s']['to_racing'] if result['load_s']['to_racing'] else t_start + 12)
    result['window'] = window_stats(sampler.rows, w0, w1) if sampler else None
    drm_rows = [r for r in (sampler.rows if sampler else []) if r.get('drm')]
    result['gpu_fdinfo_driver'] = drm_rows[-1]['drm']['driver'] if drm_rows else None
    result['frames_rr_perf'] = perf.summarize_frames(perf.perf_windows(log, w0, w1))
    result['screen_bad_samples'] = len(sampler.bad) if sampler else None
    if capture == 'wave' and recording.exists():
        import soundfile as sf
        t_rec0 = t_end - sf.info(str(recording)).duration                  # the wave device starts at sound init and mixes in real time until the engine exits
    result['recording'] = recording_metrics(recording, w0 - t_rec0, w1 - t_rec0) if recording.exists() else {'silent': True, 'note': 'NOT MEASURED (no recording)'}
    result['capture'] = capture
    result['host'] = {k: host_facts(log)[k] for k in ('gpu', 'graphics_backend', 'engine_version')}
    if recording.exists():
        recording.unlink()                   # the raw recording (11-20 MB per minute) is evidence during the run, not a repository file
    # acceptance
    proof = {'vulkan': result['host']['graphics_backend'] == 'vulkan', 'radeon_890m': 'Radeon 890M' in (result['gpu_log'] or ''),
             'amdgpu_fdinfo': bool(result['window'] and 'gpu_gfx_busy_pct' in (result['window'] or {}))}
    marker_ok = (scenario['marker'] in log and all(m in log for m in scenario.get('also', ()))) if scenario.get('marker') else True
    result['ended_by_marker'] = ended_by_marker
    bench = result['render_benchmark']
    checks = {'exit_zero': (exit_code == 0 or ended_by_marker) and not timed_out, 'marker': marker_ok,
              'benchmark_valid': (bench is not None and bench.get('racing_valid') is True and bench.get('sample_scope') == 'racing') if scenario['kind'] == 'bench' else True,
              'render_size': (bench is None) or (bench.get('width'), bench.get('height')) == SIZE if scenario['kind'] == 'bench' else True,
              'gpu_proof': all(proof.values()), 'screen_ok_during': not (sampler and sampler.bad), 'window_measured': result['window'] is not None,
              'quiet_start': gate['quiet'], 'other_cpu_low': (result['window'] or {}).get('other_cpu_pct', 100) <= 12,
              'audio_not_silent': not result['recording'].get('silent', True), 'audio_streams': len(routed) > 0 or capture == 'wave', 'no_script_errors': result['script_errors'] == 0}
    result.update(gpu_proof=proof, checks=checks, accepted=all(checks.values()) and max_wait_s > 0 and not OVERRIDES)
    write_json(folder / 'run.json', result)
    return result


def cmd_run(args):
    ensure_private_netns([sys.executable, *sys.argv])
    OVERRIDES.update(dict(item.split('=', 1) for item in args.set))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    only = args.only.split(',') if args.only else [s['id'] for s in SCENARIOS if s['tier'] <= args.tier]
    status = out / 'status.jsonl'
    import contextlib
    with (Sink() if args.capture == 'pulse' else contextlib.nullcontext()) as sink:
        for sid in only:
            scenario = BY_ID[sid]
            for rep in range(1, args.reps + 1):
                label = '%s_r%d' % (sid, rep)
                done = out / 'raw' / label / 'run.json'
                if done.exists() and json.loads(done.read_text()).get('accepted'):
                    print(label, 'already accepted', flush=True)
                    continue
                for attempt in range(1, args.retries + 2):
                    t0 = time.time()
                    result = run_once(scenario, label, out, sink, args.max_wait_h * 3600 if not args.ungated else 0, args.capture)
                    with status.open('a') as f:
                        f.write(json.dumps({'label': label, 'attempt': attempt, 'accepted': result['accepted'], 'failed_checks': [k for k, v in result['checks'].items() if not v],
                                            'seconds': round(time.time() - t0)}) + '\n')
                    print(label, 'attempt', attempt, 'ACCEPTED' if result['accepted'] else 'REJECTED ' + ','.join(k for k, v in result['checks'].items() if not v), flush=True)
                    if result['accepted']:
                        break
                    (out / 'raw' / label / 'run.json').rename(out / 'raw' / label / ('rejected-attempt%d.json' % attempt))
    return 0


# ---- facts and report ------------------------------------------------------------------------------------------------------------------
def read(path, default=None):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return default


def cmd_facts(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    project = (ROOT / 'game.project').read_text()
    sound = dict(re.findall(r'^(\w+)\s*=\s*(.+)$', project.split('[sound]', 1)[1].split('\n[', 1)[0], re.M)) if '[sound]' in project else {}
    cpu = re.search(r'model name\s*:\s*(.+)', read('/proc/cpuinfo', ''))
    lspci = subprocess.run(['lspci', '-nn'], capture_output=True, text=True).stdout
    pactl = subprocess.run(['pactl', 'info'], capture_output=True, text=True, env={**os.environ, 'LC_ALL': 'C'}).stdout
    engine_strings = subprocess.run(['strings', str(ENGINE_BIN)], capture_output=True, text=True).stdout
    facts = {
        'commit': git('rev-parse', 'HEAD').strip(), 'branch': git('rev-parse', '--abbrev-ref', 'HEAD').strip(), 'dirty_tracked_files': len([l for l in git('status', '--short', '--untracked-files=no').splitlines() if l.strip()]),
        'game_project_sha256': sha256_file(ROOT / 'game.project'), 'game_project_sound': sound,
        'archive': {'path': 'build/default', 'sha256': defold_output.sha256(ROOT / 'build/default'), 'bytes': defold_output.size(ROOT / 'build/default'),
                    'mtime': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(defold_output.modified(ROOT / 'build/default')))},
        'projectc_sha256': sha256_file(ROOT / 'build/default/game.projectc'),
        'engine': {'path': str(ENGINE_BIN.relative_to(ROOT)), 'sha256': sha256_file(ENGINE_BIN), 'bytes': ENGINE_BIN.stat().st_size, 'variant': 'debug',
                   'mtime': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ENGINE_BIN.stat().st_mtime)), 'contains_imgui_or_bridge': 'DEFOLDIMGUI' in engine_strings},
        'defold_pin': json.loads((ROOT / 'tools/defold-version.json').read_text()),
        'os': host_facts('')['os'], 'kernel': os.uname().release, 'cpu': cpu[1] if cpu else None, 'logical_cpus': NCPU,
        'cpu_governor': read('/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor'), 'cpu_max_khz_cap': read('/sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq'),
        'mem_total_mib': round(int(re.search(r'MemTotal:\s+(\d+)', read('/proc/meminfo', '')) [1]) / 1024),
        'gpus': [l for l in lspci.splitlines() if re.search(r'VGA|3D|Display', l)], 'vulkan_loader_for_runs': 'VK_DRIVER_FILES=' + RADEON_ICD + ' (the NVIDIA driver is never opened)',
        'pipewire': {'server': re.search(r'Server Name:\s*(.+)', pactl)[1] if re.search(r'Server Name:\s*(.+)', pactl) else None, 'default_sink': re.search(r'Default Sink:\s*(.+)', pactl)[1] if re.search(r'Default Sink:\s*(.+)', pactl) else None},
        'test_sink': {'name': SINK, 'format': 'module-null-sink rate=44100 channels=2', 'routing': 'PULSE_SINK + pactl move-sink-input of the engine process streams; ALSOFT_DRIVERS=pulse'},
        'resolution': '%dx%d' % SIZE, 'display': 'private nested Xwayland (no desktop scaling), one engine at a time, unshare -rn',
        'ffmpeg': subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True).stdout.splitlines()[0], 'python': sys.version.split()[0],
        'machine_state': machine_state(), 'time_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    }
    write_json(out / 'environment.json', facts)
    print(json.dumps({k: facts[k] for k in ('commit', 'branch', 'dirty_tracked_files', 'game_project_sha256', 'archive', 'engine', 'cpu', 'gpus')}, indent=1))
    return 0


def med(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 3) if values else None


def row_of(r):
    """One run.json as one row of runs.csv (S4-39: shared with bench_ab.py; behaviour unchanged)."""
    b, w, a, rec = r.get('render_benchmark') or {}, r.get('window') or {}, r.get('audio_debug') or {}, r.get('recording') or {}
    rr = r.get('frames_rr_perf') or {}
    return {'run': r['label'], 'scenario': r['scenario'], 'accepted': r['accepted'], 'kind': r['kind'], 'track': r['track'], 'wall_s': r['wall_s'],
                 'fps': round(b['fps'], 2) if b.get('fps') else rr.get('avg_fps'), 'median_ms': round(b['median_ms'], 2) if b.get('median_ms') else rr.get('median_frametime_ms'),
                 'p95_ms': round(b['p95_ms'], 2) if b.get('p95_ms') else rr.get('p95_ms_median_of_windows'), 'p99_ms': round(b['p99_ms'], 2) if b.get('p99_ms') else rr.get('p99_ms_median_of_windows'),
                 'max_ms': round(b['max_ms'], 2) if b.get('max_ms') else rr.get('max_frame_ms'), 'frame_source': 'RENDER_BENCHMARK' if b else ('RR_PERF windows' if rr.get('windows') else 'NOT MEASURED'),
                 'racers': b.get('racers'), 'render': '%sx%s' % (b.get('render_width'), b.get('render_height')) if b else None,
                 'rss_mib_start': w.get('rss_mib_start'), 'rss_mib_end': w.get('rss_mib_end'), 'rss_mib_max': w.get('rss_mib_max'), 'cpu_cores': w.get('cpu_cores_total'),
                 'cpu_cores_audio_threads': w.get('cpu_cores_audio_threads'), 'gpu_gfx_busy_pct': w.get('gpu_gfx_busy_pct'), 'threads_max': w.get('threads_max'), 'other_cpu_pct': w.get('other_cpu_pct'),
                 'voices_median': a.get('voices_median'), 'voices_max': a.get('voices_max'), 'loops_max': a.get('loops_max'), 'tyre_loops_max': a.get('tyre_loops_max'),
                 'voices_managed_peak': a.get('managed_peak'), 'audio_update_ms_peak': a.get('update_ms_peak'), 'audio_update_ms_mean': a.get('update_ms_mean'), 'audio_update_ms_p95_bucket': a.get('update_ms_p95_bucket'),
                 'load_to_countdown_s': (r.get('load_s') or {}).get('to_countdown'), 'load_to_racing_s': (r.get('load_s') or {}).get('to_racing'),
                 'problem_lines': (r.get('problem_lines') or {}).get('total'), 'audio_problem_lines': (r.get('problem_lines') or {}).get('audio_related'), 'script_errors': r.get('script_errors'),
                 'rec_peak_dbfs': rec.get('peak_dbfs'), 'rec_window_rms_dbfs': rec.get('window_rms_dbfs'), 'rec_window_lufs': rec.get('window_integrated_lufs'), 'rec_window_true_peak_dbtp': rec.get('window_true_peak_dbtp'),
                 'rec_clipped_samples': rec.get('clipped_samples'), 'rec_longest_silence_s': rec.get('longest_silence_s'), 'screen_bad_samples': r.get('screen_bad_samples'),
                 'gpu': r['host']['gpu'], 'failed_checks': ' '.join(k for k, v in r['checks'].items() if not v)}


def cmd_report(args):
    out = Path(args.out)
    runs = []
    for path in sorted((out / 'raw').glob('*/run.json')):
        runs.append(json.loads(path.read_text()))
    rows = [row_of(r) for r in runs]
    if rows:
        with open(out / 'runs.csv', 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    summary = {}
    for sid in sorted({r['scenario'] for r in rows}):
        good = [r for r in rows if r['scenario'] == sid and r['accepted']]
        entry = {'title': BY_ID[sid]['title'], 'cases': BY_ID[sid]['cases'], 'kind': BY_ID[sid]['kind'], 'valid_runs': len(good), 'rejected_runs': len([r for r in rows if r['scenario'] == sid and not r['accepted']])}
        for key in ('fps', 'median_ms', 'p95_ms', 'p99_ms', 'max_ms', 'rss_mib_end', 'rss_mib_max', 'cpu_cores', 'cpu_cores_audio_threads', 'gpu_gfx_busy_pct', 'voices_median', 'voices_max', 'loops_max', 'voices_managed_peak',
                    'audio_update_ms_peak', 'audio_update_ms_mean', 'load_to_countdown_s', 'load_to_racing_s', 'rec_window_lufs', 'rec_window_true_peak_dbtp', 'rec_peak_dbfs', 'rec_clipped_samples', 'audio_problem_lines'):
            values = [r[key] for r in good if r[key] is not None]
            entry[key] = {'median': med(values), 'min': min(values) if values else None, 'max': max(values) if values else None, 'n': len(values)} if values else 'NOT MEASURED'
        summary[sid] = entry
    write_json(out / 'summary.json', summary)
    if summary:
        with open(out / 'summary.csv', 'w', newline='') as f:
            keys = ['scenario', 'cases', 'valid_runs', 'rejected_runs'] + [k for k in next(iter(summary.values())) if isinstance(next(iter(summary.values()))[k], dict)]
            w = csv.writer(f, lineterminator='\n')
            w.writerow(keys)
            for sid, e in summary.items():
                w.writerow([sid, e['cases'], e['valid_runs'], e['rejected_runs']] + [('%s [%s..%s]' % (e[k]['median'], e[k]['min'], e[k]['max'])) if isinstance(e[k], dict) else e[k] for k in keys[4:]])
    print(json.dumps({sid: {'valid': e['valid_runs'], 'rejected': e['rejected_runs']} for sid, e in summary.items()}))
    return 0


KEY_METRICS = ('fps', 'median_ms', 'p95_ms', 'p99_ms', 'max_ms', 'rss_mib_end', 'rss_mib_max', 'cpu_cores', 'cpu_cores_audio_threads', 'gpu_gfx_busy_pct', 'voices_median', 'voices_max', 'loops_max',
               'voices_managed_peak', 'audio_update_ms_mean', 'audio_update_ms_peak', 'load_to_countdown_s', 'load_to_racing_s', 'rec_window_lufs', 'rec_window_true_peak_dbtp', 'rec_clipped_samples',
               'audio_problem_lines')
CPU_METRICS = ('cpu_cores', 'cpu_cores_audio_threads')
REPEAT_METRICS = ('fps', 'median_ms', 'p99_ms', 'rss_mib_end', 'voices_median', 'audio_update_ms_mean', 'rec_window_lufs')


def cmd_combine(args):
    """One table over several measurement series: per scenario the median [min..max] of the accepted runs of each series, and, where a scenario was measured in two series, how far
    the series medians lie apart (the repeatability of the method). A series whose CPU columns are known to be wrong (`--cpu-invalid`) shows NOT MEASURED there."""
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    series = {}
    for item in args.series:
        name, path = item.split('=', 1)
        with open(Path(path) / 'runs.csv', newline='') as f:
            series[name] = [r for r in csv.DictReader(f) if r['accepted'] == 'True']
    invalid = set(args.cpu_invalid or [])

    def values(rows, key):
        out_values = []
        for r in rows:
            try:
                out_values.append(float(r[key]))
            except (KeyError, TypeError, ValueError):
                pass
        return out_values

    summary, repeat = {}, {}
    for sid in sorted({r['scenario'] for rows in series.values() for r in rows}):
        entry = {}
        for name, rows in series.items():
            mine = [r for r in rows if r['scenario'] == sid]
            if not mine:
                continue
            cell = {'valid_runs': len(mine)}
            for key in KEY_METRICS:
                if key in CPU_METRICS and name in invalid:
                    cell[key] = 'NOT MEASURED (CPU columns of this series are wrong: thread replaced in the window)'
                    continue
                v = values(mine, key)
                cell[key] = {'median': round(statistics.median(v), 3), 'min': min(v), 'max': max(v), 'n': len(v)} if v else 'NOT MEASURED'
            entry[name] = cell
        summary[sid] = entry
        if len(entry) >= 2:
            names = list(entry)
            a, b = names[0], names[1]
            repeat[sid] = {'series': [a, b]}
            for key in REPEAT_METRICS:
                ca, cb = entry[a][key], entry[b][key]
                if isinstance(ca, dict) and isinstance(cb, dict) and ca['median']:
                    repeat[sid][key] = {'median_a': ca['median'], 'median_b': cb['median'], 'difference_pct': round((cb['median'] - ca['median']) / abs(ca['median']) * 100, 2),
                                        'spread_a_pct': round((ca['max'] - ca['min']) / abs(ca['median']) * 100, 1), 'spread_b_pct': round((cb['max'] - cb['min']) / abs(cb['median']) * 100, 1)}
    write_json(out / 'baseline-summary.json', {'scenarios': summary, 'repeatability': repeat, 'cpu_invalid_series': sorted(invalid)})
    with open(out / 'baseline-summary.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['scenario', 'cases', 'series', 'valid_runs', *KEY_METRICS])
        for sid, entry in summary.items():
            for name, cell in entry.items():
                w.writerow([sid, BY_ID[sid]['cases'], name, cell['valid_runs']] + [('%s [%s..%s]' % (cell[k]['median'], cell[k]['min'], cell[k]['max'])) if isinstance(cell[k], dict) else ('NOT MEASURED' if cell[k].startswith('NOT MEASURED') else cell[k]) for k in KEY_METRICS])
    with open(out / 'repeatability.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['scenario', 'metric', 'median_series_a', 'median_series_b', 'difference_pct_b_vs_a', 'spread_a_pct', 'spread_b_pct'])
        for sid, r in repeat.items():
            for key in REPEAT_METRICS:
                if key in r:
                    w.writerow([sid, key, r[key]['median_a'], r[key]['median_b'], r[key]['difference_pct'], r[key]['spread_a_pct'], r[key]['spread_b_pct']])
    print(json.dumps({sid: sorted(e) for sid, e in summary.items()}))
    return 0


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('facts', 'run', 'report', 'combine'):
        p = sub.add_parser(name)
        p.add_argument('--out', required=True)
    sub.choices['combine'].add_argument('--series', action='append', required=True, help='NAME=DIR of a measured series (its runs.csv); the first two are compared')
    sub.choices['combine'].add_argument('--cpu-invalid', action='append', help='NAME of a series whose CPU columns must not be used')
    sub.choices['run'].add_argument('--only')
    sub.choices['run'].add_argument('--reps', type=int, default=3)
    sub.choices['run'].add_argument('--retries', type=int, default=2)
    sub.choices['run'].add_argument('--tier', type=int, default=1)
    sub.choices['run'].add_argument('--set', action='append', default=[], help='tool test only: override one configuration key, e.g. racing.devtools=0')
    sub.choices['run'].add_argument('--capture', choices=['wave', 'pulse'], default='wave')
    sub.choices['run'].add_argument('--ungated', action='store_true', help='tool test only: skip the quiet/unlocked gate; such a run is NEVER accepted')
    sub.choices['run'].add_argument('--max-wait-h', type=float, default=3.0, help='how long one run may wait for an unlocked, quiet machine')
    args = ap.parse_args()
    try:
        return {'facts': cmd_facts, 'run': cmd_run, 'report': cmd_report, 'combine': cmd_combine}[args.cmd](args)
    except Blocked as blocked:
        print('BLOCKED:', blocked, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
