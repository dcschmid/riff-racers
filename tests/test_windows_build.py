"""The Windows build from Linux: Bob survives the shader compiler, and the program keeps all three graphics interfaces."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import defold_build
from release import validation


def manifest_block(platform):
    lines = (ROOT / 'game/render/desktop.appmanifest').read_text().split('  ' + platform + ':\n')[1].splitlines()
    block = []
    for line in lines:
        if not line.startswith('    '): break
        block.append(line)
    return '\n'.join(block)


class WindowsBuild(unittest.TestCase):
    def java(self, root, chained=True):
        (root / 'bin').mkdir();(root / 'lib').mkdir();(root / 'bin/java').touch()
        if chained: (root / 'lib/libjsig.so').touch()
        return str(root / 'bin/java')

    def test_bob_gets_signal_chaining_for_windows_only(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict('os.environ', {'LD_PRELOAD': ''}):
            root = Path(directory).resolve()
            with patch('defold_build.shutil.which', return_value=self.java(root)):
                self.assertEqual(defold_build.bob_environment('x86_64-win32')['LD_PRELOAD'], str(root / 'lib/libjsig.so'))
                self.assertEqual(defold_build.bob_environment('x86_64-linux')['LD_PRELOAD'], '')
                with patch.dict('os.environ', {'LD_PRELOAD': '/own.so'}):
                    self.assertEqual(defold_build.bob_environment('x86_64-win32')['LD_PRELOAD'], str(root / 'lib/libjsig.so') + ' /own.so')

    def test_a_java_without_the_library_still_builds(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict('os.environ', {'LD_PRELOAD': ''}):
            with patch('defold_build.shutil.which', return_value=self.java(Path(directory).resolve(), chained=False)):
                self.assertEqual(defold_build.bob_environment('x86_64-win32')['LD_PRELOAD'], '')

    def test_build_hands_the_environment_to_bob(self):
        with patch('defold_build.setup'), patch('release.versioning.settings'), patch('defold_output.drop_archive', return_value=[]), \
                patch('defold_audio.refresh_streaming_outputs', return_value=0), patch('defold_build.bob_environment', return_value={'MARK': '1'}), \
                patch('defold_build.subprocess.run') as run:
            defold_build.build(Path('/tmp/cache'), platform='x86_64-win32', data_output=ROOT / 'build/release-test')
        self.assertEqual(run.call_args.kwargs['env'], {'MARK': '1'})

    def test_manifest_keeps_vulkan_and_opengl_beside_directx(self):
        # DirectX 12 is the engine's own default since 1.14.2 and is not named; naming Vulkan alone dropped OpenGL without a word.
        block = manifest_block('x86_64-win32')
        for name in ('libgraphics_vulkan', 'libgraphics]', 'GraphicsAdapterVulkan', 'GraphicsAdapterOpenGL'): self.assertIn(name, block)
        self.assertNotIn('dx12', block.lower())

    def test_release_gate_wants_all_three(self):
        full = 'DLL Name: d3d12.dll\nDLL Name: vulkan-1.dll\nDLL Name: OPENGL32.dll\n'
        validation.windows_interfaces(full)
        for name in ('d3d12.dll', 'vulkan-1.dll', 'OPENGL32.dll'):
            with self.assertRaisesRegex(ValueError, name.split('.')[0]): validation.windows_interfaces(full.replace(name, 'other.dll'))


if __name__ == '__main__':
    unittest.main()
