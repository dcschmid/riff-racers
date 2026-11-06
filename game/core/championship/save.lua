-- Validate saved classifications and rebuild every derived series value. Never trust saved totals.
local rules=require "game.core.championship.rules"
local difficulty=require "game.core.race.difficulty"
local M={}
local function map(v) return type(v)=="table" and v or {} end
local function id(v) return type(v)=="string" and #v>0 and #v<180 end
local function integer(v,lo,hi) return type(v)=="number" and v==v and v==math.floor(v) and v>=lo and v<=hi end
local function count(v) return integer(v,0,1e12) and v or 0 end
local function run(v,world)
    if type(v)~="table" or type(v.results)~="table" or not id(v.instance_id) or v.world_id~=world or not id(v.championship_id)
        or not integer(v.sequence,1,1e12) or difficulty.index(v.difficulty)==0 or not id(v.driver_id) then return end
    local r={instance_id=v.instance_id,sequence=v.sequence,world_id=world,championship_id=v.championship_id,
        difficulty=v.difficulty,driver_id=v.driver_id,track_ids={},driver_ids={},results={},completed_race_ids={},
        started_at=count(v.started_at),updated_at=count(v.updated_at),ceremony_seen=v.ceremony_seen==true}
    local tracks,drivers={},{}
    for _,key in ipairs({"track_ids","driver_ids"}) do
        local seen=key=="track_ids" and tracks or drivers
        for i,value in ipairs(map(v[key])) do
            if not id(value) or seen[value] then return end
            seen[value]=true;r[key][i]=value
        end
    end
    if #r.track_ids~=5 or #r.driver_ids~=12 or not drivers[r.driver_id] then return end
    local manager=require "game.core.championship.manager"
    local result_count=0
    for key in pairs(v.results) do
        if not integer(key,1,5) then return end
        result_count=result_count+1
    end
    if result_count~=#v.results then return end
    for i,race in ipairs(map(v.results)) do
        if i>5 or type(race)~="table" or race.track_id~=r.track_ids[i] or race.race_id~=manager.race_id(r,i) then return end
        local rows=rules.classify(race.rows,r.driver_ids);if not rows then return end
        r.results[i]={race_id=race.race_id,track_id=race.track_id,rows=rows};r.completed_race_ids[race.race_id]=true
    end
    r.current_race_index=#r.results+1;r.completed=#r.results==5
    if r.completed then r.champion_id=rules.table(r)[1].driver_id end
    return r
end
local function summary(v,world,diff)
    if type(v)~="table" or not id(v.instance_id) or not id(v.driver_id) or not id(v.champion_id)
        or v.world_id~=world or v.difficulty~=diff or not integer(v.sequence,1,1e12)
        or not integer(v.points,0,rules.maximum(5)) or not integer(v.position,1,12) then return end
    local out={instance_id=v.instance_id,sequence=v.sequence,driver_id=v.driver_id,world_id=world,difficulty=diff,
        points=v.points,position=v.position,champion_id=v.champion_id,completed_at=count(v.completed_at),races={},wins=0,podiums=0}
    local sum,seen=0,{}
    for i,r in ipairs(map(v.races)) do
        if i>5 or type(r)~="table" or not id(r.track_id) or seen[r.track_id] or not integer(r.position,1,12)
            or (r.status~="finished" and r.status~="dnf" and r.status~="dsq" and r.status~="disqualified") then return end
        seen[r.track_id]=true
        local p=rules.score(r.position,r.status)
        out.races[i]={track_id=r.track_id,position=r.position,status=r.status,points=p};sum=sum+p
        if r.status=="finished" then out.wins=out.wins+(r.position==1 and 1 or 0);out.podiums=out.podiums+(r.position<=3 and 1 or 0) end
    end
    if #out.races~=5 or sum~=out.points or (out.position==1)~=(out.champion_id==out.driver_id) then return end
    return out
end
function M.sanitize(data)
    local c=map(data.championships)
    local championships={sequence=count(c.sequence),active={},recovery=map(c.recovery),format_version=1}
    local career={worlds={}}
    for world,tiers in pairs(map(map(data.career).worlds)) do if id(world) then
        career.worlds[world]={}
        for diff,v in pairs(map(tiers)) do if difficulty.index(diff)>0 and type(v)=="table" then
            local b={}
            for _,key in ipairs({"attempts","completed","titles","race_wins","podiums","races","last_sequence"}) do b[key]=count(v[key]) end
            b.best_points=summary(v.best_points,world,diff);b.best_finish=summary(v.best_finish,world,diff);b.trophy=summary(v.trophy,world,diff)
            if b.trophy and b.trophy.position~=1 then b.trophy=nil end
            for _,s in ipairs({b.best_points or {},b.best_finish or {},b.trophy or {}}) do
                championships.sequence=math.max(championships.sequence,s.sequence or 0);b.last_sequence=math.max(b.last_sequence,s.sequence or 0)
            end
            b.attempts=math.max(b.attempts,b.completed);b.titles=math.min(b.titles,b.completed)
            b.races=math.min(b.races,b.completed*5);b.race_wins=math.min(b.race_wins,b.races);b.podiums=math.min(b.podiums,b.races)
            career.worlds[world][diff]=b
            championships.sequence=math.max(championships.sequence,b.last_sequence)
        end end
    end end
    for world,v in pairs(map(c.active)) do if id(world) then
        local r=run(v,world)
        if r then
            championships.active[world]=r;championships.sequence=math.max(championships.sequence,r.sequence)
        else championships.recovery[world]=v end -- Retain damaged data; never silently replay an uncertain race.
    end end
    return championships,career
end
return M
