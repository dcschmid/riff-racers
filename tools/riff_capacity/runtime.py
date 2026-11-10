"""Run the real Defold engine for a bounded time and report capacity problems from its log.

No game code is touched: limits are overridden with `--config key=value` on the command line (the engine accepts any
game.project key that way), a private Xvfb display keeps the run off the desktop, and the log is classified by errors.py.
`measure_peak` turns that into an exact figure: the smallest limit with no overflow is the peak the scenario really needs.
"""
import os
import shutil
import signal
import subprocess
import time
from pathlib import Path

from . import errors

ENGINE = 'build/engines/debug/combined/x86_64-linux/dmengine'
PROJECT = 'build/default/game.projectc'
START = 'RIFF_DISPLAY'            # printed once the bootstrap script runs; a normal (non-smoke) race prints no "world ready" line
# A real race with the full field. No `racing.autoplay` / `racing.smoke`: race_options.lua treats those as probes (reduced field of 5, weather system off,
# which makes fx.lua create the track's own precipitation emitters that a real race never has).
SCENARIOS = {
    'grid': {'racing.boot_mode': 'race', 'racing.difficulty': 'legendary_set'},
}


class RuntimeUnavailable(RuntimeError):
    pass


def _children():
    """parent pid -> [child pids] from /proc/<pid>/stat (xvfb-run starts the engine in a session of its own, so a process group does not find it)."""
    tree = {}
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit():
            try:
                ppid = int((entry / 'stat').read_text().rsplit(')', 1)[1].split()[1])
            except (OSError, ValueError, IndexError):
                continue
            tree.setdefault(ppid, []).append(int(entry.name))
    return tree


def engine_rss_kb(root_pid):
    """Resident memory (kB) of the dmengine process below `root_pid`, 0 when it is not running (reads /proc, no psutil)."""
    tree, todo = _children(), [root_pid]
    while todo:
        pid = todo.pop()
        todo += tree.get(pid, [])
        try:
            if os.path.basename(os.readlink('/proc/%d/exe' % pid)) == 'dmengine':     # `comm` is renamed to engine_main by the engine itself
                for line in Path('/proc/%d/status' % pid).read_text().splitlines():
                    if line.startswith('VmRSS:'):
                        return int(line.split()[1])
        except OSError:
            continue
    return 0


def _display(root):
    local = Path(root) / '.cache/ui-qa/xvfb/usr/bin/xvfb-run'
    found = str(local) if local.is_file() else shutil.which('xvfb-run')
    if not found:
        raise RuntimeUnavailable('no xvfb-run (repo-local .cache/ui-qa/xvfb or system): runtime measurement not possible')
    return [found, '-a', '-s', '-screen 0 1280x720x24']


def run_once(root, track, overrides=None, scenario='grid', settle=12.0, timeout=90.0, engine=None, project=None, log_path=None):
    root = Path(root)
    engine, project = root / (engine or ENGINE), root / (project or PROJECT)
    for needed in (engine, project):
        if not needed.is_file():
            raise RuntimeUnavailable('missing build product: %s (run ./tools/defold build)' % needed)
    config = dict(SCENARIOS[scenario], **{'racing.track': track, 'engine.run_while_iconified': '1', 'sound.device': 'null',
                                          'engine.webserver_port': '0', 'display.fullscreen': '0', 'racing.display_sync': '0'})
    config.update(overrides or {})
    command = _display(root) + [str(engine)] + ['--config=%s=%s' % kv for kv in config.items()] + [str(project)]
    log_path = Path(log_path) if log_path else Path(root / 'build/capacity/run.log')
    log_path.parent.mkdir(parents=True, exist_ok=True)
    environment = {**os.environ, 'ALSOFT_DRIVERS': 'null', 'LP_NUM_THREADS': os.environ.get('LP_NUM_THREADS', '2')}
    started, ready_at, error_at, early_exit, rss = time.monotonic(), None, None, False, 0
    with log_path.open('w') as stream:
        process = subprocess.Popen(command, cwd=root, stdout=stream, stderr=subprocess.STDOUT, env=environment, start_new_session=True)
        try:
            while process.poll() is None and time.monotonic() - started < timeout:
                rss = max(rss, engine_rss_kb(process.pid))
                text = log_path.read_text(errors='replace')
                if ready_at is None and START in text:
                    ready_at = time.monotonic()
                problems = [p for p in errors.scan_log(text) if p['kind'] == 'limit']
                if problems and error_at is None:
                    error_at = time.monotonic()
                if (ready_at and time.monotonic() - ready_at >= settle) or (error_at and time.monotonic() - error_at >= 2.0):
                    break
                time.sleep(.25)
            early_exit = process.poll() is not None
        finally:
            try:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=8)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
    text = log_path.read_text(errors='replace')
    problems = errors.scan_log(text)
    return {'track': track, 'overrides': dict(overrides or {}), 'ready': START in text and not early_exit, 'problems': problems,
            'overflow': [p for p in problems if p['kind'] == 'limit'], 'rss_mb': round(rss / 1024, 1), 'seconds': round(time.monotonic() - started, 1), 'log': str(log_path)}


def measure_peak(root, track, key, low, high, base=None, **kw):
    """Smallest value of `key` in [low, high] with no overflow of that key, proven from both sides.

    A run is clean when the engine started and did not name the key. The minimum is only reported when the value one below it was run and
    overflowed (a clean run alone proves nothing: a world that never loaded is also clean). `base` are further overrides that stay fixed
    (other limits raised so they cannot mask this one). Returns {'peak': n|None, 'runs': [...]}; None when even `high` overflows, the engine never
    started, or the true minimum lies below the searched window.
    """
    runs, seen = [], {}

    def clean(value):
        if value not in seen:
            result = run_once(root, track, {**(base or {}), key: str(value)}, **kw)
            seen[value] = result['ready'] and not any(p['key'] == key for p in result['overflow'])
            runs.append({'value': value, 'ready': result['ready'], 'overflow': [p['key'] for p in result['overflow']], 'rss_mb': result.get('rss_mb')})
        return seen[value]

    if not clean(high):
        return {'peak': None, 'runs': runs}
    while low < high:
        mid = (low + high) // 2
        if clean(mid):
            high = mid
        else:
            low = mid + 1
    if high > 1 and clean(high - 1):                  # not falsified below: the minimum is outside the window
        return {'peak': None, 'runs': runs}
    return {'peak': high, 'runs': runs}
