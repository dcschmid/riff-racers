import json
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np
import soundfile as sf
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from audio_pipeline import vorbis

class VorbisDerivatives(unittest.TestCase):
    def test_non_destructive_repeatable_ogg_and_stale_detection(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);c=root/'game/content/audio/sounds.json';c.parent.mkdir(parents=True)
            c.write_text('{}');(root/'assets/audio/processed').mkdir(parents=True)
            for name in vorbis.LEGACY:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
                t=np.arange(22050)/22050;sf.write(p,.1*np.sin(t*440*2*np.pi),22050)
            before={p:vorbis.digest(root/p) for p in vorbis.LEGACY}
            first=vorbis.process(root);second=vorbis.process(root)
            self.assertEqual(first,second);self.assertEqual(vorbis.check(root),[])
            self.assertEqual(before,{p:vorbis.digest(root/p) for p in vorbis.LEGACY})
            for p in first.values():
                self.assertEqual(p['sample_rate'],44100);self.assertEqual(p['channels'],1)
                self.assertLess(p['true_peak_db'],-1)
            (root/next(iter(first.values()))['output']).write_bytes(b'changed')
            self.assertTrue(any('stale Vorbis output' in e for e in vorbis.check(root)))
            c.write_text(json.dumps({'unsafe':{'asset':'/tmp/escape.wav'}}))
            with self.assertRaises(ValueError):vorbis.process(root)
