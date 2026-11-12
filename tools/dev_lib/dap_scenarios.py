"""DAP tests against the REAL game (not a probe project): race start, reconnect, pit stop.

Nothing here changes the game: the breakpoints are placed by searching the shipped Lua source for a marker text, the engine runs
with the Lua DAP listener on loopback (`debugger.enabled=1`, loopback only) as a launch argument, game.project stays untouched.
"""
import json
import socket
import time
from pathlib import Path

from .common import ROOT, Engine, log_problems, write_json
from .dap import DapClient, DapError

RACE_CONFIGS = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.race_seed=731', 'racing.difficulty=warm_up',
                'racing.track=iron_chorus', 'racing.weather=off', 'racing.preferences=dev-dap']


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def line_of(project_path, marker, nth=1):
    for number, line in enumerate((ROOT / project_path.lstrip('/')).read_text().splitlines(), 1):
        if marker in line:
            nth -= 1
            if not nth:
                return number
    raise DapError('marker %r not found in %s' % (marker, project_path))


def launch(out, extra, port, wait=True, size=(1280, 720)):
    configs = ['debugger.enabled=1', 'debugger.address=127.0.0.1', 'debugger.port=%d' % port, 'debugger.wait=%d' % int(wait), *extra]
    engine = Engine(out, configs=configs, size=size).start()
    engine.wait_for(r'Lua DAP debugger listening on 127\.0\.0\.1:%d' % port, 60, 'DAP listener announcement')
    return engine


def frame_summary(frame):
    return {'name': frame.get('name'), 'line': frame.get('line'), 'source': (frame.get('source') or {}).get('path') or (frame.get('source') or {}).get('name')}


def race_start(out):
    """B2/B3/C1: breakpoints at the race start and the GO moment, locals, stack, evaluate, all stepping kinds, disconnect, reconnect."""
    mgr = '/game/core/race/manager.lua'
    start_line = line_of(mgr, 'race.phase = "countdown"')
    go_line = line_of(mgr, 'race.go_serial=1')
    port = free_port()
    steps, engine = {}, launch(out, RACE_CONFIGS, port)
    dap = None
    try:
        dap = DapClient(port)
        hello = dap.handshake({mgr: [start_line, {'line': go_line, 'condition': 'race.countdown <= 0'}]})
        steps['breakpoints_verified'] = [b.get('verified') for b in hello['breakpoints'][mgr]]
        steps['capabilities'] = {k: v for k, v in hello['capabilities'].items() if isinstance(v, bool) and v}
        # 1) race start: the countdown begins (autoplay presses nothing, the runtime calls race_manager.start)
        stop = dap.wait_stopped(120)
        frame, frames = dap.top_frame(stop)
        steps['start_hit'] = {'reason': stop.get('reason'), 'thread': stop.get('threadId'), 'top': frame_summary(frame), 'stack_depth': len(frames),
                              'stack': [frame_summary(f) for f in frames[:6]], 'locals': dap.locals(frame['id'])}
        steps['evaluate_phase_before_assignment'] = dap.evaluate(frame['id'], 'race.phase')
        steps['evaluate_expression'] = dap.evaluate(frame['id'], 'race.countdown + 1')
        stepped = dap.step('next', stop['threadId'])
        after, _ = dap.top_frame(stepped)
        steps['step_over'] = {'line': after.get('line'), 'phase_after': dap.evaluate(after['id'], 'race.phase')}
        dap.resume(stop['threadId'])
        # 2) GO: the conditional breakpoint
        try:
            go = dap.wait_stopped(120)
        except DapError:      # keep the evidence: pause the engine and read where the race is
            paused = dap.pause()
            pframe, _ = dap.top_frame(paused)
            steps['go_missed'] = {'top': frame_summary(pframe), 'locals': dap.locals(pframe['id'])}
            raise
        gframe, gframes = dap.top_frame(go)
        steps['go_hit'] = {'top': frame_summary(gframe), 'countdown': dap.evaluate(gframe['id'], 'race.countdown'), 'phase': dap.evaluate(gframe['id'], 'race.phase'),
                           'stack': [frame_summary(f) for f in gframes[:5]]}
        into = dap.step('stepIn', go['threadId'])
        iframe, _ = dap.top_frame(into)
        steps['step_into'] = frame_summary(iframe)
        outer = dap.step('stepOut', go['threadId'])
        oframe, _ = dap.top_frame(outer)
        steps['step_out'] = frame_summary(oframe)
        dap.set_breakpoints(mgr, [])
        dap.resume(go['threadId'])
        time.sleep(1.5)
        steps['engine_alive_after_continue'] = engine.alive()
        dap.disconnect()
        time.sleep(1)
        steps['engine_alive_after_disconnect'] = engine.alive()
        # 3) reconnect to the same engine (listener stays available after a disconnect)
        dap = DapClient(port, connect_timeout=10)
        again = dap.handshake({'/game/main/runtime.lua': [line_of('/game/main/runtime.lua', 'race_manager.step(race,dt)')]})
        stop2 = dap.wait_stopped(30)
        f2, _ = dap.top_frame(stop2)
        steps['reconnect_hit'] = {'top': frame_summary(f2), 'verified': [b.get('verified') for b in again['breakpoints']['/game/main/runtime.lua']]}
        dap.set_breakpoints('/game/main/runtime.lua', [])
        dap.resume(stop2['threadId'])
        dap.disconnect()
        dap = None
        time.sleep(1)
        steps['engine_alive_after_second_disconnect'] = engine.alive()
        steps['listener_after_disconnect'] = 'listening' if _listening(port) else 'closed'
    except Exception as error:  # noqa: BLE001 - the recorded step data is the evidence
        steps['error'] = repr(error)
    finally:
        if dap:
            write_json(Path(out) / 'dap-transcript.json', dap.transcript[:400])
            dap.disconnect()
        code = engine.stop()
    steps['engine_exit_code'] = code
    steps['engine_log_problems'] = log_problems(engine.log())[:10]
    write_json(Path(out) / 'dap-race-start.json', steps)
    return steps


def _listening(port):
    try:
        socket.create_connection(('127.0.0.1', port), timeout=1).close()
        return True
    except OSError:
        return False


def late_start(out):
    """B4: the listener is started from Lua (debugger.start via game.app.devtools, loopback only) after the game is already running."""
    port = free_port()
    configs = RACE_CONFIGS + ['racing.devtools=1', 'racing.devtools_dap=%d' % port]
    steps = {}
    engine = Engine(out, configs=configs).start()
    dap = None
    try:
        early = engine.log()
        steps['listener_before_lua_start'] = ('listening' if _listening(port) else 'closed') if 'RR_DAP' not in early else 'already started (race lost)'
        engine.wait_for(r'RR_DAP \{"event":"listening","port":%d\}' % port, 120, 'late debugger.start')
        steps['engine_log_listening_line'] = bool(engine.wait_for(r'Lua DAP debugger listening on 127\.0\.0\.1:%d' % port, 10))
        steps['listener_after_lua_start'] = 'listening' if _listening(port) else 'closed'
        dap = DapClient(port)
        runtime = '/game/main/runtime.lua'
        hello = dap.handshake({runtime: [line_of(runtime, 'race_manager.step(race,dt)')]})
        stop = dap.wait_stopped(30)
        frame, frames = dap.top_frame(stop)
        steps['hit'] = {'top': frame_summary(frame), 'verified_at_set': [b.get('verified') for b in hello['breakpoints'][runtime]], 'stack': [frame_summary(f) for f in frames[:4]],
                        'phase': dap.evaluate(frame['id'], 'race.phase')}
        dap.set_breakpoints(runtime, [])
        dap.resume(stop['threadId'])
        dap.disconnect()
        dap = None
        time.sleep(1)
        steps['engine_alive_after_disconnect'] = engine.alive()
    except Exception as error:  # noqa: BLE001
        steps['error'] = repr(error)
    finally:
        if dap:
            dap.disconnect()
        steps['engine_exit_code'] = engine.stop()
    steps['engine_log_problems'] = log_problems(engine.log())[:10]
    write_json(Path(out) / 'dap-late-start.json', steps)
    return steps


INSPECT = {      # read-only inspection cases: (file, marker line, expressions evaluated at the stop)
    'ai': ('/game/core/ai/pit.lua', 'local plan=strategy.think(session,id,kart,ai,p)',
           ['id', 'ai.state', 'tostring(ai.pit)', 'kart.speed', 'session.race.drivers[id].position', 'session.race.drivers[id].laps', 'tostring(kart.tyres and kart.tyres.condition)', 'session.race.elapsed']),
    'pit-state': ('/game/core/pit/manager.lua', 'local index,fraction,_,outside=pitlane.locate(session.track,kart.x,kart.z)',
                  ['id', 'p.state', 'tostring(p.bay)', 'p.s', 'tostring(kart.tyres and kart.tyres.condition)', 'tostring(P.enabled)', 'session.race.drivers[id].position',
                   'session.race.drivers[id].laps', 'tostring(session.weather and session.weather.current_state)', 'session.race.phase']),
    'rewind': ('/game/core/rewind/recorder.lua', 'if e.time-r.config.pre<=c.stop and e.time+r.config.post>=c.start then',
               ['e.kind', 'e.score', 'e.driver', 'r.count', '#r.clips', 'r.config.minimum', 'tostring(r.closed)']),
}


def inspect_case(out, case):
    """C3/C4: stop where the AI's pit decision / Riff Rewind's highlight buffer runs and only READ: nothing is evaluated that assigns, nothing is changed."""
    path, marker, expressions = INSPECT[case]
    line = line_of(path, marker)
    port = free_port()
    configs = [*RACE_CONFIGS, 'racing.difficulty=headliner']
    steps, engine, dap = {'file': path, 'line': line}, launch(out, configs, port), None
    try:
        dap = DapClient(port)
        dap.handshake({path: [line]})
        stop = dap.wait_stopped(600)
        frame, frames = dap.top_frame(stop)
        steps['hit'] = {'top': frame_summary(frame), 'stack': [frame_summary(f) for f in frames[:5]], 'locals': dap.locals(frame['id'], 12)}
        steps['evaluated'] = {}
        for expression in expressions:
            try:
                steps['evaluated'][expression] = dap.evaluate(frame['id'], expression)
            except DapError as error:
                steps['evaluated'][expression] = 'ERROR ' + str(error)
        dap.set_breakpoints(path, [])
        dap.resume(stop['threadId'])
    except Exception as error:  # noqa: BLE001
        steps['error'] = repr(error)
    finally:
        if dap:
            dap.disconnect()
        steps['engine_exit_code'] = engine.stop()
    steps['engine_log_problems'] = log_problems(engine.log())[:10]
    write_json(Path(out) / ('dap-%s.json' % case), steps)
    return steps


def pit_stop(out):
    """C2/C3: a REAL pit stop of the seeded Headliner field (no fixture: the fixtures of the QA lane did not progress in this launch, see 03-debug-scenarios.md).
    The listener is on but no client is attached while the race runs (an attached client slows the race scene ~28x); the client attaches when the first stop
    is being served (the passive RR_EV marker `tyres_fitted`) and breaks at the pit manager's pit_stop_done."""
    mgr = '/game/core/pit/manager.lua'
    done_line = line_of(mgr, 'events.emit(session.bus,"pit_stop_done"')
    port = free_port()
    configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.race_seed=731', 'racing.difficulty=headliner', 'racing.track=iron_chorus', 'racing.weather=off',
               'racing.devtools=1', 'racing.preferences=dev-dap-pit']
    steps, engine, dap = {}, launch(out, configs, port, wait=False), None
    try:
        found = engine.wait_for(r'RR_EV (\{[^}]*"event":"tyres_fitted"[^}]*\})', 900, 'the first pit stop of the field')
        steps['first_tyres_fitted'] = json.loads(found.group(1))
        dap = DapClient(port)
        dap.handshake({mgr: [done_line]})
        stop = dap.wait_stopped(600)
        frame, frames = dap.top_frame(stop)
        steps['pit_stop_done_hit'] = {'top': frame_summary(frame), 'stack': [frame_summary(f) for f in frames[:5]], 'locals': dap.locals(frame['id'])}
        for label, expr in (('driver_id', 'id'), ('state', 'p.state'), ('bay', 'p.bay'), ('fitted', 'tostring(p.fitted)'), ('lane_time_s', 'session.clock.time - p.t_in'),
                            ('place_merge', 'p.log.place_merge'), ('race_elapsed', 'session.race.elapsed')):
            try:
                steps.setdefault('evaluated', {})[label] = dap.evaluate(frame['id'], expr)
            except DapError as error:
                steps.setdefault('evaluate_errors', {})[label] = str(error)
        dap.set_breakpoints(mgr, [])
        dap.resume(stop['threadId'])
    except Exception as error:  # noqa: BLE001
        steps['error'] = repr(error)
    finally:
        if dap:
            dap.disconnect()
        steps['engine_exit_code'] = engine.stop()
    steps['engine_log_problems'] = log_problems(engine.log())[:10]
    write_json(Path(out) / 'dap-pit-stop.json', steps)
    return steps
