#!/usr/bin/env python3
"""Test scene for the animation layers of the drivers (Sprint 6.5, package 6.5.12), in a project of its own outside the game.
Interface, rules and results: docs/engineering/defold-1.14.2/animation-layers.md

  python3 tools/driver_layers.py ~/dev/driver-layers          # copies the shipped drivers, karts and the game's own animation code, then builds
  cd ~/dev/driver-layers && ./dmengine                         # all checks twice (the scene is unloaded in between), about a minute; ends with LAYERS ALL PASS, exit code 1 after a fault
  ./dmengine --config=layers.mode=demo --config=layers.driver=leo_cruz     # to look at: one driver, one gesture after another, about 12 s, again and again

More switches: --config=layers.only=drivers,ways,independent,overlap,pause,missing,coming,random,cost (a selection), --graphics-adapter=vulkan|opengl, --config=layers.view=front|hero|side|close, --config=layers.pictures=FOLDER (demo: stands still every 0.1 s, prints SHOT and waits
until the file FOLDER/next exists, then deletes it). Needs the engine of `./tools/defold build` and Bob in .cache/defold."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'
CODE = ('game/core/racers/animation_layers.lua', 'game/core/racers/driver_motion.lua', 'game/core/racers/definitions.lua', 'game/content/racers.lua')
MATERIALS = ('mika_skinned.material', 'driver_face.material', 'driver_glass.material', 'lowpoly.material')

LOADER = '''-- Holds the scene like the game holds a race: in a collection proxy, loaded twice. The Lua modules and the layer handles stay in between.
local function shot(self) return self.folder~="" and io.open(self.folder.."/next","r") end
local SPEED=sys.get_config_string("layers.mode","check")=="demo" and 1 or 4          -- four times as many pictures a second, each still a sixtieth of a second long
local function normal() sys.set_update_frequency(60*SPEED);msg.post("#scene","set_time_step",{factor=SPEED,mode=0}) end
function init(self) self.round,self.fault=1,false;self.folder=sys.get_config_string("layers.pictures","");msg.post("#scene","load") end
function update(self)
    if self.still and shot(self) then os.remove(self.folder.."/next");self.still=false;normal() end
end
function on_message(self,id,data)
    if id==hash("proxy_loaded") then msg.post("#scene","init");msg.post("#scene","enable");normal()
    elseif id==hash("fast") then if data.on then sys.set_update_frequency(0);msg.post("#scene","set_time_step",{factor=data.factor,mode=0}) else normal() end
    elseif id==hash("shot") and self.folder~="" then self.still=true;msg.post("#scene","set_time_step",{factor=0,mode=0})
    elseif id==hash("finished") then
        self.fault=self.fault or data.faults>0
        if self.round==2 then print("LAYERS "..(self.fault and "FAULTS" or "ALL PASS"));sys.exit(self.fault and 1 or 0) end
        self.round=2;msg.post("#scene","unload")
    elseif id==hash("proxy_unloaded") then msg.post("#scene","load") end
end
'''
SCRIPT = '''local scene=require "scene"
function init(self) self.scene=scene.new() end
function update(self,dt) scene.update(self.scene,dt) end
'''
CAMERA = ('embedded_instances {\n  id: "camera"\n  data: "embedded_components {\\n  id: \\"camera\\"\\n  type: \\"camera\\"\\n  data: \\"aspect_ratio: 1.5\\\\n""fov: 0.6\\\\n""near_z: 0.1\\\\n""far_z: 100.0\\\\n'
          '""auto_aspect_ratio: 1\\\\n\\"\\n}\\n"\n}\n')
PROJECT = ('[project]\ntitle = DriverLayers\n[bootstrap]\nmain_collection = /main.collectionc\n[display]\nwidth = 900\nheight = 700\nupdate_frequency = 60\nvsync = 0\n[script]\nshared_state = 1\n'
           '[model]\nmax_count = 96\n[factory]\nmax_count = 64\n[collection]\nmax_instances = 8192\n[graphics]\ndefault_texture_min_filter = linear\n')


def slug(name):
    return name.replace('_', '-')


def copy(to, *names):
    for name in names:
        (to / name).parent.mkdir(parents=True, exist_ok=True)
        (shutil.copytree if (ROOT / name).is_dir() else shutil.copy)(ROOT / name, to / name)


def make(to):
    racers = json.loads((ROOT / 'game/content/racers.json').read_text())['drivers']
    copy(to, *CODE, 'assets/processed/drivers', 'game/content/drivers', 'game/ui/showcase/title_stage.glsl', *(f'game/render/{m}' for m in MATERIALS),
         *(str(p.relative_to(ROOT)) for p in (ROOT / 'game/render').iterdir() if p.suffix in ('.vp', '.fp', '.glsl')))
    parts = ''
    for driver in racers.values():
        name, kart = driver['id'], slug(driver['kart_asset'])
        copy(to, f'assets/processed/karts/{kart}.glb', f'assets/processed/karts/{kart}-animations', *(f'game/content/wheels/{kart}-body.{x}' for x in ('model', 'go', 'factory', 'animationset')))
        parts += f'components {{ id: "d_{name}" component: "/game/content/drivers/{slug(driver["driver_asset"])}.factory" }}\ncomponents {{ id: "k_{name}" component: "/game/content/wheels/{kart}-body.factory" }}\n'
    shutil.copy(Path(__file__).with_name('driver_layers_scene.lua'), to / 'scene.lua')
    (to / 'scene.script').write_text(SCRIPT)
    (to / 'scene.go').write_text('components { id: "script" component: "/scene.script" }\n' + parts)
    (to / 'scene.collection').write_text('name: "scene"\ninstances { id: "main" prototype: "/scene.go" }\n' + CAMERA)
    (to / 'loader.script').write_text(LOADER)
    (to / 'loader.go').write_text('components { id: "script" component: "/loader.script" }\n'
                                  'embedded_components { id: "scene" type: "collectionproxy" data: "collection: \\"/scene.collection\\"\\n" }\n')
    (to / 'main.collection').write_text('name: "main"\ninstances { id: "loader" prototype: "/loader.go" }\n')
    (to / 'input').mkdir()
    (to / 'input/game.input_binding').write_text('')
    (to / 'game.project').write_text(PROJECT)
    shutil.copy(ENGINE, to / 'dmengine')


def empty(name):
    """The folder for a test project: outside the game, nothing in it yet."""
    folder = Path(name).expanduser().resolve()
    if folder == ROOT or ROOT in folder.parents:
        sys.exit('outside the game project, please')
    if folder.exists() and any(folder.iterdir()):
        sys.exit(f'{folder} is not empty')
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def build(folder):
    return subprocess.run(['java', '-jar', str(ROOT / '.cache/defold/bob.jar'), '--root', str(folder), '--platform', 'x86_64-linux', '--variant', 'debug', 'resolve', 'build'], cwd=folder).returncode


if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1].startswith('-'):
        sys.exit(__doc__)
    target = empty(sys.argv[1])
    make(target)
    sys.exit(build(target))
