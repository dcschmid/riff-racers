-- Rendering 2.0 particle effects around fixed sources: embers and smoke above flames, smoke plumes, forge sparks.
-- Sources are the world's own life entries (flames, plumes, spark emitters), so a layout change moves them too.
-- Cost is bounded by quality: only sources inside the (scaled) range of the player and inside the density share
-- run, re-evaluated a few times per second. A track's own always-on rain or snow (environment.weather, used when the weather system is off: probes, menus) is the one
-- effect that follows the focus kart: a few emitters ride 18-24 m above it and their drops stay in the world. The dynamic weather draws its rain and snow
-- on the GPU instead (game/render/weather_fx.lua). Visual only: nothing here reads or changes simulation state.
local quality=require "game.render.quality"
local steam=require "game.core.environment.steam"
local viewers=require "game.core.environment.viewers"
local comfort=require "game.core.environment.comfort"
local M={}
local atan2=math.atan2 or function(y,x) return math.atan(y,x) end
M.puff_log=nil                                    -- development only (game/main/devcap.lua): function(hazard, race time, x, z) for every steam puff that plays
local RANGE=110
local INTERVAL=.35
local EMITTER_BUDGET,EMITTERS_PER_EFFECT=52,2        -- of the 64 emitters the engine allows in the scene; embers, smoke and sparks have two emitters each
local TAIL=7                                          -- seconds a stopped effect keeps its emitters until its last particle has died (smoke lives longest)
local JUMP=60                                         -- metres the focus kart may move between two evaluations (INTERVAL, at most ~50 m/s): more is a cut (rewind clip, playback start/stop, respawn)
-- life asset -> effects spawned at its position (offset in metres above it)
local RULES={
    ["flame-big"]={embers={lift=.8},smoke={lift=2.2}},
    ["flame-riot"]={embers={lift=.8},smoke={lift=2.2}},
    -- ("flame-nave" has no rule since Sprint 6 C03-T02: the Cathedral's torch and brazier lights are steady candle-gold lenses, no embers and no smoke; its ruin plumes `smoke-plume` stay)
    ["ember-riot"]={embers={lift=.4}},
    ["smoke-plume"]={smoke={lift=0}},
    ["ambient-sparks"]={sparks={lift=0}},
}
local DENSITY={embers="fire",smoke="smoke",sparks="sparks"}
local FACTORY={embers="#fx_embers",smoke="#fx_smoke",sparks="#fx_sparks",dust="#fx_dust"}
local PUFF_EMITTERS,PUFF_LIFE=1,1.7                -- the one-shot dust effect has one emitter; it keeps it for its duration (.35 s) and its particles' life (up to 1.4 s)
-- Stable pseudo-random rank in 0..1: the same sources always make up the same share at a given density.
local function rank(i) return (i*.6180339887)%1 end
local RAIN_HEIGHT,RAIN_COPIES=24,3
-- Precipitation kinds: a weather table may declare `rain` and / or `snow` (a density 0..1 each); both ride above the focus kart with the quality tier's `rain` share.
local PRECIP={rain={factory="#fx_rain",height=RAIN_HEIGHT,emitter="rain_0"},snow={factory="#fx_snow",height=18,emitter="snow_0"}}
local function precipitation(kind,density,height)
    -- up to RAIN_COPIES (+1 at the top tier) copies of one box emitter at different yaw: flat streaks (or flakes) seen from the side are thin, from two or three angles they read as weather
    local spec=PRECIP[kind]
    local state={density=density,height=height or spec.height,copies={}}
    for i=1,RAIN_COPIES+1 do
        local yaw=(i-1)*math.pi/(RAIN_COPIES+1)
        local id=factory.create(spec.factory,vmath.vector3(0,-100,0),vmath.quat_rotation_y(yaw))
        local url=msg.url(nil,id,"fx")
        particlefx.stop(url)
        state.copies[i]={id=id,url=url,playing=false,strength=1}
    end
    return state
end
-- `extras` (Sprint 3, AP-14): ember sources that are not life entries but come from a track's atmosphere profile (game/core/environment/depth.lua): {x,y,z,scale,tint}. They are sources like the others:
-- the same range, the same density share, the same emitter budget, the same stop and clear rules; their embers are tinted down after every play (the emitter constant `tint`).
-- (AP-15) An extra of `kind="puff"` ({hazard,x,y,z,scale,tint,min_smoke}, game/core/environment/steam.lua) is not a burning source but a one-shot: the existing dust effect plays once, tinted pale, at the stack
-- of a timed `burst` hazard when that hazard's burst begins. It goes through the same range, emitter budget and reduced-motion rule. The quality tier does not thin a handful of sources by a random share (with
-- two of them the share would take both out at MEDIUM): a tier whose smoke share is below the profile's `min_smoke` leaves the puffs out, every other tier shows them all.
function M.new(config,rules,weather,extras)
    local state={sources={},puffs={},clock=0,rules=rules or RULES,rain=nil,snow=nil}
    if weather and (weather.rain or 0)>0 then state.rain=precipitation("rain",weather.rain,weather.height) end
    if weather and (weather.snow or 0)>0 then state.snow=precipitation("snow",weather.snow,weather.snow_height) end
    for index,entry in ipairs(config or {}) do
        local rule=state.rules[entry.asset]
        local anim=entry.environment_animation
        if rule and entry.position and not (anim and anim.type=="timed") then       -- a flame that belongs to a hazard (the stage pyro) burns only while its trap is live: no embers and smoke from the idle nozzle
            local p=entry.position;local scale=entry.scale or 1
            for kind,spec in pairs(rule) do
                local id=factory.create(FACTORY[kind],vmath.vector3(p[1],p[2]+(spec.lift or 0)*math.max(1,scale*.35),p[3]),nil,nil,math.max(.6,math.min(2.2,scale*.5)))
                local url=msg.url(nil,id,"fx")
                particlefx.stop(url)
                state.sources[#state.sources+1]={id=id,url=url,kind=kind,x=p[1],y=p[2],z=p[3],rank=rank(index*3+(kind=="smoke" and 1 or kind=="sparks" and 2 or 0)),playing=false}
            end
        end
    end
    for index,extra in ipairs(extras or {}) do
        local puff=extra.kind=="puff"
        local id=factory.create(FACTORY[puff and "dust" or "embers"],vmath.vector3(extra.x,extra.y,extra.z),nil,nil,extra.scale or 1)
        local url=msg.url(nil,id,"fx")
        particlefx.stop(url)
        -- the tint is set after every play: a constant can only be set on a PLAYING effect ("You need to start playing it before setting constants", measured in 1.14.1), and every play is a new instance
        local tint=extra.tint and vmath.vector4(extra.tint[1],extra.tint[2],extra.tint[3],extra.tint[4] or 1) or nil
        if puff then
            state.puffs[#state.puffs+1]={id=id,url=url,hazard=extra.hazard,x=extra.x,y=extra.y,z=extra.z,min_smoke=extra.min_smoke or 0,tint=tint,plays=0}
        else
            state.sources[#state.sources+1]={id=id,url=url,kind="embers",x=extra.x,y=extra.y,z=extra.z,rank=rank(1000+index*3),playing=false,extra=true,tint=tint}
        end
    end
    return state
end
local function set(source,on)
    if on==source.playing then return end
    source.playing=on
    if on then
        particlefx.play(source.url)
        if source.tint then
            particlefx.set_constant(source.url,"embers_0","tint",source.tint)
            particlefx.set_constant(source.url,"embers_1","tint",source.tint)
        end
    else particlefx.stop(source.url,{clear=false}) end
end
-- A hard boundary (a restart, a cut of the focus to another place): every effect, playing or dying out, is cleared at once and its emitters are free again.
local function flush(state)
    for _,source in ipairs(state.sources) do set(source,false);particlefx.stop(source.url,{clear=true});source.tail=nil end
    for _,puff in ipairs(state.puffs) do particlefx.stop(puff.url,{clear=true});puff.live_until=nil;puff.cycle=nil end
    state.puff_clock=nil
end
function M.reset(state)
    for _,drop in ipairs(state.rain and state.rain.copies or {}) do drop.playing=false;drop.strength=-1;particlefx.stop(drop.url,{clear=true}) end
    for _,drop in ipairs(state.snow and state.snow.copies or {}) do drop.playing=false;drop.strength=-1;particlefx.stop(drop.url,{clear=true}) end
    flush(state)
    state.focus_x,state.focus_z=nil,nil
    state.clock=INTERVAL
end
-- The emitters of the scene that this module holds right now (the engine allows 64, the world's share is EMITTER_BUDGET): playing sources and those dying out, the live puffs, the weather's copies.
local function emitters_in_use(state)
    local used=0
    for _,source in ipairs(state.sources) do
        if source.playing or (source.tail and source.tail>state.time) then used=used+EMITTERS_PER_EFFECT end
    end
    for _,puff in ipairs(state.puffs) do
        if puff.live_until and puff.live_until>state.time then used=used+PUFF_EMITTERS end
    end
    return used
end
local function budget_of(state)
    return EMITTER_BUDGET-(state.rain and RAIN_COPIES+1 or 0)-(state.snow and RAIN_COPIES+1 or 0)
end
-- the profile's extra sources are ambient motion: with reduced motion they are not played (the world's own flames keep burning); (AP-20: read through game/core/environment/comfort.lua)
local calm=comfort.motion
-- (AP-15) A puff plays once when its hazard's burst begins: the edge of the hazard's cycle count (steam.cycle, the same race-clock cycle as the jets and the collision), found every frame because the
-- burst lasts 1.2 s and the sources are only evaluated every INTERVAL. A clock that went back or jumped (a restart, a cut) is a new look, not a burst. Nothing here reads or changes simulation state.
local function puffs(state,session)
    if #state.puffs==0 then return end
    local t=session.clock and session.clock.time
    if type(t)~="number" then return end
    local jumped=state.puff_clock~=nil and (t<state.puff_clock or t-state.puff_clock>.5)
    state.puff_clock=t
    local views,nviews=viewers.list(session,state.viewers)           -- (AP-19) the karts a camera looks at: both in co-op, kart 1 in single player
    state.viewers=views
    for _,puff in ipairs(state.puffs) do
        if puff.hazard_row==nil then puff.hazard_row=steam.hazard(session.track,puff.hazard) or false end
        local h=puff.hazard_row
        if h then
            local n=steam.cycle(h,t)
            local before=puff.cycle
            puff.cycle=n
            if before~=nil and n>before and not jumped then
                local q=quality.current()
                local k,d2=viewers.nearest(views,nviews,puff.x,puff.z)
                local range=RANGE*q.prop_distance
                if k and d2<range*range and (q.smoke or 1)>=puff.min_smoke and not calm() and emitters_in_use(state)+PUFF_EMITTERS<=budget_of(state) then
                    puff.plays=puff.plays+1
                    puff.live_until=state.time+PUFF_LIFE
                    -- the dust effect has ONE emitter whose sprites face along the object's +Z (PARTICLE_ORIENTATION_DEFAULT; the smoke and ember effects have a second one crossed by 90 degrees for this reason): from the
                    -- side its quads are edge-on lines (measured on Frostfire Run, where the road runs across the view). The object is turned to face the kart before the play, so the puff is a cloud, not a streak.
                    go.set_rotation(vmath.quat_rotation_y(atan2(k.x-puff.x,k.z-puff.z)),puff.id)
                    particlefx.play(puff.url)
                    if puff.tint then particlefx.set_constant(puff.url,"dust_0","tint",puff.tint) end
                    if M.puff_log then M.puff_log(puff.hazard,t,puff.x,puff.z) end
                end
            end
        end
    end
end
-- Rain and snow follow the focus kart every frame (the emitter is small, the drops stay in the world); how many copies run is the quality tier's `rain` share.
-- This is the track's own always-on look (environment.weather); the dynamic weather has its own GPU volumes and never creates these emitters.
local function weather(state,session,rain,kind)
    local k=session.karts[1]
    local share=quality.current().rain or 0
    local level=math.min(RAIN_COPIES+1,math.floor(RAIN_COPIES*share*rain.density+.5))
    for i,drop in ipairs(rain.copies) do
        local on=i<=level
        if on~=drop.playing then
            drop.playing=on
            if on then particlefx.play(drop.url) else particlefx.stop(drop.url,{clear=false}) end
        end
        if on then
            local p=drop.pos
            if not p then p=vmath.vector3(0,0,0);drop.pos=p end       -- one vector per emitter, rewritten every frame (no garbage)
            p.x,p.y,p.z=k.x,(k.y or 0)+rain.height,k.z
            go.set_position(p,drop.id)
        end
    end
end
function M.step(state,session,dt)
    state.time=(state.time or 0)+dt
    state.frames=(state.frames or 0)+1
    if state.rain then weather(state,session,state.rain,"rain") end
    if state.snow then weather(state,session,state.snow,"snow") end
    puffs(state,session)
    if #state.sources==0 then return end
    state.clock=state.clock+dt
    if state.clock<INTERVAL then return end
    state.clock=0
    local q=quality.current()
    local views,nviews=viewers.list(session,state.viewers)
    state.viewers=views
    local k=views[1] or session.karts[1]
    -- A cut of the focus (a Riff Rewind clip, the start or end of a playback, a long respawn): the effects of the place left behind would keep their emitters counted for the whole TAIL
    -- while nobody sees them, and the new place would get none for up to seven seconds. They are cleared (like on a restart) and the new place starts at once.
    if state.focus_x and (k.x-state.focus_x)^2+(k.z-state.focus_z)^2>JUMP*JUMP then flush(state) end
    state.focus_x,state.focus_z=k.x,k.z
    local range=RANGE*q.prop_distance
    local limit=range*range
    -- The engine plays at most particle_fx.max_emitter_count (64) emitters in the whole scene and drops the rest with a warning every frame. Every effect here has two, and a stopped effect keeps
    -- its emitters until its last particle has died (TAIL), so the budget counts the effects that play and those that are dying out. Running effects keep their place while they stay in range
    -- (no churn at the edge of the range on a fast straight); new sources take a free slot, the nearest first. What the weather rides on is kept back.
    local wanted,want={},{}
    local calm=calm()
    -- (AP-20) the decorative embers, smoke and sparks thin out under REDUCED MOTION by the same rank rule as the quality tiers: a source goes at its rank and its particles die out (TAIL), nothing stops dead
    local share=comfort.particle_share()
    for _,source in ipairs(state.sources) do
        local d2=viewers.d2(views,nviews,source.x,source.z)           -- the nearest viewer decides (AP-19: both players in co-op)
        if d2<limit and source.rank<=(q[DENSITY[source.kind]] or 1)*share and not (source.extra and calm) then wanted[#wanted+1]={source=source,d2=d2};want[source]=true end
    end
    table.sort(wanted,function(a,b) return a.d2<b.d2 end)
    local used=0
    for _,source in ipairs(state.sources) do
        if source.playing and not want[source] then set(source,false);source.tail=state.time+TAIL end
        if source.playing or (source.tail and source.tail>state.time) then used=used+EMITTERS_PER_EFFECT end
    end
    for _,puff in ipairs(state.puffs) do if puff.live_until and puff.live_until>state.time then used=used+PUFF_EMITTERS end end
    local budget=budget_of(state)
    for _,w in ipairs(wanted) do
        local source=w.source
        -- A source that is still dying out waits until its last particle is gone: particlefx.play on it would not reuse the dying instance but start a second one beside it (measured in the
        -- pinned 1.14.1 engine, tools/vfx_lifecycle_probe.py: one instance, then two, then three on the same object), which doubles its emitters and is not in the budget.
        if not source.playing and not (source.tail and source.tail>state.time) then
            if used+EMITTERS_PER_EFFECT<=budget then
                used=used+EMITTERS_PER_EFFECT
                source.tail=nil;set(source,true)
            end
        end
    end
end
return M
