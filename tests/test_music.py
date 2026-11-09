"""Music safety and actual stereo Vorbis encoding; independent from subjective listening."""
import copy, hashlib, json, sys, tempfile, unittest
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
sys.path.insert(0,str(ROOT/'tools/validation'))
sys.path.insert(0,str(ROOT/'tools/asset_import'))
from audio_pipeline import music, music_dsp
from lua import run


class MusicTests(unittest.TestCase):
    def test_runtime_contract(self):
        self.assertEqual(run((ROOT/'tests/music.lua').read_text()),0)

    def test_immutable_registered_masters(self):
        self.assertEqual(music.check(ROOT),[])
        for master in music.load(ROOT)['masters'].values():
            if (ROOT/master['source']).is_file():   # git-ignored masters: checked when present, absent in a fresh clone
                self.assertEqual(music_dsp.digest(ROOT/master['source']),master['sha256'])

    def test_absent_master_is_allowed_but_a_changed_one_is_not(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for relative in ['game','assets/licenses','assets/audio/processed','assets/audio/licenses']:
                (root/relative).parent.mkdir(parents=True,exist_ok=True)
                (root/relative).symlink_to(ROOT/relative)
            self.assertEqual(music.check(root),[],'a clone without the masters passes')
            master=next(iter(music.load(ROOT)['masters'].values()))
            changed=root/master['source']
            changed.parent.mkdir(parents=True)
            changed.write_bytes(b'not the registered master')
            self.assertTrue(any('SOURCE ASSET MODIFIED' in e for e in music.check(root)),'a present master that does not match is still reported')

    def test_original_policy_is_narrow(self):
        pack=dict(source='assets/audio/source/mureka/test.wav',origin='project_original',license='LicenseRef-Project-Original')
        self.assertTrue(music.project_original(pack))
        for value in ['assets/source/test.wav','assets/audio/source/mureka/../other.wav','assets/audio/source/mureka/test.mp3']:
            self.assertFalse(music.project_original({**pack,'source':value}))
        self.assertFalse(music.project_original({**pack,'origin':'external'}))

    def test_generated_policy_does_not_license_external_samples(self):
        pack=dict(source='assets/audio/source/gaf/test.wav',origin='project_generated',
            license='LicenseRef-Project-Generated',generator='ACE-Step-1.5',
            provenance='docs/audio-production/prepared.json',seed=1,prompt='Instrumental')
        self.assertTrue(music.project_generated(pack))
        self.assertTrue(music.project_generated({**pack,'generator':'sa3-small-sfx'}))
        for patch in [dict(source='assets/source/test.wav'),dict(source='assets/audio/source/gaf/../other.wav'),
            dict(generator='dasheng'),dict(origin='external'),dict(seed=None),dict(provenance='')]:
            self.assertFalse(music.project_generated({**pack,**patch}))

    def test_outputs_cannot_touch_masters(self):
        for path in ['assets/audio/source/mureka/test.ogg','assets/audio/processed/music/../../source/test.ogg','/tmp/test.ogg','assets/audio/processed/music/a.mp3']:
            with self.assertRaises(ValueError): music_dsp.safe_output(ROOT,path)

    def test_loop_preserves_phrase_period_and_sustain_handle(self):
        x=np.arange(1000,dtype=np.float32)[:,None]*np.ones((1,2))
        y=music_dsp.edit(x,100,dict(region=[1,7],loop=True,overlap=.5))
        self.assertEqual(y.shape,(600,2))
        np.testing.assert_array_equal(y[0],x[700])
        np.testing.assert_array_equal(y[-1],x[699])
        with self.assertRaises(ValueError): music_dsp.edit(x,100,dict(region=[1,10],loop=True,overlap=.5))

    def test_vorbis_is_repeatable_stereo_and_sources_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); source=root/'master.wav'
            t=np.arange(44100)/44100
            sf.write(source,np.stack([.1*np.sin(t*440*2*np.pi),.1*np.sin(t*660*2*np.pi)],axis=1),44100,subtype='PCM_16')
            sha=music_dsp.digest(source)
            master=dict(title='Test',source='master.wav',sha256=sha,duration=1,review_status='awaiting_listening',processing={'gain_db':-3})
            cue=dict(region=[0,1],loop=False,asset='/assets/audio/processed/music/test.ogg')
            encoding=dict(codec='libvorbis',quality=6,sample_rate=44100,channels=2,true_peak_ceiling_db=-2)
            a=music_dsp.render(root,master,cue,encoding); b=music_dsp.render(root,master,cue,encoding)
            self.assertEqual(a['sha256'],b['sha256'])
            self.assertEqual(music_dsp.digest(source),sha)
            self.assertLessEqual(b['true_peak_db'],-2)
            self.assertEqual(sf.info(root/'assets/audio/processed/music/test.ogg').channels,2)
            with self.assertRaisesRegex(ValueError,'listening review'):
                music_dsp.render(root,master,{**cue,'region':[.1,.8]},encoding)
            source.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'SOURCE ASSET MODIFIED'):
                music_dsp.render(root,master,cue,encoding)

    def test_required_missing_and_optional_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'game/content/audio').mkdir(parents=True)
            (root/'assets/licenses').mkdir(parents=True)
            config=copy.deepcopy(music.load(ROOT));config['tracks']['iron_chorus']['continuous']='missing'
            (root/music.CONFIG).write_text(json.dumps(config))
            (root/'assets/licenses/registry.json').write_text((ROOT/'assets/licenses/registry.json').read_text())
            errors=music.check(root,runtime=False)
            self.assertIn('missing required music cue: iron_chorus continuous',errors)
            self.assertFalse(any('final_lap' in e for e in errors))

    def test_alias_cannot_claim_a_different_region_and_main_cannot_end(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'game/content/audio').mkdir(parents=True)
            (root/'assets/licenses').mkdir(parents=True)
            config=copy.deepcopy(music.load(ROOT))
            config['cues']['iron_chorus_main']['region']=[10,30]
            config['cues']['iron_chorus_main']['loop']=False
            config['tracks']['iron_chorus']['preview_seconds']=2
            (root/music.CONFIG).write_text(json.dumps(config))
            (root/'assets/licenses/registry.json').write_text((ROOT/'assets/licenses/registry.json').read_text())
            errors=music.check(root,runtime=False)
            self.assertIn('music alias differs from encoded region: iron_chorus_main',errors)
            self.assertIn('main race fallback must loop: iron_chorus',errors)
            self.assertIn('music preview must be 15..30 seconds: iron_chorus',errors)

    def test_declared_missing_optional_is_excluded_from_native_resources(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'game/content/audio').mkdir(parents=True)
            config=copy.deepcopy(music.load(ROOT))
            cue=copy.deepcopy(config['cues']['iron_chorus_continuous'])
            cue['asset']='/assets/audio/processed/music/absent-final.ogg'
            config['cues']['optional_final']=cue
            config['tracks']['iron_chorus']['final_lap']='optional_final'
            (root/music.CONFIG).write_text(json.dumps(config))
            generated,sounds,banks=music.artifacts(root)
            self.assertNotIn('optional_final',sounds)
            self.assertNotIn('absent-final.ogg',generated['game/content/audio/music.lua'])
            self.assertIn('optional_final',generated['game/content/audio/music.lua']) # one-time fallback diagnostics


if __name__=='__main__':unittest.main()
