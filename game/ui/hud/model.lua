-- In-race HUD view-model. Pure Lua: step(m,session,ctx) reads the live race session (never writes it), detects
-- changes against the previous frame and returns the view table v that the widgets draw.
--   ctx = {dt=wall seconds since the last visible frame, entrant=driver id or nil (solo: the first human),
--          records=state.settings.records or nil, profile=state.settings or nil (campaign best finish),
--          track_id=launched track id, screen=app state, resumed=bool}
-- A new session table (retry, R restart, next track) or a clock that ran backwards resets everything,
-- including the personal-best baseline, so no callout, finish card or intro clock survives a restart.
local callouts=require "game.ui.hud.callouts"
local triggers=require "game.ui.hud.triggers"
local present=require "game.ui.hud.present"
local events=require "game.core.audio.events"
local campaign=require "game.core.progression.campaign"
local M={cfg=triggers.cfg}
function M.new() return {prev={},recoveries=0} end
local function entrant(s,ctx)
    return ctx.entrant or (s.humans and s.humans[1] and s.humans[1].entrant_id) or 1
end
function M.reset(m,s,ctx)
    local id=entrant(s,ctx)
    local d,k=s.race.drivers[id],s.karts[id]
    m.session,m.id,m.clock=s,id,0
    m.q,m.v=callouts.new(),present.new()
    m.fade={t0=0,dur=.35,stagger=.08}
    m.theme=require("game.ui.common.theme").resolve(s.world,s.world and s.world.environment,ctx.theme_definitions)
    m.accent=m.theme.accent
    -- Personal best at race start: results commit can land in the same frame as the finish, so it is
    -- snapshotted here (same `.overall` record the results flow compares against).
    local record=ctx.records and ctx.records[ctx.track_id or s.track.id]
    local overall=record and record.overall or {}
    -- best_position is the stored best finish, so the finish card can announce NEW BEST / TROPHY UPGRADED before the commit.
    local best_total,best_lap=require("game.core.progression.records").times(overall,ctx.track_id or s.track.id,s.track.laps)   -- times of an older layout do not count
    m.baseline={best_lap=best_lap,best_total=best_total,best_position=(campaign.best(ctx.profile,ctx.track_id or s.track.id))}
    m.finish,m.last_lap,m.lap_hold,m.bump=nil,nil,nil,nil
    m.shown,m.pos_raw,m.pos_ref,m.pos_since=d.position,d.position,d.position,0
    m.gain_t0,m.ready_t0,m.use_t0,m.full_t0=nil,nil,nil,nil
    m.boost_peak=k.boost_time or 0
    m.ww,m.ww_since,m.ww_clear,m.g_angle=false,nil,nil,nil
    m.recoveries,m.rivalry_events,m.damage_events=0,{},{}
    if m.bus~=s.bus then   -- one listener per race bus; a same-session reset keeps the existing one
        local bus=s.bus
        m.bus=bus
        events.on(bus,"recovery",function(data)
            if m.bus==bus and data.driver_id==m.id then m.recoveries=m.recoveries+1 end   -- stale buses are ignored
        end)
        -- Only what another racer holds against the person at the controls is news; the queue is bounded and read-only.
        local function rival(data,kind)
            if m.bus~=bus or data.target~=m.id or data.holder==m.id or #m.rivalry_events>=4 then return end
            m.rivalry_events[#m.rivalry_events+1]={holder=data.holder,level=data.to,kind=kind}
        end
        -- This racer's own tyre damage (core/pit/damage.lua), one entry per event; the trigger decides what is news (a level crossed).
        events.on(bus,"tyre_damage",function(data)
            if m.bus==bus and data.driver_id==m.id and #m.damage_events<4 then m.damage_events[#m.damage_events+1]=data end
        end)
        events.on(bus,"rivalry_change",function(data) if (data.to or 0)>=3 then rival(data,"escalated") end end)
        events.on(bus,"rivalry_resolved",function(data) rival(data,"resolved") end)
    end
    triggers.snapshot(m,s,id,d,k)
    m.last_elapsed=s.race.elapsed
end
function M.step(m,s,ctx)
    if not s or not s.race or not s.karts then return nil end
    local id=entrant(s,ctx)
    if not s.race.drivers or not s.race.drivers[id] or not s.karts[id] then return nil end
    local fresh=m.session~=s or s.race.elapsed<(m.last_elapsed or 0)-.25
    if fresh then M.reset(m,s,ctx) end
    local d,k=s.race.drivers[id],s.karts[id]
    local dt=ctx.dt or 0
    -- Same session shown again after a pause: a quick re-fade only (a new session keeps its full intro).
    if ctx.resumed and not fresh then m.fade={t0=m.clock,dur=.15,stagger=0} end
    m.clock=m.clock+dt
    callouts.step(m.q,dt)
    triggers.detect(m,s,id,d,k)
    m.last_elapsed=s.race.elapsed
    return present.build(m,s,id,d,k,ctx)
end
return M
