#!/usr/bin/env python3
"""Sprint 5 (S5-04) performance baseline driver. Development evidence, not shipped; run it, never import it into the game.

It runs the project's own harness (benchmarks/defold-1.14.1/run-benchmark.py -> tools/render_audit/benchmark.py: a 12-driver autoplay race on a physical GPU, Vulkan,
vsync off, HIGH quality, dynamic resolution off, exact render size asserted, process and GPU counters sampled from outside) on a private nested Xwayland per
resolution, and adds what the harness does not record: the power state, memory and swap pressure and the foreign processes of the moment, before and after every run.

    python3 tools/validation/perf_baseline.py OUT_DIR [--track iron_chorus|id,id|all] [--reps 3] [--resolutions 1280x800,1280x720] [--rain] [--config key=value]... [--warmup 30] [--measure 60]

(Sprint 6 G02) several tracks in one series, --config applies to every run (fix the race with racing.race_seed and racing.difficulty), --rain takes each track's own strongest weather,
and a series that was interrupted continues: a run whose valid result lies in OUT_DIR for the same commit, taken with the screen on, is kept. The summary carries a run id.

One engine at a time, one run per point (a run that is invalid or ran while the screen was off/locked is repeated up to twice). A run on a busy machine is NOT repeated until it
is quiet and NOT thrown away: it is kept with `conditions.disturbed` and the reasons, because hiding it would be the wrong evidence. Nothing here is a limit or a gate.
Output: OUT_DIR/<scene>_<WxH>_r<n>.json (harness result + conditions), status.jsonl, summary.json, summary.md.
The series runs inside `unshare -rn` and refuses to start without it.
Needs: Xwayland, the debug engine built with ./tools/defold build, the amdgpu fdinfo of this machine. The measured GPU is the one the engine log names; no other GPU is ever reported.
"""
import argparse, importlib.util, json, os, statistics, subprocess, sys, time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('series', ROOT / 'benchmarks/defold-1.14.1/run-series.py')
assert spec and spec.loader, 'run-series.py not found'
series = importlib.util.module_from_spec(spec); spec.loader.exec_module(series)       # busy_percent, quiet_gate, ENGINE
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import ensure_private_netns  # noqa: E402


TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']
WEATHER = {'cathedral_of_ash': 'rain', 'frostfire_run': 'heavy_snow'}      # every other track: heavy_rain


def plan_runs(tracks, resolutions, reps, rain):
    """[(label, scene, track, resolution, rep, configs)]: dry runs interleaved over tracks and resolutions (drift hits all alike), then one weather run per point."""
    name = lambda scene, track, res, rep: '_'.join([scene] + ([track] if len(tracks) > 1 else []) + [res, 'r%d' % rep])
    plan = [(name('race', t, res, rep), 'race', t, res, rep, []) for rep in range(1, reps + 1) for t in tracks for res in resolutions]
    for t in tracks if rain else []:
        state = WEATHER.get(t, 'heavy_rain'); scene = 'snow' if 'snow' in state else 'rain'
        plan += [(name(scene, t, res, 1), scene, t, res, 1, ['racing.weather_state=' + state, 'racing.weather_seed=483927']) for res in resolutions]
    return plan


def kept(path, commit):
    """The result of an earlier, interrupted series, if it can be reused: valid, same commit, screen on before and after."""
    if not path.exists(): return None
    data = json.loads(path.read_text())
    seen = data.get('conditions', {})
    on = seen.get('before', {}).get('screen_ok') and seen.get('after', {}).get('screen_ok')
    return data if data.get('valid') and data.get('commit') == commit and on else None


def read(path):
    try: return Path(path).read_text().strip()
    except OSError: return None


def meminfo():
    m = {k: int(v.split()[0]) for k, v in (l.split(':', 1) for l in Path('/proc/meminfo').read_text().splitlines())}
    return {'mem_total_mib': m['MemTotal'] // 1024, 'mem_available_mib': m['MemAvailable'] // 1024, 'swap_total_mib': m['SwapTotal'] // 1024, 'swap_free_mib': m['SwapFree'] // 1024}


def psi(name):
    text = read('/proc/pressure/' + name) or ''
    for line in text.splitlines():
        if line.startswith('some'): return float(dict(p.split('=') for p in line.split()[1:])['avg10'])


def foreign_top(skip, n=3):
    out = subprocess.run(['ps', '-eo', 'pcpu,rss,comm', '--sort=-pcpu'], capture_output=True, text=True).stdout.splitlines()[1:]
    rows = [l.split(None, 2) for l in out if l.strip()]
    return [{'cpu_pct': float(r[0]), 'rss_mib': int(r[1]) // 1024, 'name': r[2]} for r in rows if r[2] not in skip][:n]


def power_state():
    cpu = '/sys/devices/system/cpu/cpu0/cpufreq/'
    return {'governor': read(cpu + 'scaling_governor'), 'epp': read(cpu + 'energy_performance_preference'), 'scaling_max_khz': read(cpu + 'scaling_max_freq'),
            'cpuinfo_max_khz': read(cpu + 'cpuinfo_max_freq'), 'platform_profile': read('/sys/firmware/acpi/platform_profile'), 'amd_pstate': read('/sys/devices/system/cpu/amd_pstate/status'),
            'boost': read('/sys/devices/system/cpu/cpufreq/boost'), 'ac_online': read('/sys/class/power_supply/ACAD/online'),
            'kernel': read('/proc/sys/kernel/osrelease'), 'mesa_vulkan': subprocess.run(['rpm', '-q', '--qf', '%{VERSION}-%{RELEASE}', 'mesa-vulkan-drivers.x86_64'], capture_output=True, text=True).stdout.strip() or None}     # (S5-35) kernel and Mesa: S5-04 did not record them and both changed since


def screen_ok():
    dpms = read('/sys/class/drm/card1-eDP-1/dpms')
    locker = subprocess.run("ps -eo args | grep -q '^/usr/libexec/[k]screenlocker_greet'", shell=True).returncode == 0
    return dpms in ('On', None) and not locker, dpms, locker


def snapshot():
    return {'screen_ok': screen_ok()[0], **meminfo(), 'psi_memory_some_avg10': psi('memory'), 'psi_cpu_some_avg10': psi('cpu'), 'loadavg1': float((read('/proc/loadavg') or '0').split()[0]),
            'top_foreign': foreign_top({'python3', 'dmengine', 'Xwayland', 'ps', 'top'})}


def start_x(n, res):
    p = subprocess.Popen(['Xwayland', ':%d' % n, '-geometry', res, '-noreset', '-ac'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(100):
        if Path('/tmp/.X11-unix/X%d' % n).exists(): return p
        time.sleep(.1)
    raise SystemExit('nested Xwayland :%d did not start' % n)


def disturbed(before, after, host):
    reasons = []
    if not (before['screen_ok'] and after['screen_ok']): reasons.append('screen off or locked')
    if (host.get('other_cpu_pct') or 0) > 8.0: reasons.append('other CPU %.1f %% > 8' % host['other_cpu_pct'])
    if host.get('foreign_engines_max'): reasons.append('foreign engine or build running')
    if after['swap_total_mib'] and after['swap_free_mib'] < 0.05 * after['swap_total_mib']: reasons.append('swap nearly full (%d of %d MiB free)' % (after['swap_free_mib'], after['swap_total_mib']))
    if (after['psi_memory_some_avg10'] or 0) > 1.0: reasons.append('memory pressure avg10 %.1f %%' % after['psi_memory_some_avg10'])
    return reasons


def summarize(out, rows, run_id):
    groups = {}
    for r in rows: groups.setdefault((r['track'], r['scene'], r['resolution']), []).append(r)
    lines = ['Run id: `%s`' % run_id, '', '| track | scene | resolution | runs | fps (mean / min / max) | median frame ms | p95 ms | p99 ms | CPU cores | RSS MiB | GPU busy % | disturbed |', '|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|']
    summary = {}
    for (track, scene, res), g in sorted(groups.items()):
        v = [x for x in g if x['valid']]
        if not v: lines.append('| %s | %s | %s | 0 | NOT MEASURED | | | | | | | |' % (track, scene, res)); continue
        fps = [x['fps'] for x in v]
        host = [x['host'] for x in v]
        row = dict(runs=len(v), fps_mean=statistics.mean(fps), fps_min=min(fps), fps_max=max(fps), median_ms=statistics.median(x['median_ms'] for x in v), p95_ms=statistics.median(x['p95_ms'] for x in v),
                   p99_ms=statistics.median(x['p99_ms'] for x in v), cpu_cores=statistics.mean(h['proc_cpu_pct'] for h in host) / 100, rss_mib=statistics.mean(h['rss_kb_mean'] for h in host) / 1024,
                   gpu_busy_pct=statistics.mean(h['gpu_busy_sys_pct_mean'] for h in host), disturbed=sum(1 for x in v if x['conditions']['disturbed']))
        summary['%s %s %s' % (track, scene, res)] = row
        lines.append('| %s | %s | %s | %d | %.1f / %.1f / %.1f | %.1f | %.1f | %.1f | %.2f | %.0f | %.0f | %d of %d |' % (track, scene, res, row['runs'], row['fps_mean'], row['fps_min'], row['fps_max'], row['median_ms'],
                     row['p95_ms'], row['p99_ms'], row['cpu_cores'], row['rss_mib'], row['gpu_busy_pct'], row['disturbed'], row['runs']))
    (out / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n'); (out / 'summary.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('out'); p.add_argument('--track', default='iron_chorus'); p.add_argument('--config', action='append', default=[]); p.add_argument('--reps', type=int, default=3)
    p.add_argument('--resolutions', default='1280x800,1280x720'); p.add_argument('--rain', action='store_true'); p.add_argument('--warmup', type=int, default=30); p.add_argument('--measure', type=int, default=60)
    a = p.parse_args()
    ensure_private_netns([sys.executable, '-B', str(Path(__file__).resolve()), *sys.argv[1:]])      # (G02) the debug engine's service listens on every interface
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    resolutions = a.resolutions.split(',')
    tracks = TRACKS if a.track == 'all' else a.track.split(',')
    plan = plan_runs(tracks, resolutions, a.reps, a.rain)
    servers = {res: start_x(95 + i, res) for i, res in enumerate(resolutions)}
    data: dict[str, Any] = {}
    rows, commit = [], subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(['git', 'status', '--porcelain', '--', 'game', 'game.project', 'assets'], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    try:
        for i, (label, scene, track, res, rep, extra) in enumerate(plan, 1):
            old = kept(out / (label + '.json'), commit)
            if old:
                rows.append(old); print('[%d/%d] %s kept from an earlier series' % (i, len(plan), label), flush=True); continue
            for attempt in range(1, 4):
                before = snapshot()
                waited, quiet, busy, engines = series.quiet_gate([str(ROOT)], 120, 15.0)      # waits at most 2 min for a quiet machine, then measures anyway and says so
                cmd = [sys.executable, str(ROOT / 'benchmarks/defold-1.14.1/run-benchmark.py'), '--project-root', str(ROOT), '--engine', str(ROOT / series.ENGINE), '--label', label, '--out', str(out),
                       '--track', track, '--resolution', res, '--warmup', str(a.warmup), '--measure', str(a.measure), '--display', ':%d' % (95 + resolutions.index(res)), '--tool-root', str(ROOT)]
                for c in a.config + extra: cmd += ['--config', c]
                started = time.time(); subprocess.run(cmd, capture_output=True, text=True)
                after = snapshot()
                data = json.loads((out / (label + '.json')).read_text()) if (out / (label + '.json')).exists() else {'valid': False}
                data = dict(data)
                host = data.get('host', {})
                reasons = disturbed(before, after, host)
                data.update(scene=scene, track=track, configs=a.config + extra, resolution=res, rep=rep, attempt=attempt, commit=commit, game_tree_dirty=dirty,
                            conditions=dict(power=power_state(), before=before, after=after, quiet_gate=dict(waited_s=waited, quiet=quiet, busy_pct=busy, foreign_engines=engines), disturbed=bool(reasons), reasons=reasons,
                                            wall_s=round(time.time() - started)))
                (out / (label + '.json')).write_text(json.dumps(data, indent=2) + '\n')
                with (out / 'status.jsonl').open('a') as f:
                    f.write(json.dumps(dict(i=i, of=len(plan), label=label, attempt=attempt, valid=data.get('valid'), fps=data.get('fps'), p99=data.get('p99_ms'), disturbed=reasons)) + '\n')
                print('[%d/%d] %s attempt %d valid=%s fps=%s disturbed=%s' % (i, len(plan), label, attempt, data.get('valid'), data.get('fps') and round(data['fps'], 1), reasons or 'no'), flush=True)
                if data.get('valid') and before['screen_ok'] and after['screen_ok']: break       # a busy machine is flagged, not repeated
                time.sleep(20)
            rows.append(data)
    finally:
        for server in servers.values(): server.terminate()
    summarize(out, rows, '%s-%s' % (out.name, commit[:8]))


if __name__ == '__main__':
    main()
