-- Race incidents (docs/rivalry.md): one logical incident per kart pair and contact episode, classified, blamed conservatively and judged by what it cost.
-- The contact resolver emits `significant_collision` every physics tick while two karts overlap, once per kart. Those callbacks are folded into an
-- EPISODE (contacts closer together than episode_gap are one scrape), judged after an aftermath window, and published once on the session bus as
-- `race_incident`. Every racer, human or AI, goes through exactly the same code; nothing here reads a controller, an input or an AI state.
local events=require "game.core.audio.events"
local blame=require "game.core.race.blame"
local C=require "game.content.foundation.rivalry"
local M={}
local function wrap(d,length) return (d+length/2)%length-length/2 end
function M.class_of(peak)
    if peak<C.brush_speed then return "brush",1 end
    if peak<C.ordinary_speed then return "ordinary",2 end
    if peak<C.severe_speed then return "meaningful",3 end
    return "severe",4
end
function M.new(session)
    local st={ring={},head=0,count=0,next_sample=0,open={},pending={},recent={},last_open={},log={},totals={episodes=0,brush=0,ordinary=0,meaningful=0,severe=0,ambiguous=0}}
    for i=1,#session.karts do
        st.ring[i]={};st.recent[i]={recovery=-1e9,wall=-1e9,hazard=-1e9}
    end
    session.incidents=st
    local bus=session.bus
    events.on(bus,"significant_collision",function(d) if d.kind=="kart" and d.other_id then M.contact(session,d) end end)
    events.on(bus,"recovery",function(d) st.recent[d.driver_id].recovery=session.race.elapsed end)
    events.on(bus,"wall_contact",function(d) if (d.impact_speed or 0)>=C.wall_impact then st.recent[d.driver_id].wall=session.race.elapsed end end)
    events.on(bus,"hazard_hit",function(d) st.recent[d.driver_id].hazard=session.race.elapsed end)
    return st
end
-- Sample the motion of every kart at sample_dt: a ring of the last C.history samples (track lateral, track distance, speed, race position).
local function sample(session,st,now)
    st.head=st.head%C.history+1;st.count=math.min(C.history,st.count+1)
    for i,k in ipairs(session.karts) do
        local slot=st.ring[i][st.head] or {};st.ring[i][st.head]=slot
        slot.t,slot.lat,slot.dist,slot.speed,slot.pos=now,k.track_lateral,k.track_distance,k.speed,session.race.drivers[i].position
    end
end
-- The newest sample at least `age` seconds old (the motion window), or the oldest one kept.
local function before(st,i,now,age)
    local best
    for n=0,st.count-1 do
        local slot=st.ring[i][(st.head-1-n)%C.history+1]
        if slot and slot.t then
            best=slot
            if now-slot.t>=age then return slot end
        end
    end
    return best
end
local function motion(st,i,k,now,sign_toward,length)
    local old=before(st,i,now,C.window)
    if not old or not old.lat or not k.track_lateral then return {move=0,fwd=0,speed=k.speed},nil end
    local dt=math.max(now-old.t,1e-3)
    return {move=(k.track_lateral-old.lat)*sign_toward/dt,fwd=wrap(k.track_distance-old.dist,length)/dt,speed=old.speed,pos=old.pos},old
end
function M.contact(session,d)
    local st,race=session.incidents,session.race
    local i,j=d.driver_id,d.other_id
    local a,b=math.min(i,j),math.max(i,j)
    if race.drivers[a].finished or race.drivers[b].finished then return end
    local key=a*64+b;local now=race.elapsed
    local ep=st.open[key]
    if not ep then
        local ka,kb=session.karts[a],session.karts[b]
        if not (ka.track_distance and kb.track_distance) then return end
        local length=session.track.length
        local fwd,lat=wrap(kb.track_distance-ka.track_distance,length),(kb.track_lateral or 0)-(ka.track_lateral or 0)
        local sign=lat>=0 and 1 or -1                        -- a moves toward b when its lateral grows toward b's side
        local ma,olda=motion(st,a,ka,now,sign,length);local mb,oldb=motion(st,b,kb,now,-sign,length)
        -- Alongside before the touch: the two were already within a kart length of each other half a second ago.
        if olda and oldb then
            local gap=math.abs(wrap(oldb.dist-olda.dist,length))
            ma.overlap,mb.overlap=gap<C.overlap_forward,gap<C.overlap_forward
        end
        -- A kart that was in another contact a moment ago is part of a chain (pile-up): see blame.lua.
        local function chain(k,partner) local l=st.last_open[k];return l~=nil and now-l.t<C.cascade_window and l.other~=partner end        -- the same pair touching again is no pile-up
        ma.recent,mb.recent=chain(a,b),chain(b,a)
        st.last_open[a]={t=now,other=b};st.last_open[b]={t=now,other=a}
        ep={a=a,b=b,t0=now,last=now,ticks=0,peak=0,sev_a=0,sev_b=0,fwd=fwd,lat=lat,ma=ma,mb=mb,
            pos_a=race.drivers[a].position,pos_b=race.drivers[b].position,v0_a=ka.speed,v0_b=kb.speed,vmin_a=ka.speed,vmin_b=kb.speed}
        st.open[key]=ep
    end
    ep.last=now;ep.ticks=ep.ticks+1
    -- The chain clock follows the last contact tick of the pair, not the moment the episode opened: a long scrape is still "a contact a moment ago".
    local la,lb=st.last_open[a],st.last_open[b]
    if la and la.other==b then la.t=now end
    if lb and lb.other==a then lb.t=now end
    ep.peak=math.max(ep.peak,d.impact_speed or 0)
    local field=d.driver_id==a and "sev_a" or "sev_b"
    ep[field]=math.max(ep[field],d.severity or 0)
end
local function offender_victim(ep,verdict)
    if verdict=="a" then return ep.a,ep.b elseif verdict=="b" then return ep.b,ep.a end
end
-- What the incident cost the kart that was hit, measured after the aftermath window: places lost to the offender, speed lost, a wall, a recovery or a hazard.
local function judge(session,ep,now)
    local st,race=session.incidents,session.race
    local verdict,confidence,reason=blame.evaluate({fwd=ep.fwd,lat=ep.lat,window=C.window,a=ep.ma,b=ep.mb})
    local offender,victim=offender_victim(ep,verdict)
    local class,rank=M.class_of(ep.peak)
    local inc={t=ep.t0,duration=ep.last-ep.t0,a=ep.a,b=ep.b,class=class,rank=rank,peak=ep.peak,offender=offender,victim=victim,confidence=confidence,reason=reason,
        ambiguous=offender==nil,lost=0,swapped=false,speed_loss=0,off=false,hazard=false,pass_attempt=false}
    local who=victim or ep.a                                -- the consequences of an ambiguous contact are only reported (for the first kart)
    local other=victim and offender or ep.b
    local pos_before={[ep.a]=ep.pos_a,[ep.b]=ep.pos_b}
    local d_who,d_other=race.drivers[who],race.drivers[other]
    if not d_who.finished then
        inc.lost=math.max(0,d_who.position-pos_before[who])
        inc.swapped=pos_before[who]<pos_before[other] and d_who.position>d_other.position
    end
    local v0,vmin=who==ep.a and ep.v0_a or ep.v0_b,who==ep.a and ep.vmin_a or ep.vmin_b
    inc.speed_loss=math.min(1,math.max(0,(v0-vmin)/math.max(v0,8)))
    local r=st.recent[who];local from=ep.t0-.25
    inc.off=r.recovery>=from or r.wall>=from
    inc.hazard=r.hazard>=from
    -- The victim was behind and closing before the touch: the contact interrupted a pass.
    local ma=who==ep.a and ep.ma or ep.mb;local mo=who==ep.a and ep.mb or ep.ma
    inc.pass_attempt=victim~=nil and (ma.fwd or 0)>(mo.fwd or 0)+C.pass_closing and pos_before[who]>pos_before[other]
    return inc
end
function M.step(session,dt)
    local st,race=session.incidents,session.race
    if not st then return end
    local now=race.elapsed
    if now>=st.next_sample then
        st.next_sample=now+C.sample_dt;sample(session,st,now)
        for _,ep in pairs(st.open) do
            ep.vmin_a=math.min(ep.vmin_a,session.karts[ep.a].speed);ep.vmin_b=math.min(ep.vmin_b,session.karts[ep.b].speed)
        end
        for _,ep in ipairs(st.pending) do
            ep.vmin_a=math.min(ep.vmin_a,session.karts[ep.a].speed);ep.vmin_b=math.min(ep.vmin_b,session.karts[ep.b].speed)
        end
    end
    for key,ep in pairs(st.open) do
        if now-ep.last>C.episode_gap then st.open[key]=nil;ep.resolve_at=ep.t0+C.aftermath;st.pending[#st.pending+1]=ep end
    end
    if #st.pending==0 then return end
    local keep={}
    for _,ep in ipairs(st.pending) do
        if now>=ep.resolve_at then
            local inc=judge(session,ep,now)
            local totals=st.totals;totals.episodes=totals.episodes+1;totals[inc.class]=totals[inc.class]+1
            if inc.ambiguous then totals.ambiguous=totals.ambiguous+1 end
            if #st.log>=C.log_size then table.remove(st.log,1) end
            st.log[#st.log+1]=inc
            events.emit(session.bus,"race_incident",inc)
        else keep[#keep+1]=ep end
    end
    st.pending=keep
end
return M
