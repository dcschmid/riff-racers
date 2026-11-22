#!/usr/bin/env python3
"""Sprint 3 / AP-05: what the ParticleFX API calls do to live particles in the pinned Defold 1.14.1 engine.

Same method as tools/vfx_material_probe.py (isolated project with its own game.project, the game's shipped fx material/atlas staged next to it, built with the
pinned bob.jar, run with the game's debug engine in a private nested Xwayland), different script: tools/vfx_lifecycle_probe/project/lc.script plays, stops, clears,
plays twice and deletes one emitter and prints a profiler dump after each step. This tool reads `rmtp_ParticleVertexCount` (6 vertices per particle) from the dumps.

  tools/vfx_lifecycle_probe.py run --work DIR      build + one engine run (Vulkan or --backend opengl)

Output: DIR/lifecycle-results.json. Exit code 2 = BLOCKED.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json  # noqa: E402
from vfx_material_probe import BOB, SHIPPED  # noqa: E402

PROJECT = ROOT / 'tools/vfx_lifecycle_probe/project'
PROP = re.compile(r"'(rmtp_\w+)': ([\d.]+)\s*$")
EXPECT = {  # label -> (what the step is, what the engine is expected to show if the API behaves as documented)
    'D1_after_create_stop': 'factory.create + particlefx.stop(url): no particle is ever emitted (the pattern of fx.new / start_fx.new)',
    'D2_playing_steady': 'play: a steady stream (rate 10/s, life 2 s: about 20 particles = 120 vertices)',
    'D3_after_second_play': 'a second play() of a playing emitter: not doubled',
    'D4_just_after_stop': 'stop(url) without clear: emission ends, particles alive stay (natural fade-out)',
    'D5_stop_life_over': 'stop(url) without clear, after the particle life: nothing left',
    'D6_playing_again': 'play after stop: emission resumes (a stopped emitter can be restarted)',
    'D7_after_clear': 'stop(url, {clear=true}): all particles gone at once',
    'D8_playing_before_delete': 'play again after clear',
    'D9_after_delete': 'go.delete of the object that owns a playing emitter: particles gone, no error',
    'D11_second_playing_steady': 'a second emitter, one instance playing',
    'D12_replay_0_5s_after_stop': 'play() 0.5 s after stop() while its particles are still alive: if play makes a new instance, ParticleFx shows 2',
    'D13_replay_0_4s_after_second_stop': 'the same once more: instances pile up while earlier ones die out?',
    'D14_all_stopped_life_over': 'everything stopped, life over: nothing left',
    'E0_empty': 'empty scene', 'E1_A_playing': 'A: one playing emitter', 'E2_A_0_2s_after_delete': 'A: go.delete while playing: particles gone at once?',
    'E3_A_1_2s_after_delete': 'A: fading out (life 2 s) or still emitting?', 'E4_A_3_2s_after_delete': 'A: after the particle life', 'E5_A_6_2s_after_delete': 'A: long after',
    'E6_B_playing': 'B: one playing emitter', 'E7_B_0_2s_after_stop_delete': 'B: stop then go.delete', 'E8_B_3_0s_after': 'B: after the particle life',
    'F0_empty': 'empty scene', 'F1_after_create_stop_clear': 'X1 create + stop{clear=true} in one frame (start_fx.new): nothing runs?',
    'F2_after_create_stop': 'X2 create + stop in one frame (fx.new): nothing runs?', 'F3_after_create_play_stop_clear': 'X3 create + play + stop{clear=true}: nothing runs?',
    'F4_after_create_play_stop': 'X4 create + play + stop: nothing runs?', 'F5_four_seconds_later': 'everything still quiet 4 s later?',
    'F6_existing_object_play_stop_same_frame': 'X5 play + stop in one frame on an existing object', 'F7_existing_object_play_stop_clear_same_frame': 'X6 the same with clear=true',
    'F8_play_then_stop_next_frames': 'X7 play, then stop in a later frame: stops?',
    'E9_C_playing': 'C: one playing emitter', 'E10_C_0_3s_after_clear_delete': 'C: stop{clear=true} then go.delete',
}


def build(work):
    project = Path(work).resolve() / 'project'
    shutil.rmtree(project, ignore_errors=True)
    shutil.copytree(PROJECT, project)
    for rel in SHIPPED:
        target = project / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, target)
    log = Path(work).resolve() / 'bob.log'
    result = subprocess.run(['java', '-jar', str(BOB), '--root', str(project), '--platform', 'x86_64-linux', '--variant', 'debug', '--archive', '--output', 'build/default', 'build'],
                            cwd=project, capture_output=True, text=True)
    log.write_text(result.stdout + result.stderr)
    if result.returncode:
        raise Blocked('bob failed (see %s):\n%s' % (log, (result.stdout + result.stderr)[-1500:]))
    return project / 'build/default/game.projectc'


def parse(log):
    rows, current = [], None
    for line in log.splitlines():
        marker = re.search(r'LC_DUMP (\w+)', line)
        if marker:
            current = dict(label=marker[1], vertices=0.0, particlefx=None)
            rows.append(current)
        elif current is not None:
            m = PROP.search(line)
            if m and m[1] == 'rmtp_ParticleVertexCount' and current['vertices'] == 0.0:
                current['vertices'] = float(m[2])
            if m and m[1] == 'rmtp_ParticleFx' and current['particlefx'] is None:
                current['particlefx'] = float(m[2])
    for row in rows:
        row['particles'] = round(row['vertices'] / 6, 1)
        row['expected'] = EXPECT.get(row['label'], '')
    return rows


def run(args):
    work = Path(args.work).resolve()
    projectc = work / 'project/build/default/game.projectc'
    folder = work / ('run_' + args.backend + ('' if args.mode == 'all' else '_' + args.mode))
    with Engine(folder, configs=['display.width=1280', 'display.height=720', 'probe.mode=' + args.mode], size=(1280, 720), project=projectc, backend=args.backend) as engine:
        engine.wait_for(r'LC_DONE', 90, 'probe finished')
        log = engine.log()
    rows = parse(log)
    callbacks = re.findall(r'LC_CB t=([\d.]+) state=(\S+)', log)
    constants = re.findall(r'LC_CONST (.*)', log)
    result = dict(backend=args.backend, callbacks=[dict(t=float(a), state=b) for a, b in callbacks], constants=constants[:1], host={k: host_facts(log)[k] for k in ('gpu', 'graphics_backend', 'engine_version')}, dumps=rows,
                  errors=[l for l in log.splitlines() if re.match(r'(ERROR|WARNING):', l) and 'SOCKET: Unknown result code 19' not in l and 'gamepad' not in l])
    write_json(work / ('lifecycle-results-%s%s.json' % (args.backend, '' if args.mode == 'all' else '-' + args.mode)), result)
    for row in rows:
        print('%-26s particles %6.1f  ParticleFx %s' % (row['label'], row['particles'], row['particlefx']))
    print('constants:', constants[:1])
    print('callbacks:', callbacks)
    print('errors:', len(result['errors']), result['errors'][:3])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('run')
    p.add_argument('--work', required=True)
    p.add_argument('--backend', choices=['vulkan', 'opengl'], default='vulkan')
    p.add_argument('--mode', choices=['all', 'delete', 'create'], default='all')
    p.add_argument('--skip-build', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        if not args.skip_build:                      # Bob builds the manifest engine through the Defold build service (like ./tools/defold build): outside the private network
            Path(args.work).mkdir(parents=True, exist_ok=True)
            build(args.work)
            sys.argv.append('--skip-build')
        ensure_private_netns([sys.executable, *sys.argv])
        run(args)
    except Blocked as blocked:
        print('BLOCKED:', blocked)
        sys.exit(2)


if __name__ == '__main__':
    main()
