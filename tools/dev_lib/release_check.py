"""Release safety checks (Sprint 6 phase K): the release engine must carry no developer service, the debug engine must be inert unless asked.

Static: strings of the engines. Runtime (private network namespace, nested display): listeners of the process, log lines, key presses.
"""
import re
import subprocess
import time
from pathlib import Path

from .common import Engine, ROOT, log_problems, write_json
from .xkeys import XSession

PATTERNS = ['recording/start', 'recording/capabilities', 'X-Recording-Instance', 'openh264', 'Lua DAP debugger', 'debugger.enabled', 'openapi.json', 'Engine service started']


def strings_count(binary, pattern):
    data = Path(binary).read_bytes()
    return data.count(pattern.encode())


def listeners(pid):
    """TCP listeners owned by one process (ss inside the private namespace)."""
    out = subprocess.run(['ss', '-ltnpH'], capture_output=True, text=True).stdout
    return [line.split()[3] for line in out.splitlines() if 'pid=%d,' % pid in line]


def static_report(debug_bin, release_bin):
    return {p: {'debug': strings_count(debug_bin, p), 'release': strings_count(release_bin, p)} for p in PATTERNS}


def release_runtime(out, release_bin, release_project):
    """Release engine started with every developer switch we have: nothing may listen, nothing may be logged, keys do nothing."""
    result = {}
    configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.devtools=1', 'racing.devtools_perf=1', 'racing.devtools_dap=0', 'debugger.enabled=1',
               'debugger.address=127.0.0.1', 'debugger.port=8172', 'debugger.wait=0', 'racing.preferences=dev-release-check']
    out = Path(out) / 'release'
    engine = Engine(out, variant='release', configs=configs, engine_bin=release_bin, project=release_project).start(wait_service=False)
    try:
        time.sleep(45)
        result['alive_after_45s'] = engine.alive()
        result['tcp_listeners'] = listeners(engine.proc.pid)
        keys = XSession(engine.x.display)
        keys.key('End')
        keys.key('Delete')
        time.sleep(2)
        log = engine.log()
        result['alive_after_keys'] = engine.alive()
        result['forbidden_log_lines'] = [l for l in log.splitlines() if re.search(r'RR_(REC|EV|CTX|PERF|DAP|DEVTOOLS)|Lua DAP debugger|Engine service started|OpenAPI', l)]
        result['script_errors'] = [l for l in log_problems(log) if 'ERROR:SCRIPT' in l or 'ERROR:GAMESYS' in l][:5]
        result['build_line'] = next((l for l in log.splitlines() if 'RIFF_BUILD' in l), 'none')
        result['recordings_created'] = [str(p) for p in Path(out).rglob('*.mp4')]
    finally:
        result['engine_exit'] = engine.stop()
    write_json(Path(out) / 'release-runtime.json', result)
    return result


def debug_inert(out):
    """Debug engine WITHOUT racing.devtools=1 and WITHOUT debugger.enabled: no DAP listener, no RR_* lines, End/Delete do nothing."""
    result = {}
    out = Path(out) / 'debug-inert'
    engine = Engine(out, configs=['racing.boot_mode=race', 'racing.autoplay=1', 'racing.preferences=dev-inert']).start()
    try:
        time.sleep(40)
        pid = engine.proc.pid
        result['tcp_listeners'] = listeners(pid)
        XSession(engine.x.display).key('End')
        XSession(engine.x.display).key('Delete')
        time.sleep(2)
        log = engine.log()
        result['rr_lines'] = [l for l in log.splitlines() if re.search(r'RR_(REC|EV|CTX|PERF|DAP|DEVTOOLS)', l)]
        result['dap_listening_line'] = [l for l in log.splitlines() if 'Lua DAP debugger' in l]
        result['alive'] = engine.alive()
        result['mp4_files'] = [str(p) for p in Path(out).rglob('*.mp4')]
    finally:
        result['engine_exit'] = engine.stop()
    write_json(Path(out) / 'debug-inert.json', result)
    return result
