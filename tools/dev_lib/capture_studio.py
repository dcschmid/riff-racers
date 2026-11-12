"""Capture studio (Sprint 6, phases F and I): reproducible capture scenarios CAP-01..CAP-08 for articles and trailer prototypes.

Two capture paths, chosen by measurement (docs/engineering/sprint-6/04-mp4-recorder.md, 07-gameplay-capture.md):
  * native   - the engine's recorder through the HTTP service. Built for bug reports; on this machine it delivers ~8-9 fps whatever fps is requested.
  * x11grab  - ffmpeg on the PRIVATE nested display (no desktop window, no overlay): 60.0 fps with unique frames. The trailer-prototype path.
Game audio (optional) goes to a temporary virtual null sink; the same ffmpeg process records its monitor, so picture and sound share one clock.
The default sink is never changed (checked before and after, restored if a policy moved it) and the sink is always removed again.
No scenario edits a race result: the game's own dev switches (cap_plan cameras, weather presets, startup-only fixtures) are used as documented.
"""
import json
import re
import subprocess
import time
from pathlib import Path

from . import media
from .common import Blocked, Engine, utc_stamp, write_json

BASE = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.race_seed=731', 'racing.devtools=1', 'racing.preferences=dev-capture']
SCENARIOS = {
    'CAP-01': dict(name='Iron Chorus - grid and field of twelve', track='iron_chorus', difficulty='headliner', seconds=40, plan='0:wide;8:chase;22:low',
                   note='Start grid, then the full field through the first corners. Track intro cinematic is not part of boot_mode=race (CAP-01 intro: NOT CAPTURED).'),
    'CAP-02': dict(name='Razorline Riot - drifts and tight corners', track='razorline_riot', difficulty='headliner', seconds=40, plan='0:chase;10:low;24:lowwide',
                   note='Drift and overtake moments depend on the seeded AI field; the CAP event log (racing.cap_log) lists them for editing.'),
    'CAP-03': dict(name='Into the Cathedral (cathedral_of_ash) - architecture', track='cathedral_of_ash', difficulty='headliner', seconds=40, plan='0:wide;10:high;22:chase',
                   note='Wide and high views show the track architecture; the plan only moves the camera.'),
    'CAP-04': dict(name='Thunderforge (machine_reign) - industrial, sparks', track='machine_reign', difficulty='headliner', seconds=40, plan='0:chase;12:low;26:high',
                   note='Sparks and environment effects come from the world itself.'),
    'CAP-05': dict(name='Frostfire Run - frost, snow, jumps', track='frostfire_run', difficulty='headliner', seconds=45, plan='0:chase;14:low;30:wide', weather='snow',
                   note='Snow comes from the developer weather preset (visual weather only). The human driver of the dev entry is not Imani: NOT CAPTURED with Imani (no driver switch exists).'),
    'CAP-06': dict(name='Pitstop - entry, crew, tyre change, exit', track='iron_chorus', difficulty='headliner', seconds=90, plan='0:chase;', fixture='ai_pitstop', graphics='LOW',
                   status='BLOCKED',
                   note='No pit stop occurs: the seeded dry Headliner field made none in 15 min, and the QA fixtures ai_pitstop/pitstop do not advance in this launch (03-debug-scenarios.md). '
                        'A clip of an idle pit lane would mislead, so nothing is recorded. Scenario is ready (fixture + graphics LOW); remove status once the fixture is fixed.'),
    'CAP-07': dict(name='Riff Rewind - detected highlights and playback', track='iron_chorus', difficulty='headliner', seconds=0, plan='', status='NOT CAPTURED',
                   note='Playback needs a finished race and the results flow (racing.rewind_probe drives it with assertions). Not scripted in Sprint 6.'),
    'CAP-08': dict(name='Victory - finish, podium', track='iron_chorus', difficulty='warm_up', seconds=0, plan='', status='SEE lua-record --case race-end',
                   note='A warm-up race is ~4 minutes; the Lua recorder race-end test records across finish and results. A podium cut is not scripted.'),
}


def sh(*cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def default_sink():
    return sh('pactl', 'get-default-sink').stdout.strip()


class NullSink:
    """A temporary virtual sink for game audio. Context manager; the default sink is verified unchanged on exit."""

    def __init__(self, name='rr_capture'):
        self.name, self.module, self.default_before = name, None, None

    def __enter__(self):
        if sh('which', 'pactl').returncode:
            raise Blocked('pactl not installed: no audio capture')
        self.default_before = default_sink()
        loaded = sh('pactl', 'load-module', 'module-null-sink', 'sink_name=' + self.name, 'sink_properties=device.description=RiffRacersCapture')
        if loaded.returncode:
            raise Blocked('cannot create the capture sink: ' + loaded.stderr.strip())
        self.module = loaded.stdout.strip()
        return self

    def __exit__(self, *exc):
        after = default_sink()
        self.default_changed = after != self.default_before
        if self.default_changed:
            sh('pactl', 'set-default-sink', self.default_before)      # restore what a policy may have moved
        if self.module:
            sh('pactl', 'unload-module', self.module)


def configs_for(spec):
    configs = [*BASE, 'racing.track=' + spec['track'], 'racing.difficulty=' + spec['difficulty']]
    if spec.get('plan'):
        configs += ['racing.cap_plan=' + spec['plan'], 'racing.cap_log=1']
    if spec.get('weather'):
        configs += ['racing.weather_preset=' + spec['weather']]
    else:
        configs += ['racing.weather=off']
    if spec.get('fixture'):
        configs += ['racing.qa_scenario=' + spec['fixture']]
    if spec.get('graphics'):
        configs += ['racing.graphics_quality=' + spec['graphics']]
    return configs


def screenshot(engine, dest, size):
    """One still of the private display: no HUD removal, no overlay, exactly what the player sees."""
    result = sh('ffmpeg', '-v', 'error', '-y', '-f', 'x11grab', '-draw_mouse', '0', '-video_size', '%dx%d' % size, '-i', engine.x.display, '-frames:v', '1', str(dest))
    return result.returncode == 0 and Path(dest).is_file()


def grab_command(display, size, fps, seconds, dest, sink=None):
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'x11grab', '-draw_mouse', '0', '-framerate', str(fps), '-video_size', '%dx%d' % size, '-i', display]
    if sink:
        cmd += ['-f', 'pulse', '-i', sink + '.monitor']
    cmd += ['-t', str(seconds), '-c:v', 'libopenh264', '-b:v', '16M', '-pix_fmt', 'yuv420p']
    if sink:
        cmd += ['-c:a', 'aac', '-b:a', '192k']
    return cmd + [str(dest)]


def capture(out, cap_id, fps=60, size=(1280, 720), audio=False, seconds=None):
    spec = SCENARIOS[cap_id]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if spec.get('status'):
        result = {'id': cap_id, 'name': spec['name'], 'status': spec['status'], 'note': spec['note']}
        write_json(out / (cap_id + '.json'), result)
        return result
    seconds = seconds or spec['seconds']
    sink_ctx = NullSink() if audio else None
    result = {'id': cap_id, 'name': spec['name'], 'method': 'x11grab', 'fps_requested': fps, 'size': size, 'audio': audio, 'note': spec['note'], 'configs': configs_for(spec)}
    sink = None
    try:
        if sink_ctx:
            sink = sink_ctx.__enter__()
        env = {'ALSOFT_DRIVERS': 'pulse', 'PULSE_SINK': sink.name} if sink else None
        with Engine(out, configs=result['configs'], size=size, env=env) as engine:
            engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"racing"', 240, 'racing phase')
            time.sleep(3)
            still = out / (cap_id + '-still.png')
            result['still'] = {'file': still.name, 'ok': screenshot(engine, still, size)}
            target = out / ('%s_%s_%dfps.mp4' % (cap_id, utc_stamp(), fps))
            t0 = time.time()
            run = sh(*grab_command(engine.x.display, size, fps, seconds, target, sink.name if sink else None))
            result['ffmpeg'] = {'returncode': run.returncode, 'stderr': run.stderr[:300], 'wall_s': round(time.time() - t0, 2)}
            log = engine.log()
        result['events_in_capture'] = len(re.findall(r'\bCAPEV ', log))
        result['events_by_kind'] = {}
        for kind in re.findall(r'CAPEV \{[^}]*"e":"(\w+)"', log):
            result['events_by_kind'][kind] = result['events_by_kind'].get(kind, 0) + 1
        result['overlay_check'] = 'no devtools overlay exists; racing.debug (F1 overlay) is not set' if 'racing.debug' not in ' '.join(result['configs']) else 'racing.debug set!'
        report = media.verify(target, expect_fps=fps, expect_size=size)
        result['media'] = {k: report[k] for k in ('probe', 'timing', 'frames', 'checks', 'verdict')}
        result['file'] = str(target)
        if audio:
            probe = sh('ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,start_time,duration', '-of', 'json', str(target))
            streams = json.loads(probe.stdout).get('streams', [])
            result['av_streams'] = streams
            starts = {s['codec_type']: float(s.get('start_time') or 0) for s in streams}
            durations = {s['codec_type']: float(s.get('duration') or 0) for s in streams}
            result['av_sync'] = {'start_offset_ms': round((starts.get('audio', 0) - starts.get('video', 0)) * 1000, 1),
                                 'duration_delta_ms': round((durations.get('audio', 0) - durations.get('video', 0)) * 1000, 1),
                                 'note': 'one ffmpeg process, one clock: offsets are container start times, not an independent beep/flash marker test'}
            vol = sh('ffmpeg', '-v', 'info', '-i', str(target), '-vn', '-af', 'volumedetect', '-f', 'null', '-')
            result['audio_level'] = {k: v for k, v in re.findall(r'(mean_volume|max_volume): (-?[\d.]+) dB', vol.stderr)} if vol.returncode == 0 else 'NOT MEASURED'
    finally:
        if sink_ctx and sink:
            sink_ctx.__exit__(None, None, None)
            result['default_sink_changed'] = sink_ctx.default_changed
    write_json(out / (cap_id + '.json'), result)
    return result
