import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from defold_audio import refresh_streaming_outputs

class StreamingArchiveTests(unittest.TestCase):
    def test_only_compiled_audio_is_refreshed_with_streaming_enabled(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);output=root/'build/native';output.mkdir(parents=True)
            (root/'game.project').write_text('[sound]\nstream_enabled = 1\n')
            for name in ['cue.wavc','music.oggc','keep.scriptc','source.wav']:(output/name).write_bytes(b'keep')
            self.assertEqual(refresh_streaming_outputs(root,output),2)
            self.assertTrue((output/'keep.scriptc').exists());self.assertTrue((output/'source.wav').exists())
            self.assertEqual(refresh_streaming_outputs(root,output),0)
            with self.assertRaises(ValueError):refresh_streaming_outputs(root,root)
            with self.assertRaises(ValueError):refresh_streaming_outputs(root,root/'build')
            (root/'game.project').write_text('[sound]\nstream_enabled = 0\n')
            (output/'cue.wavc').write_bytes(b'keep')
            self.assertEqual(refresh_streaming_outputs(root,output),0)
