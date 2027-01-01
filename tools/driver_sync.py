#!/usr/bin/env python3
"""Test scene for skinning and for driver, steering wheel and kart moving together (Sprint 6.5, package 6.5.13), in a project of its own outside the game.
What it found and what the numbers mean: docs/engineering/defold-1.14.2/skinning-and-sync.md

  python3 tools/driver_sync.py ~/dev/driver-sync               # copies the shipped drivers, karts, shaders and the game's own racer code, poses the reference meshes, then builds
  cd ~/dev/driver-sync && ./dmengine                            # twelve pairs on a fixed drive through game/core/racers/view.lua; ends with SYNC ALL PASS, exit code 1 after a fault
  ./dmengine --config=sync.mode=cost                            # a picture with skinning on the GPU, on the processor and instanced, in turns
  ./dmengine --config=sync.mode=skin --config=sync.pictures=F   # twelve drivers in four poses, drawn in four ways, as normals: F/log says which one stands still until F/next exists
  ./dmengine --config=sync.mode=drive --config=sync.pictures=F  # the same for twelve pairs in the states of the drive, from the front and from behind

Compare the pictures of the four ways: python3 tools/driver_sync.py --compare F. Needs the engine of `./tools/defold build`, Bob in .cache/defold and numpy; --compare also needs Pillow."""
import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

import driver_layers as base

ROOT = base.ROOT
sys.path.insert(0, str(ROOT / 'tools/validation'))
import driver_rig as rig_tool  # noqa: E402

POSES = (('steer_left', .999), ('react_surprise', .5), ('seated_defeat', .6), ('victory_jubilation', .5))
SHIPPED = {'Surface': 'mika_skinned', 'SurfaceFace': 'driver_face', 'Glass': 'driver_glass'}
NORMALS = '''#version 140
in mediump vec4 var_color;
in highp vec3 var_world;
in mediump vec3 var_world_normal;
out vec4 color;
void main() { color = vec4(normalize(var_world_normal) * .5 + .5, 1.0); }
'''
RENDER = '''function init(self)
    self.model=render.predicate({"model"});self.steam=render.predicate({"steam"});self.frustum=true;self.color=vmath.vector4(.16,.17,.22,1)
end
function update(self)
    local cam=camera.get_cameras()[1]
    render.set_depth_mask(true);render.clear({[graphics.BUFFER_TYPE_COLOR0_BIT]=self.color,[graphics.BUFFER_TYPE_DEPTH_BIT]=1})
    if not cam then return end
    render.set_viewport(0,0,render.get_window_width(),render.get_window_height())
    render.set_camera(cam,{use_frustum=self.frustum})
    render.enable_state(graphics.STATE_DEPTH_TEST);render.set_depth_func(graphics.COMPARE_FUNC_LEQUAL);render.enable_state(graphics.STATE_CULL_FACE);render.disable_state(graphics.STATE_BLEND)
    render.draw(self.model)
    render.set_depth_mask(false);render.enable_state(graphics.STATE_BLEND);render.set_blend_func(graphics.BLEND_FACTOR_ONE,graphics.BLEND_FACTOR_ONE_MINUS_SRC_ALPHA)
    render.draw(self.steam)
    render.disable_state(graphics.STATE_BLEND);render.set_depth_mask(true)
end
function on_message(self,id,data)
    if id==hash("frustum") then self.frustum=data.on elseif id==hash("background") then self.color=data.color end
end
'''
LOADER = '''-- Holds the scene in a proxy, so that it can stand still for a picture. Four times as many pictures a second while it checks, each still a sixtieth of a second long.
local folder=sys.get_config_string("sync.pictures","")
local speed=sys.get_config_string("sync.mode","check")=="check" and 4 or 1
local function normal() sys.set_update_frequency(60*speed);msg.post("#scene","set_time_step",{factor=speed,mode=0}) end
function init() msg.post("#scene","load") end
function update(self)
    if not self.still then return end
    local f=io.open(folder.."/next","r")
    if f then f:close();os.remove(folder.."/next");self.still=false;normal() end
end
function on_message(self,id,data)
    if id==hash("proxy_loaded") then msg.post("#scene","init");msg.post("#scene","enable");normal()
    elseif id==hash("fast") then sys.set_update_frequency(0);msg.post("#scene","set_time_step",{factor=1,mode=0})
    elseif id==hash("shot") and folder~="" then self.still=true;msg.post("#scene","set_time_step",{factor=0,mode=0}) end
end
'''
SCRIPT = '''local scene=require "scene"
function init(self) self.scene=scene.new() end
function update(self,dt) scene.update(self.scene,dt) end
function late_update() scene.late() end
'''


def as_normals(text):
    """The same material with the direction of the normals as the colour."""
    return '\n'.join(line for line in re.sub(r'fragment_program: "[^"]*"', 'fragment_program: "/way/normals.fp"', text).splitlines() if not line.startswith('fragment_constants') and '"shadow_map"' not in line) + '\n'


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def materials(to):
    """The shipped materials once more: as normals (n_), on the processor (cpu) and instanced (inst). What is shipped is not changed."""
    render = to / 'game/render'
    write(to / 'way/normals.fp', NORMALS)
    for name in ('mika_skinned', 'driver_face'):
        vp = (render / f'{name}.vp').read_text()
        for old, new in (('    highp mat4 mtx_worldview;\n', '    highp mat4 mtx_view;\n'), ('    highp mat4 mtx_world;\n', ''), ('    mediump vec4 animation_data;\n', ''),
                         ('out mediump vec4 var_color;\n', 'in highp mat4 mtx_world;\nin highp vec4 animation_data;\nout mediump vec4 var_color;\n'), ('(mtx_worldview *', '(mtx_view * mtx_world *')):
            assert vp.count(old) == 1, (name, old)
            vp = vp.replace(old, new)
        write(to / f'way/{name}_inst.vp', vp)
    for name in SHIPPED.values():
        text = (render / f'{name}.material').read_text().replace('tags: "steam"', 'tags: "model"')
        for way in ('gpu', 'cpu', 'inst'):
            own = text
            if way == 'cpu':
                own = own.replace('VERTEX_SPACE_LOCAL', 'VERTEX_SPACE_WORLD')
                own = re.sub(r'vertex_program: "[^"]*"', 'vertex_program: "/game/render/riff_stylized.vp"', own)
                own = '\n'.join(line for line in own.splitlines() if '"morph_targets"' not in line) + '\n'
            elif way == 'inst':
                own = re.sub(r'vertex_program: "/game/render/(\w+)\.vp"', r'vertex_program: "/way/\1_inst.vp"', own)
                own = own.replace('"mtx_worldview" type: CONSTANT_TYPE_WORLDVIEW', '"mtx_view" type: CONSTANT_TYPE_VIEW')
                own = '\n'.join(line for line in own.splitlines() if not line.startswith('vertex_constants { name: "mtx_world"')) + '\n'
            write(to / f'way/{name}_{way}.material', own)
            write(to / f'way/n_{name}_{way}.material', as_normals(own))
    write(to / 'way/n_still.material', as_normals((render / 'mika.material').read_text()))


def posed(rig, clips, clip, cursor):
    """Positions and normals of every mesh in this pose, worked out from the files alone: first the shapes of the face, then the bones."""
    g, source = rig.source, rig_tool.Source(clips / f'{clip}.glb')
    pose, time = rig.clip(clips / f'{clip}.glb')
    at = np.array([cursor * time[-1]])
    world = rig.world(rig_tool.resample(pose, time, at))
    inverse = g.read(g.doc['skins'][0]['inverseBindMatrices']).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1)
    bones = np.stack([world[b][0] for b in rig.bones]) @ inverse
    weights = {}
    animation = source.doc['animations'][0]
    for c in animation['channels']:
        if c['target']['path'] == 'weights':
            s = animation['samplers'][c['sampler']]
            keys = source.read(s['input'])[:, 0].astype(float)
            values = source.read(s['output']).astype(float).reshape(len(keys), -1)
            weights[source.names[c['target']['node']]] = np.array([np.interp(at[0], keys, values[:, i]) for i in range(values.shape[1])])
    out = []
    for node in g.doc['nodes']:
        if 'mesh' not in node:
            continue
        for p in g.doc['meshes'][node['mesh']]['primitives']:
            a = p['attributes']
            v, n = g.read(a['POSITION']).astype(float), g.read(a['NORMAL']).astype(float)
            w = weights.get(node.get('name'))
            if p.get('targets') and w is not None:
                for share, t in zip(w, p['targets']):
                    if share:
                        v = v + share * g.read(t['POSITION'])
                        n = n + share * g.read(t['NORMAL'])
                n /= np.linalg.norm(n, axis=1, keepdims=True)
            skin = np.einsum('vi,vijk->vjk', g.read(a['WEIGHTS_0']).astype(float), bones[g.read(a['JOINTS_0']).astype(int)])
            v = np.einsum('vjk,vk->vj', skin[:, :3], np.c_[v, np.ones(len(v))])
            n = np.einsum('vjk,vk->vj', skin[:, :3, :3], n)
            out.append((v, n / np.linalg.norm(n, axis=1, keepdims=True), g.read(p['indices']).ravel().astype(np.uint32)))
    return out


def glb(path, parts):
    """A plain mesh without bones: one position and one normal per corner, all parts in one."""
    start, v, n, index = 0, [], [], []
    for position, normal, corners in parts:
        v.append(position)
        n.append(normal)
        index.append(corners + start)
        start += len(position)
    v, n, index = np.concatenate(v).astype('<f4'), np.concatenate(n).astype('<f4'), np.concatenate(index).astype('<u4')
    color = np.ones((len(v), 4), '<f4')
    data, views, accessors = b'', [], []
    for array, kind, target in ((v, 'VEC3', 34962), (n, 'VEC3', 34962), (color, 'VEC4', 34962), (index, 'SCALAR', 34963)):
        views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': array.nbytes, 'target': target})
        accessors.append({'bufferView': len(views) - 1, 'componentType': 5125 if kind == 'SCALAR' else 5126, 'count': len(array), 'type': kind})
        data += array.tobytes()
    accessors[0].update(min=v.min(0).tolist(), max=v.max(0).tolist())
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': 'still'}], 'buffers': [{'byteLength': len(data)}], 'bufferViews': views, 'accessors': accessors,
           'materials': [{'name': 'Surface'}], 'meshes': [{'name': 'still', 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2}, 'indices': 3, 'material': 0}]}]}
    text = json.dumps(doc).encode()
    text += b' ' * (-len(text) % 4)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(data)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(data), b'BIN\0') + data)


def spawnable(to, name, model):
    """A model with its game object and factory; returns the component line for the scene."""
    write(to / f'way/{name}.model', model)
    write(to / f'way/{name}.go', f'components {{ id: "model" component: "/way/{name}.model" }}\n')
    write(to / f'way/{name}.factory', f'prototype: "/way/{name}.go"\n')
    return f'components {{ id: "{name}" component: "/way/{name}.factory" }}\n'


def make(to):
    racers = json.loads((ROOT / 'game/content/racers.json').read_text())
    contract = json.loads(rig_tool.CONTRACT.read_text())
    lua = [str(p.relative_to(ROOT)) for folder in ('game/core', 'game/content', 'game/render', 'game/ui') for p in (ROOT / folder).rglob('*.lua')]
    base.copy(to, *lua, 'assets/processed/drivers', 'game/content/drivers', 'game/ui/showcase/title_stage.glsl',
              *(str(p.relative_to(ROOT)) for p in (ROOT / 'game/render').iterdir() if p.suffix in ('.vp', '.fp', '.glsl', '.material')))
    materials(to)
    write(to / 'empty.go', '')
    write(to / 'empty.factory', 'prototype: "/empty.go"\n')
    parts, rims = '', []
    for name, entry in contract['drivers'].items():
        kart, slug = entry['kart'], base.slug(name)
        base.copy(to, *(str(p.relative_to(ROOT)) for p in (ROOT / 'assets/processed/karts').glob(f'{base.slug(kart)}*')), *(str(p.relative_to(ROOT)) for p in (ROOT / 'game/content/wheels').glob(f'{base.slug(kart)}*')))
        parts += f'components {{ id: "drivers_{name}" component: "/game/content/drivers/{slug}.factory" }}\ncomponents {{ id: "karts_{kart}" component: "/empty.factory" }}\n'
        assert racers['karts'][kart]['factory'] == f'#karts_{kart}'
        for part in ('body', 'wheel_fr', 'wheel_fl', 'wheel_rr', 'wheel_rl'):
            parts += f'components {{ id: "wheels_{kart}_{part}" component: "/game/content/wheels/{base.slug(kart)}-{part.replace("_", "-")}.factory" }}\n'
        mesh, clips, kart_mesh, _ = rig_tool.paths(name, kart)
        rig, line = rig_tool.Rig(mesh), rig_tool.rim(rig_tool.Rig(kart_mesh))
        leave = ','.join(f'{c}="{side}"' for c, side in entry['hands_leave_the_wheel'].items())
        rims.append(f'{name}={{rim={{{",".join("{%.5f,%.5f,%.5f}" % tuple(p) for p in line)}}},leave={{{leave}}}}}')
        shipped = (ROOT / f'game/content/drivers/{slug}.model').read_text()
        # the racing clips plus the standing one of POSES, which only the podium carries in the game
        write(to / f'way/{slug}.animationset', (ROOT / f'game/content/drivers/{slug}.animationset').read_text() + ''.join(
            f'animations {{ animation: "/{(clips / (clip + ".glb")).relative_to(ROOT)}" }}\n' for clip, _ in POSES if f'/{clip}.glb"' not in (ROOT / f'game/content/drivers/{slug}.animationset').read_text()))
        shipped = shipped.replace(f'"/game/content/drivers/{slug}.animationset"', f'"/way/{slug}.animationset"')
        assert f'"/way/{slug}.animationset"' in shipped, slug
        for way in ('gpu', 'cpu', 'inst'):
            for look in ('', 'n_'):
                parts += spawnable(to, f'{look}{way}_{name}', re.sub(r'"/game/render/(\w+)\.material"', lambda m: f'"/way/{look}{m[1]}_{way}.material"', shipped))
        for i, (clip, cursor) in enumerate(POSES, 1):
            glb(to / f'way/still{i}_{name}.glb', posed(rig, clips, clip, cursor))
            parts += spawnable(to, f'still{i}_{name}', f'mesh: "/way/still{i}_{name}.glb"\nmaterials {{ name: "Surface" material: "/way/n_still.material" }}\n')
    write(to / 'facts.lua', 'return {poses={' + ','.join(f'{{"{c}",{t}}}' for c, t in POSES) + '},drivers={' + ',\n'.join(rims) + '}}\n')
    shutil.copy(Path(__file__).with_name('driver_sync_scene.lua'), to / 'scene.lua')
    write(to / 'scene.script', SCRIPT)
    write(to / 'scene.go', 'components { id: "script" component: "/scene.script" }\n' + parts)
    write(to / 'scene.collection', 'name: "scene"\ninstances { id: "main" prototype: "/scene.go" }\n' + base.CAMERA.replace('near_z: 0.1', 'near_z: 0.2').replace('far_z: 100.0', 'far_z: 200.0'))
    write(to / 'loader.script', LOADER)
    write(to / 'loader.go', 'components { id: "script" component: "/loader.script" }\nembedded_components { id: "scene" type: "collectionproxy" data: "collection: \\"/scene.collection\\"\\n" }\n')
    write(to / 'main.collection', 'name: "main"\ninstances { id: "loader" prototype: "/loader.go" }\n')
    write(to / 'input/game.input_binding', '')
    write(to / 'sync.render_script', RENDER)
    write(to / 'sync.render', 'script: "/sync.render_script"\n')
    project = base.PROJECT.replace('title = DriverLayers', 'title = DriverSync').replace('main_collection = /main.collectionc', 'main_collection = /main.collectionc\nrender = /sync.renderc')
    write(to / 'game.project', project.replace('[model]\nmax_count = 96', '[model]\nmax_count = 256').replace('[factory]\nmax_count = 64', '[factory]\nmax_count = 256'))
    shutil.copy(base.ENGINE, to / 'dmengine')


AROUND = [(y, x) for y in (-1, 0, 1) for x in (-1, 0, 1)]


def largest(mask):
    """The number of pixels in the largest patch that hangs together."""
    left, most = set(zip(*np.nonzero(mask))), 0
    while left:
        todo, size = [left.pop()], 1
        while todo:
            y, x = todo.pop()
            for near in [(y + dy, x + dx) for dy, dx in AROUND]:
                if near in left:
                    left.remove(near)
                    todo.append(near)
                    size += 1
        most = max(most, size)
    return most


def compare(folder):
    """The ways of drawing against the shipped one: outline and direction of the normals. Every picture is the same view of the same twelve drivers."""
    from PIL import Image
    fault = False
    read = lambda name: np.asarray(Image.open(folder / f'{name}.png').convert('RGB')).astype(float)
    for i, (clip, _) in enumerate(POSES, 1):
        for one, other, what in ((f'gpu{i}', f'still{i}', 'posed from the files, with the shapes of the face'), (f'gpu{i}', f'inst{i}', 'instanced'), (f'plain{i}', f'cpu{i}', 'on the processor, both without shapes'),
                                 (f'gpu{i}', f'plain{i}', 'control: without shapes')):
            a, b = read(one), read(other)
            inside = [x.max(-1) > 40 for x in (a, b)]
            n = [x / 127.5 - 1 for x in (a, b)]
            n = [x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-6) for x in n]
            angle = lambda x, y: np.degrees(np.arccos(np.clip((x * y).sum(-1), -1, 1)))
            both = inside[0] & inside[1]
            turn = angle(*n)
            # Two ways of working out the same corner differ in the last bits. Where two faces lie in one plane or meet at an edge, single pixels then go to the other face.
            # A wrong bone, a wrong normal or a missing shape turns a whole patch. So: pixels whose normal the other picture does not show right beside them either (both
            # directions), and how many of them hang together.
            lost = [np.min([np.where(np.roll(inside[1 - k], s, (0, 1)), angle(n[k], np.roll(n[1 - k], s, (0, 1))), 180) for s in AROUND], axis=0) for k in (0, 1)]
            outline, single = 100 * (inside[0] ^ inside[1]).sum() / inside[0].sum(), 100 * (turn[both] > 5).mean()
            patch = largest((lost[0] > 5) & inside[0] | (lost[1] > 5) & inside[1])
            good = (outline < .1 and single < .5 and patch < 40) if 'control' not in what else patch > 100
            fault |= not good
            print(f'{"PASS" if good else "FAIL"}  {clip:20}{what:52}outline {outline:.3f} %  normals off by more than 5 deg: {single:.3f} % of the pixels, largest patch {patch} pixels  median {np.median(turn[both]):.2f} deg  pixels {inside[0].sum()}')
    return fault


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--compare':
        sys.exit(compare(Path(sys.argv[2]).expanduser()))
    if len(sys.argv) != 2 or sys.argv[1].startswith('-'):
        sys.exit(__doc__)
    folder = base.empty(sys.argv[1])
    make(folder)
    sys.exit(base.build(folder))
