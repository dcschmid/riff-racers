-- Character Reaction Controller (docs/character-reactions.md): race event -> evaluation -> driver profile -> relationship context -> reaction choice -> animation request.
-- Presentation only. It READS the session (karts, race state, incidents, rivalry rows) and writes nothing back: no kart, AI, grudge, scoring or timing value is ever
-- changed, and there is no speech. It is created lazily by the racers view (the engine's presentation layer), so the analytic AI harness and every headless
-- race never even load it. With the feature off (`level` 0) `bind` returns nil and the game behaves exactly as before.
local data=require "game.content.foundation.reactions"
local choice=require "game.core.reactions.choice"
local detect=require "game.core.reactions.detect"
local finish=require "game.core.reactions.finish"
local relationships=require "game.core.reactions.relationships"
local driver_motion=require "game.core.racers.driver_motion"
local M={}
local LIMITS=data.limits
function M.new(session,level,seed)
    local n=#session.karts
    local rc={session=session,level=level,seed=seed or session.seed or 0,t=0,n=n,streams={},memory={},cool={},rest={},busy={},pending={},pending_count=0,
        vis={},scale={},sink=nil,next_sample=0,finish={},stats={fired=0,still=0,dropped=0,hidden=0,attempts={},by_event={},by_reaction={}},log={},log_size=48,log_head=0}
    for i=1,n do
        local id=session.entries[i] and session.entries[i].driver
        rc.streams[i]=choice.stream(rc.seed,id);rc.memory[i]={};rc.cool[i]={};rc.vis[i]=false;rc.scale[i]=1
    end
    return rc
end
local function remember(rc,i,reaction)
    local m=rc.memory[i];m[2]=m[1];m[1]=reaction
end
local function log(rc,entry)
    rc.log_head=rc.log_head%rc.log_size+1;rc.log[rc.log_head]=entry
end
-- Count of drivers whose reaction is still playing.
local function active(rc)
    local count=0
    for i=1,rc.n do if (rc.busy[i] or 0)>rc.t then count=count+1 end end
    return count
end
-- Evaluate one event for one driver (index). ctx: partner (driver id), side, grudge, chance_scale, force. Malformed input is ignored, never an error.
-- Returns the decision {event,reaction,clip,rate,delay,priority,...} (queued when it has a clip) or nil + the reason it was dropped.
function M.emit(session,event,i,ctx)
    local rc=session.reactions
    if not rc or rc.level<=0 then return nil,"off" end
    local cfg=data.events[event]
    if not cfg then return nil,"unknown event" end
    local entry=type(i)=="number" and session.entries[i]
    if not entry or not rc.streams[i] then return nil,"unknown driver" end
    if rc.level<cfg.level then return nil,"level" end
    ctx=ctx or {}
    if not (ctx.force or rc.vis[i]) then rc.stats.hidden=rc.stats.hidden+1;return nil,"hidden" end
    local profile=data.profiles[entry.driver]
    if not profile then return nil,"no profile" end
    local now=rc.t
    local cool=rc.cool[i]
    if now-(cool[event] or -1e9)<cfg.cooldown*profile.cooldown then return nil,"cooldown" end
    if cfg.priority<4 and now<(rc.rest[i] or 0) then return nil,"rest" end
    ctx.level,ctx.memory,ctx.chance_scale=rc.level,rc.memory[i],ctx.chance_scale or rc.scale[i]
    local attempts=rc.stats.attempts;attempts[event]=(attempts[event] or 0)+1       -- evaluated (visible, off cooldown); by_event counts the ones that decided on a gesture or stillness
    local r,why=choice.choose(rc.streams[i],entry.driver,event,ctx)
    if not r then return nil,why end
    cool[event]=now
    r.driver,r.index,r.time=entry.driver,i,now
    local by=rc.stats.by_event;by[event]=(by[event] or 0)+1
    if not r.clip then
        rc.stats.still=rc.stats.still+1;r.outcome="still";log(rc,r);return r         -- deliberate stillness: counted, nothing plays
    end
    local pending=rc.pending[i]
    if pending and pending.priority>=r.priority then rc.stats.dropped=rc.stats.dropped+1;return nil,"busy" end
    r.at,r.window=now+r.delay,cfg.window
    if not pending then rc.pending_count=rc.pending_count+1 end
    rc.pending[i]=r
    return r
end
local function session_time(rc) return rc.session and rc.session.race.elapsed or nil end
local function deliver(rc,i,r)
    rc.pending[i]=nil;rc.pending_count=rc.pending_count-1
    if rc.t>(r.at or 0)+r.window then rc.stats.dropped=rc.stats.dropped+1;return end
    if r.priority<4 and active(rc)>=LIMITS.active_max[rc.level] then rc.stats.dropped=rc.stats.dropped+1;return end
    local accepted,seconds=false,0
    if rc.sink then accepted,seconds=rc.sink(i,r) end
    if not accepted then rc.stats.dropped=rc.stats.dropped+1;r.outcome="refused";log(rc,r);return end
    local profile=data.profiles[r.driver]
    rc.busy[i]=rc.t+seconds
    rc.rest[i]=rc.t+seconds+LIMITS.driver_cooldown*profile.cooldown
    remember(rc,i,r.reaction)
    rc.stats.fired=rc.stats.fired+1
    local by=rc.stats.by_reaction;by[r.reaction]=(by[r.reaction] or 0)+1
    r.outcome="played";r.seconds=seconds;r.played_at=rc.t;r.race_time=session_time(rc)
    log(rc,r)
    if rc.debug then print(string.format("REACTION %s %s %s -> %s%s rate=%.2f t=%.1f",r.driver,r.event,r.partner or "-",r.reaction,r.relation and (" ["..r.relation.."]") or "",r.rate,rc.t)) end
end
-- Bind to a session (created by the racers view). Returns the controller state or nil when the feature is off.
function M.bind(session,level,seed)
    if (level or 0)<=0 then session.reactions=nil;return nil end
    local rc=M.new(session,level,seed)
    rc.debug=require("game.core.build_info").dev_config("racing.reaction_debug","")=="1"
    session.reactions=rc
    detect.bind(session,rc,M.emit)
    return rc
end
-- Per frame (presentation clock). Delivers due requests; the event sampling runs at LIMITS.sample_hz and only looks at drivers near a human player's kart.
function M.step(session,dt)
    local rc=session.reactions
    if not rc then return end
    rc.t=rc.t+dt
    if rc.pending_count>0 then
        for i=1,rc.n do
            local r=rc.pending[i]
            if r and rc.t>=r.at then deliver(rc,i,r) end
        end
    end
    if rc.t>=rc.next_sample then
        rc.next_sample=rc.t+1/LIMITS.sample_hz
        detect.sample(session,rc,M.emit)
    end
end
-- Stop reacting (race restart, unload): drop pending requests and the sink so no animation call can arrive after the visuals are gone.
function M.release(session)
    local rc=session.reactions
    if not rc then return end
    rc.sink=nil;rc.pending={};rc.pending_count=0;rc.session=nil
    session.reactions=nil
end
-- Result clip for a driver who has finished (chosen once, then cached so the pose never flips): nil when reactions are off, so the caller keeps its legacy rule.
-- Reads only: the finish order and times, the last-lap leader noted by the sampler and the related driver (if any) who finished just ahead.
function M.finish_clip(session,i,extra,field)
    local rc=session.reactions
    if not rc then return nil end
    local cached=rc.finish[i]
    if cached then return cached end
    local race=session.race
    local d=race.drivers[i]
    local id=session.entries[i].driver
    local winner=race.finish_order[1]
    local wd=winner and race.drivers[winner]
    local close=d.position>1 and d.position<=3 and wd~=nil and wd.finish_time~=nil and d.finish_time~=nil and d.finish_time-wd.finish_time<LIMITS.close_gap
    local partner,side
    for j=1,rc.n do
        local o=race.drivers[j]
        if j~=i and o.finished and o.position==d.position-1 and relationships.get(id,session.entries[j].driver) then
            partner,side=session.entries[j].driver,driver_motion.side_of(session.karts[i],session.karts[j])
        end
    end
    local clip,why=finish.clip{id=id,position=d.position,field=field,extra=extra,start_position=rc.start_pos and rc.start_pos[i],
        led_final_lap=rc.final_lap and rc.final_lap[i] and rc.final_lap[i].leader and d.position>1,close=close,partner=partner,side=side,level=rc.level,stream=rc.streams[i]}
    rc.finish[i]=clip
    log(rc,{event="race_finished",driver=id,index=i,reaction=why,clip=clip,partner=partner,outcome="played",played_at=rc.t,time=rc.t})
    rc.stats.by_event.race_finished=(rc.stats.by_event.race_finished or 0)+1
    return clip
end
-- Change the level of a running controller (settings or graphics tier changed): 0 releases it, a positive level (re)binds. Returns the controller or nil.
function M.configure(session,level,seed,sink)
    local rc=session.reactions
    if (level or 0)<=0 then M.release(session);return nil end
    if rc then rc.level=level;return rc end
    rc=M.bind(session,level,seed)
    if rc then rc.sink=sink end
    return rc
end
-- Riff Rewind metadata: what the driver's face and head did inside a highlight window (race clock seconds), as "event:reaction", or nil. Purely descriptive; it is
-- attached to a clip when the highlights are finalised and never changes what is recorded or saved.
function M.metadata(session,i,from,to)
    local rc=session.reactions
    if not rc then return nil end
    local best
    for _,e in pairs(rc.log) do
        if e.index==i and e.outcome=="played" and e.race_time and e.race_time>=from and e.race_time<=to and e.reaction~="focus" and (not best or e.priority>best.priority) then best=e end
    end
    return best and (best.event..":"..best.reaction) or nil
end
-- The most recent reaction of a driver within `seconds` (Riff Rewind metadata), or nil.
function M.recent(session,i,seconds)
    local rc=session.reactions
    if not rc then return nil end
    local best
    for _,e in pairs(rc.log) do
        if e.index==i and e.outcome=="played" and rc.t-e.played_at<=seconds and (not best or e.played_at>best.played_at) then best=e end
    end
    return best
end
return M
