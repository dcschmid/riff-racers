#!/usr/bin/env python3
"""S4-38: an isolated test route for the game's sound, without touching the owner's audio setup.

The owner approved ONE temporary virtual sink in the running PipeWire session (2026-11-28, S4-38): `s438_test`, loaded here, never set as default, removed in every case (context manager, `finally`, SIGTERM,
`cleanup`). What this module guarantees, and PROVES in the guard report that every user of it writes down:
  * the default sink is read before and after and must be the same one (this module never calls `set-default-sink`: if a policy moved the default, the report says so and the run is a FAIL);
  * every sink input (stream) that existed before still plays on the same sink afterwards: nothing of the owner's is moved (Firefox keeps its speakers);
  * the sink exists only inside the `with` block; afterwards `pactl` lists no `s438_*` sink and no module of it;
  * the sink is a plain `module-null-sink` at the LOWEST session priority, so no policy prefers it as a default. It needs no extra scheduling property: PipeWire makes a null sink a driver node on its own
    (`pw-dump`: node.driver true, measured by the probe). What B-03 (S4-03, 12-performance.md) really was is not decided by a missing clock: S4-38 found that a stream or a sink can come up MUTED from the
    sound server's stored state (WirePlumber `stream-properties`, audio-captures/README.md F-01, and the earlier F-09); the capture records the mute state of the stream and of the sink.

    .cache/ui-qa/bin/python tools/audio_pipeline/route.py status        # what the session looks like now (read only)
    .cache/ui-qa/bin/python tools/audio_pipeline/route.py cleanup       # unload a sink a crashed run may have left (nothing else is touched)
    .cache/ui-qa/bin/python tools/audio_pipeline/route.py probe         # a sine through the sink and back: the route works, the guard holds (writes a json)
"""
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

SINK = 's438_test'
DESCRIPTION = 'RiffRacersAudioTest'


def sh(*cmd, timeout=30, **kw):
    # LC_ALL=C: pactl prints its labels in the user's language (German here: "Senke:" for "Sink:"); every parser below reads the English ones. (The first version of this module did not, its guard compared
    # `None` with `None` for every stream, and the first capture's stream info stayed empty: found by the first real-route capture.)
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env={**os.environ, 'LC_ALL': 'C'}, **kw)


def default_sink():
    return sh('pactl', 'get-default-sink').stdout.strip()


def sink_inputs():
    """Every stream that plays now: {index: (sink index, application name)}. (A `pactl list short` line: index, sink, client, format.)"""
    out = {}
    text = sh('pactl', 'list', 'sink-inputs').stdout
    for block in text.split('Sink Input #')[1:]:
        index = int(block.split('\n', 1)[0])
        sink = re.search(r'\n\tSink: (\d+)', block)
        app = re.search(r'application.name = "([^"]*)"', block)
        out[index] = (int(sink.group(1)) if sink else None, app.group(1) if app else '?')
    return out


def sinks():
    return {int(l.split('\t')[0]): l.split('\t')[1] for l in sh('pactl', 'list', 'short', 'sinks').stdout.splitlines() if l.strip()}


def route_modules():
    return [l.split('\t')[0] for l in sh('pactl', 'list', 'short', 'modules').stdout.splitlines() if SINK in l]


def snapshot():
    inputs = sink_inputs()
    return {'default_sink': default_sink(), 'sinks': sorted(sinks().values()), 'sink_inputs': {str(k): list(v) for k, v in sorted(inputs.items())},
            'route_sink_present': SINK in sinks().values()}


def cleanup():
    """Unload every module of this route (and nothing else)."""
    for module in route_modules():
        sh('pactl', 'unload-module', module)
    return route_modules() == []


class IsolatedSink:
    """The temporary sink. `guard` (after exit) holds the proof of what did not change."""

    def __init__(self):
        self.module = None
        self.before = None
        self.guard = None
        self._previous = {}

    def __enter__(self):
        if sh('which', 'pactl').returncode:
            raise RuntimeError('pactl is not installed')
        if SINK in sinks().values():
            raise RuntimeError('a sink named %s exists already: run `route.py cleanup`' % SINK)
        self.before = snapshot()
        for sig in (signal.SIGTERM, signal.SIGINT):
            self._previous[sig] = signal.signal(sig, self._signal)
        properties = 'device.description=%s priority.session=1 priority.driver=1' % DESCRIPTION
        loaded = sh('pactl', 'load-module', 'module-null-sink', 'sink_name=' + SINK, 'sink_properties="%s"' % properties, 'channel_map=front-left,front-right', 'rate=48000')
        if loaded.returncode:
            raise RuntimeError('cannot create the sink: ' + loaded.stderr.strip())
        self.module = loaded.stdout.strip()
        return self

    def _signal(self, signum, frame):
        self.__exit__(None, None, None)
        raise SystemExit(128 + signum)

    def __exit__(self, *exc):
        if self.module:
            sh('pactl', 'unload-module', self.module)
            self.module = None
        cleanup()
        for sig, handler in self._previous.items():
            signal.signal(sig, handler)
        after = snapshot()
        self.guard = compare(self.before, after)


def compare(before, after):
    """The guard: what the owner's session looked like before and after. A stream that ended meanwhile is not a move; a stream that is still there must play on the same sink."""
    moved = {k: {'before': v, 'after': after['sink_inputs'].get(k)} for k, v in before['sink_inputs'].items() if k in after['sink_inputs'] and after['sink_inputs'][k] != v}
    guard = {'default_sink_before': before['default_sink'], 'default_sink_after': after['default_sink'], 'default_unchanged': before['default_sink'] == after['default_sink'],
             'streams_before': len(before['sink_inputs']), 'streams_moved': moved, 'streams_unmoved': not moved, 'sink_removed': not after['route_sink_present'],
             'sinks_before': before['sinks'], 'sinks_after': after['sinks']}
    guard['ok'] = guard['default_unchanged'] and guard['streams_unmoved'] and guard['sink_removed'] and before['sinks'] == after['sinks']
    return guard


def node_info():
    """What PipeWire says about the sink's node: is it a driver, its state, its clock. (pw-dump: the graph as json.)"""
    dump = json.loads(sh('pw-dump').stdout)
    for obj in dump:
        props = obj.get('info', {}).get('props', {})
        if props.get('node.name') == SINK:
            info = obj['info']
            return {'id': obj['id'], 'state': info.get('state'), 'driver': props.get('node.driver'), 'priority_session': props.get('priority.session'), 'priority_driver': props.get('priority.driver'),
                    'media_class': props.get('media.class'), 'clock_name': props.get('clock.name'), 'quantum': props.get('clock.quantum-limit')}
    return None


def engine_stream():
    """The game's own stream in the sink, as the sound server reports it (None until it exists): application, backend, the sink, format, latency. (`pactl list sink-inputs`, the block of the stream whose sink is ours.)"""
    names = {i: n for i, n in sinks().items()}
    text = sh('pactl', 'list', 'sink-inputs').stdout
    for block in text.split('Sink Input #')[1:]:
        sink = re.search(r'\n\tSink: (\d+)', block)
        if not sink or names.get(int(sink.group(1))) != SINK:
            continue
        get = lambda pattern: (re.search(pattern, block) or [None, None])[1]            # noqa: E731
        return {'application': get(r'application.name = "([^"]*)"'), 'media_name': get(r'media.name = "([^"]*)"'), 'sample_spec': get(r'Sample Specification: (.+)'), 'buffer_latency': get(r'Buffer Latency: (.+)'),
                'sink_latency': get(r'Sink Latency: (.+)'), 'resample_method': get(r'Resample method: (.+)'), 'driver': get(r'Driver: (.+)'),
                'mute': get(r'\n\tMute: (\w+)'), 'volume': get(r'\n\tVolume: (.+)')}
    return None


def sink_state():
    """The isolated sink as the sound server reports it: mute and volume (a sink can come up muted from stored state: S4-38 F-01, vfx-sprint-3 F-09)."""
    for block in sh('pactl', 'list', 'sinks').stdout.split('Sink #')[1:]:
        if re.search(r'\n\tName: %s\n' % SINK, block):
            return {'mute': (re.search(r'\n\tMute: (\w+)', block) or [None, None])[1], 'volume': (re.search(r'\n\tVolume: (.+)', block) or [None, None])[1], 'state': (re.search(r'\n\tState: (\w+)', block) or [None, None])[1]}
    return None


def record_monitor(seconds, path, fmt='float32le'):
    """Record the sink's monitor (what went into the sink) with the PulseAudio tool of the system, 48 kHz stereo, 32 bit float by default (a recording that can show a clip)."""
    return subprocess.Popen(['parecord', '--device=%s.monitor' % SINK, '--file-format=wav', '--rate=48000', '--channels=2', '--format=' + fmt, str(path)], stderr=subprocess.PIPE)


def sine(path, seconds=3.0, hz=1000.0, left_db=-20.0, right_db=-20.0, rate=48000):
    import numpy as np
    import soundfile as sf
    t = np.arange(int(seconds * rate)) / rate
    x = np.stack([10 ** (left_db / 20) * np.sin(2 * np.pi * hz * t), 10 ** (right_db / 20) * np.sin(2 * np.pi * hz * t)], axis=1) if right_db is not None else None
    sf.write(str(path), x, rate, subtype='PCM_16')


def probe(out):
    """A sine, left only, through the sink and back. Proves: the sink runs with a clock, the stream reaches it, the recording is not silent, left stays left, the owner's session did not change."""
    import numpy as np
    import soundfile as sf
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    tone = out / 'probe_tone.wav'
    recorded = out / 'probe_recorded.wav'
    sine(tone, 3.0, 1000.0, -20.0, -80.0)
    result = {}
    with IsolatedSink() as sink:
        time.sleep(1.0)
        result['node'] = node_info()
        recorder = record_monitor(6, recorded, 's16le')
        time.sleep(0.8)
        player = subprocess.Popen(['paplay', '--device=' + SINK, str(tone)])
        time.sleep(1.2)
        result['during'] = {'stream_on_sink': [k for k, v in sink_inputs().items() if v[1] != 'Firefox' and v[0] in [i for i, n in sinks().items() if n == SINK]]}
        player.wait(timeout=15)
        time.sleep(0.8)
        recorder.terminate()
        recorder.wait(timeout=10)
    result['guard'] = sink.guard
    x, rate = sf.read(str(recorded), dtype='float64', always_2d=True)
    loud = np.abs(x).max(axis=1) > 10 ** (-60 / 20)
    peak = lambda c: 20 * np.log10(np.abs(x[:, c]).max() + 1e-12)       # noqa: E731
    result['recording'] = {'seconds': round(len(x) / rate, 2), 'rate': rate, 'peak_left_dbfs': round(peak(0), 1), 'peak_right_dbfs': round(peak(1), 1),
                           'sound_seconds': round(float(loud.sum()) / rate, 2), 'silent': bool(not loud.any())}
    result['verdict'] = 'PASS' if (not result['recording']['silent'] and sink.guard['ok'] and result['recording']['peak_left_dbfs'] - result['recording']['peak_right_dbfs'] > 30) else 'FAIL'
    (out / 'probe.json').write_text(json.dumps(result, indent=1))
    return result


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else 'status'
    if action == 'status':
        print(json.dumps(snapshot(), indent=1))
        return 0
    if action == 'cleanup':
        print('route sink removed' if cleanup() else 'a module is still loaded')
        return 0
    if action == 'probe':
        out = sys.argv[2] if len(sys.argv) > 2 else 'build/s438/probe'
        r = probe(out)
        print('%s: peak L/R %s/%s dBFS, node %s, guard ok %s' % (r['verdict'], r['recording']['peak_left_dbfs'], r['recording']['peak_right_dbfs'], r['node'] and (r['node']['driver'], r['node']['state']), r['guard']['ok']))
        return 0
    raise SystemExit('usage: route.py status|cleanup|probe [out]')


if __name__ == '__main__':
    sys.exit(main())
