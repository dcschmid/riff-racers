-- Riff Rewind strategy highlights: the pit decisions that changed a race. It adds NO recording of its own - it only looks at events
-- and a handful of scalars (session.pit_log, positions, tyre condition) and asks the existing bounded recorder for a clip when a
-- tactical moment is clear. A highlight exists only in the recorder's short ring buffer and its few clips (rewind/recorder.lua) and
-- is written to disk only when the player asks for it (rewind/storage.lua). Moments:
--   undercut    a driver that stopped first is ahead of a rival that was ahead of it before both stopped (the rival's rejoin)
--   overcut     a driver that stayed out longer is ahead of a rival that was ahead of it before both stopped
--   gamble      a driver took RAIN/FROST on a road that turned that way and has gained places 30 s after rejoining
--   bad_stop    a stop that dropped a driver several places more than the assistant's own estimate said
--   damage_loss serious tyre damage that cost places in the next 25 s
--   tyre_pass   a final-lap overtake by the driver on clearly fresher rubber
--   rival_split two rivals that chose differently (one stopped, one stayed out) and the order between them changed
local events=require "game.core.audio.events"
local data=require "game.content.foundation.pitstop"
local H=data.highlights
if not H then return {bind=function() end,step=function() end,pass=function() end} end
local M={}
local function ahead_of(s,a,b) return (s.race.drivers[a].progress or 0)>(s.race.drivers[b].progress or 0) end
local function pending(r,item) r.tactics=r.tactics or {};r.tactics[#r.tactics+1]=item end
local function rival_value(s,a,b)
    local row=s.rivalry and s.rivalry.rows[a] and s.rivalry.rows[a][b]
    return row and row.v or 0
end
-- The stop of the same lap window before `entry` by another driver (merged already), the one an undercut/overcut is measured against.
local function exchange(s,r,entry,emit)
    local per_lap=#s.race.track.checkpoints
    for _,other in ipairs(s.pit_log) do
        if other~=entry and other.merged_at and other.merged_at<=entry.merged_at and math.abs(other.lap-entry.lap)<=H.stop_window then
            -- before both stops: who was ahead (positions at their entries; the earlier stopper's entry is the older)
            local a,b=other.id,entry.id                                       -- a stopped first, b has just rejoined
            local b_was_ahead=entry.place<other.place
            local a_was_ahead=other.place<entry.place
            if b_was_ahead and ahead_of(s,a,b) then emit(s,"undercut",a,b,H.score_bonus)
            elseif a_was_ahead and ahead_of(s,b,a) then emit(s,"overcut",b,a,H.score_bonus) end
        end
    end
    return per_lap
end
function M.bind(s,r,emit)
    local function on(name,fn) events.on(s.bus,name,function(d) if not r.closed and s.race.phase=="racing" then fn(d) end end) end
    on("pit_stop_done",function(d)
        local entry=d.entry
        local id=entry.id
        exchange(s,r,entry,emit)
        -- a stop that cost more than it should have
        local lost=(entry.place_merge or entry.place)-entry.place
        if lost>=H.bad_stop_places+(entry.expected_loss or 0) then emit(s,"bad_stop",id) end
        -- outcomes that need time: the weather call and the rival split
        local took_weather=entry.compound_to and entry.compound_to~=entry.compound_from and (entry.compound_to=="wet" or entry.compound_to=="snow")
        if took_weather then pending(r,{kind="gamble",id=id,at=s.race.elapsed+H.evaluate_after*10,place=entry.place_merge or entry.place}) end
        for j=1,#s.karts do
            if j~=id and rival_value(s,id,j)>=data.tactics.rival_value then
                pending(r,{kind="rival_split",id=id,other=j,at=s.race.elapsed+H.evaluate_after*10,before=ahead_of(s,id,j),stops=#s.pit_log})
            end
        end
    end)
    on("tyre_damage",function(d)
        if d.serious then pending(r,{kind="damage_loss",id=d.driver_id,at=s.race.elapsed+25,place=s.race.drivers[d.driver_id].position}) end
    end)
end
-- Called by detect.lua when it found a pass: a final-lap pass by the driver on clearly fresher rubber is a tyre-strategy highlight.
function M.pass(s,id,other,emit)
    local a,b=s.karts[id].tyres,s.karts[other].tyres
    if not a or not b then return end
    local last=s.race.drivers[id].laps>=s.track.laps-1
    if last and a.condition-b.condition>=.2 and (s.pit_log and #s.pit_log>0) then emit(s,"tyre_pass",id,other,H.score_bonus) end
end
-- Once per step: the pending outcomes whose time has come.
function M.step(s,r,emit)
    local list=r.tactics
    if not list or #list==0 then return end
    local now=s.race.elapsed
    for i=#list,1,-1 do
        local p=list[i]
        if now>=p.at then
            local d=s.race.drivers[p.id]
            if p.kind=="gamble" and d.position<=p.place-H.gamble_places then emit(s,"gamble",p.id)
            elseif p.kind=="damage_loss" and d.position-p.place>=H.damage_places then emit(s,"damage_loss",p.id)
            elseif p.kind=="rival_split" then
                local after=ahead_of(s,p.id,p.other)
                local other_stops=0
                for _,e in ipairs(s.pit_log) do if e.id==p.other then other_stops=other_stops+1 end end
                -- one of them stopped, the other did not (or later), and the order between them changed
                if after~=p.before and other_stops==0 then emit(s,"rival_split",p.id,p.other,H.score_bonus) end
            end
            table.remove(list,i)
        end
    end
end
return M
