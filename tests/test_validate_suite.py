"""Guards the parallel Lua suite of ./tools/validate (tools/validation/lua_modules.py, lua_suite.py).

The module lists used to be two long `require` strings; they are plain tuples now and one Lua state per module runs in a process pool. These
tests make sure the split keeps the old coverage: every listed module exists, nothing is listed twice, the slow set only names real modules,
and the per-track shards of tests/tracks.lua cover exactly the tracks of the registry.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/validation"))
import lua_modules
import lua_suite


class LuaSuiteLists(unittest.TestCase):
    def test_every_listed_module_exists_once(self):
        listed = list(lua_modules.CORE) + list(lua_modules.UI)
        self.assertEqual(len(listed), len(set(listed)), "a module is listed twice")
        for name in listed:
            self.assertTrue((ROOT / "tests" / (name + ".lua")).is_file(), "tests/%s.lua is listed but missing" % name)

    def test_slow_set_names_real_modules(self):
        known = set(lua_modules.CORE) | set(lua_modules.UI) | {"gameplay"}
        self.assertEqual(set(lua_modules.SLOW) - known, set())

    def test_old_coverage_is_kept(self):
        # (Sprint 6.5, package 6.5.18: optional_worlds is the 195th module; package 6.5.17: ui_curved_text is the 194th module; package 6.5.15: body_correction is the 193rd module; package 6.5.12: animation_layers is the 192nd module; 2027-01-01: rewind_isolation and track_nearest, which nothing ran before, are the 190th and 191st module; Sprint 6.5: render_targets, shadow_rate, weather_atmosphere_render, camera_chase and lua_vm are the 185th to 189th module; Sprint 6.5: renderer_choice is the 184th module; Sprint 6 F05-T15: frostfire_leads is the 183rd module; Sprint 6 F05-T14: frostfire_surfaces is the 182nd module; Sprint 6 F05-T12: frostfire_cinder is the 181st module; Sprint 6 F05-T11: frostfire_icefall is the 180th module; Sprint 6 F05-T10: frostfire_winds is the 179th module; Sprint 6 F05-T09: frostfire_thermal is the 178th module; Sprint 6 F05-T06: frostfire_vents is the 177th module; Sprint 6 T04-T14: thunderforge_surfaces is the 176th module; Sprint 6 T04-T11: thunderforge_sweepers is the 175th module; Sprint 6 T04-T10: thunderforge_steam is the 174th module; Sprint 6 T04-T09: thunderforge_coils is the 173rd module; Sprint 6 T04-T06: thunderforge_stormwalk is the 172nd module; Sprint 6 C03-T14: cathedral_surfaces is the 171st module; Sprint 6 C03-T12: cathedral_drips is the 170th module; Sprint 6 C03-T11: cathedral_shutters is the 169th module; Sprint 6 C03-T10: cathedral_fog is the 168th module; Sprint 6 C03-T09: hazard_orientation is the 167th module; Sprint 6 R02-T14: razorline_surfaces is the 166th module; Sprint 6 R02-T12: razorline_rivets is the 165th module; Sprint 6 R02-T11: razorline_sliders is the 164th module; Sprint 6 R02-T10: razorline_gravel is the 163rd module; Sprint 6 R02-T09: razorline_shutters is the 162nd module; Sprint 6 R02-T05: razorline_cutline is the 161st module; Sprint 6 G06: grip_contract is the 160th module; Sprint 6 G04: hazard_contract is the 159th module; Sprint 6 G03: lap_integrity and recovery_zones are the 157th and 158th module
        # (Sprint 5 S5-34: pit_input is the 156th module; Sprint 5 S5-33: rewind_events is the 155th module; Sprint 5 S5-32: finish_integrity is the 154th module; Sprint 5 S5-30: fairness_audit is the 153rd module; Sprint 5 S5-26: route_progress is the 152nd module; Sprint 5 S5-20: track_elements is the 151st module; Sprint 5 S5-19: pit_individual is the 150th module; Sprint 5 S5-18: pit_tactics is the 149th module; Sprint 5 S5-17: pit_advice is the 148th module; Sprint 5 S5-16: pit_service is the 147th module; Sprint 5 S5-15: pit_lane is the 146th module; Sprint 5 S5-14: race_length is the 145th module; Sprint 5 S5-13: wet_line is the 144th module; Sprint 5 S5-11: tyre_model is the 143rd module; Sprint 5 S5-10: feedback_sync is the 142nd module; Sprint 5 S5-09: impact_feel is the 141st module; Sprint 5 S5-08: drift_feel is the 140th module; Sprint 5 S5-07: grip_surfaces is the 139th module; Sprint 5 S5-06: steering_feel is the 138th module; Sprint 5 S5-05: longitudinal_feel is the 137th module; Alpha 15: save_compat is the 136th module; Alpha 14: update_check is the 135th module; Alpha 02: pit_bay_route is the 134th module; Sprint 3 AP-15: vfx_forge is the 124th module, AP-16: vfx_frost the 125th, AP-16 follow-up: vfx_fall_dust the 126th, AP-17: vfx_crowd the 127th, AP-18: vfx_stage the 128th, AP-19: vfx_lod the 129th, AP-20: vfx_comfort the 130th, AP-21: vfx_visibility the 131st, AP-22: perf_benchmark the 132nd, AP-23: vfx_playback the 133rd)
        # 104 modules + tests/gameplay.lua + the two shell contract files made the old 106-module gate; hud_detail (UI sprint 2b) is the 105th, ui_kit (UI sprint 2, package 01) the 106th, ui_focus (package 02) the 107th and ui_layout (package 03) the 108th and ui_text_fit (package 03 follow-up) the 109th and ui_main_menu (package 04) the 110th and ui_driver_select (package 05) the 111th and grid_tyre_input (package 07) the 112th and grid_hold (package 07 follow-up) the 113th and hud_tactics (package 10) the 114th and settings_persistence (package 16) the 115th and ui_calm (package 17) the 116th and track_material (Sprint 3 / AP-08) the 117th and vfx_sparks (Sprint 3 / AP-09) the 118th and vfx_jumps (Sprint 3 / AP-10) the 119th and vfx_priority (Sprint 3 / AP-11) the 120th and vfx_arena (Sprint 3 / AP-12) the 121st and vfx_razor (Sprint 3 / AP-13) the 122nd and vfx_depth (Sprint 3 / AP-14) the 123rd.
        self.assertEqual(len(lua_modules.CORE) + len(lua_modules.UI), 195)
        labels = [job[0] for job in lua_suite.build_jobs([], "", quick=False)]
        self.assertIn("gameplay", labels)
        self.assertIn("shell", labels)
        # syntax+world, gameplay, shell and 133 modules, of which `tracks` is the six shard jobs instead of one.
        self.assertEqual(len(labels), 3 + 195 - 1 + len(lua_modules.TRACK_SHARDS))

    def test_quick_leaves_out_only_the_slow_set(self):
        full = {job[0].split(":")[0] for job in lua_suite.build_jobs([], "", quick=False)}
        quick = {job[0].split(":")[0] for job in lua_suite.build_jobs([], "", quick=True)}
        self.assertEqual(full - quick, set(lua_modules.SLOW))
        self.assertEqual(quick - full, set())

    def test_track_shards_cover_the_registry(self):
        code, output, _ = lua_suite.run_source(
            lua_suite.PRELUDE + "package.path='./?.lua;'..package.path\n"
            "for _,e in ipairs(require('game.content.catalog').tracks) do print('TRACK_ID', e.id) end")
        self.assertEqual(code, 0, output)
        ids = [line.split("\t")[1] for line in output.splitlines() if line.startswith("TRACK_ID")]
        self.assertTrue(ids)
        self.assertEqual(sorted(lua_modules.TRACK_SHARDS), sorted(ids + ["cups"]),
                         "add the new track id to lua_modules.TRACK_SHARDS, or the full gate skips its simulation checks")

    def test_every_shard_job_selects_its_track(self):
        jobs = dict(lua_suite.build_jobs([], "", quick=False))
        for shard in lua_modules.TRACK_SHARDS:
            self.assertIn('RIFF_TRACKS_ONLY="%s"' % shard, jobs["tracks:" + shard])
        self.assertNotIn("tracks", jobs)

    def test_depth_is_one_lap_unless_deep(self):
        smoke = dict(lua_suite.build_jobs([], "", quick=False))["tracks:iron_chorus"]
        deep = dict(lua_suite.build_jobs([], "", quick=False, deep=True))["tracks:iron_chorus"]
        self.assertIn('RIFF_TRACKS_DEPTH="smoke"', smoke)
        self.assertIn('RIFF_TRACKS_DEPTH="deep"', deep)


if __name__ == "__main__":
    unittest.main()
