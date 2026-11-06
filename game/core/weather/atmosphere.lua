-- A track-configured atmosphere plan alongside the existing precipitation timeline.
-- Stream 4 never consumes precipitation/thaw/AI randomness. All motion uses race seconds.
local rng=require "game.core.weather.rng"
local data=require "game.content.foundation.weather"
local M={}
local function smooth(x) x=math.max(0,math.min(1,x));return x*x*(3-2*x) end
function M.allowed(profile,id)
    if id=="auto" or id=="no_fog" then return true end
    local cfg=profile.atmosphere
    if not cfg then return false end
    for _,weights in pairs(cfg.scenarios) do if (weights[id] or 0)>0 then return true end end
    return false
end
function M.new(profile,timeline,seed,opts)
    opts=opts or {}
    local cfg=profile.atmosphere
    local r=rng.new(seed,4)
    local family="dry"
    for _,key in ipairs(timeline.keyframes) do
        local kind=data.states[key.state].kind
        if kind~="dry" then family=kind;break end
    end
    local override=opts.atmosphere
    if override and not M.allowed(profile,override) and not opts.force_atmosphere then override=nil end
    local id=override and override~="auto" and override or cfg and rng.pick(r,cfg.scenarios[family]) or "no_fog"
    if not data.atmosphere.scenarios[id] then id="no_fog" end
    local def=data.atmosphere.scenarios[id]
    local angle=rng.range(r,0,math.pi*2)
    local seconds=timeline.race_seconds>0 and timeline.race_seconds or (opts.lap_seconds or 100)*(opts.laps or 3)
    local a={hold_event=override and override~="auto" and def.envelope=="event",scenario=id,type=def.type,elapsed=0,duration=seconds,definition=def,config=cfg,
        scale=rng.range(r,.85,1),begin=rng.range(r,.12,.24),finish=rng.range(r,.65,.88),
        wind_angle=angle,wind_base=cfg and rng.range(r,cfg.wind[1],cfg.wind[2]) or 0,
        wind_gust_duration=rng.range(r,9,18),wind_phase=rng.range(r,0,6.28),wind_strength=0,
        wind_x=math.cos(angle),wind_z=math.sin(angle),wind_gust_intensity=0,
        fog_density=0,fog_start_distance=def.start,fog_end_distance=def.finish,
        fog_height=def.height,fog_height_falloff=def.falloff,ground_fog_amount=0,haze_amount=0,
        visibility_factor=1,fog_color=cfg and cfg.color or {.55,.62,.72},zones={}}
    return a
end
-- Pure evaluation at elapsed race time: identical at 30/60/144 Hz, no render clock integration.
function M.sample(a,seconds)
    a.elapsed=seconds
    local d=a.definition
    local p=seconds/math.max(1,a.duration)
    local amount=1
    if a.hold_event then amount=1
    elseif d.envelope=="morning" then amount=1-smooth(p/.8)
    elseif d.envelope=="in" then amount=smooth((p-a.begin)/.35)
    elseif d.envelope=="out" then amount=1-smooth((p-.12)/.6)
    elseif d.envelope=="event" then amount=smooth((p-a.begin)/.22)*(1-smooth((p-a.finish)/.18)) end
    amount=amount*a.scale
    a.fog_density=d.density*amount
    a.ground_fog_amount=d.ground*amount
    a.haze_amount=d.haze*amount
    a.visibility_factor=1-.5*a.fog_density
    local phase=seconds/a.wind_gust_duration*math.pi*2+a.wind_phase
    local pulse=(.5+.5*math.sin(phase))^4
    a.wind_gust_intensity=pulse*(d.gust or .35)
    a.wind_strength=a.wind_base*(1+a.wind_gust_intensity)
    local angle=a.wind_angle+.12*math.sin(seconds*.031+a.wind_phase)
    a.wind_x,a.wind_z=math.cos(angle),math.sin(angle)
end
-- Resolve authored node-relative banks once, after the existing track has been prepared.
function M.bind(a,track)
    for _,zone in ipairs(a.config and a.config.zones or {}) do
        local p=track.points[zone.node]
        if p then a.zones[#a.zones+1]={x=p.x+math.cos(p.yaw or 0)*zone.lateral,
            y=(p.y or 0)+zone.height*.35,z=p.z-math.sin(p.yaw or 0)*zone.lateral,
            radius=zone.radius,height=zone.height,drift=zone.drift or 2} end
    end
end
function M.line(a)
    if not a then return "FOG off" end
    return string.format("FOG %s %s density %.2f start %.0f end %.0f height %.1f RGB %.2f %.2f %.2f vis %.2f WIND %.2f %.2f / %.1f gust %.2f",
        a.fog_density+a.ground_fog_amount>.001 and "on" or "off",string.upper(a.scenario),a.fog_density,a.fog_start_distance,a.fog_end_distance,
        a.fog_height,a.fog_color[1],a.fog_color[2],a.fog_color[3],a.visibility_factor,a.wind_x,a.wind_z,a.wind_strength,a.wind_gust_intensity)
end
return M
