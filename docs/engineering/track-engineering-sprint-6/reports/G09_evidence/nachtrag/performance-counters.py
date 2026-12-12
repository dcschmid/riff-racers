#!/usr/bin/env python3
"""G09: the engine's own draw-call and vertex counters per track, with and without the crowd class, on a private display with software Vulkan (counts are made on the CPU;
the times of these runs mean nothing). Reuses the scenes and the log parser of tools/vfx_lod_profile.py. Start inside `unshare -rn`."""
import json, os, subprocess, sys, time
from pathlib import Path
ROOT = Path('~/dev/github/riff-racers'); S = Path('/tmp/claude-1000/s/990409388943/scratchpad')
os.chdir(ROOT); sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Engine
from vfx_baseline import COMMON, TRACKS, pick_nodes
from vfx_lod_profile import BENCH, SCENES, parse
os.environ.pop('WAYLAND_DISPLAY', None)
x = subprocess.Popen(['Xvfb', ':152', '-screen', '0', '1280x720x24'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(20):
    if subprocess.run(['xdpyinfo', '-display', ':152'], capture_output=True).returncode == 0: break
    time.sleep(.5)
home = S / 'g09-home'
env = {'DISPLAY': ':152', 'VK_DRIVER_FILES': '/usr/share/vulkan/icd.d/lvp_icd.x86_64.json', 'HOME': str(home), 'XDG_CONFIG_HOME': str(home / '.config'),
       'XDG_DATA_HOME': str(home / '.local/share'), 'XDG_CACHE_HOME': str(home / '.cache')}
out, results = S / sys.argv[1], []
try:
    for track in TRACKS:
        for scene in ('grid', 'crowd'):
            for arm in ('perf',):
                configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.track=' + track, 'racing.profile_dump=1', *COMMON, *BENCH, *SCENES[scene]]
                if scene == 'crowd':
                    n = pick_nodes(track); configs.append('racing.review_node=%d' % ((n['crowd_node'] - 8) % n['nodes']))
                configs = ['%s=%s' % kv for kv in dict(c.split('=', 1) for c in configs).items()]
                configs = [c for c in configs if not c.startswith('racing.graphics_quality')] + ['racing.graphics_quality=PERFORMANCE']
                row = dict(scene=scene, track=track, arm=arm)
                try:
                    with Engine(out / f'{scene}_{track}_{arm}', configs=configs, size=(1280, 720), display='current', env=env) as engine:
                        deadline = time.time() + 300
                        while engine.alive() and time.time() < deadline: time.sleep(.5)
                        log = engine.log()
                    frames = parse(log)
                    row['dumps'] = [[f.get('phase'), f.get('race_time'), f['counters'].get('rmtp_DrawCalls'), f['counters'].get('rmtp_ModelVertexCount')] for f in frames]
                    row['GOInstances'] = max((f['counters'].get('rmtp_GOInstances', 0) for f in frames), default=None)
                except Exception as error:
                    row['error'] = repr(error)
                results.append(row); print(json.dumps(row), flush=True)
                (S / (sys.argv[1] + '.json')).write_text(json.dumps(results, indent=1))
finally:
    x.terminate()
