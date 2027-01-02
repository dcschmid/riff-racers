"""The Lua test modules of ./tools/validate and how they are grouped.

Until UI sprint 2 these lists were two long `require` strings inside validate.py and all modules ran one after another in two shared Lua
states. Every module also passes on its own (measured 2026-11-12, 106 of 106), so they now run in separate Lua states in parallel
(lua_suite.py); the lists below are exactly the old ones (tests/test_validate_suite.py pins that against the files in tests/).

CORE modules ran in the old gameplay chunk (after tests/gameplay.lua), UI modules in the old shell chunk (after tests/shell.lua and
tests/input_devices.lua). 'gameplay' in SLOW is tests/gameplay.lua itself. SLOW is what a module needs 30 s or more for (isolated run, 6 in parallel, nice 19): the simulation soak tests.
`./tools/validate --quick` skips them; the full gate and every release run them.
"""
CORE=(
    'polish', 'world_life', 'racers', 'roster', 'track_features', 'lap_budget', 'foundation', 'championship',
    'championship_commit', 'competitive_ai', 'final_polish', 'race_polish', 'race_intro', 'race_intro_shell',
    'ai_random', 'ai_calibration', 'rivalry', 'pitstop', 'pit_bay_route', 'surface_lines', 'forecast', 'tyre_damage', 'tyre_choice',
    'strategy', 'tactics_highlights', 'revenge', 'human_benchmark', 'automation_bridge', 'devtools', 'audio',
    'elevation', 'hazards', 'hazard_contract', 'hazard_orientation', 'cathedral_fog', 'cathedral_shutters', 'cathedral_drips', 'cathedral_surfaces', 'zones', 'longitudinal_feel', 'steering_feel', 'grip_surfaces', 'grip_contract', 'drift_feel', 'impact_feel', 'body_correction', 'feedback_sync', 'tyre_model', 'wet_line', 'race_length', 'pit_lane', 'pit_service', 'pit_advice', 'pit_tactics', 'pit_individual', 'track_elements', 'route_progress', 'lap_integrity', 'recovery_zones', 'fairness_audit', 'finish_integrity', 'rewind_events', 'pit_input', 'tracks', 'razorline_cut', 'razorline_cutline', 'razorline_shutters','razorline_gravel','razorline_sliders', 'razorline_rivets', 'razorline_surfaces', 'razorline_circuit', 'razorline_pit',
    'razorline_exploit', 'cathedral_circuit', 'cathedral_cuts', 'cathedral_pit', 'cathedral_exploit',
    'thunderforge_circuit', 'thunderforge_cuts', 'thunderforge_stormwalk', 'thunderforge_coils', 'thunderforge_steam', 'thunderforge_sweepers', 'thunderforge_surfaces', 'thunderforge_pit', 'thunderforge_exploit', 'frostfire_circuit',
    'frostfire_cuts', 'frostfire_pit', 'frostfire_exploit', 'frostfire_world', 'frostfire_vents', 'frostfire_thermal', 'frostfire_winds', 'frostfire_leads', 'frostfire_icefall', 'frostfire_cinder', 'frostfire_surfaces', 'iron_chorus', 'iron_chorus_pit',
    'iron_chorus_exploit', 'offtrack', 'coop', 'campaign', 'optional_worlds', 'releases', 'driver_motion', 'animation_layers', 'reactions',
    'reactions_isolation', 'rewind_isolation', 'track_nearest', 'racers_view', 'racers_tyres', 'track_material', 'vfx_sparks', 'vfx_jumps', 'vfx_priority', 'vfx_arena', 'vfx_razor', 'vfx_depth', 'vfx_forge', 'vfx_frost', 'vfx_fall_dust', 'vfx_crowd', 'vfx_stage', 'vfx_lod', 'vfx_comfort', 'vfx_visibility', 'perf_benchmark', 'vfx_playback', 'audio_tyres', 'graphics_quality', 'display_mode', 'look',
    'weather_model', 'weather_timeline', 'weather_gameplay', 'weather_isolation', 'weather_ai', 'weather_fx',
    'weather_gpu', 'weather_audio', 'weather_dry_identity', 'weather_puddle_ai', 'weather_snow_kinds',
    'weather_hydro', 'weather_look', 'weather_perf', 'weather_progression', 'weather_scenarios', 'weather_debug',
    'weather_atmosphere',
)
UI=(
    'championship_navigation', 'championship_setup', 'championship_hub', 'championship_finish', 'ui_motion',
    'ui_accessibility', 'ui_contrast', 'select_model', 'setup_model', 'results_model', 'hud_ui', 'hud_model',
    'hud_map', 'hud_shapes', 'hud_detail', 'hud_tactics', 'pause_model', 'settings_model', 'renderer_choice', 'render_targets', 'shadow_rate', 'weather_atmosphere_render', 'camera_chase', 'lua_vm', 'settings_persistence', 'controls_model', 'credits_ui', 'lobby_model',
    'lobby_router', 'ui_kit', 'ui_focus', 'ui_layout', 'ui_text_fit', 'ui_curved_text', 'ui_main_menu',
    'ui_driver_select', 'grid_tyre_input', 'grid_hold', 'ui_calm', 'update_check', 'save_compat',
)
# Seconds measured on 2026-11-12 (isolated run, 6 modules in parallel at nice 19, Radeon 890M host capped at 2 GHz).
SLOW={
    'tracks': 2903,
    'lap_budget': 231,
    'fairness_audit': 105,
    'reactions_isolation': 179,
    'weather_dry_identity': 140,
    'cathedral_pit': 119,
    'frostfire_pit': 103,
    'iron_chorus_pit': 96,
    'revenge': 96,
    'razorline_pit': 96,
    'thunderforge_pit': 82,
    'frostfire_world': 70,
    'hud_model': 70,
    'frostfire_circuit': 63,
    'cathedral_circuit': 51,
    'thunderforge_circuit': 49,
    'gameplay': 47,
    'rewind_isolation': 42,
    'frostfire_leads': 35,
    'frostfire_cuts': 31,
}
# tests/tracks.lua alone is 2903 s of simulation (five tracks, each a full AI field plus a dozen lap runs), longer than everything else
# together. It reads the global RIFF_TRACKS_ONLY: one process per track and one for the championship configuration checks ('cups').
# tests/test_validate_suite.py pins this list against the track registry, so a new track cannot silently go unchecked.
TRACK_SHARDS=('iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run', 'cups')
