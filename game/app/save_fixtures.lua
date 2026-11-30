-- SYNTHETIC save fixtures (ALPHA-15): hand-made shapes of every historical profile schema plus two hostile ones. No player data, no real names or times; the numbers are
-- round on purpose. Used by tests/save_compat.lua and, in development builds only, by the settings probe (racing.settings_save=v1|v2|v3|v4|newer|invalid).
-- A schema 5 profile is not stored here: the tests build it with the real code (profile.sanitize + manager.start), so it can never drift from the game.
local M={}
-- Schema 1: before progression existed. No `version` key at all: only the five mixer levels, the stick deadzone and the intro flag.
function M.v1() return {master=.42,music=.5,sfx=.25,ambience=.9,ui=.1,deadzone=.15,intro_seen=true} end
-- Schema 2: progression, rewards and records.
function M.v2()
    local d=M.v1()
    d.version=2;d.fans=1500;d.difficulty="opening_act";d.assists={auto_recovery=false,track_guidance=true}
    d.records={iron_chorus={overall={best_total=93.5,best_lap=30.25,best_rating="A",best_position=2,total_laps=3,totals={["3"]=93.5}},
        difficulties={headliner={best_total=95,best_lap=31}}}}
    d.unlocks={tracks={razorline_riot=true},karts={}};d.challenges={iron_chorus={first_win=true}};d.awarded={welcome=true};d.seen_intros={iron_chorus=true}
    return d
end
-- Schema 3: cooperative records stay separate from solo records.
function M.v3() local d=M.v2();d.version=3;d.coop_records={players={{},{}},teams={}};d.coop_tours={};return d end
-- Schema 4: sequential campaign progression and trophies.
function M.v4() local d=M.v3();d.version=4;d.campaign={tracks={iron_chorus={best_position=2}},unlocked={razorline_riot=true},worlds={}};return d end
-- A profile written by a game that is newer than this one: a higher schema number and fields nobody here knows.
function M.newer() local d=M.v4();d.version=99;d.fans=4242;d.future_progress={season=7,pass={tier=12}};return d end
-- A version that is not a schema number at all.
function M.invalid() local d=M.v4();d.version="five";return d end
M.names={"v1","v2","v3","v4","newer","invalid"}
return M
