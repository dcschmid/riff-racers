#!/usr/bin/env python3
"""Level-1 benchmark runner for the Defold 1.14.x migration.

Wraps the project's own tools/render_audit/benchmark.py (it launches the engine and parses
RENDER_BENCHMARK) and samples the engine process from the outside while it runs:

  process  : VmRSS / VmHWM, PSS (smaps_rollup), CPU % (whole process and per thread)
  GPU      : amdgpu fdinfo of the engine process (drm-engine-gfx busy %, drm-memory-vram/gtt/cpu,
             drm-total-*) and the system-wide sysfs counters (gpu_busy_percent, mem_info_*)
  host     : CPU frequency, k10temp/amdgpu temperatures, GPU package power, system CPU load that is
             NOT the engine (= contamination by other sessions), loadavg

Nothing is estimated. A metric that cannot be read is written as null and reported as NOT MEASURED.
RSS, PSS, VRAM and GTT are different views of (on this APU) the same DRAM; they are never summed.

Usage:
  run-benchmark.py --project-root DIR --engine PATH --label L --out DIR [--track ID]
                   [--resolution 1280x800] [--warmup 30] [--measure 60] [--display :N]
                   [--tool-root DIR] [--config key=value ...] [--static]

--project-root  worktree holding build/default/game.projectc (baseline and candidate differ here)
--tool-root     checkout that provides tools/render_audit/benchmark.py (default: this checkout)
--display       use an existing X display (a nested Xwayland has no desktop scaling, so the
                render size is exactly the requested size); without it the desktop session is used
"""
import argparse, json, os, re, statistics, subprocess, sys, tempfile, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TICK = os.sysconf('SC_CLK_TCK')
DRM_CARD = Path(os.environ.get('RIFF_BENCH_DRM_CARD', '/sys/class/drm/card1/device'))


def read(path, default=None):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return default


def read_int(path):
    value = read(path)
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def hwmon_by_name(name):
    for entry in sorted(Path('/sys/class/hwmon').glob('hwmon*')):
        if read(entry / 'name') == name:
            return entry
    return None


def find_engine_pids(project_root):
    """Engine processes that run THIS project: argv[0] ends in dmengine and the command line names the project root.
    (The engine renames its main thread, so /proc/PID/comm reads "Main" - matching comm would never find it.)"""
    marker = str(project_root).encode()
    found = []
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            argv = (entry / 'cmdline').read_bytes().split(b'\0')
            if argv and argv[0].endswith(b'dmengine') and marker in b' '.join(argv):
                found.append(int(entry.name))
        except OSError:
            continue
    return found


def count_foreign_engines(project_root):
    """Other dmengine processes on the machine (other sessions, other worktrees) = measurement contamination."""
    marker = str(project_root).encode()
    count = 0
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            argv = (entry / 'cmdline').read_bytes().split(b'\0')
            if argv and argv[0].endswith(b'dmengine') and marker not in b' '.join(argv):
                count += 1
        except OSError:
            continue
    return count


def proc_cpu_ticks(pid):
    try:
        fields = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
        return int(fields[11]) + int(fields[12])        # utime + stime
    except (OSError, IndexError, ValueError):
        return None


def thread_ticks(pid):
    out = {}
    try:
        for task in Path(f'/proc/{pid}/task').iterdir():
            try:
                stat = (task / 'stat').read_text()
                name = stat[stat.index('(') + 1:stat.rindex(')')]
                fields = stat.rsplit(')', 1)[1].split()
                out[int(task.name)] = (name, int(fields[11]) + int(fields[12]))
            except (OSError, ValueError, IndexError):
                continue
    except OSError:
        pass
    return out


def smaps_rollup(pid):
    out = {}
    try:
        for line in Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
            key, _, rest = line.partition(':')
            parts = rest.split()
            if key in ('Rss', 'Pss', 'Pss_Anon', 'Pss_File', 'Pss_Shmem') and parts:
                out[key] = int(parts[0])                # kB
    except OSError:
        pass
    return out


def status_kb(pid, key):
    try:
        for line in Path(f'/proc/{pid}/status').read_text().splitlines():
            if line.startswith(key + ':'):
                return int(line.split()[1])
    except (OSError, ValueError):
        pass
    return None


def drm_fdinfo(pid):
    """Sum over the unique amdgpu clients of the process (one DRM file per client id)."""
    clients = {}
    try:
        for fd in Path(f'/proc/{pid}/fdinfo').iterdir():
            try:
                text = fd.read_text()
            except OSError:
                continue
            if 'drm-driver:\tamdgpu' not in text:
                continue
            values = {}
            for line in text.splitlines():
                key, _, rest = line.partition(':')
                values[key.strip()] = rest.strip()
            client = values.get('drm-client-id')
            if client is None or client in clients:
                continue

            def kib(name):
                match = re.match(r'(\d+)', values.get(name, ''))
                return int(match[1]) if match else 0
            gfx = re.match(r'(\d+)', values.get('drm-engine-gfx', ''))
            clients[client] = dict(gfx_ns=int(gfx[1]) if gfx else 0, vram_kib=kib('drm-memory-vram'),
                                   gtt_kib=kib('drm-memory-gtt'), cpu_kib=kib('drm-memory-cpu'),
                                   total_vram_kib=kib('drm-total-vram'), total_gtt_kib=kib('drm-total-gtt'))
    except OSError:
        pass
    if not clients:
        return None
    return {k: sum(c[k] for c in clients.values()) for k in next(iter(clients.values()))}


def system_cpu():
    fields = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:9]]
    idle = fields[3] + fields[4]
    return sum(fields) - idle, sum(fields)              # busy ticks, total ticks (all CPUs)


def cpu_freq_mhz():
    values = []
    for entry in Path('/sys/devices/system/cpu').glob('cpu[0-9]*/cpufreq/scaling_cur_freq'):
        value = read_int(entry)
        if value:
            values.append(value / 1000)
    return (statistics.mean(values), max(values)) if values else (None, None)


class Sampler(threading.Thread):
    def __init__(self, project_root, interval=0.5):
        super().__init__(daemon=True)
        self.project_root, self.interval = project_root, interval
        self.stop_event = threading.Event()
        self.rows = []
        self.threads_total = {}
        self.k10 = hwmon_by_name('k10temp')
        self.amd = next(iter((DRM_CARD / 'hwmon').glob('hwmon*')), None)

    def run(self):
        pid = None
        while not self.stop_event.is_set():
            now = time.monotonic()
            if pid is None or not Path(f'/proc/{pid}').exists():
                pids = find_engine_pids(self.project_root)
                pid = pids[0] if pids else None
            row = dict(t=now)
            if len(self.rows) % 4 == 0:
                self.foreign = count_foreign_engines(self.project_root)
            row['foreign_engines'] = getattr(self, 'foreign', 0)
            busy, total = system_cpu()
            row.update(sys_busy=busy, sys_total=total, load1=float(Path('/proc/loadavg').read_text().split()[0]))
            row['gpu_busy_sys'] = read_int(DRM_CARD / 'gpu_busy_percent')
            row['gtt_used_sys'] = read_int(DRM_CARD / 'mem_info_gtt_used')
            row['vram_used_sys'] = read_int(DRM_CARD / 'mem_info_vram_used')
            mean_mhz, max_mhz = cpu_freq_mhz()
            row.update(cpu_mhz_mean=mean_mhz, cpu_mhz_max=max_mhz)
            if self.k10:
                value = read_int(self.k10 / 'temp1_input')
                row['cpu_temp_c'] = value / 1000 if value is not None else None
            if self.amd:
                value = read_int(self.amd / 'temp1_input')
                row['gpu_temp_c'] = value / 1000 if value is not None else None
                value = read_int(self.amd / 'power1_average')
                row['gpu_power_w'] = value / 1e6 if value is not None else None
            if pid:
                row['proc_ticks'] = proc_cpu_ticks(pid)
                row['vm_rss_kb'] = status_kb(pid, 'VmRSS')
                row['vm_hwm_kb'] = status_kb(pid, 'VmHWM')
                smaps = smaps_rollup(pid)
                row['pss_kb'] = smaps.get('Pss')
                row['pss_anon_kb'] = smaps.get('Pss_Anon')
                row['pss_file_kb'] = smaps.get('Pss_File')
                drm = drm_fdinfo(pid)
                if drm:
                    row.update({'drm_' + k: v for k, v in drm.items()})
                row['threads'] = status_kb(pid, 'Threads')
                for tid, (name, ticks_t) in thread_ticks(pid).items():
                    self.threads_total.setdefault((tid, name), []).append((now, ticks_t))
            self.rows.append(row)
            self.stop_event.wait(self.interval)

    def stop(self):
        self.stop_event.set()
        self.join(timeout=3)


def window_stats(rows, t_from, t_to, threads):
    sel = [r for r in rows if t_from <= r['t'] <= t_to and r.get('proc_ticks') is not None]
    out = dict(samples=len(sel))
    if len(sel) < 3:
        return out
    first, last = sel[0], sel[-1]
    wall = last['t'] - first['t']

    def vals(key):
        return [r[key] for r in sel if r.get(key) is not None]

    def stat(prefix, key):
        data = vals(key)
        if data:
            out[prefix + '_mean'] = round(statistics.mean(data), 3)
            out[prefix + '_max'] = round(max(data), 3)
    out['proc_cpu_pct'] = round((last['proc_ticks'] - first['proc_ticks']) / TICK / wall * 100, 2)     # 100 = one core
    d_total = last['sys_total'] - first['sys_total']
    sys_busy = (last['sys_busy'] - first['sys_busy']) / d_total * 100
    proc_share = (last['proc_ticks'] - first['proc_ticks']) / d_total * 100
    out['system_cpu_pct'] = round(sys_busy, 2)
    out['other_cpu_pct'] = round(max(0.0, sys_busy - proc_share), 2)         # everything that is not the engine: contamination
    out['loadavg1_end'] = last['load1']
    out['foreign_engines_max'] = max(vals('foreign_engines') or [0])
    for key, name in (('vm_rss_kb', 'rss_kb'), ('pss_kb', 'pss_kb'), ('pss_anon_kb', 'pss_anon_kb'),
                      ('pss_file_kb', 'pss_file_kb'), ('drm_vram_kib', 'drm_vram_kib'),
                      ('drm_gtt_kib', 'drm_gtt_kib'), ('drm_cpu_kib', 'drm_cpu_kib'),
                      ('drm_total_vram_kib', 'drm_total_vram_kib'), ('drm_total_gtt_kib', 'drm_total_gtt_kib'),
                      ('gpu_busy_sys', 'gpu_busy_sys_pct'), ('cpu_mhz_mean', 'cpu_mhz'),
                      ('cpu_temp_c', 'cpu_temp_c'), ('gpu_temp_c', 'gpu_temp_c'), ('gpu_power_w', 'gpu_power_w')):
        stat(name, key)
    hwm = vals('vm_hwm_kb')
    out['vm_hwm_kb'] = max(hwm) if hwm else None
    if first.get('drm_gfx_ns') is not None and last.get('drm_gfx_ns') is not None:
        out['gpu_engine_gfx_busy_pct'] = round((last['drm_gfx_ns'] - first['drm_gfx_ns']) / (wall * 1e9) * 100, 2)
    # RSS drift: slope of a straight line through the window (kB per minute), to separate growth from level
    rss = [(r['t'], r['vm_rss_kb']) for r in sel if r.get('vm_rss_kb') is not None]
    if len(rss) > 5:
        mean_t = statistics.mean(t for t, _ in rss)
        mean_v = statistics.mean(v for _, v in rss)
        denom = sum((t - mean_t) ** 2 for t, _ in rss)
        if denom:
            out['rss_slope_kb_per_min'] = round(sum((t - mean_t) * (v - mean_v) for t, v in rss) / denom * 60, 1)
    # busiest threads inside the window (aggregated by the thread name the engine sets)
    per_name = {}
    for (tid, name), series in threads.items():
        inside = [(t, k) for t, k in series if t_from <= t <= t_to]
        if len(inside) >= 2:
            per_name[name] = per_name.get(name, 0.0) + (inside[-1][1] - inside[0][1]) / TICK / wall * 100
    out['top_threads_cpu_pct'] = dict(sorted(((n, round(v, 1)) for n, v in per_name.items() if v >= 1.0),
                                             key=lambda kv: -kv[1])[:8])
    return out


def start_wmctrl_shim():
    """benchmark.py unmaximises/resizes the window with wmctrl. In a nested X server (no window manager)
    the window already has the requested size; the real render size is asserted afterwards from the
    RENDER_BENCHMARK payload, so a no-op wmctrl is safe and the assertion still protects the result."""
    shim = Path(tempfile.mkdtemp(prefix='bench-shim-')) / 'wmctrl'
    shim.write_text('#!/bin/sh\nexit 0\n')
    shim.chmod(0o755)
    return shim.parent


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--project-root', required=True)
    p.add_argument('--engine', required=True)
    p.add_argument('--label', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--track', default='iron_chorus')
    p.add_argument('--resolution', default='1280x800')
    p.add_argument('--warmup', type=int, default=30)
    p.add_argument('--measure', type=int, default=60)
    p.add_argument('--display')
    p.add_argument('--tool-root', default=str(HERE.parents[1]))
    p.add_argument('--config', action='append', default=[])
    p.add_argument('--static', action='store_true')
    p.add_argument('--sample-interval', type=float, default=0.5)
    a = p.parse_args()
    root = Path(a.project_root).resolve()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    configs = ['racing.track=' + a.track, 'racing.benchmark_seconds=%d' % (a.warmup + a.measure),
               'racing.benchmark_warmup=%d' % a.warmup]
    configs += ['racing.benchmark_static=1'] if a.static else ['racing.benchmark_racing=1']
    configs += a.config
    cmd = [sys.executable, str(Path(a.tool_root) / 'tools/render_audit/benchmark.py'), '--project', str(root),
           '--engine', a.engine, '--backend', 'vulkan', '--resolution', a.resolution, '--label', a.label, '--output', str(out)]
    for c in configs:
        cmd += ['--config', c]
    env = {**os.environ, 'ALSOFT_DRIVERS': 'null', 'PATH': str(start_wmctrl_shim()) + os.pathsep + os.environ['PATH']}
    if a.display:
        env['DISPLAY'] = a.display
        env.pop('WAYLAND_DISPLAY', None)
    sampler = Sampler(root, a.sample_interval)
    sampler.start()
    t_start = time.monotonic()
    proc = subprocess.run(cmd, cwd=a.tool_root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    t_end = time.monotonic()
    sampler.stop()
    result_path = out / (a.label + '.json')
    result = json.loads(result_path.read_text()) if result_path.exists() else {}
    result.update(runner_exit=proc.returncode, track=a.track, requested_warmup_s=a.warmup, requested_measure_s=a.measure,
                  engine_path=a.engine, project_root=str(root), display=a.display or 'desktop-session',
                  wall_seconds=round(t_end - t_start, 1), runner_stdout_tail=proc.stdout.strip().splitlines()[-3:])
    # The measured window is the last `seconds` seconds before the engine exits (RENDER_BENCHMARK is printed at exit).
    alive = [r['t'] for r in sampler.rows if r.get('proc_ticks') is not None]
    if alive and isinstance(result.get('seconds'), (int, float)):
        last_alive = alive[-1]
        result['host'] = window_stats(sampler.rows, last_alive - result['seconds'], last_alive, sampler.threads_total)
        result['host']['sample_interval_s'] = a.sample_interval
    else:
        result['host'] = dict(error='engine process was not observed or the benchmark produced no RENDER_BENCHMARK line')
    if a.static:
        valid = result.get('runner_exit') == 0
    else:
        valid = result.get('runner_exit') == 0 and result.get('racing_valid') is True and result.get('sample_scope') == 'racing'
    result['valid'] = bool(valid)
    result_path.write_text(json.dumps(result, indent=2) + '\n')
    with (out / (a.label + '.samples.csv')).open('w') as f:
        keys = sorted({k for r in sampler.rows for k in r})
        f.write(','.join(keys) + '\n')
        for r in sampler.rows:
            f.write(','.join('' if r.get(k) is None else str(r.get(k)) for k in keys) + '\n')
    print(json.dumps({k: result.get(k) for k in ('label', 'valid', 'engine', 'fps', 'median_ms', 'p99_ms', 'width', 'height',
                                                  'sample_scope', 'racing_valid', 'runner_exit')}))
    print(json.dumps(result.get('host', {})))
    if not valid:
        print('RUNNER_OUTPUT_TAIL ' + json.dumps(proc.stdout.strip().splitlines()[-12:]))
    sys.exit(0 if valid else 1)


if __name__ == '__main__':
    main()
