"""The measurement groups of Sprint 6 J2/J3 on top of perf.measure. One engine per group, never two at once."""
import json
import socket
from pathlib import Path

from . import perf
from .common import ROOT, write_json
from .dap import DapClient

DEV = ['racing.devtools=1', 'racing.devtools_perf=1']


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def dap_pre(breakpoint_path=None):
    """Attach a real DAP client before the game starts (debugger.wait=1 holds the engine until configurationDone)."""
    def run(engine):
        engine.wait_for(r'Lua DAP debugger listening on 127\.0\.0\.1:(\d+)', 60)
        port = int(engine.wait_for(r'Lua DAP debugger listening on 127\.0\.0\.1:(\d+)', 5).group(1))
        client = DapClient(port)
        breakpoints = {}
        if breakpoint_path:
            path, marker = breakpoint_path
            line = next(n for n, text in enumerate((ROOT / path.lstrip('/')).read_text().splitlines(), 1) if marker in text)
            breakpoints[path] = [line]
        client.handshake(breakpoints)
        engine.dap_client = client                # kept alive for the whole measurement
        return {'attached': True, 'breakpoint': breakpoint_path}
    return run


def groups(release=None):
    dbg = lambda wait: ['debugger.enabled=1', 'debugger.address=127.0.0.1', 'debugger.port=%d' % free_port(), 'debugger.wait=%d' % wait]
    table = {
        'S0': dict(configs=[], shell=True, settle=40, desc='S0 debug engine at the title/intro screen (shell, no race, no tools)'),
        'A0': dict(configs=[], desc='A0 debug build, no developer tools at all (CPU/GPU/RSS only)'),
        'A': dict(configs=DEV, desc='A normal gameplay: tools loaded, no recording, no debugger'),
        'B30': dict(configs=DEV, record_fps=30, desc='B native MP4 recording, 30 fps requested (HTTP)'),
        'B60': dict(configs=DEV, record_fps=60, desc='B native MP4 recording, 60 fps requested (HTTP)'),
        'C0': dict(configs=[*DEV, *dbg(0)], desc='C0 DAP listener enabled, no client'),
        'C1': dict(configs=[*DEV, *dbg(1)], pre=dap_pre(), desc='C1 DAP client attached, no breakpoint'),
        'C2': dict(configs=[*DEV, *dbg(1)], pre=dap_pre(('/game/app/pause_flow.lua', 'function M.command')), desc='C2 DAP client attached, one never-hit breakpoint'),
    }
    if release:
        table['D'] = dict(configs=[], variant='release', shell=True, settle=40, engine_bin=release['engine'], project=release['project'],
                          desc='D release engine and archive at the title/intro screen (compare with S0; a race cannot be started without menu input)')
    return table


def run(out, names, seconds=60, track='iron_chorus', release=None):
    out = Path(out)
    table = groups(release)
    results = {}
    for name in names:
        spec = dict(table[name])
        desc = spec.pop('desc')
        try:
            results[name] = perf.measure(out, name, seconds=seconds, track=track, **spec)
        except Exception as error:  # noqa: BLE001 - a group that cannot be measured is a result (e.g. the game never reached the race), not a crash
            results[name] = {'name': name, 'error': repr(error)}
        results[name]['description'] = desc
        write_json(out / 'perf-results.json', results)
        print(name, json.dumps({k: results[name].get(k) for k in ('cpu_cores_total', 'cpu_cores_main_thread', 'rss_mib_start_end', 'error')}), json.dumps(results[name].get('frames')), flush=True)
    return results
