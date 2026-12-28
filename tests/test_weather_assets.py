"""The weather's GPU assets: the generated meshes, and that every shader, material and component of the weather pass agree with each other.

A shader constant that the material does not declare is silently zero in the engine; a material constant that the shader does not read is dead weight.
Both are caught here, plus the structure of the generated GLB meshes, so a typo cannot reach a screenshot first.
"""
import json, re, struct, subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import weather_volumes

RENDER = ROOT / 'game/render'
STAGES = {'wx_rain': ('wx_rain.vp', 'wx_rain.fp'), 'wx_snow': ('wx_snow.vp', 'wx_snow.fp'), 'wx_spray': ('wx_spray.vp', 'wx_spray.fp'),
          'wx_burst': ('wx_burst.vp', 'wx_burst.fp'), 'wx_marks': ('wx_marks.vp', 'wx_marks.fp'),
          'wx_smoke': ('wx_smoke.vp', 'wx_smoke.fp'), 'steam': ('steam.vp', 'steam.fp'),          # steam: the vents of Thunderforge, drawn by the same pass (Sprint 6 T04-T10)
          'spindrift': ('spindrift.vp', 'spindrift.fp'),          # the gust of the Ice Bridge Winds, drawn by the pass of the steam (Sprint 6 F05-T10)
          'cinders': ('cinders.vp', 'cinders.fp')}          # the gust of the Cinder Drifts, the same program gust.glsl (Sprint 6 F05-T12)
BUILTIN = {'view_proj', 'mtx_view'}      # engine constants (CONSTANT_TYPE_VIEWPROJ / CONSTANT_TYPE_VIEW)


def uniform_names(source):
    source = re.sub(r'#[ \t]*include "(/game/[^"]+)"', lambda m: (ROOT / m.group(1).lstrip("/")).read_text(), source)
    names = {}
    for block in re.finditer(r'uniform\s+\w+\s*\{(.*?)\};', source, re.S):
        body = re.sub(r'//.*', '', block.group(1))
        for decl in re.finditer(r'(?:highp|mediump|lowp)?\s*(?:vec[234]|mat4|float)\s+(\w+)(?:\[(\d+)\])?\s*;', body):
            names[decl.group(1)] = int(decl.group(2) or 1)
    return names


def material_constants(text, kind):
    out = {}
    for m in re.finditer(r'%s\s*\{\s*name:\s*"(\w+)"\s*type:\s*(\w+)(.*?)\}\s*(?=\n|$)' % kind, text, re.S):
        out[m.group(1)] = (m.group(2), len(re.findall(r'value\s*\{', m.group(3))) or 1)
    return out


def read_glb(path):
    data = path.read_bytes()
    magic, version, length = struct.unpack('<III', data[:12])
    assert magic == 0x46546C67 and version == 2 and length == len(data)
    jl, jt = struct.unpack('<II', data[12:20])
    doc = json.loads(data[20:20 + jl])
    bl, bt = struct.unpack('<II', data[20 + jl:28 + jl])
    return doc, data[28 + jl:28 + jl + bl]


class WeatherAssets(unittest.TestCase):
    def test_meshes_are_up_to_date(self):
        done = subprocess.run([sys.executable, str(ROOT / 'tools/asset_import/weather_volumes.py'), '--check'], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_mesh_structure(self):
        counts = {'wx_rain.glb': weather_volumes.RAIN_STREAKS, 'wx_snow.glb': weather_volumes.SNOW_FLAKES,
                  'wx_spray.glb': weather_volumes.KARTS * weather_volumes.WHEELS * weather_volumes.PER_WHEEL,
                  'wx_burst.glb': weather_volumes.BURSTS * weather_volumes.PER_BURST,
                  'wx_steam.glb': 2 + len(weather_volumes.STEAM_NOZZLES) * (weather_volumes.STEAM_WISPS + weather_volumes.STEAM_PUFFS),
                  'wx_spindrift.glb': 2 + weather_volumes.DRIFT_SNAKES + weather_volumes.DRIFT_STREAKS + weather_volumes.DRIFT_PUFFS,
                  'wx_cinders.glb': 2 + weather_volumes.CINDER_SNAKES + weather_volumes.CINDER_EMBERS + weather_volumes.CINDER_PUFFS}
        for name, quads in counts.items():
            doc, blob = read_glb(ROOT / 'assets/processed/weather' / name)
            acc = doc['accessors']
            self.assertEqual(acc[0]['count'], quads * 4, name)
            self.assertEqual(acc[3]['count'], quads * 6, name)
            self.assertLessEqual(acc[0]['count'], 65535, name + ' must fit 16-bit indices')
            self.assertEqual(doc['materials'][0]['name'], 'Surface' if name in ('wx_steam.glb', 'wx_spindrift.glb', 'wx_cinders.glb') else 'Weather', name)          # the steam and the gusts of the Ice Bridge Winds and the Cinder Drifts are props of a track (presentation.json), not a component of the race
            self.assertEqual(set(doc['meshes'][0]['primitives'][0]['attributes']), {'POSITION', 'TEXCOORD_0', 'COLOR_0'})
            colors = struct.unpack('<%df' % (acc[2]['count'] * 4), blob[doc['bufferViews'][2]['byteOffset']:doc['bufferViews'][2]['byteOffset'] + acc[2]['count'] * 16])
            self.assertTrue(all(0.0 <= c <= 1.0 for c in colors), name + ': random numbers in 0..1')
            # all four corners of a quad carry the same random numbers
            for q in (0, quads // 2, quads - 1):
                self.assertEqual(len({colors[(q * 4 + c) * 4:(q * 4 + c) * 4 + 4] for c in range(4)}), 1, name)
        doc, blob = read_glb(ROOT / 'assets/processed/weather/wx_spray.glb')
        uv = struct.unpack('<%df' % (doc['accessors'][1]['count'] * 2), blob[doc['bufferViews'][1]['byteOffset']:doc['bufferViews'][1]['byteOffset'] + doc['accessors'][1]['count'] * 8])
        karts = {uv[i] for i in range(0, len(uv), 2)}
        wheels = {uv[i] for i in range(1, len(uv), 2)}
        self.assertEqual(karts, {float(k) for k in range(weather_volumes.KARTS)}, 'every kart owns spray')
        self.assertEqual(wheels, {float(w) for w in range(weather_volumes.WHEELS)}, 'every wheel owns spray')
        doc, blob = read_glb(ROOT / 'assets/processed/weather/wx_rain.glb')
        layers = struct.unpack('<%df' % (doc['accessors'][0]['count'] * 3), blob[:doc['accessors'][0]['count'] * 12])[2::3]
        self.assertGreater(sum(1 for z in layers if z > 0.5) / len(layers), 0.6, 'more streaks in the wide, far volumes')

    def test_shaders_and_materials_agree(self):
        for name, (vp, fp) in STAGES.items():
            material = (RENDER / (name + '.material')).read_text()
            self.assertIn('/game/render/' + vp, material)
            self.assertIn('/game/render/' + fp, material)
            for kind, program in (('vertex_constants', vp), ('fragment_constants', fp)):
                declared = material_constants(material, kind)
                used = uniform_names((RENDER / program).read_text())
                for const, size in used.items():
                    if const in BUILTIN:
                        continue
                    self.assertIn(const, declared, '%s: %s reads %s but the material does not declare it' % (name, program, const))
                    self.assertEqual(declared[const][1], size, '%s: %s has %d values in the shader and %d in the material' % (name, const, size, declared[const][1]))
                for const in declared:
                    self.assertIn(const, used, '%s: the material declares %s which %s never reads' % (name, const, program))

    def test_world_shader_and_material_agree(self):
        material = (RENDER / 'lowpoly.material').read_text()
        used = uniform_names((RENDER / 'lowpoly.fp').read_text())
        declared = material_constants(material, 'fragment_constants')
        for const in ('wx_puddle_a', 'wx_puddle_b', 'wx_marks_a', 'weather', 'weather_b', 'weather_c', 'weather_d', 'weather_e', 'weather_f'):
            self.assertIn(const, used)
            self.assertIn(const, declared, const + ' is not declared in lowpoly.material')
            self.assertEqual(used[const], declared[const][1], const)
        self.assertIn('name: "marks_map"', material)
        self.assertIn('uniform sampler2D marks_map;', (RENDER / 'lowpoly.fp').read_text())

    def test_components_reach_every_race_collection(self):
        for collection in sorted((ROOT / 'game/main').glob('*.collection')):
            text = collection.read_text()
            for component in ('wx_rain', 'wx_snow', 'wx_spray', 'wx_burst', 'wx_marks', 'wx_smoke'):
                self.assertTrue('id: \\"%s\\"' % component in text, '%s lacks %s' % (collection.name, component))
            self.assertTrue('fx_spray' not in text, collection.name + ': the emitter-based spray is gone')
        for model in ('wx_rain', 'wx_snow', 'wx_spray', 'wx_burst'):
            text = (ROOT / 'game/content/fx/weather' / (model + '.model')).read_text()
            self.assertIn('/assets/processed/weather/%s.glb' % model, text)
            self.assertIn('/game/render/%s.material' % model, text)
        # the tyre smoke of locked wheels draws on the wheel spray's mesh (same kart / wheel indices, same quads)
        smoke = (ROOT / 'game/content/fx/weather/wx_smoke.model').read_text()
        self.assertIn('/assets/processed/weather/wx_spray.glb', smoke)
        self.assertIn('/game/render/wx_smoke.material', smoke)
        mesh = (ROOT / 'game/content/fx/weather/wx_marks.mesh').read_text()
        self.assertIn('/game/render/wx_marks.material', mesh)
        streams = json.loads((ROOT / 'game/content/fx/weather/wx_marks.buffer').read_text())
        self.assertEqual([s['name'] for s in streams], ['position', 'texcoord0', 'color'])

    def test_materials_tags_do_not_collide_with_the_world_passes(self):
        # the world pass draws "model", the shadow pass "shadow", the particles "particle": the weather pass has tags of its own
        for name in STAGES:
            tags = re.findall(r'tags:\s*"(\w+)"', (RENDER / (name + '.material')).read_text())
            self.assertEqual(len(tags), 1)
            self.assertNotIn(tags[0], {'model', 'shadow', 'particle', 'fx_add', 'fx_alpha', 'sky', 'post', 'gui', 'text'})

    def test_race_script_draws_every_weather_predicate(self):
        script = (RENDER / 'racing.render_script').read_text()
        world = (RENDER / 'world_pass.lua').read_text()
        for tag in ('wx_rain', 'wx_snow', 'wx_spray', 'wx_burst', 'wx_marks', 'wx_smoke'):
            self.assertIn('render.predicate({"%s"})' % tag, script)
        for predicate in ('self.wx_rain', 'self.wx_snow', 'self.wx_spray', 'self.wx_burst', 'self.wx_smoke'):
            self.assertIn('render.draw(%s' % predicate, world)
        self.assertIn('render.draw(self.wx_marks', (RENDER / 'marks_pass.lua').read_text())
        self.assertIn('render.set_color_mask(true,true,true,false)', world, 'the bloom mask (alpha) is never written by the weather')


if __name__ == '__main__':
    unittest.main()
