import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/validation'))
from lua import run
class RewindTests(unittest.TestCase):
    def test_runtime_contract(self):
        self.assertEqual(run((ROOT/'tests/rewind.lua').read_text()),0)

    def test_flow_contract(self):
        self.assertEqual(run((ROOT/'tests/rewind_flow.lua').read_text()),0)

    def test_ui_contract(self):
        self.assertEqual(run((ROOT/'tests/rewind_ui.lua').read_text()),0)

    def test_storage_contract(self):
        self.assertEqual(run((ROOT/'tests/rewind_storage.lua').read_text()),0)

    def test_all_tracks_and_difficulties(self):
        self.assertEqual(run((ROOT/'tests/rewind_formats.lua').read_text()),0)

    def test_reconnect_and_input(self):
        self.assertEqual(run((ROOT/'tests/rewind_input.lua').read_text()),0)

    def test_music_routing(self):
        fixture=(ROOT/'tests/music.lua').read_text()
        self.assertEqual(run(fixture+'\n'+(ROOT/'tests/rewind_music.lua').read_text()),0)
