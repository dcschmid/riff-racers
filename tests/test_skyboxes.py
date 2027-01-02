"""The sky generator (tools/render_audit/skyboxes.py) still paints the skies the game ships. Thunderforge's painter was once deleted by mistake, and the whole tool could not start."""
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/render_audit'))
import skyboxes  # noqa: E402

SHIPPED = ROOT / 'assets/processed/metal/skybox'
STEP = 16                                       # every pixel depends on its own direction only, so one in 16 x 16 is enough


class Skies(unittest.TestCase):
    def test_every_generated_sky_has_a_painter(self):
        folders = {p.name for p in SHIPPED.iterdir() if p.is_dir()} - {'iron-day'}        # iron-day is not made by this tool
        self.assertEqual({name.replace('_', '-') for name in skyboxes.SKIES}, folders)

    def test_the_painters_give_the_shipped_pictures(self):
        for name, paint in skyboxes.SKIES.items():
            for face, direction in skyboxes.faces(1024):
                shipped = np.array(Image.open(SHIPPED / name.replace('_', '-') / f'{face}.png').convert('RGB'))[::STEP, ::STEP].astype(int)
                fresh = np.uint8(np.clip(paint(direction[::STEP, ::STEP]), 0, 1) * 255).astype(int)
                # another processor may round the last bit the other way at an edge: nearly all pixels are equal, none is far off on average
                different = np.abs(fresh - shipped).max(-1) > 1
                self.assertLess(different.mean(), .002, f'{name}/{face}')


if __name__ == '__main__':
    unittest.main()
