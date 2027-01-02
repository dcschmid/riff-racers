"""Saves and JSON across engine versions (package 6.5.19): the recorded results of Defold 1.14.1 are complete, and the list of files the game stores is the documented one.
The engine run itself: tools/data_formats.py."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORDED = ROOT / 'tests/fixtures/data_formats_engine_1_14_1'


class DataFormats(unittest.TestCase):
    def test_every_case_was_recorded_with_the_old_engine(self):
        lines = dict(l.split('\t', 1) for l in (RECORDED / 'results.txt').read_text().splitlines())
        names = re.findall(r'\{"([^"]+)",', (ROOT / 'tools/data_formats/cases.lua').read_text().split('M.decode={')[1].split('\nfunction M.encode')[0])
        self.assertGreater(len(names), 60)
        self.assertEqual([n for n in names if 'decode ' + n not in lines], [])
        for kind in ('JSON', 'sys.save'): self.assertEqual(lines['random trees through %s' % kind], '400\tchanged 0')
        self.assertEqual([len(list(RECORDED.glob(p))) for p in ('tree-*.json', 'save-*.save')], [20, 20])

    def test_the_game_stores_only_the_documented_files(self):
        # A new place that stores something has to get into docs/engineering/defold-1.14.2/saves-and-builds.md and into the save tests.
        found = {}
        for path in (p for s in ('*.lua', '*script') for p in (ROOT / 'game').rglob(s)):
            for call in re.findall(r'sys\.save\b(?!_)|sys\.get_save_file', path.read_text()): found.setdefault(call, set()).add(path.relative_to(ROOT / 'game').as_posix())
        self.assertEqual(found['sys.save'], {'core/progression/storage.lua', 'core/preferences/renderer.lua', 'app/settings_probe.lua'})         # the probe: development builds only
        self.assertEqual(found['sys.get_save_file'], {'core/progression/profile.lua', 'core/preferences/renderer.lua', 'core/rewind/storage.lua', 'app/devtools.lua'})

    def test_the_release_build_compiles_and_packs_and_keeps_the_names(self):
        self.assertIn("'resolve', 'build', 'bundle'", (ROOT / 'tools/release/build.py').read_text())
        for path in (ROOT / 'tools').rglob('*.py'): self.assertNotIn('path-minification', path.read_text(), path)


if __name__ == '__main__':
    unittest.main()
