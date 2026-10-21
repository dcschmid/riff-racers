-- Weather timeline: the whole weather of a race, generated once before the start from (track profile, seed, laps).
-- A timeline is a short list of keyframes over race progress (0 = start, 1 = finish) plus the starting surface.
-- It is a pure function of its inputs: the same seed gives the same timeline, and nothing is rolled while racing.
local rng=require "game.core.weather.rng"
local profile_mod=require "game.core.weather.profile"
local scenario=require "game.core.weather.scenario"
local data=profile_mod.data
local TIMING=data.timing
local M={}
function M.length_class(laps)
    for _,class in ipairs(TIMING.length_classes) do if laps<=class.max_laps then return class end end
    return TIMING.length_classes[#TIMING.length_classes]
end
-- Surface at the start: a race that begins in rain (or snow) begins on a damp (or white) road.
local function initial(def,rung,r)
    local state=rung.state
    local share=def.wet_start and rng.range(r,def.wet_start[1],def.wet_start[2]) or 0
    return {wetness=state.kind=="rain" and state.wet_cap*share or 0,snow=state.kind=="snow" and state.snow_cap*share or 0}
end
-- opts: scenario (force one), peak (force the peak state of an event), thaw (force the warm spell after a snow event), lap_seconds (pace of the track, scales minimum steps)
function M.generate(profile,seed,laps,opts)
    opts=opts or {}
    laps=math.max(1,laps or 3)
    local class=M.length_class(laps)
    local race_seconds=(opts.lap_seconds or TIMING.lap_seconds_fallback)*laps
    local id=opts.scenario
    if id then assert(profile_mod.can_run(profile,id),"scenario "..id.." cannot run on "..profile.id) end
    id=id or rng.pick(rng.new(seed,1),profile.weights) or "stable_clear"
    local def=data.scenarios[id]
    local r=rng.new(seed,2)
    local ctx={profile=profile,r=r,def=def,class=class,race_seconds=race_seconds,force_peak=opts.peak}
    local bias=rng.range(r,TIMING.cloud_bias[1],TIMING.cloud_bias[2])
    local list,events={},{}
    local at=scenario.start(ctx,def.start)
    local start_rung=profile.rungs[at]
    if def.pattern=="hold" then scenario.hold(ctx,list,at)
    elseif def.pattern=="wander" then scenario.wander(ctx,list,at)
    else
        list[1]={progress=0,rung=at,state=start_rung.id,speed=1,intensity=1}
        local begin=rng.range(r,def.begin[1],def.begin[2])
        local count=id=="unstable" and 1+math.floor(rng.next(r)*class.max_events) or 1       -- repeated showers only in longer races
        for _=1,count do
            local finish,done=scenario.event(ctx,list,at,begin,events)
            at=finish
            begin=done+rng.range(r,def.gap and def.gap[1] or .1,def.gap and def.gap[2] or .2)
            if begin>TIMING.end_margin-.12 or events[#events].persists then break end
        end
    end
    local warm=(def.thaw or opts.thaw) and scenario.thaw(ctx,events,rng.new(seed,3),opts.thaw) or nil
    return {seed=seed,scenario=id,label=def.label,ladder=profile.ladder,profile=profile.id,laps=laps,length_class=class.id,
        race_seconds=race_seconds,keyframes=list,events=events,cloud_bias=bias,initial=initial(def,start_rung,r),
        start_rung=list[1].rung,warm=warm}
end
-- A developer-forced state: one keyframe, the road already at what the state would have made it.
function M.forced(profile,state,seed,laps)
    local rung=profile.rung_of[state] or 1
    local rung_state=profile.rungs[rung]
    return {seed=seed,scenario="forced",label="FORCED "..rung_state.state.label,ladder=profile.ladder,profile=profile.id,laps=laps or 3,
        length_class=M.length_class(laps or 3).id,race_seconds=0,events={},cloud_bias=0,start_rung=rung,
        keyframes={{progress=0,rung=rung,state=rung_state.id,speed=1,intensity=1}},
        initial={wetness=rung_state.state.wet_cap,snow=rung_state.state.snow_cap}}
end
-- Checks a timeline against its profile; returns a list of problems (empty when it is sound).
function M.problems(timeline,profile)
    local out={}
    local keys=timeline.keyframes
    if #keys==0 then out[1]="no keyframes";return out end
    if keys[1].progress~=0 then out[#out+1]="the first keyframe is not at the start" end
    for i,key in ipairs(keys) do
        if not profile.allowed[key.state] and not profile.rung_of[key.state] then out[#out+1]="state "..key.state.." is not allowed on "..profile.id end
        if key.progress<0 or key.progress>1 then out[#out+1]="progress out of range" end
        if i>1 then
            if key.progress<keys[i-1].progress then out[#out+1]="keyframes are not ordered" end
            if math.abs(key.rung-keys[i-1].rung)~=1 then out[#out+1]="jump "..keys[i-1].state.." -> "..key.state end
        end
    end
    return out
end
function M.describe(timeline)
    local parts={}
    for _,key in ipairs(timeline.keyframes) do parts[#parts+1]=string.format("%.2f %s",key.progress,key.state) end
    local thaw=""
    if timeline.warm then thaw=string.format(" thaw %.2f-%.2f (%.2f)",timeline.warm[1].progress,timeline.warm[2].progress,timeline.warm[1].value) end
    return string.format("seed=%d scenario=%s laps=%d [%s]%s",timeline.seed,timeline.scenario,timeline.laps,table.concat(parts," > "),thaw)
end
return M
