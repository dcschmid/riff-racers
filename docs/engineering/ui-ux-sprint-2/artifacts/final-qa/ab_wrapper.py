#!/usr/bin/env python3
"""UI sprint 2, package 19: run a package-00 measuring script (ui_baseline.py race|menu, drawcalls.py scene) against a chosen game archive.

    AB_PROJECT=<game.projectc> AB_ENGINE=<dmengine> ab_wrapper.py ui_baseline.py race --size 1280x800 --name X --out DIR
    AB_PROJECT=<game.projectc> AB_ENGINE=<dmengine> ab_wrapper.py drawcalls.py race --size 1280x800 --out DIR

Both scripts start engines through dev_lib.common.Engine; this wrapper only fills its `project` and `engine_bin` when the caller left them empty, so the SAME
measuring code runs the baseline archive (main @ 9c41263) and the final one with the SAME engine binary. Nothing else is changed."""
import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]          # docs/engineering/ui-ux-sprint-2/artifacts/final-qa -> the repository root
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib import common   # noqa: E402

script = sys.argv[1]
rest = sys.argv[2:]
# Re-execute inside the private network namespace first (the debug engine's service listens on every interface); the re-executed process lands here again.
common.ensure_private_netns([sys.executable, os.path.abspath(__file__), script, *rest])

original = common.Engine.__init__


def patched(self, *args, **kwargs):
    original(self, *args, **kwargs)
    if os.environ.get('AB_PROJECT') and not self.project:
        self.project = os.environ['AB_PROJECT']
    if os.environ.get('AB_ENGINE') and not self.engine_bin:
        self.engine_bin = os.environ['AB_ENGINE']


common.Engine.__init__ = patched
target = HERE.parent / 'measure' / script
sys.argv = [str(target), *rest]
sys.path.insert(0, str(target.parent))
runpy.run_path(str(target), run_name='__main__')
