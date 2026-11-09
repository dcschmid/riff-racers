-- Observe the existing pit machine. A normal stop is provisional until a real stable strategy gain.
local C=require "game.core.rewind.config"
local M={}
local function racing(k) return not k.pit or k.pit.state=="RACING" end
local function clip(s,id,time)
    for _,c in ipairs(s.rewind.clips) do if c.kind=="pit" and c.driver==id and c.time==time then return c end end
end
function M.release(s,d,emit)
    local id=d.driver_id;local p=s.karts[id].pit
    if not p or not p.fitted or not p.duration then return end
    local marks=s.rewind.pitmarks;local m=marks[id] or {entry=s.race.elapsed,position=s.race.drivers[id].position,ahead={}}
    marks[id]=m;m.release=s.race.elapsed;m.fitted=true;m.compound_after=s.karts[id].tyres and s.karts[id].tyres.compound
    local fast=p.duration<=C.fast_pit_seconds
    emit(s,"pit",id,nil,fast and 0 or C.minimum-C.scores.pit)
    for _,c in ipairs(s.rewind.clips) do
        if c.kind=="pit" and c.driver==id and math.abs(c.time-s.race.elapsed)<.05 then
            c.provisional=not fast;c.strategy=fast and "fast_service" or nil;m.clip_time=c.time
        end
    end
end
function M.done(s,d)
    local m=s.rewind.pitmarks[d.driver_id];local e=d.entry
    if not m or not e then return end
    m.position=e.place or m.position;m.entry=e.time or m.entry
    m.compound_before=e.compound_from or m.compound_before
    m.compound_after=e.compound_to or m.compound_after
    m.repaired=e.damage_repaired
end
function M.step(s,id)
    local now=s.race.elapsed;local k=s.karts[id];local d=s.race.drivers[id]
    local marks=s.rewind.pitmarks;local m=marks[id]
    if k.pit and k.pit.state~="RACING" and k.pit.state~="PIT_REQUESTED" and (not m or m.exit) then
        m={entry=now,position=d.position,ahead={},compound_before=k.tyres and k.tyres.compound};marks[id]=m
        for j,other in ipairs(s.race.drivers) do if j~=id and other.position<d.position then m.ahead[j]=true end end
    end
    if not m or not m.release then return end
    if racing(k) and not m.exit then m.exit=now end
    if not m.exit or m.verified or now-m.exit>C.strategy_seconds or now<(m.next_check or 0) then return end
    m.next_check=now+.25
    local gain=m.position-d.position
    local undercut=false
    for other in pairs(m.ahead) do
        local theirs=marks[other]
        if theirs and theirs.entry>m.entry and theirs.exit and racing(s.karts[other])
            and d.position<s.race.drivers[other].position then undercut=true;break end
    end
    if gain>0 and racing(k) then
        m.proof=m.proof or now
        if now-m.proof>=C.stable then
            local c=clip(s,id,m.clip_time)
            if c then c.provisional=false;c.strategy=undercut and "undercut" or m.compound_before~=m.compound_after and "tyre_strategy" or "position_gain";c.score=math.min(100,C.scores.pit+math.min(10,gain*2)+(undercut and 8 or 0)) end
            m.verified=true
        end
    else m.proof=nil end
end
return M
