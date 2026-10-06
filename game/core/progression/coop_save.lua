local M={}
local function map(v) return type(v)=="table" and v or {} end
local function number(v) return type(v)=="number" and v==v and v>=0 and v<1e12 and v or 0 end
local function records(source,record)
    local out={}
    for id,value in pairs(map(source)) do
        if type(id)=="string" and type(value)=="table" then
            local tiers={};for key,r in pairs(map(value.difficulties)) do if type(key)=="string" then tiers[key]=record(r) end end
            out[id]={overall=record(value.overall),difficulties=tiers}
        end
    end
    return out
end
local function run(value)
    if type(value)~="table" or type(value.id)~="string" or type(value.run_id)~="string" then return end
    local config=require "game.content.foundation.coop"
    local definition=config.tours[value.id];if not definition then return end
    local tracks=require("game.content.foundation.championships")[definition.championship].races
    local r={id=value.id,run_id=value.run_id,difficulty=require("game.core.race.difficulty").get(value.difficulty).id,
        assists=map(value.assists),humans={},legs={},p1_points=0,p2_points=0,team_points=0,riff_score=0,fans=0,rewards={}}
    local roster=require "game.content.racers"
    for _,a in ipairs(require("game.content.foundation.progression").assists) do
        if type(r.assists[a.id])~="boolean" then r.assists[a.id]=a.default end
    end
    for i=1,2 do
        local h=map(map(value.humans)[i]);local default=require("game.content.racers").entries[i]
        r.humans[i]={player_slot=i,driver_id=roster.drivers[h.driver_id] and h.driver_id or default.driver,kart_id=roster.karts[h.kart_id] and h.kart_id or default.kart}
    end
    for i,leg in ipairs(map(value.legs)) do
        if i>#tracks or type(leg)~="table" or leg.track_id~=tracks[i] or type(leg.race_id)~="string" then return end
        local l={race_id=leg.race_id,track_id=leg.track_id,p1_points=number(leg.p1_points),p2_points=number(leg.p2_points),riff_score=number(leg.riff_score),fans=number(leg.fans)}
        r.legs[i]=l;r.p1_points=r.p1_points+l.p1_points;r.p2_points=r.p2_points+l.p2_points
        r.riff_score=r.riff_score+l.riff_score;r.fans=r.fans+l.fans
    end
    r.team_points=r.p1_points+r.p2_points
    for id,owned in pairs(map(value.rewards)) do if type(id)=="string" and owned==true then r.rewards[id]=true end end
    r.championship={id=r.id,races={},standings={}}
    for _,leg in ipairs(r.legs) do r.championship.races[leg.race_id]=leg.track_id end
    for id,s in pairs(map(map(value.championship).standings)) do
        if type(id)=="string" and type(s)=="table" and roster.drivers[s.driver_id] then
            r.championship.standings[id]={entrant_id=id,driver_id=s.driver_id,points=number(s.points),wins=number(s.wins),podiums=number(s.podiums)}
        end
    end
    r.completed=#r.legs==#tracks;r.rating="Completed"
    for _,tier in ipairs(definition.thresholds) do if r.team_points>=tier.points then r.rating=tier.name end end
    return r
end
function M.sanitize(data,record)
    local c=map(data.coop_records);local players=map(c.players)
    local out={players={records(players[1],record),records(players[2],record)},teams=records(c.teams,record)}
    local t=map(data.coop_tours);local tours={active=run(t.active),completed={}}
    if tours.active and tours.active.completed then tours.active=nil end
    for id,value in pairs(map(t.completed)) do
        if type(id)=="string" then
            local tiers={}
            for tier,v in pairs(map(value)) do local r=run(v);if r and r.completed then tiers[tier]=r end end
            tours.completed[id]=tiers
        end
    end
    return out,tours
end
return M
