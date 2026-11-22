#!/usr/bin/env python3
"""Sprint 3 / AP-19: what each effect group costs in the real engine, from the ENGINE'S OWN profiler (not from a model): per track and per ARM (one effect group switched off in the same build through
`racing.quality_override`, tier HIGH fixed, dynamic resolution off, uncapped) the profiler frames of a running twelve-kart race: CPU time of the scopes (scripts, models and rigs, particle effects, the render list)
and the engine's counters (draw calls, model vertices, particle vertices, particle effects running, game objects, components). The deltas against the `base` arm are the cost of the group.

  tools/vfx_lod_profile.py run    --out DIR [--scene grid|pack] [--tracks a,b] [--arms base,no_crowd,...] [--reps 3] [--full-race]
  tools/vfx_lod_profile.py report --out DIR [--json FILE]

`--full-race` takes twelve frames spread over the whole race (racing.profile_full_race) instead of four frames at the start (race seconds 8 to 12.5: the field is still bunched = the tight field).
The profiler is switched on in these runs: the absolute times are for comparison between arms of the SAME run series, not for frame-rate claims. The machine's other load (`machine` in the raw data: load average,
the busiest foreign process) is recorded per run; a delta below the spread of the base arm is no finding.
Every engine command runs inside `unshare -rn` (a debug engine's service listens on every interface).
"""
import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json  # noqa: E402
from vfx_baseline import COMMON, TRACKS, WEATHER, machine_state, pick_nodes  # noqa: E402

# the arms: one group of effects away, through the quality parameters every system already reads (game/render/quality.lua `dev_override`)
ARMS = {
    'base': [],
    'no_crowd': ['crowd=0'],                         # class `crowd` (the tribunes): the existing LOD hides them by scale, it does not remove them
    'no_deco': ['deco=0'],                           # class `deco` (cranes, gears, fans, crews, ...)
    'no_fire': ['fire=0'],                           # class `fire` (the flame models) and the ember sources of fx.lua
    'no_storm': ['storm=0'],                         # class `storm` (the bolts, Thunderforge)
    'no_fx': ['smoke=0', 'sparks=0', 'particles=0'],  # smoke and spark emitters of fx.lua, the start smoke, tyre smoke and spray share
    'no_rain': ['rain=0'],                           # the precipitation emitters (the CPU fallback of Thunderforge and Frostfire Run)
    'weather': [],                                   # the strongest precipitation the track allows (a preset), everything else as in `base`
}
BENCH = ['racing.preferences=graphics_benchmark', 'racing.graphics_quality=HIGH', 'racing.dynamic_resolution=OFF', 'racing.vsync=0', 'racing.frame_limit=0',
         'display.width=1280', 'display.height=720', 'display.high_dpi=0', 'display.vsync=0']
# the scenes: `grid` = the settled start grid of twelve karts, the race frozen in the countdown (racing.profile_static): the tightest field, the same picture in every run; `pack` = the first 22 race seconds
# with the AI field racing (the field is still bunched), dumps at fixed RACE seconds (racing.profile_at) so that runs of different speed look at the same moment of the seeded race
# `crowd` = the review start 8 nodes before the first tribune (the camera looks at the stands, the field is parked, the kart stands: autoplay off, speed 0), the same picture in every run
SCENES = {'grid': ['racing.profile_static=1'], 'pack': ['racing.profile_at=10,14,18,22'], 'crowd': ['racing.autoplay=0', 'racing.review_speed=0', 'racing.cap_plan=0:high']}
KEYS = ['rmtp_DrawCalls', 'rmtp_ModelVertexCount', 'rmtp_ParticleVertexCount', 'rmtp_ParticleFx', 'rmtp_Model', 'rmtp_Factory', 'rmtp_GOInstances', 'rmtp_Components', 'rmtp_ComponentsAnim',
        'rmtp_LuaMem', 'rmtp_ScriptCount']
SUMMED = ['scriptc', 'modelc', 'RigUpdate', 'RigAnimate', 'particlefxc', 'guic', 'soundc', 'collisionobjectc', 'ModelRenderBatch', 'ParticleRenderBatch', 'FontRenderBatch', 'VulkanDrawElements', 'VulkanDraw',
          'DrawRenderList', 'RenderScript', 'UpdateRSI', 'Render', 'Sim', 'Step', 'Frame']
SCOPE = re.compile(r"INFO:PROFILER:(\s*)'([^']+)': time: ([\d.]+) ms self: ([\d.]+) ms\s+count: (\d+)")
PROP = re.compile(r"'(rmtp_\w+)': ([\d.]+)\s*$")


def parse(log):
    """One dict per PROFILE_FRAME: the summed time (ms) of the named scopes, the time of every script update, the counters."""
    frames = []
    for block in log.split('PROFILE_FRAME')[1:]:
        row = {'scopes': {}, 'scripts': {}, 'counters': {}}
        head = re.match(r'\s*(\d+) phase=(\w+) racers=(\d+) race_time=([\d.]+)', block)
        if head:
            row.update(n=int(head[1]), phase=head[2], racers=int(head[3]), race_time=float(head[4]))
        for line in block.splitlines():
            m = SCOPE.match(line)
            if m:
                name, ms = m[2], float(m[3])
                if name in SUMMED:
                    row['scopes'][name] = row['scopes'].get(name, 0.0) + ms
                elif name.startswith(('update@@', 'fixed_update@@')) and ms >= 0.02:
                    row['scripts'][name] = row['scripts'].get(name, 0.0) + ms
                continue
            p = PROP.search(line)
            if p and p[1] in KEYS and p[1] not in row['counters']:
                row['counters'][p[1]] = float(p[2])
        if row['scopes'] or row['counters']:
            frames.append(row)
    return frames


def foreign_load():
    """The machine's state at the start of a run: the load average and the busiest process that is not ours."""
    load = os.getloadavg()[0]
    out = subprocess.run(['ps', '-eo', 'pcpu,comm', '--sort=-pcpu'], capture_output=True, text=True).stdout.splitlines()[1:4]
    return {'load1': round(load, 2), 'top': [line.strip() for line in out]}


def run(args):
    out = Path(args.out)
    tracks = args.tracks.split(',') if args.tracks else TRACKS
    arms = args.arms.split(',') if args.arms else list(ARMS)
    results_file = out / 'lod-profile-results.json'
    results = json.loads(results_file.read_text()) if results_file.exists() and args.resume else []
    scene = args.scene
    done = {(r.get('scene', 'pack'), r['track'], r['arm'], r['rep']) for r in results if 'error' not in r}
    for track in tracks:
        for rep in range(1, args.reps + 1):                  # the arms alternate inside one repetition: a drift of the machine hits all arms alike
            for arm in arms:
                if arm == 'no_storm' and track != 'machine_reign':
                    continue                                 # the bolts exist on Thunderforge only
                if (scene, track, arm, rep) in done:
                    continue
                if not machine_state()['screen_ok']:
                    raise Blocked('screen locked')
                configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.track=' + track, 'racing.profile_dump=1', *COMMON, *BENCH, *SCENES[scene]]
                if args.full_race:
                    configs.append('racing.profile_full_race=1')
                if scene == 'crowd':
                    nodes = pick_nodes(track)
                    configs.append('racing.review_node=%d' % ((nodes['crowd_node'] - 8) % nodes['nodes']))
                configs = ['%s=%s' % kv for kv in dict(c.split('=', 1) for c in configs).items()]      # Defold takes the first occurrence: a scene overrides a default
                if ARMS[arm]:
                    configs.append('racing.quality_override=' + ','.join(ARMS[arm]))
                if arm == 'weather':
                    configs.append(WEATHER[track])
                row = dict(scene=scene, track=track, arm=arm, rep=rep, machine=foreign_load())
                folder = out / 'raw' / ('%s_%s_%s_r%d' % (scene, track, arm, rep))
                try:
                    with Engine(folder, configs=configs, size=(1280, 720)) as engine:
                        deadline = time.time() + (900 if args.full_race else 200)
                        while engine.alive() and time.time() < deadline:
                            time.sleep(.5)
                        log = engine.log()
                    row['frames'] = parse(log)
                    row['host'] = {k: host_facts(log)[k] for k in ('gpu', 'graphics_backend')}
                except Exception as error:  # noqa: BLE001
                    row['error'] = repr(error)
                results.append(row)
                print(scene, track, arm, rep, len(row.get('frames', [])), 'frames', row.get('error', ''), flush=True)
                write_json(results_file, results)


def median(values):
    return round(statistics.median(values), 3) if values else None


def summarise(results):
    table = {}
    for r in results:
        if 'error' in r:
            continue
        cell = table.setdefault((r.get('scene', 'pack'), r['track'], r['arm']), {'frames': [], 'runs': 0, 'load1': []})
        cell['frames'].extend(r.get('frames', []))
        cell['runs'] += 1
        cell['load1'].append(r['machine']['load1'])
    rows = []
    for (scene, track, arm), cell in sorted(table.items()):
        frames = cell['frames']
        row = {'scene': scene, 'track': track, 'arm': arm, 'runs': cell['runs'], 'frames': len(frames), 'load1': median(cell['load1'])}
        # the engine's counters alternate between two kinds of frame (the shadow and marks passes render every other frame: 178 against 329 draw calls on the same picture): the FULL frame is the maximum
        for key in KEYS:
            values = [f['counters'][key] for f in frames if key in f['counters']]
            row[key] = max(values) if values else None
            row[key + '_min'] = min(values) if values else None
        for name in SUMMED:
            row['ms_' + name] = median([f['scopes'][name] for f in frames if name in f['scopes']])
        spread = [f['scopes']['Step'] for f in frames if 'Step' in f['scopes']]
        row['Step_min_max'] = [round(min(spread), 3), round(max(spread), 3)] if spread else None
        rows.append(row)
    return rows


def report(args):
    results = json.loads((Path(args.out) / 'lod-profile-results.json').read_text())
    rows = summarise(results)
    base = {(r['scene'], r['track']): r for r in rows if r['arm'] == 'base'}
    cols = [('Step', 'ms_Step'), ('Sim', 'ms_Sim'), ('script', 'ms_scriptc'), ('model', 'ms_modelc'), ('rig', 'ms_RigUpdate'), ('part', 'ms_particlefxc'), ('draw', 'ms_DrawRenderList'),
            ('calls', 'rmtp_DrawCalls'), ('mverts', 'rmtp_ModelVertexCount'), ('pverts', 'rmtp_ParticleVertexCount'), ('fx', 'rmtp_ParticleFx'), ('GO', 'rmtp_GOInstances')]
    print('%-5s %-17s %-9s %3s %4s ' % ('scene', 'track', 'arm', 'run', 'frm') + ' '.join('%8s' % c[0] for c in cols))
    for r in rows:
        line = '%-5s %-17s %-9s %3d %4d ' % (r['scene'], r['track'], r['arm'], r['runs'], r['frames'])
        line += ' '.join('%8s' % ('-' if r.get(k) is None else ('%.2f' % r[k] if abs(r[k]) < 1000 else '%.0f' % r[k])) for _, k in cols)
        print(line)
    print('\nDelta against the base arm of the same track (negative = the group costs this much):')
    for r in rows:
        if r['arm'] == 'base' or (r['scene'], r['track']) not in base:
            continue
        b = base[(r['scene'], r['track'])]
        line = '%-5s %-17s %-9s          ' % (r['scene'], r['track'], r['arm'])
        line += ' '.join('%8s' % ('-' if r.get(k) is None or b.get(k) is None else '%+.2f' % (r[k] - b[k]) if abs(r[k]) < 1000 else '%+.0f' % (r[k] - b[k])) for _, k in cols)
        print(line)
    if args.json:
        Path(args.json).write_text(json.dumps(rows, indent=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('run')
    p.add_argument('--out', required=True)
    p.add_argument('--scene', choices=list(SCENES), default='grid')
    p.add_argument('--tracks')
    p.add_argument('--arms')
    p.add_argument('--reps', type=int, default=3)
    p.add_argument('--full-race', action='store_true')
    p.add_argument('--resume', action='store_true', help='keep the results of an earlier run in the same folder and take only what is missing')
    p = sub.add_parser('report')
    p.add_argument('--out', required=True)
    p.add_argument('--json')
    args = parser.parse_args()
    try:
        if args.command == 'run':
            ensure_private_netns([sys.executable, *sys.argv])
            run(args)
        else:
            report(args)
    except Blocked as blocked:
        print('BLOCKED:', blocked)
        sys.exit(2)


if __name__ == '__main__':
    main()
