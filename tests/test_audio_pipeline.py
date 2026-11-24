import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from audio_pipeline.content import check
class AudioValidation(unittest.TestCase):
    def setUp(self):
        self.sounds=json.loads((ROOT/'game/content/audio/sounds.json').read_text())
        self.recipes=json.loads((ROOT/'assets/audio/recipes.json').read_text())
    def test_current_pipeline(self):self.assertEqual(check(),[])
    def test_processed_ogg_is_reproducible(self):
        from audio_pipeline.dsp import render
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);recipe=dict(duration=.3,notes=[220,330],noise=.02,seed=17,loop=True,output='processed/test.ogg')
            render(recipe,root);first=(root/recipe['output']).read_bytes()
            render(recipe,root);self.assertEqual(first,(root/recipe['output']).read_bytes())
    def test_unsafe_output_and_unregistered_source(self):
        self.recipes[0]['output']='assets/audio/source/overwrite.wav'
        self.recipes[0]['layers'][0]['source']='unknown.wav'
        errors=check(sounds=self.sounds,recipes=self.recipes)
        self.assertIn('unsafe audio output',errors);self.assertIn('unregistered recipe source',errors)
    def test_invalid_sound_category_limit_and_asset(self):
        self.sounds['engine_low'].update(category='unknown',max_voices=12,asset='/missing.wav')
        errors=check(sounds=self.sounds)
        for text in ('invalid audio category: engine_low','invalid voice limit: engine_low','missing processed audio: engine_low'):self.assertIn(text,errors)
    def test_the_voice_limit_is_four_except_for_the_rival_engines(self):
        """S4-15: the rival engines have four voices at full level and two spare for the ones fading out; no other sound may have more than four."""
        self.sounds['engine_opponent'].update(max_voices=6)
        self.assertNotIn('invalid voice limit: engine_opponent',check(sounds=self.sounds))
        self.sounds['engine_opponent'].update(max_voices=7)
        self.assertIn('invalid voice limit: engine_opponent',check(sounds=self.sounds))
        self.sounds['engine_opponent'].update(max_voices=6)
        self.sounds['engine_low'].update(max_voices=5)
        self.assertIn('invalid voice limit: engine_low',check(sounds=self.sounds))
    def test_source_checksum_and_non_cc0(self):
        # Negative fixture copies metadata and one tiny source; production originals remain untouched.
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name in ('assets/licenses/registry.json','game/content/audio/engines.json','game/content/racers.json','game/content/audio/worlds/iron_chorus.json','game/worlds/metal/track.json'):
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
            registry=json.loads((root/'assets/licenses/registry.json').read_text())
            p=next(p for p in registry['packs'] if p['id']=='audio-engine');p['license']='CC-BY-4.0'
            (root/'assets/licenses/registry.json').write_text(json.dumps(registry))
            dest=root/p['source'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b'changed')
            profiles=root/'game/content/audio/engines.json';data=json.loads(profiles.read_text())
            data['standard']['throttle_response']=0;profiles.write_text(json.dumps(data))
            world=root/'game/content/audio/worlds/iron_chorus.json';data=json.loads(world.read_text())
            data['emitters'][0]['radius']=0;world.write_text(json.dumps(data))
            errors=check(root,sounds={},recipes=[])
            self.assertIn('non-CC0 audio: audio-engine',errors)
            self.assertIn('audio SOURCE ASSET MODIFIED: '+p['source'],errors)
            self.assertIn('invalid engine profile: standard throttle_response',errors)
            self.assertIn('invalid ambience emitter',errors)
            # S4-12: the gas may not be let go faster than it is taken (a release below the response would make short lifts pump the engine level)
            data=json.loads(profiles.read_text());data['standard']['throttle_response']=.5;data['standard']['throttle_release']=.1;profiles.write_text(json.dumps(data))
            self.assertIn('invalid engine profile: standard throttle_release',check(root,sounds={},recipes=[]))
