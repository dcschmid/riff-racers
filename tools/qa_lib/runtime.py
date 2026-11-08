#!/usr/bin/env python3
"""Owned Debug engine/client inside the QA launcher's private network namespace."""
import dataclasses
import json
import os
import re
import signal
import subprocess
import sys
import traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa_lib.common import ROOT, Blocked, free_port, poll, stop, wrapper, write_json
from qa_lib.journey import Journey

NEEDED = ['scene', 'screenshot', 'input.key>=2', 'application.state', 'application.catalog']


def main():
    def interrupted(signum, frame):
        raise KeyboardInterrupt('QA runtime interrupted')
    signal.signal(signal.SIGTERM, interrupted)
    out, case, track, size = Path(sys.argv[1]), *sys.argv[2:]
    width, height = size.split('x')
    _, engine = wrapper()
    port, profiler_port = free_port(), free_port()
    checks = []
    log = out / 'engine.log'
    profile = 'qa-' + out.name
    command = [str(ROOT / 'build/bridge/engine/x86_64-linux/dmengine'), '--graphics-adapter=opengl',
        '--config=racing.boot_mode=' + ('shell' if case == 'journey' else 'race'),
        '--config=racing.preferences=' + profile, '--config=racing.menu_probe=1',
        '--config=racing.unlock_all=1', '--config=racing.race_seed=731', '--config=racing.weather=off',
        '--config=racing.ai_telemetry=1', '--config=racing.display_sync=0', '--config=racing.track=' + track,
        '--config=display.fullscreen=0', '--config=racing.menu_window=' + size,
        '--config=profiler.remotery_port=' + str(profiler_port), '--config=engine.webserver_port=' + str(port)]
    if case == 'race':
        command += ['--config=racing.difficulty=warm_up']
    elif case in ('pitstop', 'overtake', 'ai_pitstop', 'pit_queue'):
        command += ['--config=racing.difficulty=headliner', '--config=racing.qa_scenario=' + case,
                    '--config=racing.graphics_quality=LOW', '--config=physics.max_fixed_timesteps=8', '--config=engine.max_time_step=0.2']
    command.append(str(ROOT / 'build/bridge/game.projectc'))
    game = None
    status = 'FAILED'
    with log.open('w') as stream:
        process = subprocess.Popen(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
            env={**os.environ, 'DM_SERVICE_PORT': str(port), 'ALSOFT_DRIVERS': 'null', 'LP_NUM_THREADS': '2'})
    try:
        game = engine.Client(port, timeout=10, profiler_url='ws://127.0.0.1:' + str(profiler_port) + '/rmt')
        def health():
            if process.poll() is not None:
                raise RuntimeError('Engine exited before readiness')
            try:
                return game.health()
            except engine.Error:
                return None
        live = poll(health, 90, 'Bridge did not answer')
        write_json(out / 'health.json', live)
        try:
            game.require(*NEEDED)
        except engine.UnsupportedCapabilityError as error:
            raise Blocked(str(error)) from error
        assert live['debug'] is True and live['platform'] == 'linux', live
        checks.append({'name': 'Bridge health and required capabilities', 'status': 'PASSED', 'capabilities': live['capabilities']})
        journey = Journey(game, out, log, checks)
        journey.game_error = engine.Error
        journey.size = (int(width), int(height))
        if case in ('pitstop', 'overtake', 'ai_pitstop', 'pit_queue'):
            from qa_lib.scenarios import run
            run(journey, case, track)
            status = 'PASSED'
            return 0
        if case == 'journey':
            journey.menu(track)
        else:
            journey.wait(lambda s: s['screen'] == 'RACE')
            journey.tap('ENTER')
        race = journey.wait(lambda s: s['phase'] == 'racing', name='race')
        assert race['track'] == track and race['difficulty'] == 'warm_up' and race['laps'] == 3
        assert race['racers'] == len(race['drivers']) == len({d['driver'] for d in race['drivers']}) == 12
        assert len(game.state('riff_racers.ai').value['drivers']) == 11
        checks.append({'name': 'Warm-Up field and race phase', 'status': 'PASSED', 'track': track, 'laps': 3, 'racers': 12})
        write_json(out / 'scene.json', game.scene())
        write_json(out / 'before-input.json', race)
        before = race['drivers'][0]['vehicle']['position']
        # Observe while the key is held: a slow renderer can miss a short transient
        # between two application publications. Cancel promptly after observed movement.
        receipt = game.key('W', hold=30, wait='started', timeout=15)
        try:
            moved = journey.wait(lambda s: s['drivers'][0]['speed'] > 1 and
                s['drivers'][0]['vehicle']['throttle'] > 0 and s['drivers'][0]['vehicle']['position'] != before, name='race', timeout=25)
        finally:
            released = game.input.cancel(receipt.input_id, release=True)
        journey.wait(lambda s: s['drivers'][0]['vehicle']['throttle'] == 0, name='race')
        assert moved['elapsed'] > race['elapsed']
        assert 'SHELL_INPUT RACE' in log.read_text(), 'No application input observation'
        checks.append({'name': 'Controlled throttle changes the real human kart', 'status': 'PASSED', 'receipt': dict(receipt), 'release': dict(released),
                       'speed': moved['drivers'][0]['speed'], 'from': before, 'to': moved['drivers'][0]['vehicle']['position']})
        journey.shot('race-hud')
        advanced = journey.wait(lambda s: any(d['gates'] > 0 for d in s['drivers'][1:]), name='race')
        assert all(d['speed'] == d['speed'] for d in advanced['drivers'])
        write_json(out / 'race.json', advanced)
        write_json(out / 'ai.json', game.state('riff_racers.ai').value)
        write_json(out / 'rivalry.json', game.state('riff_racers.rivalry').value)
        checks.append({'name': 'AI advances through real checkpoints', 'status': 'PASSED'})
        try:
            capture = game.profiler.capture(frames=120, warmup_frames=30, timeout=30)
            scopes = [dataclasses.asdict(row) for row in capture.scopes()]
            write_json(out / 'profiler.json', scopes)
            checks.append({'name': 'Defold profiler capture', 'status': 'PASSED', 'frames': len(capture.frames), 'file': 'profiler.json'})
        except engine.Error as error:
            checks.append({'name': 'Defold profiler capture', 'status': 'BLOCKED', 'reason': str(error)})
        checks.append({'name': 'Automated pitlane capture', 'status': 'SKIPPED', 'reason': 'No teleport/write commands; use existing pit-probe/pit-shots for this separate scenario'})
        checks.append({'name': 'Driver/kart visual reference fidelity >=90', 'status': 'SKIPPED', 'reason': 'Requires independent multi-view art review; screenshots are evidence only'})
        errors = [line for line in log.read_text().splitlines() if re.search(r'ERROR:(SCRIPT|RESOURCE|GAMEOBJECT|GAMESYS):|AUTOMATION_ERROR', line)]
        assert not errors, errors
        checks.append({'name': 'No script/resource/runtime adapter errors', 'status': 'PASSED'})
        status = 'PASSED'
        return 0
    except Blocked as error:
        checks.append({'name': 'Runtime capability', 'status': 'BLOCKED', 'reason': str(error)})
        status = 'BLOCKED'
        return 2
    except Exception:
        (out / 'runtime-error.log').write_text(traceback.format_exc())
        raise
    finally:
        if game:
            try:
                game.close()
            except engine.Error:
                pass
        stop(process)
        # Only remove files created under the exact unique QA profile emitted by this engine.
        for path in re.findall(r'SHELL_SAVE_PATH ([^\r\n]+)', log.read_text()):
            saved = Path(path)
            if profile in saved.name:
                saved.unlink(missing_ok=True)
                Path(str(saved) + '.backup').unlink(missing_ok=True)
        write_json(out / 'diagnostics.json', {'warnings': [s for s in log.read_text().splitlines() if 'WARNING:' in s or 'ERROR:' in s]})
        write_json(out / 'runtime.json', {'status': status, 'checks': checks})


if __name__ == '__main__':
    sys.exit(main())
