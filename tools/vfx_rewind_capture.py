#!/usr/bin/env python3
"""Sprint 3 / AP-09 follow-up: the contact sparks of a Riff Rewind PLAYBACK in the real engine (the derived ones: game/core/feedback/hits.lua `derive`).

A Riff Rewind playback has its own empty event bus, so the sparks of landings, kart contacts and wall hits are derived from the recorded kart states of the playback scene. This runs the real
game once: a one-lap race with the expert bot (racing.lap_probe, like tools/validation/rewind_probe.py), highlights at fixed race seconds (racing.rewind_fixture labels REAL recorded moments, the
recorder, the ring buffer and the playback are the production ones), then watches every highlight from the offer. Every spark request the game logs (CAPSPARK, racing.cap_log) before the
playback is a LIVE spark of the race, every one after `REWIND_NATIVE start` a DERIVED spark of the playback. The playback is filmed (x11grab, 60 fps, private nested display) and frames are cut at the
derived sparks.

  tools/vfx_rewind_capture.py run --track razorline_riot --out DIR [--backend vulkan|opengl] [--fixture "12:pass:2;24:close:3;..."]

Keys go to the PRIVATE nested display only (tools/dev_lib/xkeys.py refuses :0/:1). Nothing is injected into the race: only the labels of the highlights come from the fixture.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json  # noqa: E402
from vfx_baseline import RADEON_ICD, machine_state  # noqa: E402
from vfx_freeze import wait_unlocked  # noqa: E402
from dev_lib.capture_studio import grab_command  # noqa: E402
from dev_lib import media  # noqa: E402
from vfx_drift_capture import cut_frame  # noqa: E402
from vfx_lifecycle_run import Driver  # noqa: E402

FIXTURE = '8:pass:2;18:close:3;28:shortcut;38:pass:4;48:close:5;58:shortcut'
CAPSPARK = re.compile(r'CAP(?:SPARK|JUMP) (\{.*\})')       # the contact sparks (AP-09) and the take-off / touch-down puffs (AP-10)


def sparks_in(text):
    out = []
    for m in CAPSPARK.finditer(text):
        try:
            out.append(json.loads(m.group(1)))
        except ValueError:
            pass
    return out


def run(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    profile = 'dev-rewind-%d' % os.getpid()
    configs = ['racing.menu_probe=1', 'racing.preferences=' + profile, 'racing.boot_mode=track_select', 'racing.rewind_probe=1', 'racing.lap_probe=expert', 'racing.lap_probe_laps=1',
               'racing.difficulty=warm_up', 'racing.unlock_all=1', 'racing.race_seed=731', 'racing.track=' + args.track, 'racing.weather=off', 'racing.cap_log=1',
               'racing.rewind_fixture=' + args.fixture]
    result = {'track': args.track, 'backend': args.backend, 'fixture': args.fixture, 'configs': configs, 'host': host_facts()}
    size = (1280, 720)
    video = out / ('rewind_%s_%s.mp4' % (args.track, args.label))
    wait_unlocked(machine_state)              # a locked screen throttles the nested display: the keys are not processed (found by the AP-23 run, which failed three times in a row on it)
    # the loader sees the Radeon's driver only (as in the soak and freeze tools): a wedged NVIDIA kernel driver left the engine of the AP-23 run in an uninterruptible sleep at its start (the process had one thread
    # and no log line for 28 minutes; the kernel log shows the NVRM assertions from 05:51), because the default Vulkan loader opens every driver it finds
    env = {'VK_DRIVER_FILES': RADEON_ICD, 'VK_ICD_FILENAMES': RADEON_ICD} if args.backend == 'vulkan' else {}
    with Engine(out, configs=configs, size=size, backend=args.backend, env=env) as engine:
        d = Driver(engine, out)
        d.wait(r'SHELL_STATE TRACK_SELECT', 0, 90, 'the track stage')
        time.sleep(2.0)                       # the shell takes no key before its first view is up (a Return pressed at once was lost in the AP-23 run: the view stayed `world`)
        for attempt in range(4):
            views = re.findall(r'SHELL_VIEW TRACK_SELECT (\w+)', d.text())
            if views and views[-1] == 'track':
                break
            d.tap('Return')
            try:
                d.wait(r'SHELL_VIEW TRACK_SELECT track', 0, 8)
                break
            except TimeoutError:
                continue
        else:
            raise TimeoutError('the track stage did not come up after four presses')
        d.select_track(args.track)
        d.tap('Return')
        d.wait(r'SHELL_STATE DIFFICULTY', 0, 20)
        time.sleep(.7)
        d.tap('Down')
        d.tap('Return')
        d.step('race started (one lap, expert bot)')
        d.wait(r'REWIND_NATIVE session track=', 0, 120, 'the race session')
        d.wait(r'SHELL_STATE REWIND_OFFER', 0, 700, 'the Riff Rewind offer after the finish')
        d.step('the offer is open')
        time.sleep(.9)
        mark = d.mark()
        d.tap('Return')
        d.wait(r'REWIND_NATIVE start', mark, 40, 'the start of the playback')
        t0 = time.time()
        grab = subprocess.Popen(grab_command(engine.x.display, size, 60, args.seconds, video), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        d.step('playback started, filming')
        end = None
        try:
            d.wait(r'SHELL_STATE REWIND_SAVE', mark, args.seconds + 20, 'the end of the playback')
            end = time.time()
        except TimeoutError:
            pass
        out_text, err_text = grab.communicate(timeout=args.seconds + 60)
        log = engine.log()
        result['gpu_line'] = next((line for line in log.splitlines() if 'Vulkan device selected' in line or 'GL_RENDERER' in line), 'NOT FOUND')
        (out / ('rewind_%s_%s-engine.log' % (args.track, args.label))).write_text(log)
    start = log.find('REWIND_NATIVE start')
    live = sparks_in(log[:start])
    derived = sparks_in(log[start:])
    result['ffmpeg'] = {'returncode': grab.returncode, 'stderr': err_text[:300], 'grab_started': round(t0, 3), 'playback_wall_s': round((end or time.time()) - t0, 2)}
    result['clips'] = [l.split('REWIND_NATIVE ')[1] for l in log.splitlines() if 'REWIND_NATIVE clip=' in l]
    result['live_sparks_kart1'] = [{k: s.get(k) for k in ('t', 'k', 'n', 'x', 'z', 'debris', 'metal', 'a', 'm')} for s in live if s.get('d') == 1]
    result['live_sparks_all'] = len(live)
    result['derived_sparks'] = [{k: s.get(k) for k in ('d', 'k', 'n', 'x', 'z', 'w', 'debris', 'metal', 'a', 'm')} for s in derived]
    result['errors'] = [l for l in log.splitlines() if 'ERROR:SCRIPT:' in l or 'ERROR:RESOURCE:' in l][:5]
    result['media'] = media.verify(video, expect_fps=60, expect_size=size) if video.is_file() else 'NO VIDEO'
    result['frames'] = []
    # frames around every derived burst (one anchor per half second): a scan of offsets, because the grab starts a little after the game's clock
    anchors = []
    for s in derived:
        if not anchors or s['w'] - anchors[-1]['w'] > .5:
            anchors.append(dict(s, kinds=[s['k']]))
        elif s['k'] not in anchors[-1]['kinds']:
            anchors[-1]['kinds'].append(s['k'])
    result['anchors'] = [{'w': a['w'], 'd': a['d'], 'kinds': a['kinds'], 'x': a.get('x'), 'z': a.get('z')} for a in anchors]
    for index, a in enumerate(anchors[:args.episodes]):
        for off in args.offsets:
            vt = a['w'] - t0 + off
            png = out / ('rewind_%s_%s_e%d_%+04d.png' % (args.track, args.label, index + 1, int(round(off * 100))))
            ok = cut_frame(video, vt, png) if 0 <= vt <= args.seconds else False
            result['frames'].append({'file': png.name, 'video_s': round(vt, 3), 'ok': ok, 'note': '%s of kart %s, %+.2f s' % ('+'.join(k.replace('spark_', '') for k in a['kinds']), a['d'], off)})
    write_json(out / ('rewind_%s_%s.json' % (args.track, args.label)), result)
    print(json.dumps({k: result[k] for k in ('clips', 'live_sparks_kart1', 'derived_sparks', 'anchors', 'errors', 'media')}, indent=1)[:4000])
    return 0 if (derived and not result['errors']) else 2


def main():
    ensure_private_netns([sys.executable, *sys.argv])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--track', required=True)
    r.add_argument('--out', required=True)
    r.add_argument('--label', default='new')
    r.add_argument('--backend', choices=('vulkan', 'opengl'), default='vulkan')
    r.add_argument('--fixture', default=FIXTURE)
    r.add_argument('--seconds', type=int, default=52, help='length of the film of the playback (6 highlights are about 42 s)')
    r.add_argument('--episodes', type=int, default=3)
    r.add_argument('--offsets', type=lambda t: [float(v) for v in t.split(',')], default=[-0.3, -0.1, 0.0, 0.1, 0.2, 0.35, 0.5])
    args = ap.parse_args()
    try:
        return run(args)
    except Blocked as exc:
        print('BLOCKED:', exc)
        return 3


if __name__ == '__main__':
    sys.exit(main())
