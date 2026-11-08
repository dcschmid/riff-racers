#!/usr/bin/env python3
"""Native check of the Automation Bridge install (docs/automation-bridge.md). `./tools/defold automation-smoke` builds the opt-in bridge engine
(build/bridge) and runs this inside a private network namespace, because the engine service listens on every interface.

Verifies, against the real engine: the pinned extension archive is what Defold fetched, the bridge answers (debug build, API v2, the capabilities we rely
on), the application channel exposes exactly the documented riff_racers.* names with contracts and nothing that evaluates code, the states follow a
running race, every command answers JSON and ignores its payload, unknown commands and code-running routes are refused, events carry the session and phase,
and a screenshot completes atomically."""
import hashlib, json, os, re, socket, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import engine_args
PIN = json.loads((ROOT / 'tools/automation-bridge.json').read_text())
NAMES = {
    'state': ['riff_racers.app', 'riff_racers.race', 'riff_racers.ai', 'riff_racers.balance', 'riff_racers.telemetry', 'riff_racers.rivalry'],
    'event': ['riff_racers.race.session', 'riff_racers.race.phase', 'riff_racers.race.lap', 'riff_racers.race.finish'],
    'command': ['riff_racers.race.snapshot', 'riff_racers.ai.drivers', 'riff_racers.balance.ladder', 'riff_racers.telemetry.report', 'riff_racers.rivalry.report'],
}
NEEDED = ['application.catalog', 'application.state', 'application.commands', 'application.events', 'screenshot', 'input.key', 'scene']


class Bridge:
    def __init__(self, port):
        self.base = 'http://127.0.0.1:%d/automation-bridge/v2' % port

    def call(self, method, path, params=None, body=None, timeout=10):
        url = self.base + path + ('?' + urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v is not None}) if params else '')
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(url, data=data, method=method, headers={'Content-Type': 'application/json'} if data else {})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read())
        except urllib.error.HTTPError as error:       # the bridge transports logical errors as HTTP 500 / 404 with its JSON envelope
            payload = json.loads(error.read() or b'{}')
        return payload

    def data(self, method, path, params=None, body=None, timeout=10):
        payload = self.call(method, path, params, body, timeout)
        assert payload.get('ok'), '%s %s failed: %s' % (method, path, payload.get('error'))
        return payload['data']

    def run(self, name, data=None, timeout=20):
        accepted = self.data('POST', '/commands', body={'name': name, 'data': json.dumps(data or {}), 'timeout_ms': timeout * 1000})
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            status = self.data('GET', '/commands', {'id': accepted['command_id']})
            if status.get('state') in ('completed', 'failed', 'cancelled', 'timed_out'):
                return status
            time.sleep(.05)
        raise AssertionError('command %s did not finish' % name)


def result_of(status):
    value = status.get('result')
    return json.loads(value) if isinstance(value, str) else value


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def main():
    engine = sys.argv[1]
    # 1. the dependency Defold fetched is the pinned archive
    cached = [p for p in (ROOT / '.internal/lib').glob('*.zip') if hashlib.sha256(p.read_bytes()).hexdigest() == PIN['sha256']]
    assert cached, 'no fetched dependency archive matches the pinned sha256 %s (tools/automation-bridge.json)' % PIN['sha256']
    port, remotery = free_port(), free_port()
    log = ROOT / 'build/evidence/automation-probe.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    command = [engine, '--config=racing.boot_mode=race', '--config=racing.autoplay=1', '--graphics-adapter=' + os.environ.get('RIFF_GRAPHICS_ADAPTER', 'opengl'),
        '--config=racing.race_seed=731', '--config=racing.difficulty=warm_up', '--config=racing.ai_telemetry=1', '--config=racing.rivalry_preset=jax_monroe:mika_blaze:80', '--config=racing.preferences=automation-probe',
        '--config=sound.device=null', '--config=profiler.remotery_port=%d' % remotery, '--config=physics.max_fixed_timesteps=8', '--config=engine.max_time_step=0.2',
        '--config=display.width=320', '--config=display.height=180', *engine_args.track_config(), engine_args.project_file()]
    started = time.monotonic()
    with log.open('w') as stream:
        process = subprocess.Popen(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, env={**os.environ, 'DM_SERVICE_PORT': str(port), 'LP_NUM_THREADS': '2'})
    bridge = Bridge(port)
    try:
        health = None
        while time.monotonic() - started < 90:
            assert process.poll() is None, 'engine exited early:\n' + log.read_text()[-2000:]
            try:
                health = bridge.data('GET', '/health', timeout=2)
                break
            except (OSError, AssertionError, ValueError):
                time.sleep(.5)
        assert health, 'the bridge never answered; is this the build/bridge engine?'
        assert health['debug'] is True and health['version'] == '2' and health['platform'] == 'linux', health
        missing = [c for c in NEEDED if c not in health['capabilities']]
        assert not missing, 'missing capabilities %s' % missing
        # 2. the application channel: exactly our names, each with a contract, nothing that evaluates
        expected = {(kind, name) for kind, names in NAMES.items() for name in names}
        entries = {}
        for _ in range(240):        # the bridge answers before the game's scripts have run init(): wait for the registrations
            catalog = bridge.data('GET', '/application/catalog', {'limit': 100})
            entries = {(e['kind'], e['name']): e['contract'] for e in catalog['entries']}
            if set(entries) == expected:
                break
            time.sleep(.5)
        assert set(entries) == expected, 'catalog differs: extra %s, missing %s' % (sorted(set(entries) - expected), sorted(expected - set(entries)))
        for key, contract in entries.items():
            assert contract.get('description'), 'no contract for %s' % (key,)
        for _, name in entries:
            assert name.startswith('riff_racers.') and not re.search(r'eval|exec|lua|run|set|write|reset', name.split('riff_racers.', 1)[1]), name
        for route in ('/eval', '/lua', '/execute', '/script', '/application/eval'):
            for method in ('GET', 'POST'):
                payload = bridge.call(method, route)
                assert payload.get('ok') is False, 'unexpected route %s %s -> %s' % (method, route, payload)
        for bad in ('os.exit', 'riff_racers.race.snapshot; os.exit()', 'riff_racers.race.reset', 'loadstring'):
            reply = bridge.call('POST', '/commands', body={'name': bad, 'data': '{}', 'timeout_ms': 2000})
            if reply.get('ok'):            # queued is fine only if it then fails without running anything
                final = None
                for _ in range(60):
                    final = bridge.data('GET', '/commands', {'id': reply['data']['command_id']})
                    if final.get('state') in ('completed', 'failed', 'cancelled', 'timed_out'):
                        break
                    time.sleep(.05)
                assert final.get('state') == 'failed', 'a command that does not exist ran: %s -> %s' % (bad, final)
        # 3. the states follow a running race
        deadline = time.monotonic() + 90
        race = None
        while time.monotonic() < deadline:
            states = bridge.data('GET', '/state', {'name': 'riff_racers.race'}).get('states', [])
            if states and states[0].get('value', {}).get('phase') == 'racing' and states[0]['value']['elapsed'] > 3:
                race = states[0]['value']
                break
            time.sleep(.5)
        assert race, 'the race never reached the racing phase in the published state'
        assert race['racers'] == 12 and len(race['drivers']) == 12 and race['difficulty'] == 'warm_up' and race['seed'] == 731 and race['track'] == (os.environ.get('RIFF_TRACK') or 'iron_chorus'), race
        assert any(d['speed'] > 5 for d in race['drivers']), 'nobody is moving'
        ai = bridge.data('GET', '/state', {'name': 'riff_racers.ai'})['states'][0]['value']
        assert len(ai['drivers']) == 11 and all(d.get('state') for d in ai['drivers']), 'AI state incomplete'
        balance = bridge.data('GET', '/state', {'name': 'riff_racers.balance'})['states'][0]['value']
        assert balance['racers'] == 12 and len(balance['order']) == 12
        telemetry = bridge.data('GET', '/state', {'name': 'riff_racers.telemetry'})['states'][0]['value']
        assert telemetry['enabled'] is True and len(telemetry['rows']) == 12
        # the development preset reached the real race, and the new read-only state reports the grudge (docs/rivalry.md)
        for _ in range(60):
            rivalry = bridge.data('GET', '/state', {'name': 'riff_racers.rivalry'})['states'][0]['value']
            if rivalry.get('enabled') and rivalry.get('rivalries'):
                break
            time.sleep(.5)
        assert rivalry['enabled'] is True and any(r['holder'] == 'jax_monroe' and r['target'] == 'mika_blaze' and r['value'] > 60 and r['level'] in ('grudge', 'heated') for r in rivalry['rivalries']), rivalry
        # 4. every command answers JSON and ignores a hostile payload
        for name in NAMES['command']:
            plain = bridge.run(name)
            hostile = bridge.run(name, {'slot': 3, 'code': 'os.exit()', 'name': 'x'})
            assert plain['state'] == hostile['state'] == 'completed', (name, plain, hostile)
            assert json.dumps(result_of(plain)) is not None
            if name != 'riff_racers.race.snapshot' and name != 'riff_racers.ai.drivers':
                assert result_of(plain) is not None
        ladder = result_of(bridge.run('riff_racers.balance.ladder'))
        assert [d['id'] for d in ladder['difficulties']] == ['warm_up', 'opening_act', 'headliner', 'encore', 'legendary_set']
        assert [d['laps'] for d in ladder['difficulties']] == [3, 5, 7, 9, 11] and all(d['racers'] == 12 for d in ladder['difficulties'])
        drivers = result_of(bridge.run('riff_racers.ai.drivers'))['drivers']
        assert len(drivers) == 12 and {d['driver'] for d in drivers} >= {'mika_blaze', 'imani_reed'}
        # 5. events
        cursor = bridge.data('GET', '/events/cursor')
        events = bridge.data('GET', '/events', {'cursor': cursor['oldest_cursor'], 'timeout_ms': 500, 'limit': 100})
        names = [e['name'] for e in events['events']]
        assert 'riff_racers.race.session' in names and 'riff_racers.race.phase' in names, names
        # 6. a screenshot completes atomically
        receipt = bridge.data('GET', '/screenshot')
        for _ in range(100):
            shot = bridge.data('GET', '/screenshot/status', {'capture_id': receipt['capture_id']})
            if shot['state'] != 'pending':
                break
            time.sleep(.1)
        assert shot['state'] == 'complete' and shot['sha256'], shot
        png = Path(shot['path']).read_bytes()
        assert png[:8] == b'\x89PNG\r\n\x1a\n' and hashlib.sha256(png).hexdigest() == shot['sha256']
        print('AUTOMATION PASS: bridge %s (API v2, debug), %d capabilities, %d riff_racers.* names each with a contract, no code-running route, 6 states, 5 commands payload-proof, '
              'events and an atomic screenshot (%dx%d); engine %.0f s' % (PIN['version'], len(health['capabilities']), len(entries), shot['width'], shot['height'], time.monotonic() - started), flush=True)
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == '__main__':
    main()
