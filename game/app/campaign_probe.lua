-- Probe-only helpers (racing.menu_probe=1): seed synthetic finishes through the real campaign rules and
-- describe stored progress for the log. racing.menu_campaign="iron_chorus:1,razorline_riot:4" applies a
-- 1st place on Iron Chorus and a 4th on Razorline Riot, in that order. Never active in normal play.
local campaign=require "game.core.progression.campaign"
local catalog=require "game.content.catalog"
local M={}
function M.seed(profile,spec)
    for id,position in (spec or ""):gmatch("([%w_]+):(%d+)") do
        local track=catalog.track(id)
        if track then campaign.apply(profile,{track_id=id,player_position=tonumber(position)},catalog.track_ids(track.world_id)) end
    end
end
-- racing.menu_coop_tour="2:47" seeds a saved co-op tour with 2 finished legs and 47 team points, so Co-op Select shows
-- RESUME TOUR. It lives in the throwaway probe profile only; nothing here races or saves.
function M.seed_tour(profile,spec)
    local legs,points=(spec or ""):match("^(%d+):(%d+)$")
    if not legs then return end
    local tour=require "game.core.coop.tour"
    local ids=tour.tracks("metal_world_1")
    local run=tour.start(profile,"metal_world_1",profile.difficulty,profile.assists or {},{})
    for i=1,math.min(tonumber(legs),#ids-1) do run.legs[i]={race_id="probe"..i,track_id=ids[i],p1_points=0,p2_points=0,riff_score=0,fans=0} end
    run.team_points=tonumber(points)
end
-- racing.menu_series="valid" | "roster" | "tracks" | "partial:N[:dnf]" | "done" | "damaged" seeds a World Championship in the throwaway probe profile (packages 04 and 08):
--   valid   a fresh series (race 1 of 5) that CONTINUE CHAMPIONSHIP can resume
--   roster  the same series, but one of its twelve drivers no longer exists (a save from before a roster change)
--   tracks  the same series, but its first two tracks swapped (a save from before the world's track list changed)
-- roster and tracks are refused by the championship flow when resumed (game/app/championship_flow.lua continue()).
--   roster:N / tracks:N  the same refusals after N finished races (1..4): a series with results that cannot be continued. The classifications stay
--                        consistent with the saved roster, so the loader keeps the series valid (an inconsistent one would become `recovery`).
--   partial:N[:dnf]  the same series after N finished races (1..4, package 08): the real manager.accept classifies each race, so points, table and route
--                    come from the production rules. The player (the first driver of the grid) finishes 2nd, 4th, 1st, 6th, 3rd; ":dnf" makes race 2 a DNF.
--   done              all five races finished: the series is complete (champion decided, career bucket written by the real rules)
--   damaged           the saved series fails validation: it is moved to championships.recovery (what the load does with a damaged save), no active series
local PLAYER_PLACE={2,4,1,6,3}
local function finish_races(profile,run,count,dnf_race)
    local rules=require "game.core.race.championship"
    local manager=require "game.core.championship.manager"
    local difficulty=require "game.core.race.difficulty"
    local ids=rules.grid();local player=run.driver_id
    local others={};for _,id in ipairs(ids) do if id~=player then others[#others+1]=id end end
    for race=1,count do
        local place=PLAYER_PLACE[race];local out={}
        local lost=race==dnf_race
        if lost then place=#ids end
        local shift=race-1;local n=0
        for position=1,#ids do
            if position~=place then
                n=n+1;out[#out+1]={driver_id=others[(n-1+shift)%#others+1],position=position,status="finished",total_time=200+position,championship_points=rules.score(position,"finished")}
            end
        end
        out[#out+1]={driver_id=player,position=place,status=lost and "dnf" or "finished",total_time=lost and 0 or 200+place,championship_points=rules.score(place,lost and "dnf" or "finished")}
        local result={standings=out,difficulty=run.difficulty,world_id=run.world_id,track_id=manager.next(run),lap_count=difficulty.get(run.difficulty).lap_count,
            mode="solo",finalized=true,race_id=manager.race_id(run),championship={instance_id=run.instance_id,race_index=race},driver_id=player}
        assert(manager.accept(profile,result))
    end
end
function M.seed_series(profile,spec)
    local kind,count,flag=(spec or ""):match("^(%a+):?(%d*):?(%a*)$")
    if kind~="valid" and kind~="roster" and kind~="tracks" and kind~="partial" and kind~="done" and kind~="damaged" then return end
    local worlds=require "game.core.championship.worlds"
    local rules=require "game.core.race.championship"
    local manager=require "game.core.championship.manager"
    local world=assert(worlds.available()[1],"no installed world").world_id
    local run=assert(manager.start(profile,world,rules.grid()[1],profile.difficulty,true))
    local function driven() return math.max(1,math.min(4,tonumber(count) or 2)) end
    if kind=="roster" then
        if count~="" then finish_races(profile,run,driven()) end
        local gone=run.driver_ids[#run.driver_ids]
        run.driver_ids[#run.driver_ids]="probe_removed_driver"
        -- the departed driver keeps his saved classifications (the loader accepts exactly that); the roster just cannot field him any more
        for _,result in ipairs(run.results) do for _,row in ipairs(result.rows) do if row.driver_id==gone then row.driver_id="probe_removed_driver" end end end
    elseif kind=="tracks" then
        run.track_ids[1],run.track_ids[2]=run.track_ids[2],run.track_ids[1]
        if count~="" then finish_races(profile,run,driven()) end      -- after the swap: the races are driven in the series' own order
    elseif kind=="partial" then finish_races(profile,run,driven(),flag=="dnf" and 2 or nil)
    elseif kind=="done" then finish_races(profile,run,5)
    elseif kind=="damaged" then
        finish_races(profile,run,2)
        profile.championships.active[world]=nil
        run.results[2].rows[1]=nil      -- an incomplete classification: the loader's validation refuses exactly this and keeps the data as recovery
        profile.championships.recovery[world]=run
    end
end
-- racing.menu_savefail=1 makes saving the profile fail (a read-only or full profile folder), so resuming a series is refused with "Saving unavailable".
function M.seed_save_failure(spec)
    if spec=="1" then require("game.app.preferences").save=function() return false end end
end
-- racing.menu_reduced=1 turns REDUCED MOTION on in the probe profile, 2 REDUCED STAGE FLASHES, 3 both; true when it turned one on (the caller applies the
-- preferences again). Development only.
function M.seed_reduced(profile,spec)
    local motion,flashes=spec=="1" or spec=="3",spec=="2" or spec=="3"
    if not motion and not flashes then return false end
    local schema=require("game.core.preferences.schema")
    if motion then schema.set(profile,"accessibility.reduced_motion",true) end
    if flashes then schema.set(profile,"accessibility.reduced_flashing",true) end
    return true
end
-- "iron_chorus=completed:2:silver razorline_riot=unlocked:-:- ... world:metal=perfect" for every registered track and world.
function M.describe(profile)
    local out={}
    for _,world in ipairs(catalog.worlds) do
        local ids=catalog.track_ids(world.id)
        for i,id in ipairs(ids) do
            local best,trophy=campaign.best(profile,id)
            out[#out+1]=string.format("%s=%s:%s:%s",id,campaign.status(profile,ids,i),best or "-",trophy or "-")
        end
        local w=campaign.world_state(profile,ids,world.id)
        out[#out+1]="world:"..world.id.."="..(w.perfect and "perfect" or w.complete and "complete" or "open")
    end
    return table.concat(out," ")
end
return M
