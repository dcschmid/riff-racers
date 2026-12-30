-- Edge detectors for HUD callouts. Each frame the model diffs the live session against m.prev (a snapshot
-- taken on reset and at the end of every detect), so nothing fires on the first frame of a session and a
-- replaced session (retry) starts clean. Read-only: gameplay state is never written.
local callouts=require "game.ui.hud.callouts"
local derive=require "game.ui.hud.derive"
local tokens=require "game.ui.hud.tokens"
local tuning=require "game.core.kart.tuning"
local copy=tokens.copy
local M={}
M.cfg={pos_stable=.12,pos_call=.35,pos_cooldown=1.0,pos_grace=3.0,ww_enter=.8,ww_exit=.35,ww_min=1.0,
    stuck_from=1.2,lap_hold=2.0,gain_eps=.01}
local function banner_of(s,id) return (s.banners and s.banners[id]) or (id==1 and s.banner) or nil end
local function feedback_of(s,id) return (s.feedbacks and s.feedbacks[id]) or (id==1 and s.feedback) or nil end
M.banner_of,M.feedback_of=banner_of,feedback_of
function M.name_of(s,i)
    local e=s.entries and s.entries[i]
    return string.upper((e and (e.short_name or e.display_name or e.driver_name)) or ("P"..i))
end
function M.snapshot(m,s,id,d,k)
    local p=m.prev
    p.laps,p.passed,p.last_gate,p.lap_start,p.best_lap,p.finished=d.laps,d.passed,d.last_gate,d.lap_start,d.best_lap,d.finished
    p.groove,p.boost,p.remix=k.groove or 0,k.boost_time or 0,k.remix_time or 0
    p.banner=banner_of(s,id);p.recoveries=m.recoveries
end
local function lap_done(m,s,d)
    local p,base=m.prev,m.baseline
    local time=d.lap_start-p.lap_start
    local ref=math.min(base.best_lap or math.huge,p.best_lap or math.huge)
    local best=ref<math.huge and time<ref-1e-6
    m.last_lap,m.lap_hold=time,{t0=m.clock,best=best}
    if d.finished then return end
    local laps=s.track.laps
    local final=laps>=2 and d.laps==laps-1
    local delta=ref<math.huge and derive.delta(time,ref) or nil
    callouts.push(m.q,{kind=final and "final_lap" or "lap",priority=final and 80 or best and 70 or 60,
        ttl=final and 2 or best and 2.2 or 1.8,tag=best and copy.new_best_lap or nil,
        title=final and copy.final_lap or string.format("LAP %d / %d",d.laps+1,laps),
        sub=derive.clock(time)..(delta and ("   "..delta) or ""),color=best and tokens.gold or final and tokens.warn or nil})
end
local function checkpoint(m,s,d)
    if not (s.assists and s.assists.track_guidance) then return end
    local gates=#s.track.checkpoints
    callouts.push(m.q,{kind="checkpoint",lane="info",priority=10,ttl=.8,cooldown=2.5,
        title=string.format("%s %d / %d",copy.checkpoint,d.last_gate-1,gates-1),color=tokens.muted})
end
local function finish(m,s,d)
    local base=m.baseline
    m.finish={t0=m.clock,
        new_time=base.best_total~=nil and d.finish_time~=nil and d.finish_time<base.best_total,
        new_lap=base.best_lap~=nil and d.best_lap~=nil and d.best_lap<base.best_lap}
    callouts.lock(m.q)
end
-- Place changes: the numeral bumps after a short stable window, the callout needs a longer one so a
-- 3-4-3 flicker in a pack says nothing, and never fires before the grid has spread out or after the finish.
local function position(m,s,id,d,racing)
    local cfg,clock=M.cfg,m.clock
    if d.position~=m.pos_raw then m.pos_raw,m.pos_since=d.position,clock end
    local stable=clock-m.pos_since
    if m.pos_raw~=m.shown and stable>=cfg.pos_stable then
        m.bump={t0=clock,gain=m.pos_raw<m.shown};m.shown=m.pos_raw
    end
    if m.pos_raw==m.pos_ref or stable<cfg.pos_call then return end
    local old=m.pos_ref
    m.pos_ref=m.pos_raw
    if not racing or s.race.elapsed<cfg.pos_grace or d.finished then return end
    local gain=m.pos_raw<old
    local ahead,behind=derive.neighbors(s.race,id)
    local rival=gain and behind or ahead
    callouts.push(m.q,{kind=gain and "gained" or "lost",priority=50,ttl=1.5,cooldown=cfg.pos_cooldown,
        tag=gain and copy.gained or copy.lost,title=m.pos_raw..derive.ordinal(m.pos_raw),color=gain and tokens.cyan or tokens.warn,
        sub=rival and (gain and ("PASSED "..M.name_of(s,rival)) or (M.name_of(s,rival).." PASSES")) or nil})
end
local function groove(m,s,k)
    local p,clock=m.prev,m.clock
    local remix,g=s.world.remix or {},k.groove or 0
    local full=s.world.groove.maximum-.01
    if g>p.groove+M.cfg.gain_eps then m.gain_t0=clock end
    if remix.enabled~=false and remix.cost and p.groove<remix.cost and g>=remix.cost and (k.remix_time or 0)<=0 then
        m.ready_t0=clock
        callouts.push(m.q,{kind="amplify_ready",priority=45,ttl=1.4,cooldown=3,title=(remix.name or "AMPLIFY").." "..copy.ready,color=tokens.ready})
    end
    if p.remix<=0 and (k.remix_time or 0)>0 then m.use_t0=clock end
    if g>=full and p.groove<full then m.full_t0=clock end
    local boost=k.boost_time or 0
    if boost>p.boost+1e-6 then m.boost_peak=boost elseif boost<=0 then m.boost_peak=0 end
end
-- Wrong way: sustained wrong-direction travel shows a sticky callout; a short window both ways keeps it from flickering.
local function wrong_way(m,s,id)
    local cfg,clock,q=M.cfg,m.clock,m.q
    if derive.wrong_way_raw(s,id) then
        m.ww_clear=nil
        m.ww_since=m.ww_since or clock
        if not m.ww and clock-m.ww_since>=cfg.ww_enter then
            m.ww=true
            callouts.push(q,{kind="wrong_way",priority=65,sticky=true,min_show=cfg.ww_min,pulse=2.5,
                title=copy.wrong_way,sub=copy.turn_around,color=tokens.warn})
        end
    else
        m.ww_since=nil
        if m.ww then
            m.ww_clear=m.ww_clear or clock
            if clock-m.ww_clear>=cfg.ww_exit then m.ww,m.ww_clear=false,nil;callouts.clear(q,"wrong_way") end
        end
    end
end
-- Auto-recovery countdown (only when the assist is on) and the recovery event itself.
local function recovery(m,s,k,racing,finished)
    local q=m.q
    if m.recoveries>m.prev.recoveries then
        m.ww,m.ww_since,m.ww_clear=false,nil,nil
        callouts.clear(q,"wrong_way");callouts.clear(q,"stuck")
        callouts.push(q,{kind="recovered",priority=55,ttl=1.3,cooldown=1.0,title=copy.recovered,color=tokens.good})
        return
    end
    local stuck=k.stuck or 0
    if racing and not finished and s.assists and s.assists.auto_recovery and stuck>M.cfg.stuck_from then
        local fields={progress=math.min(1,(stuck-M.cfg.stuck_from)/(tuning.recovery_timeout-M.cfg.stuck_from))}
        if not callouts.refresh(q,"stuck",fields) then
            callouts.push(q,{kind="stuck",priority=40,sticky=true,title=copy.stuck,sub=copy.auto_recovery,color=tokens.warm,progress=fields.progress})
        end
    else callouts.clear(q,"stuck") end
end
-- A racer's grudge against the player: a main-lane callout when it escalates to rival/grudge/heated, a quiet info line when it cools.
-- Events arrive from the race bus (model.lua); nothing is shown after the finish or while paused, and nothing is ever written back.
local function rivalry(m,s,racing,finished)
    local list=m.rivalry_events
    if not list or #list==0 then return end
    for i=1,#list do
        local e=list[i]
        if racing and not finished then
            local name=M.name_of(s,e.holder)
            if e.kind=="escalated" and copy.rivalry_sub[e.level] then
                callouts.push(m.q,{kind="rivalry",priority=48,ttl=2.2,cooldown=3,tag=copy.rivalry,title=name,sub=copy.rivalry_sub[e.level],
                    color=e.level>=4 and tokens.warn or tokens.warm})
            elseif e.kind=="resolved" then
                callouts.push(m.q,{kind="rivalry_calm",lane="info",priority=18,ttl=1.8,cooldown=3,title=name..copy.calms,color=tokens.muted})
            end
        end
        list[i]=nil
    end
end
-- Tyre damage (the "tyre_damage" event of core/pit/damage.lua: a hit with its cause): one callout when the set CROSSES the DAMAGED or the SERIOUS level, never for a hit below it and never
-- twice for the same level (a new set resets the damage, so the next crossing is news again). A continuing contact is already one event (the core's cooldown); the corner's rubber line and the
-- assistant keep the state and the advice ("TYRE DAMAGE", "PIT ADVISED"), so this callout says only what happened (the cause is the title) and how bad it is, with none of the assistant's words:
-- tag TYRES, title WALL HIT, sub SERIOUS.
local pit_damage=require("game.content.foundation.pitstop").damage
local function tyre_damage(m,s,racing,finished)
    local list=m.damage_events
    if not list or #list==0 then return end
    for i=1,#list do
        local e=list[i]
        if racing and not finished then
            local total,before=e.total or 0,(e.total or 0)-(e.amount or 0)
            local level=total>=pit_damage.serious and before<pit_damage.serious and "SERIOUS" or total>=pit_damage.warn and before<pit_damage.warn and "DAMAGED" or nil
            if level then
                local color=level=="SERIOUS" and tokens.warn or tokens.warm
                callouts.push(m.q,{kind="tyre_damage",priority=58,ttl=2.0,tag=copy.tyre_damage,title=string.upper(e.cause or "HIT"),sub=level,color=color})
            end
        end
        list[i]=nil
    end
end
local function section(m,s,id)
    local b=banner_of(s,id)
    if b and b~=m.prev.banner and b.time>0 and b.text then
        callouts.push(m.q,{kind="section",lane="info",priority=20,ttl=math.min(2.2,b.time),title=string.upper(b.text),color=m.accent})
    end
end
function M.detect(m,s,id,d,k)
    local p,race=m.prev,s.race
    local racing=race.phase=="racing" and not race.paused
    if d.finished and not m.finish then finish(m,s,d) end
    if d.laps>p.laps then lap_done(m,s,d)
    elseif d.passed>p.passed and d.last_gate~=1 and not d.finished then checkpoint(m,s,d) end
    position(m,s,id,d,racing)
    groove(m,s,k)
    if racing and not d.finished then wrong_way(m,s,id) elseif m.ww then m.ww,m.ww_since,m.ww_clear=false,nil,nil;callouts.clear(m.q,"wrong_way") end
    recovery(m,s,k,racing,d.finished)
    rivalry(m,s,racing,d.finished)
    tyre_damage(m,s,racing,d.finished)
    section(m,s,id)
    M.snapshot(m,s,id,d,k)
end
return M
