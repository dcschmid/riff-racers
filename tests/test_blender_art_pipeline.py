"""Run authoring/export regressions when the supported Blender launcher is available."""
import os
from pathlib import Path
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]
LAUNCHER=ROOT/'.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh'


class BlenderArtPipeline(unittest.TestCase):
    def test_high_detail_authoring_export_and_lod0_preservation(self):
        available=subprocess.run([str(LAUNCHER),'--version'],capture_output=True,text=True,timeout=30)
        if available.returncode==127:self.skipTest('Blender unavailable; run this regression on the art workstation')
        self.assertEqual(available.returncode,0,available.stderr)
        evidence=ROOT/'build/evidence/art-migration';evidence.mkdir(parents=True,exist_ok=True)
        log=evidence/'blender-regression.log'
        with log.open('w') as output:
            result=subprocess.run([str(LAUNCHER),'--background','--factory-startup','--python-exit-code','1',
                                   '--python',str(ROOT/'tests/blender_art_quality.py')],cwd=ROOT,
                                  env=dict(os.environ,TMPDIR=str(evidence)),stdout=output,stderr=subprocess.STDOUT,timeout=180)
        self.assertEqual(result.returncode,0,'Blender regression failed; see '+str(log))
        self.assertIn('BLENDER ART REGRESSION PASS',log.read_text())
