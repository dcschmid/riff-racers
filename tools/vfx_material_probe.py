#!/usr/bin/env python3
"""Sprint 3 / AP-04: A/B probe of the particle materials against the pinned Defold 1.14.1 engine.

An isolated probe project (tools/vfx_material_probe/project, its own game.project: the game's game.project is never read for writing or overridden)
is staged together with the files the game actually ships for its particles (game/render/fx*.{material,vp,fp}, atmosphere.glsl, game/content/fx/fx.atlas
and its sprites), built with the pinned bob.jar and run with the game's own debug engine on the Vulkan adapter in a private nested Xwayland.
Twelve deterministic one-particle emitters are laid out as tiles; the render script replicates the particle part of game/render/world_pass.lua.

  tools/vfx_material_probe.py build --work DIR                 stage + bob build
  tools/vfx_material_probe.py run   --work DIR [--only ...]    the eight engine runs, screenshots, tile pixels, profiler counters

Output: DIR/results.json (tile pixels per run, vertex-size counters, warnings) and DIR/shots/*.png. Exit code 2 = BLOCKED.
"""
import argparse
import json
import math
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, sha256_file, write_json  # noqa: E402
from dev_lib.capture_studio import screenshot  # noqa: E402

PROBE = ROOT / 'tools/vfx_material_probe/project'
BOB = ROOT / '.cache/defold/bob.jar'
SHIPPED = ['game/render/desktop.appmanifest', 'game/render/fx.material', 'game/render/fx_smoke.material', 'game/render/fx.vp', 'game/render/fx.fp', 'game/render/atmosphere.glsl', 'game/content/fx/fx.atlas',
           *['assets/processed/fx/%s.png' % n for n in ('glow', 'ember', 'flame', 'smoke_a', 'smoke_b', 'spark', 'rain', 'snow')]]
COLOR = (0.6, 0.3, 0.9)          # particle colour and alpha of every tile (EMITTER_KEY_PARTICLE_RED...)
ALPHA = 0.5
SIZE = 1.2
DEPTH = -8.0
# id, group, material, emitter blend, x, y, z of the emitter, tint (set_constant), occluder
TILES = [
    ('t01', 'fx', 'plain', 'ADD', -4.5, 3.3, DEPTH, None, False),
    ('t02', 'fx', 'plain', 'ALPHA', -1.5, 3.3, DEPTH, None, False),
    ('t03', 'misc', 'smoke', 'ALPHA', 1.5, 3.3, DEPTH, None, False),
    ('t04', 'misc', 'smoke', 'ADD', 4.5, 3.3, DEPTH, None, False),
    ('t05', 'misc', 'builtin', 'ALPHA', -4.5, 1.1, DEPTH, None, False),
    ('t06', 'misc', 'builtin', 'ADD', -1.5, 1.1, DEPTH, None, False),
    ('t07', 'compact', 'compact', 'ADD', 1.5, 1.1, DEPTH, None, False),
    ('t08', 'compact', 'compact', 'ALPHA', 4.5, 1.1, DEPTH, None, False),
    ('t09', 'misc', 'plain', 'ALPHA', -4.5, -1.1, DEPTH, (1, 1, 1, .5), False),
    ('t10', 'misc', 'builtin', 'ALPHA', -1.5, -1.1, DEPTH, (1, 1, 1, .5), False),
    ('t11', 'misc', 'plain', 'ADD', 1.5, -1.1, DEPTH - .6, None, True),         # behind the occluder at z = DEPTH
    ('t12', 'misc', 'plain', 'ADD', 4.5, -1.1, DEPTH + .6, None, True),         # in front of it
    ('t13', 'shipped', 'shipped', 'ADD', -4.5, -3.3, DEPTH, None, False),       # game/render/fx.material as it ships now
    ('t14', 'shipped', 'shipped', 'ALPHA', -1.5, -3.3, DEPTH, None, False),
    ('t15', 'misc', 'pm', 'ALPHA', 1.5, -3.3, DEPTH, None, False),              # prepared fix: tint premultiplied (probe_fx_pm.fp)
    ('t16', 'misc', 'pm', 'ALPHA', 4.5, -3.3, DEPTH, (1, 1, 1, .5), False),
]
MATERIAL = {'plain': '/probe_fx_plain.material', 'compact': '/probe_fx_compact.material', 'shipped': '/game/render/fx.material', 'smoke': '/game/render/fx_smoke.material',
            'builtin': '/probe_builtin.material', 'pm': '/probe_fx_pm.material'}
RUNS = [  # name, background, swap blend functions, which tiles play, profiler dump
    dict(name='bg0', bg='0,0,0', swap=0, only='all'),
    dict(name='bg50', bg='0.5,0.5,0.5', swap=0, only='all'),
    dict(name='bg90', bg='0.9,0.9,0.9', swap=0, only='all'),
    dict(name='bg0_swap', bg='0,0,0', swap=1, only='all'),
    dict(name='bg50_swap', bg='0.5,0.5,0.5', swap=1, only='all'),
    dict(name='bg90_swap', bg='0.9,0.9,0.9', swap=1, only='all'),
    dict(name='size_fx', bg='0.5,0.5,0.5', swap=0, only='fx', dump=1),
    dict(name='size_compact', bg='0.5,0.5,0.5', swap=0, only='compact', dump=1),
    dict(name='size_shipped', bg='0.5,0.5,0.5', swap=0, only='shipped', dump=1),
]


def emitter_text(material, blend):
    pt = lambda key, value, spread=0: '  properties { key: %s points { x: 0.0 y: %s t_x: 1.0 t_y: 0.0 } spread: %s }\n' % (key, value, spread)
    return ('emitters {\n  id: "e"\n  mode: PLAY_MODE_LOOP\n  duration: 1.0\n  space: EMISSION_SPACE_WORLD\n  position { x: 0.0 y: 0.0 z: 0.0 }\n'
            '  rotation { x: 0.0 y: 0.0 z: 0.0 w: 1.0 }\n  tile_source: "/game/content/fx/fx.atlas"\n  animation: "glow"\n  material: "%s"\n'
            '  blend_mode: BLEND_MODE_%s\n  particle_orientation: PARTICLE_ORIENTATION_DEFAULT\n  inherit_velocity: 0.0\n  max_particle_count: 1\n'
            '  type: EMITTER_TYPE_SPHERE\n  start_delay: 0.0\n' % (material, blend)
            + pt('EMITTER_KEY_SPAWN_RATE', 1.0) + pt('EMITTER_KEY_SIZE_X', .01) + pt('EMITTER_KEY_SIZE_Y', .01) + pt('EMITTER_KEY_SIZE_Z', .01)
            + pt('EMITTER_KEY_PARTICLE_LIFE_TIME', 600.0) + pt('EMITTER_KEY_PARTICLE_SPEED', 0.0) + pt('EMITTER_KEY_PARTICLE_SIZE', SIZE)
            + pt('EMITTER_KEY_PARTICLE_RED', COLOR[0]) + pt('EMITTER_KEY_PARTICLE_GREEN', COLOR[1]) + pt('EMITTER_KEY_PARTICLE_BLUE', COLOR[2])
            + pt('EMITTER_KEY_PARTICLE_ALPHA', ALPHA)
            + ''.join('  particle_properties { key: PARTICLE_KEY_%s points { x: 0.0 y: 1.0 t_x: 1.0 t_y: 0.0 } points { x: 1.0 y: 1.0 t_x: 1.0 t_y: 0.0 } }\n' % key
                      for key in ('RED', 'GREEN', 'BLUE', 'SCALE', 'ALPHA')) + '}\n')       # unit curves, exactly like the game's own emitters


def occluder_buffer():
    """A 2.4 x 2.4 square facing +z as a Defold mesh buffer (the same JSON format as game/content/fx/weather/wx_marks.buffer): no external art."""
    quad = [(-1.2, -1.2), (1.2, -1.2), (1.2, 1.2), (-1.2, -1.2), (1.2, 1.2), (-1.2, 1.2)]
    data = [v for x, y in quad for v in (x, y, 0.0)]
    return json.dumps([{'name': 'position', 'type': 'float32', 'count': 3, 'data': data}])


def lua_script():
    tiles = ','.join('{"%s","%s",%s}' % (t[0], t[1], 'true' if t[7] else 'false') for t in TILES)
    return f'''-- generated by tools/vfx_material_probe.py
local TILES={{{tiles}}}
local TINT={{t09=true,t10=true,t16=true}}
local function cfg(key,default) return sys.get_config_string("probe."..key,default) end
function init(self)
    self.t,self.stage=0,0
    self.only=cfg("only","all");self.dump=cfg("dump","0")=="1";self.hold=tonumber(cfg("hold","3"))
    for _,t in ipairs(TILES) do
        if self.only=="all" or self.only==t[2] then particlefx.play("/"..t[1].."#fx") end
    end
end
function update(self,dt)
    self.t=self.t+dt
    if self.stage==0 and self.t>.2 then
        self.stage=1
        for _,t in ipairs(TILES) do
            if TINT[t[1]] and (self.only=="all" or self.only==t[2]) then particlefx.set_constant("/"..t[1].."#fx","e","tint",vmath.vector4(1,1,1,.5)) end
        end
    end
    if self.stage==1 and self.t>self.hold then self.stage=2;print("PROBE_READY "..self.t) end
    if self.stage==2 and self.dump and self.t>self.hold+.5 then self.stage=3;profiler.enable(true) end
    if self.stage==3 and self.t>self.hold+1.5 then self.stage=4;print("PROBE_DUMP");profiler.dump_frame() end
    if self.stage>=2 and self.t>self.hold+(self.dump and 3.5 or 1.2) then sys.exit(0) end
end
'''


def collection():
    parts = ['name: "main"\n', 'embedded_instances {\n  id: "main"\n  data: "components {\\n  id: \\"script\\"\\n  component: \\"/probe.script\\"\\n}\\n"\n}\n']
    for tid, _g, mat, blend, x, y, z, tint, occ in TILES:
        parts.append('embedded_instances {\n  id: "%s"\n  data: "components {\\n  id: \\"fx\\"\\n  component: \\"/probe/%s.particlefx\\"\\n}\\n"\n  position { x: %s y: %s z: %s }\n}\n' % (tid, tid, x, y, z))
        if occ:
            parts.append('embedded_instances {\n  id: "%s_occ"\n  data: "components {\\n  id: \\"m\\"\\n  component: \\"/occluder.mesh\\"\\n}\\n"\n  position { x: %s y: %s z: %s }\n}\n' % (tid, x, y, DEPTH))
    return ''.join(parts)


def stage(work):
    project = Path(work).resolve() / 'project'
    shutil.rmtree(project, ignore_errors=True)
    shutil.copytree(PROBE, project)
    for rel in SHIPPED:                       # exactly the files the game ships
        target = project / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, target)
    # variants derived from the shipped fx.material: "plain" = without the colour attribute, "compact" = with the attribute Defold 1.14.1 gives its built-in
    # particle material, "pm" = plain with the tint premultiplied in the fragment program (prepared fix, not shipped)
    builtin = subprocess.run(['unzip', '-p', str(BOB), 'builtins/materials/particlefx.material'], capture_output=True, text=True, check=True).stdout
    attr = builtin[builtin.index('attributes {'):]
    fx = (ROOT / 'game/render/fx.material').read_text()
    plain = fx.split('attributes {')[0].rstrip('\n') + '\n'
    rename = lambda text, name: text.replace('name: "fx"', 'name: "%s"' % name, 1)
    (project / 'probe_fx_plain.material').write_text(rename(plain, 'fx_plain'))
    (project / 'probe_fx_compact.material').write_text(rename(plain, 'fx_compact').rstrip('\n') + '\n' + attr)
    fragment = (ROOT / 'game/render/fx.fp').read_text()
    old_line = 'vec4 c = texture(texture_sampler, var_texcoord0.xy) * var_color * tint;'
    if old_line not in fragment:
        raise Blocked('game/render/fx.fp changed: the prepared tint fix needs to be re-derived')
    (project / 'probe_fx_pm.fp').write_text(fragment.replace(old_line, 'vec4 c = texture(texture_sampler, var_texcoord0.xy) * var_color * vec4(tint.rgb * tint.a, tint.a);'))
    (project / 'probe_fx_pm.material').write_text(rename(plain, 'fx_pm').replace('"/game/render/fx.fp"', '"/probe_fx_pm.fp"'))
    (project / 'probe').mkdir()
    for tid, _g, mat, blend, *_rest in TILES:
        (project / 'probe' / (tid + '.particlefx')).write_text(emitter_text(MATERIAL[mat], blend))
    (project / 'occluder.buffer').write_text(occluder_buffer())
    (project / 'occluder.mesh').write_text('material: "/probe_occluder.material"\nvertices: "/occluder.buffer"\nprimitive_type: PRIMITIVE_TRIANGLES\nposition_stream: "position"\n')
    (project / 'probe.script').write_text(lua_script())
    (project / 'probe.collection').write_text(collection())
    return project


def build(work):
    project = stage(work)
    log = Path(work).resolve() / 'bob.log'
    result = subprocess.run(['java', '-jar', str(BOB), '--root', str(project), '--platform', 'x86_64-linux', '--variant', 'debug', '--archive', '--output', 'build/default', 'build'],
                            cwd=project, capture_output=True, text=True)
    log.write_text(result.stdout + result.stderr)
    if result.returncode:
        raise Blocked('bob failed (see %s):\n%s' % (log, (result.stdout + result.stderr)[-1800:]))
    return project / 'build/default/game.projectc'


def tile_pixels(png):
    from PIL import Image
    image = Image.open(png).convert('RGB')
    width, height = image.size
    out = {}
    half_h, half_w = abs(DEPTH) * math.tan(math.radians(30)), abs(DEPTH) * math.tan(math.radians(30)) * width / height
    for tid, _g, _m, _b, x, y, z, _t, occ in TILES:
        px = int(round(width / 2 + x / half_w * width / 2))
        py = int(round(height / 2 - y / half_h * height / 2))
        patch = [image.getpixel((px + dx, py + dy)) for dx in range(-4, 5) for dy in range(-4, 5)]
        out[tid] = [round(sum(p[i] for p in patch) / len(patch), 1) for i in range(3)]
    out['bg_probe'] = list(image.getpixel((12, 12)))
    return out


PROP = re.compile(r"'(rmtp_\w+)': ([\d.]+)\s*$")


def run(args):
    work = Path(args.work).resolve()
    projectc = build(work) if not (work / 'project/build/default/game.projectc').exists() or args.rebuild else work / 'project/build/default/game.projectc'
    results = dict(engine=str(sha256_file(ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'))[:16], runs={}, tiles=[list(map(str, t[:9])) for t in TILES])
    (work / 'shots').mkdir(exist_ok=True)
    suffix = '' if args.backend == 'vulkan' else '_' + args.backend
    for spec in RUNS:
        if args.only and spec['name'] not in args.only.split(','):
            continue
        configs = ['probe.bg=' + spec['bg'], 'probe.swap=%d' % spec['swap'], 'probe.only=' + spec['only'], 'probe.dump=%d' % spec.get('dump', 0), 'display.width=1280', 'display.height=720']
        folder = work / 'runs' / (spec['name'] + suffix)
        row = dict(spec=spec)
        with Engine(folder, configs=configs, size=(1280, 720), project=projectc, backend=args.backend) as engine:
            engine.wait_for(r'PROBE_READY', 60, 'probe ready')
            time.sleep(.4)
            png = work / 'shots' / (spec['name'] + suffix + '.png')
            row['screenshot'] = screenshot(engine, png, (1280, 720))
            deadline = time.time() + 30
            while engine.alive() and time.time() < deadline:
                time.sleep(.2)
            log = engine.log()
        row['engine_exit'] = 'clean' if 'PROBE_READY' in log else 'unknown'
        row['host'] = {k: host_facts(log)[k] for k in ('gpu', 'graphics_backend', 'engine_version')}
        row['warnings'] = [l for l in log.splitlines() if re.match(r'(WARNING|ERROR):', l) and 'SOCKET: Unknown result code 19' not in l]
        if row['screenshot']:
            row['pixels'] = tile_pixels(png)
        if spec.get('dump'):
            counters = {}
            for line in log.split('PROBE_DUMP', 1)[-1].splitlines():
                m = PROP.search(line)
                if m and m[1] not in counters:
                    counters[m[1]] = float(m[2])
            row['counters'] = {k: counters.get(k) for k in ('rmtp_ParticleVertexSize', 'rmtp_ParticleVertexSizeGPU', 'rmtp_ParticleVertexCount', 'rmtp_ParticleFx', 'rmtp_DrawCalls')}
        results['runs'][spec['name']] = row
        print(spec['name'], 'warnings', len(row['warnings']), row.get('counters', ''), flush=True)
        write_json(work / ('results%s.json' % suffix), results)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('build', 'run'):
        p = sub.add_parser(name)
        p.add_argument('--work', required=True)
        if name == 'run':
            p.add_argument('--only')
            p.add_argument('--rebuild', action='store_true')
            p.add_argument('--backend', choices=['vulkan', 'opengl'], default='vulkan')
    args = parser.parse_args()
    try:
        if args.command == 'run':
            ensure_private_netns([sys.executable, *sys.argv])
            run(args)
        else:
            print(build(args.work))
    except Blocked as blocked:
        print('BLOCKED:', blocked)
        sys.exit(2)


if __name__ == '__main__':
    main()
