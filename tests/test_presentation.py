import copy,json,re,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_import'))
from presentation_assets import validate_content
class PresentationTests(unittest.TestCase):
    def setUp(self):
        self.catalog=json.loads((ROOT/'assets/presentation.json').read_text())
        self.roster=json.loads((ROOT/'game/content/racers.json').read_text())
        self.life=json.loads((ROOT/'game/worlds/metal/life.json').read_text())
    # The real [model] max_count (validate.py passes it too); the function's built-in default is an old floor that every new own-kart driver outgrows.
    LIMIT=int(re.search(r'\[model\]\s*max_count\s*=\s*(\d+)',(ROOT/'game.project').read_text()).group(1))
    def errors(self): return validate_content(self.catalog,self.roster,self.life,model_limit=self.LIMIT)
    def test_combinations_valid(self): self.assertEqual(self.errors(),[])
    def test_roster_extension_is_not_rejected_by_starter_count(self):
        self.roster['driver_assets']['hero']=dict(self.roster['driver_assets']['kira_pulse'],id='hero')
        self.assertEqual(self.errors(),[])
    def test_unknown_driver_rejected(self):
        self.roster['entries'][0]['driver']='ghost'; self.assertIn('unknown race combination',self.errors())
    def test_extreme_handling_rejected(self):
        self.roster['karts']['hard_rock_kart']['handling']['weight']=9
        self.assertIn('kart profile outside starter bounds',self.errors())
    def test_missing_wheel_rejected(self):
        self.roster['karts']['hard_rock_kart']['wheels'].pop(); self.assertIn('invalid wheel anchors',self.errors())
    def test_hero_kart_wheel_is_registered_and_validated(self):
        kart=self.roster['karts']['hard_rock_kart']
        self.assertEqual(kart['wheel_factory'],'#wheels_hard_rock_kart_wheel_rear')
        self.assertEqual(self.catalog['hard-rock-kart-wheel-rear']['category'],'wheels')
        self.roster['karts']['hard_rock_kart']['wheel_factory']='#wheels_missing'
        self.assertIn('missing kart wheel factory',self.errors())
    def test_hero_kart_wheel_radius_bounds(self):
        self.roster['karts']['hard_rock_kart']['wheel_radius']=2
        self.assertIn('invalid wheel radius',self.errors())
    def test_racer_scale_is_bounded(self):
        # no shipped racer is scaled any more (the Backroad Kart went to scale 1 with the true low-poly rebuild of 2026-11-09): the bound is checked on a fixture
        self.roster['karts']['hard_rock_kart']['scale']=4
        self.assertIn('invalid racer scale',self.errors())
        self.roster['karts']['hard_rock_kart']['scale']=1.2
        self.roster['driver_assets']['tex_rivers']['scale']=.1
        self.assertIn('invalid racer scale',self.errors())
    def test_no_racer_is_scaled_and_every_kart_carries_its_body_model(self):
        # the engine ignores the component scale of a model inside a prototype: view.lua scales the game objects, so no .go carries a scale.
        # Since the true low-poly rebuilds of 2026-11-09 (Hard Rock, Pulse and Backroad Kart) every shipped racer is shown at scale 1 and the kart's own
        # prototype carries the body model; the scaled-body generation stays in presentation_assets for a future scaled kart.
        from presentation_assets import artifacts
        result=artifacts(ROOT)
        for path,text in result.items():
            if path.endswith('.go'): self.assertNotIn('scale {',text,path)
        for stem in ('hard-rock-kart','pulse-kart','backroad-kart'):
            self.assertIn('"model"',result['game/content/karts/'+stem+'.go'])
            self.assertNotIn('game/content/wheels/'+stem+'-body.go',result)
        for kart in self.roster['karts'].values():
            self.assertNotIn('scale',kart); self.assertNotIn('body_factory',kart)
        for asset in self.roster['driver_assets'].values(): self.assertNotIn('scale',asset)
    def test_scaled_kart_without_body_factory_is_rejected(self):
        self.roster['karts']['hard_rock_kart']['scale']=1.2
        self.assertIn('a scaled kart needs a body factory',self.errors())
    def test_duplicate_prop_rejected(self):
        self.life.append(copy.deepcopy(self.life[0])); self.assertIn('duplicate environment id',self.errors())
    def test_nonfinite_motion_rejected(self):
        self.life[1]['environment_animation']['speed']=float('nan'); self.assertIn('invalid motion numeric parameter',self.errors())
    def test_environment_capacity_uses_scene_models_not_old_prop_quota(self):
        self.life=[dict(self.life[0],id='prop-'+str(i)) for i in range(80)]
        self.assertEqual(validate_content(self.catalog,self.roster,self.life,chunk_count=10),[])
        self.assertIn('configured model component capacity exceeded',
                      validate_content(self.catalog,self.roster,self.life,chunk_count=20,model_limit=192))

    def test_animated_resource_generation_preserves_mesh_skin_and_clips(self):
        from presentation_assets import artifacts
        import unittest.mock
        catalog=dict(self.catalog,hero=dict(category='drivers',model='assets/processed/hero.glb',factory='hero_factory',
                    material='/game/render/skinned.material',skeleton='assets/processed/hero.glb',
                    animation_dir='assets/processed/hero-animations',clips=['drive_idle','victory'],default_animation='drive_idle'))
        original=Path.read_text
        def read(path,*args,**kwargs):
            return json.dumps(catalog) if path==ROOT/'assets/presentation.json' else original(path,*args,**kwargs)
        with unittest.mock.patch.object(Path,'read_text',read):generated=artifacts(ROOT)
        model=generated['game/content/drivers/hero.model']
        self.assertIn('skinned.material',model);self.assertIn('skeleton:',model)
        self.assertIn('default_animation: "drive_idle"',model)
        self.assertIn('/hero-animations/victory.glb',generated['game/content/drivers/hero.animationset'])

class NativeAnimationTests(unittest.TestCase):
    def test_native_lifecycle(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('lua_runner',ROOT/'tools/validation/lua.py')
        runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
        self.assertEqual(runner.run((ROOT/'tests/native_animation.lua').read_text()),0)
    def test_particle_emitter_budget(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('lua_runner',ROOT/'tools/validation/lua.py')
        runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
        self.assertEqual(runner.run((ROOT/'tests/fx_budget.lua').read_text()),0)
