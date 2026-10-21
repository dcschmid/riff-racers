-- Builds the per-frame view table (v) the HUD widgets draw from. Everything is derived from the session and
-- the model clock, so no widget keeps its own animation state; the table is allocated once and reused.
local motion=require "game.ui.common.motion"
local derive=require "game.ui.hud.derive"
local tokens=require "game.ui.hud.tokens"
local triggers=require "game.ui.hud.triggers"
local callouts=require "game.ui.hud.callouts"
local tuning=require "game.core.kart.tuning"
local campaign=require "game.core.progression.campaign"
local util=require "game.core.math"
local copy=tokens.copy
local seg,outback,outcubic=motion.seg,motion.outback,motion.outcubic
local M={}
function M.new()
    return {fade={0,0,0,0},dim=1,position={},lap={},times={time={},lap={},best={}},rivals={ahead={},behind={}},
        groove={},drift={pips={false,false,false}},riff={},feed={},speed={},guidance={},
        start={lit={false,false,false}},finish={},debug={},weather={}}
end
local function position(m,v,s,race)
    local p=v.position
    p.n,p.suffix,p.total,p.p1=m.shown,derive.ordinal(m.shown),#race.drivers,m.shown==1
    local b=m.bump
    if b then
        local age=m.clock-b.t0
        p.scale,p.pulse,p.gain=1+.38*(1-seg(age,0,.38,outback)),1-seg(age,0,.6),b.gain
    else p.scale,p.pulse,p.gain=1,0,false end
end
local function times(m,v,race,d)
    local t,base=v.times,m.baseline
    t.time.whole,t.time.frac=derive.clock_parts(d.finished and d.finish_time or race.elapsed)
    local lap,tone=0,nil
    if d.finished then lap=m.last_lap or 0
    elseif m.lap_hold and m.clock-m.lap_hold.t0<triggers.cfg.lap_hold then lap,tone=m.last_lap or 0,m.lap_hold.best and "good" or nil
    elseif race.phase=="racing" then lap=math.max(0,race.elapsed-d.lap_start) end
    t.lap.whole,t.lap.frac=derive.clock_parts(lap)
    t.lap.tone=tone
    local best=math.min(base.best_lap or math.huge,d.best_lap or math.huge)
    if best<math.huge then t.best.whole,t.best.frac=derive.clock_parts(best) else t.best.whole,t.best.frac="-:--",".--" end
    t.best.new=base.best_lap~=nil and d.best_lap~=nil and d.best_lap<base.best_lap
end
-- The weather indicator: the state in words (the sky), a note on the road when it matters, and a pulse that decays after the state changed.
local KIND={clear="clear",clear_cold="clear",partly_cloudy="partly",cloudy="cloud",drizzle="rain",light_rain="rain",rain="rain",heavy_rain="rain",
    flurries="snow",light_snow="snow",snow="snow",heavy_snow="snow"}
local function weather(m,v,s)
    local out,w=v.weather,s.weather
    if not (w and w.enabled and w.current_state) then out.show=false;return end
    local data=require "game.content.foundation.weather"
    local state=w.current_state
    if m.weather_state~=state then m.weather_state,m.weather_t0=state,m.clock end
    out.show=true
    out.kind=KIND[state] or "cloud"
    out.label=data.states[state].label
    -- the road itself, in the words a driver uses: slush (snow and water together), packed snow (driven flat), snow, a wet road
    if w.snow_amount>.18 and w.road_wetness>=.30 then out.road="SLUSH"
    elseif w.snow_amount>.22 then out.road=(w.snow_packed or 0)>=.60 and "PACKED SNOW" or "SNOW ON ROAD"
    else out.road=w.road_wetness>.22 and "WET ROAD" or "" end
    out.pulse=m.weather_t0 and m.weather_t0>0 and 1-seg(m.clock-m.weather_t0,0,3.2) or 0
end
local function rival(m,row,s,d,k,other,dt)
    if not other or s.race.phase~="racing" or d.finished then row.show,row.id=false,nil;return end
    local od=s.race.drivers[other]
    if row.id~=other then row.id,row.gap=other,nil end   -- snap when the neighbour changes
    local _,secs=derive.gap(s.track,d,od,k,s.karts[other])
    row.show,row.fin,row.name=true,od.finished,triggers.name_of(s,other)
    row.gap=row.gap and motion.damp(row.gap,secs,dt,.3) or secs
    row.text=od.finished and copy.finished or row.gap<10 and string.format("~%.1fs",row.gap) or string.format("~%ds",math.floor(row.gap+.5))
end
local function groove(m,v,s,k)
    local g,remix,max=v.groove,s.world.remix or {},s.world.groove.maximum
    local amount,rt,clock=k.groove or 0,k.remix_time or 0,m.clock
    local usable=remix.enabled~=false and remix.cost~=nil
    g.fill=util.clamp(amount/max,0,1)
    g.state=rt>0 and "amplify" or (usable and amount>=remix.cost) and "ready" or "build"
    g.marker=usable and remix.cost/max or nil
    g.gain_k=m.gain_t0 and 1-seg(clock-m.gain_t0,0,.3) or 0
    g.ready_k=m.ready_t0 and 1-seg(clock-m.ready_t0,0,.6) or 0
    g.use_k=m.use_t0 and 1-seg(clock-m.use_t0,0,.25) or 0
    g.full=amount>=max-.01
    g.amp_frac=remix.duration and util.clamp(rt/remix.duration,0,1) or 0
    g.boost_frac=m.boost_peak>0 and util.clamp((k.boost_time or 0)/m.boost_peak,0,1) or 0
    g.label=g.state=="amplify" and string.format("%s  %.1f",remix.name or "AMPLIFY",rt)
        or g.state=="ready" and ((remix.name or "AMPLIFY").." "..copy.ready) or ""
    g.pulse=1+((s.world.environment or {}).gain_pulse or 0)*1.5*g.gain_k
    local music=s.world.music
    g.beat=s.clock and music and music.bpm and (s.clock.time*music.bpm/60)%1 or nil
end
local function drift(v,k)
    local dr,tier=v.drift,k.drift_tier or 0
    dr.active,dr.tier=k.drifting and true or false,tier
    for i=1,3 do dr.pips[i]=(k.charge or 0)>=tuning.drift_tiers[i] end
    dr.label=k.drifting and (tier>0 and ("RIFF "..tier.."  RELEASE") or copy.build_riff) or (k.boost_time or 0)>0 and "BOOST" or ""
end
local function guidance(m,v,s,id,d,racing,dt)
    local gd=v.guidance
    local route=s.routes and s.routes[id] and s.routes[id].active
    gd.on=(s.assists and s.assists.track_guidance and racing and not d.finished) and true or false
    gd.hold=route and ((route.label or "SOLO").."  /  "..copy.hold) or nil
    if not gd.on then m.g_angle,gd.route=nil,nil;return end
    local rel,meters=derive.guidance(s,id)
    m.g_angle=m.g_angle and util.angle(m.g_angle+util.angle(rel-m.g_angle)*(1-math.exp(-dt/.08))) or rel
    gd.angle,gd.meters,gd.bright=m.g_angle,derive.round_distance(meters),math.abs(rel)>.35
    gd.route=route and ((route.name or "ROUTE").." / "..copy.follow) or nil
end
local function start(m,v,s,d,ctx)
    local st,race=v.start,s.race
    local counting=race.phase=="countdown"
    local go=race.phase=="racing" and race.elapsed<.8
    st.lights,st.go,st.counting=counting or go,go,counting
    for i=1,3 do st.lit[i]=counting and race.countdown<=4-i end
    st.digit=counting and math.max(1,math.ceil(race.countdown)) or nil
    if counting then
        local frac=st.digit-race.countdown
        st.digit_scale,st.digit_alpha=1.15+.9*(1-seg(frac,0,.25,outcubic)),1-seg(frac,.85,1)
    end
    if go then st.go_scale,st.go_alpha=1.2+.8*seg(race.elapsed,0,.25,outback),1-seg(race.elapsed,.5,.8) end
    local gone=race.phase=="racing" and seg(race.elapsed,1,1.4) or race.phase=="finished" and 1 or 0
    st.card=d.finished and 0 or seg(m.clock,.15,.5)*(1-gone)
    st.track=string.upper(s.track_name or s.track.id or "")
    st.world=string.upper((s.world and s.world.name) or "")
    st.grid=string.format("STARTING %d%s / %d   %d LAPS",d.position,derive.ordinal(d.position),#race.drivers,s.track.laps)
    st.prompt,st.prompt_sub=nil,nil
    if race.phase=="ready" then st.prompt,st.prompt_sub=st.track,copy.start
    elseif race.paused and ctx.screen~="RACE_FINISH" and not d.finished then st.prompt,st.prompt_sub=copy.paused,copy.resume end
end
-- One authoritative finish reveal: FINISH, the place, its trophy and (when the stored best changes) a chip, the crowd line,
-- then the time. The verdict is the campaign's own (campaign.judge), computed against the best finish snapshotted at race
-- start, so the card announces exactly what the results commit stores. Re-judged only if the place changes.
local function finish(m,v,d)
    local f,fin=v.finish,m.finish
    if not fin then f.show=false;v.dim=1;return end
    if fin.place~=d.position then fin.place,fin.verdict=d.position,campaign.judge(m.baseline.best_position,d.position) end
    local j=fin.verdict
    local tier=j and j.race_trophy
    f.show,f.age,f.n=true,m.clock-fin.t0,d.position
    f.place=d.position..derive.ordinal(d.position)
    f.tier=tier
    f.trophy=tier and copy.trophy[tier] or nil
    -- Upgrading an owned trophy outranks NEW BEST; both only apply to a podium finish, and never to a worse result.
    f.chip=tier and ((j.improved and j.previous_trophy) and copy.trophy_upgraded or j.new_best and copy.new_best) or nil
    f.crowd=copy.crowd[tier or "none"]
    f.time=derive.clock(d.finish_time)
    f.best_lap=d.best_lap and derive.clock(d.best_lap) or nil
    f.new_time,f.new_lap,f.p1=fin.new_time,fin.new_lap,d.position==1
    v.dim=1-.65*seg(f.age,0,.3)
end
function M.build(m,s,id,d,k,ctx)
    local v,race=m.v,s.race
    local dt=ctx.dt or 0
    local racing=race.phase=="racing" and not race.paused
    local fa,age=m.fade,m.clock-m.fade.t0
    for i=1,4 do v.fade[i]=seg(age,(i-1)*fa.stagger,(i-1)*fa.stagger+fa.dur,outcubic) end
    position(m,v,s,race);times(m,v,race,d)
    local lap,laps,final=derive.lap_state(d,s.track)
    v.lap.n,v.lap.laps,v.lap.final=lap,laps,final
    local ahead,behind=derive.neighbors(race,id)
    rival(m,v.rivals.ahead,s,d,k,ahead,dt);rival(m,v.rivals.behind,s,d,k,behind,dt)
    groove(m,v,s,k);drift(v,k)
    local st=s.scoring and s.scoring[id]
    v.riff.score,v.riff.style=st and st.total or 0,st and st.multiplier or 1
    local fb=triggers.feedback_of(s,id)
    v.feed.text=fb and fb.time>0 and fb.text or ""
    v.feed.alpha,v.feed.dy=fb and math.min(1,fb.time*3) or 0,fb and (1.5-math.min(1.5,fb.time))*8 or 0
    v.speed.kmh=math.floor(math.max(0,k.speed or 0)*3.6+.5)
    v.speed.boosted=((k.boost_time or 0)>0 or (k.remix_time or 0)>0) and true or false
    v.speed.off_track=(racing and not d.finished and k.surface=="offroad") and true or false
    guidance(m,v,s,id,d,racing,dt);start(m,v,s,d,ctx);finish(m,v,d);weather(m,v,s)
    v.accent=m.accent
    v.callouts=callouts.view(m.q)
    v.debug.on=s.debug and true or false
    v.debug.line=s.debug and string.format("CP %d -> %d / %s / v %.1f %.1f %.1f / %s",d.last_gate,d.next_gate,
        tostring(k.surface),k.vx or 0,k.vy or 0,k.vz or 0,string.upper(s.section or "")) or ""
    if s.debug then v.debug.weather_a,v.debug.weather_b,v.debug.weather_c,v.debug.weather_d,v.debug.weather_e=require("game.core.weather.debug").lines(s) else v.debug.weather_a,v.debug.weather_b,v.debug.weather_c,v.debug.weather_d,v.debug.weather_e="","","","","" end
    return v
end
return M
