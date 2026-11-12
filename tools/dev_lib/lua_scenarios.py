"""Runtime tests of the Lua recorder state machine (game/app/devtools*.lua) against a REAL debug engine: End key = start/stop, Delete = marker.

Keys are sent with XTest to the private nested display only. The evidence is the engine's own RR_REC log lines plus ffprobe/ffmpeg on the MP4s.
"""
import json
import re
import time
from pathlib import Path

from . import media
from .common import Engine, log_problems, write_json
from .xkeys import XSession

BASE = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.race_seed=731', 'racing.difficulty=warm_up', 'racing.track=iron_chorus', 'racing.weather=off',
        'racing.preferences=dev-lua-record', 'racing.devtools=1']


def rr(log, tag='RR_REC'):
    out = []
    for match in re.finditer(tag + r' (\{.*\})', log):
        try:
            out.append(json.loads(match[1]))
        except ValueError:
            pass
    return out


def wait_state(engine, state, start_index=0, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for index, line in enumerate(rr(engine.log())[start_index:], start_index):
            if line.get('event') == 'state' and line.get('state') == state:
                return index, line
        if not engine.alive():
            raise RuntimeError('engine exited while waiting for ' + state)
        time.sleep(.1)
    raise TimeoutError('no %s transition within %ss; last: %s' % (state, timeout, rr(engine.log())[-3:]))


def launch(out, extra=(), size=(1280, 720)):
    engine = Engine(out, configs=[*BASE, 'racing.devtools_dir=' + str(Path(out) / 'lua-captures'), *extra], size=size).start()
    (Path(out) / 'lua-captures').mkdir(exist_ok=True)
    engine.wait_for(r'RR_DEVTOOLS \{"event":"ready","recorder":true', 120, 'devtools ready with a recorder')
    engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"racing"', 180, 'racing phase')
    return engine


def verify(path, fps, size):
    return media.verify(path, expect_fps=fps, expect_size=size)


def basic(out):
    """Start (End), marker (Delete), stop (End), a second recording after completion, a double press, files verified."""
    steps = {}
    engine = launch(out)
    try:
        keys = XSession(engine.x.display)
        keys.key('End')
        index, _ = wait_state(engine, 'RECORDING')
        keys.key('Delete')
        time.sleep(6)
        keys.key('End')
        _, done = wait_state(engine, 'STOPPING', index)
        _, completed = wait_state(engine, 'COMPLETED', index, 60)
        steps['first'] = {'path': completed['path'], 'stopped_by': completed.get('stopped_by'), 'report': verify(completed['path'], 30, (1280, 720))}
        before = len(rr(engine.log()))
        keys.key('End')
        index2, started = wait_state(engine, 'RECORDING', before - 1)
        time.sleep(3)
        keys.key('End')
        _, completed2 = wait_state(engine, 'COMPLETED', index2, 60)
        steps['second'] = {'path': completed2['path'], 'different_file': completed2['path'] != completed['path'], 'report': verify(completed2['path'], 30, (1280, 720))}
        # a stop pressed right behind a start: it is held while STARTING or sent after EVENT_STARTED, never sent into a pending start
        before = len(rr(engine.log()))
        keys.key('End')
        time.sleep(.04)
        keys.key('End', hold=.02)
        index3, _ = wait_state(engine, 'STARTING', before - 1, 10)
        _, last = wait_state(engine, 'COMPLETED', index3, 60)
        steps['quick_stop'] = {'events': [(l.get('event'), l.get('state')) for l in rr(engine.log())[index3:]], 'path': last.get('path'),
                               'report': verify(last['path'], None, (1280, 720))}
        steps['markers'] = [m for m in rr(engine.log(), 'RR_EV') if m.get('event') == 'marker']
        steps['transitions'] = [(l['state'], l.get('serial')) for l in rr(engine.log()) if l.get('event') == 'state']
        steps['engine_alive'] = engine.alive()
    except Exception as error:  # noqa: BLE001 - the recorded steps are the evidence
        steps['error'] = repr(error)
    finally:
        steps['engine_exit'] = engine.stop()
    steps['log_problems'] = log_problems(engine.log())[:8]
    write_json(Path(out) / 'lua-basic.json', steps)
    return steps


def resize(out):
    """Window resize while recording: the engine finalises the file (EVENT_STOPPED) and the state machine reports an external stop."""
    steps = {}
    engine = launch(out)
    try:
        keys = XSession(engine.x.display)
        keys.key('End')
        index, _ = wait_state(engine, 'RECORDING')
        time.sleep(3)
        keys.resize(1000, 600)
        _, completed = wait_state(engine, 'COMPLETED', index, 30)
        steps['stopped_by'] = completed.get('stopped_by')
        steps['report'] = verify(completed['path'], None, None)
        steps['engine_alive_after_resize'] = engine.alive()
        before = len(rr(engine.log()))
        time.sleep(1)
        keys.key('End')                         # a new recording at the new size
        index2, _ = wait_state(engine, 'RECORDING', before)
        time.sleep(2)
        keys.key('End')
        _, completed2 = wait_state(engine, 'COMPLETED', index2, 30)
        steps['second_size'] = media.probe(completed2['path']).get('width'), media.probe(completed2['path']).get('height')
    except Exception as error:  # noqa: BLE001
        steps['error'] = repr(error)
    finally:
        steps['engine_exit'] = engine.stop()
    write_json(Path(out) / 'lua-resize.json', steps)
    return steps


def unwritable(out):
    steps = {}
    engine = Engine(out, configs=[*BASE, 'racing.devtools_dir=/proc/no_such_dir']).start()
    try:
        engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"racing"', 180)
        keys = XSession(engine.x.display)
        keys.key('End')
        _, error = wait_state(engine, 'ERROR', 0, 20)
        steps['error_state'] = error
        time.sleep(1)
        steps['engine_alive'] = engine.alive()
        steps['recordings_created'] = list(Path('/proc').glob('no_such_dir*'))
        keys.key('End')                         # still usable: tries again, fails again, never claims a file
        time.sleep(1)
        steps['second_attempt_states'] = [l.get('state') for l in rr(engine.log()) if l.get('event') == 'state']
    except Exception as error:  # noqa: BLE001
        steps['error'] = repr(error)
    finally:
        steps['engine_exit'] = engine.stop()
    write_json(Path(out) / 'lua-unwritable.json', steps)
    return steps


def race_end(out):
    """Record across the whole race: start on the grid, stop after the finish on the results screen (scene changes keep the recorder alive)."""
    steps = {}
    engine = Engine(out, configs=[*BASE, 'racing.devtools_dir=' + str(Path(out) / 'lua-captures')]).start()
    (Path(out) / 'lua-captures').mkdir(exist_ok=True)
    try:
        engine.wait_for(r'RR_DEVTOOLS \{"event":"ready","recorder":true', 120)
        keys = XSession(engine.x.display)
        engine.wait_for(r'RR_EV \{[^}]*"event":"phase"', 120)
        keys.key('End')
        index, _ = wait_state(engine, 'RECORDING')
        engine.wait_for(r'RR_EV \{[^}]*"event":"finish"', 420, 'the human finish')
        steps['finish_seen_at_s'] = round(time.monotonic(), 1)
        time.sleep(10)                          # results screen / scene change after the finish
        steps['state_at_results'] = rr(engine.log())[-1].get('state') if rr(engine.log()) else None
        keys.key('End')
        _, completed = wait_state(engine, 'COMPLETED', index, 60)
        steps['report'] = verify(completed['path'], 30, (1280, 720))
        steps['engine_alive'] = engine.alive()
    except Exception as error:  # noqa: BLE001
        steps['error'] = repr(error)
    finally:
        steps['engine_exit'] = engine.stop()
    steps['log_problems'] = log_problems(engine.log())[:8]
    write_json(Path(out) / 'lua-race-end.json', steps)
    return steps


def conflict(out):
    """Lua and HTTP share ONE native recorder: a Lua start (End key) while an HTTP recording runs must be refused by the engine, and must not disturb the HTTP take."""
    from .recording import RecordingClient
    steps = {}
    engine = launch(out)
    try:
        keys = XSession(engine.x.display)
        client = RecordingClient(engine.port)
        client.capabilities()
        op = client.start(fps=30)['operation_id']
        client.wait_active(op)
        keys.key('End')
        index, state = wait_state(engine, 'ERROR', 0, 20)
        steps['lua_start_while_http_active'] = {'state': state['state'], 'error': state.get('error')}
        time.sleep(2)
        status = client.status()
        steps['http_take_after_refused_lua_start'] = {'operation_id': status['operation_id'], 'same_operation': status['operation_id'] == op, 'active': status['active'], 'state': status['state']}
        client.stop(op)
        done = client.wait_finalized(op)
        receipt = client.download(done, Path(out) / 'conflict-http.mp4')
        steps['http_download'] = receipt
        steps['http_media'] = verify(receipt['path'], None, (1280, 720))['verdict']
        before = len(rr(engine.log()))
        keys.key('End')                         # now free: Lua may record
        index2, _ = wait_state(engine, 'RECORDING', before - 1, 20)
        time.sleep(2)
        keys.key('End')
        _, completed = wait_state(engine, 'COMPLETED', index2, 30)
        steps['lua_after_http_completed'] = {'path': completed['path'], 'verdict': verify(completed['path'], None, (1280, 720))['verdict']}
    except Exception as error:  # noqa: BLE001
        steps['error'] = repr(error)
    finally:
        steps['engine_exit'] = engine.stop()
    write_json(Path(out) / 'lua-conflict.json', steps)
    return steps
