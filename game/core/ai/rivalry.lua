-- Directed rivalry memory (docs/rivalry.md): how much each racer holds against each other racer, inside the current race only.
-- `rows[holder][target]` is a small record; the relationship is NOT symmetric (Jax pushing Daniel wide irritates Daniel, not Jax) and a holder keeps at most
-- C.max_active of them. Incidents come from core/race/incidents.lua on the session bus, one per logical contact, already blamed conservatively. A grudge
-- only ever changes DECISIONS (ai/revenge.lua); nothing here touches a kart. Racers are indices: the code never asks who is human.
local events=require "game.core.audio.events"
local C=require "game.content.foundation.rivalry"
local M={}
M.levels={"neutral","irritated","rival","grudge","heated"}
function M.level(v)
    local t=C.levels
    if v<t[1] then return 1 elseif v<t[2] then return 2 elseif v<t[3] then return 3 elseif v<t[4] then return 4 end
    return 5
end
local function wrap(d,length) return (d+length/2)%length-length/2 end
local function trait(rv,i,key,default) local t=rv.traits[i];return t and t[key] or default end
function M.new(session)
    local count=#session.karts
    local id=session.difficulty and session.difficulty.id
    local rv={rows={},count=count,scale=C.difficulty[id] or C.difficulty.headliner,traits={},stats={},next_step=0,log={},protect={},pairs={},funnel={}}
    for i=1,count do
        rv.rows[i]={}
        rv.stats[i]={formed=0,escalated=0,heated=0,resolved=0,attempts=0,defences=0,passes=0,as_offender=0,as_victim=0,mutual=0,peak=0}
        local t=session.ai_config and session.ai_config.personalities and session.ai_config.personalities[i]
        rv.traits[i]=type(t)=="table" and t or {}
    end
    -- Authored opening relationships (docs/rivalry.md, section "Relationship seeds"): six named pairs start the race with a small
    -- mutual regard, so the duel reads as personal from the first lap. It is the SAME memory as a grudge (same rows, same decay,
    -- same resolution) and it opens BELOW the irritated level, so it biases nothing until an incident actually happens; what it
    -- changes is what an ambiguous contact is worth between these two (feud_scale) and how a resolved quarrel lands (respect).
    if C.seeds then
        local index={}
        for i,e in ipairs(session.entries) do index[e.driver]=i end
        rv.bonds={}
        for _,pair in ipairs(C.seeds) do
            local a,b=index[pair[1]],index[pair[2]]
            if a and b and a~=b then rv.bonds[a*64+b]=pair[3];rv.bonds[b*64+a]=pair[3] end     -- the seed is symmetric; grudges stay directed
        end
    end
    session.rivalry=rv
    events.on(session.bus,"race_incident",function(inc) M.incident(session,rv,inc) end)
    -- A racer that has just fallen or been struck by a hazard is left alone (no hazard-side pressure on it for a while): nobody is punished twice.
    -- (the AI's own clock, session.clock.time: the same time base revenge.lua compares them with)
    events.on(session.bus,"recovery",function(d) rv.protect[d.driver_id]=session.clock.time+C.hazard_protect end)
    events.on(session.bus,"hazard_hit",function(d) rv.protect[d.driver_id]=session.clock.time+C.hazard_target_cooldown end)
    return rv
end
-- Development only (racing.rivalry_preset, `./tools/defold run --rival jax_monroe:mika_blaze:60,tex_rivers:zoe_volt:40`): start a race with chosen grudges so a
-- retaliation can be watched on purpose instead of waiting for one. holder:target:value, value 0..100; unknown drivers and a driver against itself are ignored.
function M.preset(session,rv,text)
    local now=session.race.elapsed
    for holder,target,value in tostring(text or ""):gmatch("([%w_]+):([%w_]+):([%d%.]+)") do
        local h,t
        for i,e in ipairs(session.entries) do if e.driver==holder then h=i end;if e.driver==target then t=i end end
        if h and t and h~=t then
            rv.rows[h][t]={v=math.min(100,tonumber(value) or 0),incidents=1,stamps={},last_incident=now-60,last_interaction=now,class="meaningful",severity=0,blame=1,side=0,cool_until=0,resolved=0,since=now,reason="preset"}
        end
    end
end
function M.get(rv,holder,target)
    local rec=rv.rows[holder][target]
    return rec
end
-- The strongest grudge a racer holds, if any is at least irritated.
function M.strongest(rv,holder)
    local best,id
    for target,rec in pairs(rv.rows[holder]) do if rec.v>=C.levels[1] and (not best or rec.v>best.v) then best,id=rec,target end end
    return id,best
end
-- The authored bond of a seeded pair (docs/rivalry.md), or nil. Symmetric by construction.
function M.bond(rv,holder,target) return rv.bonds and rv.bonds[holder*64+target] end
-- What one incident is worth to the racer that was hit, before the holder's temperament and the difficulty.
function M.worth(inc,feud,bond)
    if inc.class=="brush" then return 0 end
    local g=C.gain[inc.class] or 0
    g=g+C.lost_gain*math.min(inc.lost or 0,3)+(inc.swapped and C.swap_gain or 0)+math.min(inc.speed_loss or 0,C.slow_cap)*C.slow_gain
    g=g+(inc.off and C.off_gain or 0)+(inc.hazard and C.hazard_gain or 0)+(inc.pass_attempt and C.pass_gain or 0)
    if inc.ambiguous then
        if inc.rank<3 then return 0 end
        return g*(feud and C.feud_scale or C.ambiguous_scale)*(bond or 1)   -- two racers already at odds (or a seeded pair) who touch again, blame unclear, keep the quarrel warm
    end
    return g*math.max(inc.confidence or 0,C.min_confidence)
end
-- Add `gain` to holder's grudge against target. A second incident right after the first adds only a share (cooldown, not a new quarrel), repeated incidents
-- inside the escalation window raise the next one, and the holder never keeps more than C.max_active relationships.
function M.add(session,rv,holder,target,gain,inc)
    if gain<=0 then return end
    local now=session.race.elapsed
    local row=rv.rows[holder]
    local rec=row[target]
    if not rec then
        local count,weak,weak_id=0,nil,nil
        for id,r in pairs(row) do count=count+1;if not weak or r.v<weak.v then weak,weak_id=r,id end end
        if count>=C.max_active then
            if weak.v>=gain*.9 then return end
            row[weak_id]=nil
        end
        rec={v=0,incidents=0,stamps={},last_incident=-1e9,last_interaction=now,class="brush",severity=0,blame=0,side=0,cool_until=0,resolved=0,since=now}
        row[target]=rec
    end
    if now-rec.last_incident<C.cooldown then gain=gain*C.cooldown_share end
    local recent=0
    for n=#rec.stamps,1,-1 do if now-rec.stamps[n]<=C.escalation_window then recent=recent+1 else table.remove(rec.stamps,n) end end
    gain=math.min(gain*(1+C.escalation*math.min(recent,C.escalation_cap)),C.incident_cap)
    local before=M.level(rec.v)
    local v=math.min(rv.scale.cap,rec.v+gain)
    rec.v=v;rec.incidents=rec.incidents+1;rec.stamps[#rec.stamps+1]=now
    rec.last_incident,rec.last_interaction=now,now
    rec.class,rec.severity,rec.blame,rec.reason=inc.class,gain,inc.confidence or 0,inc.reason
    -- A small permanent record of every directed pair that ever fell out (at most count*(count-1) entries): the live memory forgets, the evidence stays.
    local key=holder*64+target
    local seen=rv.pairs[key] or {holder=holder,target=target,peak=0,incidents=0,first=now}
    rv.pairs[key]=seen;seen.peak=math.max(seen.peak,v);seen.incidents=seen.incidents+1;seen.last=now;seen.class=inc.class
    local after=M.level(v)
    local stats=rv.stats[holder]
    stats.peak=math.max(stats.peak,v)
    if after>before then
        stats.escalated=stats.escalated+1
        if before==1 then stats.formed=stats.formed+1 end
        if after==5 then stats.heated=stats.heated+1 end
        local reverse=rv.rows[target][holder]
        if reverse and reverse.v>=C.levels[1] and after>=2 then stats.mutual=stats.mutual+1 end
        events.emit(session.bus,"rivalry_change",{holder=holder,target=target,from=before,to=after,value=v,class=inc.class,reason=inc.reason,time=now})
    end
end
function M.incident(session,rv,inc)
    local stats=rv.stats
    if inc.offender then
        stats[inc.offender].as_offender=stats[inc.offender].as_offender+1;stats[inc.victim].as_victim=stats[inc.victim].as_victim+1
        local holder,target=inc.victim,inc.offender
        M.add(session,rv,holder,target,M.worth(inc,rv.rows[holder] and rv.rows[holder][target] and rv.rows[holder][target].v>=C.levels[1],M.bond(rv,holder,target))*rv.scale.gain*(.6+.8*trait(rv,holder,"grudge",.5)),inc)
        -- A retaliation that makes contact is judged like any other contact: if the racer who was holding the grudge is now the one to blame, the
        -- original offender's grudge grows by the same rules (that is how a quarrel can become mutual; the cooldown and the cap keep it finite).
    else
        for _,pair in ipairs({{inc.a,inc.b},{inc.b,inc.a}}) do
            local row=rv.rows[pair[1]][pair[2]]
            local worth=M.worth(inc,row~=nil and row.v>=C.levels[1],M.bond(rv,pair[1],pair[2]))
            if worth>0 then M.add(session,rv,pair[1],pair[2],worth*rv.scale.gain*(.6+.8*trait(rv,pair[1],"grudge",.5)),inc) end
        end
    end
end
-- Decay, and the end of a quarrel: ~4 Hz. A grudge cools slowly while the two are racing close to each other and quickly once they are far apart;
-- a clean pass by the holder resolves a good part of it.
function M.step(session,rv,dt)
    local race,karts=session.race,session.karts
    local now=race.elapsed
    if now<rv.next_step then return end
    local step=math.max(dt,now-(rv.last_step or now-C.step_dt));rv.last_step=now;rv.next_step=now+C.step_dt
    local length,gates=session.track.length,#session.track.checkpoints
    for holder,row in pairs(rv.rows) do
        for target,rec in pairs(row) do
            local kh,kt=karts[holder],karts[target]
            local gap=math.abs(race.drivers[holder].progress-race.drivers[target].progress)/gates*length
            local rate=C.decay*(.5+trait(rv,holder,"forgive",.5))
            if gap<C.near_gap then rate=rate*C.near_scale elseif gap>C.far_gap then rate=rate*C.far_scale end
            if race.drivers[target].finished or race.drivers[holder].finished then rate=rate*C.finish_scale end
            local fwd=kh.track_distance and kt.track_distance and wrap(kh.track_distance-kt.track_distance,length) or 0
            if gap<C.near_gap*2 then
                local side=fwd>C.resolve_lead and 1 or fwd<-C.resolve_lead and -1 or 0
                if side==1 and rec.side==-1 and rec.v>=C.levels[1] then
                    -- A clean pass settles a quarrel; a seeded pair (respect) settles further, so a personal duel never outruns the race itself.
                    rec.v=rec.v*(1-math.min(.9,C.resolve_drop*(M.bond(rv,holder,target) or 1)));rec.cool_until=now+C.resolve_cooldown;rec.resolved=rec.resolved+1
                    rv.stats[holder].resolved=rv.stats[holder].resolved+1;rv.stats[holder].passes=rv.stats[holder].passes+1
                    events.emit(session.bus,"rivalry_resolved",{holder=holder,target=target,value=rec.v,time=now})
                end
                if side~=0 then rec.side=side end
            end
            if now-rec.last_incident>C.settle then rec.v=math.max(0,rec.v-rate*step) end
            if gap<C.near_gap*2 then rec.last_interaction=now end
            if rec.v<=0 then row[target]=nil end
        end
    end
end
return M
