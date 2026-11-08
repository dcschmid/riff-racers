"""The Automation Bridge stays a development aid: pinned, opt-in, debug-only, and out of game.project, release, bundle and web builds (docs/automation-bridge.md)."""
import configparser
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import defold_build


def build_args(**kwargs):
    with patch('defold_build.setup'), patch('release.versioning.settings'), patch('defold_build.subprocess.run') as run, patch('defold_build.engine'):
        defold_build.build(Path('/tmp/cache'), **kwargs)
    return run.call_args.args[0]


class AutomationBridge(unittest.TestCase):
    def test_pin_matches_settings_overlay(self):
        pin = json.loads((ROOT / 'tools/automation-bridge.json').read_text())
        text = (ROOT / 'tools/automation-bridge.settings').read_text()
        self.assertEqual(pin['version'], '2.6.0')
        self.assertIn('dependencies#0 = ' + pin['url'], text)
        self.assertTrue(pin['url'].endswith('/refs/tags/%s.zip' % pin['version']), 'a tag, never a branch')
        self.assertRegex(pin['sha256'], r'^[0-9a-f]{64}$')
        self.assertNotIn('#', ''.join(l for l in text.splitlines() if not l.startswith('dependencies#')), 'Bob cannot parse comments in a settings overlay')
        parser = configparser.ConfigParser(strict=False)
        parser.optionxform = str
        parser.read_string(text)
        self.assertEqual(parser['automation_bridge']['application_api'], '1')
        self.assertEqual(list(parser['project']), ['dependencies#0'])

    def test_game_project_is_untouched(self):
        project = (ROOT / 'game.project').read_text()
        self.assertNotIn('dependencies', project)
        self.assertNotIn('automation_bridge', project)

    def test_default_builds_never_contain_the_bridge(self):
        overlay = str(defold_build.BRIDGE_SETTINGS)
        self.assertNotIn(overlay, build_args())
        self.assertNotIn(overlay, build_args(variant='release'))
        self.assertNotIn(overlay, build_args(commands=('--bundle-output', '/tmp/x', 'resolve', 'build', 'bundle')))
        self.assertNotIn(overlay, build_args(platform='wasm-web', data_output=ROOT / 'build/releases/test/data'))
        self.assertNotIn(overlay, build_args(compatibility=True))

    def test_bridge_is_opt_in_and_debug_linux_only(self):
        args = build_args(bridge=True)
        self.assertIn(str(defold_build.BRIDGE_SETTINGS), args)
        self.assertEqual(args[args.index('--variant') + 1], 'debug')
        for kwargs in ({'variant': 'release'}, {'platform': 'wasm-web'}, {'platform': 'x86_64-win32'}, {'compatibility': True}):
            with self.assertRaises(RuntimeError):
                build_args(bridge=True, **kwargs)
        with self.assertRaises(RuntimeError):
            build_args(bridge=True, commands=('resolve', 'build', 'bundle'))

    def test_release_tooling_does_not_ask_for_the_bridge(self):
        for name in ('tools/release/build.py', 'tools/defold_build.py'):
            text = (ROOT / name).read_text()
            self.assertFalse(re.search(r'build\([^)]*bridge\s*=\s*True', text), name)

    def test_wrapper_builds_the_bridge_apart_from_the_normal_engine(self):
        text = (ROOT / 'tools/defold').read_text()
        self.assertIn("sys.argv+=['--output','build/bridge']", text)
        self.assertIn("raise ValueError('--bridge needs the debug variant')", text)
        self.assertIn('unshare', text)       # automation-smoke runs inside a private network namespace

    def test_bridge_cannot_enter_an_unisolated_probe_or_bundle_path(self):
        for action in ('smoke', 'input-smoke', 'pit-probe', 'bundle'):
            result = subprocess.run([sys.executable, str(ROOT / 'tools/defold'), action, '--bridge'],
                                    capture_output=True, text=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('--bridge only supports build, run and automation-smoke', result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
