-- Opt-in evidence for the actual engine preference journey; absent in release builds.
local M={}
function M.report(p)
    if require("game.core.build_info").dev_config("racing.settings_probe","0")~="1" then return end
    local store=require("game.core.progression.profile")
    print("SAVE_STATE version="..tostring(p.version).." read_only="..tostring(store.read_only).." kind="..tostring(store.error_kind).." recovery="..tostring(store.recovery_available).." master="..tostring(p.master).." fans="..tostring(p.fans)
        .." quality="..tostring(require("game.core.preferences.schema").get(p,"graphics.quality")).." campaign="..tostring(p.campaign and p.campaign.tracks and p.campaign.tracks.iron_chorus and p.campaign.tracks.iron_chorus.best_position))
    print("SHELL_PREFERENCES "..json.encode({preferences=p.preferences,master=p.master,music=p.music,sfx=p.sfx,ambience=p.ambience,ui=p.ui,
        fans=p.fans,intro_seen=p.intro_seen,seen_intros=p.seen_intros,assists=p.assists,
        progress={difficulty=p.difficulty,records=p.records,unlocks=p.unlocks,campaign=p.campaign,
            awarded=p.awarded,coop_records=p.coop_records,coop_tours=p.coop_tours}}))
end

-- Development only (racing.settings_probe=1 racing.settings_save=hostile|old|partial): before the profile is loaded, writes a damaged or historical save for
-- the profile named by racing.preferences, so the real engine loads it through the real migration and validation (UI sprint 2, package 16). A restart keeps the
-- file the first run left: nothing is written when a save already exists.
local function hostile()
    return {version=5,fans=1234,intro_seen=true,difficulty="headliner",
        master=7,music=-3,sfx="loud",ambience=0/0,ui=math.huge,
        preferences={version=1,
            audio={menu_music="yes",dynamic_music=0,mute_unfocused={},reduced_dynamics=7,stereo_width={},engine_level="LOUD"},
            controls={steering_deadzone=99,throttle_deadzone="x",brake_deadzone=-1,sensitivity=0/0,response="TURBO",bindings="broken"},
            graphics={quality="MAXIMUM",display_mode=7,dynamic_resolution=false,vsync="on",frame_limit=1000,render_scale=-5},
            gameplay={race_intro=1,speed_effects="HUGE",character_reactions={}},
            accessibility={hud_scale=500,high_contrast="true",reduced_flashing=1,reduced_fog="x",reduced_motion=2,hud_detail="TINY"}}}
end
local SAMPLES={
    hostile=hostile,
    -- A schema 1 save from before progression existed: only the five mixer levels and the intro flag (no `version` key at all).
    old=function() return {master=.42,music=.5,sfx=.25,ambience=.9,ui=.1,deadzone=.15,intro_seen=true} end,
    -- Current schema, a few real choices, retired and unknown keys, and no other category at all.
    partial=function() return {version=5,fans=77,preferences={graphics={quality="HIGH",render_scale=75,bloom=true,particles="LOW"},
        accessibility={reduced_motion=true,unknown_future_option=3},audio={menu_music=false,reduced_dynamics="STRONG",stereo_width="NARROW",engine_level="60%"}}} end,
}
-- ALPHA-15: the synthetic historical profiles (game/app/save_fixtures.lua) and a file that sys.load cannot read.
for _,name in ipairs(require("game.app.save_fixtures").names) do SAMPLES[name]=function() return require("game.app.save_fixtures")[name]() end end
function M.seed_save(spec)
    if spec=="" or require("game.core.build_info").dev_config("racing.settings_probe","0")~="1" then return end
    local path=require("game.core.progression.profile").path()
    local existing=io.open(path,"rb");if existing then existing:close();return end                  -- a restart keeps the file the first run left (also a damaged one)
    if spec=="corrupt" then
        print("SHELL_SETTINGS_SEED corrupt")
        local f=io.open(path,"wb");if f then f:write("\0\1 not a Defold table \255\254");f:close() end;return
    end
    if not SAMPLES[spec] then return end
    print("SHELL_SETTINGS_SEED "..spec)
    sys.save(path,SAMPLES[spec]())
end
return M
