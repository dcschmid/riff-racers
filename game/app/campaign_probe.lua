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
