-- Weather manager: the single weather state of a race, shared by every kart, the AI and the visuals.
--   profile (track data) -> seeded timeline (keyframes over race progress) -> continuous state (ladder position,
--   precipitation, road wetness, snow on the road) -> gameplay response (grip, drift) and visual response.
-- It is computed once per fixed step; karts and drivers only read from it. Nothing here rolls a die while racing:
-- everything random was decided when the timeline was generated from the seed.
local rng=require "game.core.weather.rng"
local profile_mod=require "game.core.weather.profile"
local timeline_mod=require "game.core.weather.timeline"
local ladder=require "game.core.weather.ladder"
local atmosphere=require "game.core.weather.atmosphere"
local surface=require "game.core.weather.surface"
local gameplay=require "game.core.weather.gameplay"
local data=profile_mod.data
local M={}
-- A race without weather: dry and clear, every effect at rest. Tracks and tests that do not ask for weather get this.
function M.disabled()
    local w={enabled=false,seed=0,scenario="none",label="NONE",race_progress=0,level=1,current_state="clear",target_state="clear",
        precipitation=0,precip_kind="none",rain_intensity=0,snow_intensity=0,cloud_amount=0,road_wetness=0,snow_amount=0,
        ambient_darkness=0,haze=0,spray_intensity=0,wet_cap=0,snow_cap=0,intensity=1,cloud_bias=0,key=1,peak_wetness=0,peak_snow=0,warm=0,snow_packed=0}
    w.gameplay=gameplay.new()
    return w
end
-- opts: seed (weather seed) or race_seed (derived per track), laps, lap_seconds, scenario / peak (forced, tests),
--       override {state, wetness, snow} (developer), on_change(from, to), log(text), profile (a raw profile instead of the track's: tests)
function M.new(track_id,opts)
    opts=opts or {}
    local profile=opts.profile and profile_mod.resolve(opts.profile,track_id) or profile_mod.for_track(track_id)
    local seed=opts.seed and math.floor(math.abs(opts.seed)) or rng.weather_seed(opts.race_seed or 0,track_id)       -- a whole number: it is printed and fed to the stream
    local override=opts.override or {}
    -- "clear" and "clear cold" are the same sky on a rain and a snow track: the override accepts either name
    local alias={clear="clear_cold",clear_cold="clear"}
    if override.state and not profile_mod.allows(profile,override.state) and alias[override.state] and profile_mod.allows(profile,alias[override.state]) then
        override.state=alias[override.state]
    end
    local timeline
    if override.state and profile_mod.allows(profile,override.state) then
        timeline=timeline_mod.forced(profile,override.state,seed,opts.laps)
    else
        override.rejected=override.state;override.state=nil          -- not a weather this track can show: stay on AUTO
        timeline=timeline_mod.generate(profile,seed,opts.laps,{lap_seconds=opts.lap_seconds,scenario=opts.scenario,peak=opts.peak,thaw=opts.thaw})
    end
    local first=timeline.keyframes[1]
    local w={enabled=true,track_id=track_id,opts=opts,seed=seed,scenario=timeline.scenario,label=timeline.label,profile=profile,timeline=timeline,rungs=profile.rungs,
        key=1,level=timeline.start_rung,target=timeline.start_rung,intensity=first.intensity,cloud_bias=timeline.cloud_bias,race_progress=0,
        road_wetness=timeline.initial.wetness,snow_amount=timeline.initial.snow,override=override,on_change=opts.on_change,log=opts.log,on_surface=opts.on_surface,
        precipitation=0,precip_kind="none",rain_intensity=0,snow_intensity=0,cloud_amount=0,ambient_darkness=0,haze=0,
        wet_cap=0,snow_cap=0,spray_intensity=0,peak_wetness=0,peak_snow=0,warm=0,snow_packed=0}
    if override.wetness or override.snow or override.packed then w.lock={wetness=override.wetness,snow=override.snow,packed=override.packed} end
    ladder.channels(w);w.target_state=w.current_state
    if w.lock then w.road_wetness=w.lock.wetness or w.road_wetness;w.snow_amount=w.lock.snow or w.snow_amount;w.snow_packed=w.lock.packed or 0 end
    w.atmosphere=atmosphere.new(profile,timeline,seed,opts)
    atmosphere.sample(w.atmosphere,0)
    surface.step(w,0)
    w.peak_wetness,w.peak_snow=w.road_wetness,w.snow_amount
    w.gameplay=gameplay.new()
    gameplay.update(w)
    if w.log then
        w.log(string.format("[WEATHER] seed=%d",seed))
        w.log("[WEATHER] scenario="..string.upper(timeline.scenario).." "..timeline_mod.describe(timeline))
        w.log("[ATMOSPHERE] "..atmosphere.line(w.atmosphere))
    end
    return w
end
-- Rebuilds a weather in place from changed options (the table, and the shared gameplay table inside it, stay the same objects, so karts,
-- AI drivers and the visuals keep their references). Mid-race the new weather snaps to what its timeline says at the current progress.
local function rebuild(w,opts)
    local progress=w.race_progress
    local old_atmosphere=w.atmosphere
    local fresh=M.new(w.track_id,opts)
    local gameplay_table=w.gameplay
    for k in pairs(w) do if k~="gameplay" then w[k]=nil end end
    for k,v in pairs(fresh) do if k~="gameplay" then w[k]=v end end
    if progress>0 then
        local keys=w.timeline.keyframes
        w.race_progress=progress
        while keys[w.key+1] and keys[w.key+1].progress<=progress do w.key=w.key+1 end
        w.level,w.target,w.intensity=keys[w.key].rung,keys[w.key].rung,keys[w.key].intensity
        ladder.channels(w)
        if not w.lock or not w.lock.wetness then w.road_wetness=w.wet_cap end
        if not w.lock or not w.lock.snow then w.snow_amount=w.snow_cap end
        w.warm=M.warm_target(w)
    end
    w.atmosphere.zones=old_atmosphere.zones
    atmosphere.sample(w.atmosphere,old_atmosphere.elapsed)
    surface.step(w,0)
    gameplay.update(w)
    w.target_state=w.rungs[w.target].id
    return w
end
local function copy(t) local o={};for k,v in pairs(t or {}) do o[k]=v end;return o end
-- Developer override: a state of this track (nil = AUTO, the seeded timeline), and a locked road wetness / snow (nil = free).
function M.set_override(w,state,wetness,snow,packed,fog)
    if not w.enabled then return w end
    local opts=copy(w.opts)
    opts.override={state=state,wetness=wetness,snow=snow,packed=packed}
    if fog~=nil then opts.atmosphere=fog end
    return rebuild(w,opts)
end
-- Another weather seed for the same race (developer): a new timeline, the override kept.
function M.reseed(w,seed)
    if not w.enabled then return w end
    local opts=copy(w.opts)
    opts.seed=seed
    opts.override=copy(w.override);opts.override.rejected=nil
    return rebuild(w,opts)
end

-- Seconds of one lap at normal pace: scales the minimum step between two weather changes to the race length.
function M.lap_seconds(track)
    local foundation=require "game.content.foundation.tracks"
    local entry=foundation[track.id]
    local calibration=entry and entry.calibration
    return calibration and calibration.normal_flying_lap or entry and entry.pace_target or data.timing.lap_seconds_fallback
end
-- The leader's share of the race distance: 0 until the start, 1 at the finish. Weather follows the race, never a lap number.
function M.race_progress(race)
    if race.phase~="racing" and race.phase~="finished" then return 0 end
    local best=0
    for _,d in ipairs(race.drivers) do if (d.progress or 0)>best then best=d.progress end end
    return math.min(1,best/math.max(1,#race.track.checkpoints*race.track.laps))
end
-- The warm spell the timeline planned (a thaw after a snow event): its value at the current race progress, 0 when there is none.
function M.warm_target(w)
    local list=w.timeline and w.timeline.warm
    if not list then return 0 end
    local value=0
    for i=1,#list do
        if list[i].progress<=w.race_progress then value=list[i].value else break end
    end
    return value
end
function M.step(w,dt,progress)
    if not w.enabled then return end
    if progress>w.race_progress then w.race_progress=math.min(1,progress) end         -- never runs backwards (respawns, rank noise)
    atmosphere.sample(w.atmosphere,w.atmosphere.elapsed+dt)
    local keys=w.timeline.keyframes
    while keys[w.key+1] and keys[w.key+1].progress<=w.race_progress do w.key=w.key+1 end
    local key=keys[w.key]
    local previous=w.current_state
    w.target=key.rung
    ladder.advance(w,dt,key.rung,key.speed)
    w.intensity=w.intensity+(key.intensity-w.intensity)*(1-math.exp(-dt*.5))
    ladder.channels(w)
    w.warm=w.warm+(M.warm_target(w)-w.warm)*(1-math.exp(-dt*data.surface.warm_speed))
    surface.step(w,dt)
    if w.road_wetness>w.peak_wetness then w.peak_wetness=w.road_wetness end
    if w.snow_amount>w.peak_snow then w.peak_snow=w.snow_amount end
    gameplay.update(w)
    if w.on_surface then local text=M.surface_announcement(w);if text then w.on_surface(text,w) end end
    if previous~=w.current_state then
        local from,to=data.states[previous].label,data.states[w.current_state].label
        if w.log then w.log(string.format("[WEATHER] %s -> %s (progress %.2f)",from,to,w.race_progress)) end
        if w.on_change then w.on_change(previous,w.current_state,w) end
    end
end
-- What the player is told when the sky changes (a short HUD banner), or nil when nothing worth saying changed: the first drops or flakes announce themselves
-- ("RAIN STARTING", "SNOW STARTING"), a heavier fall names the new state; when it stops, the road is named instead, because that is what grips (or does not).
function M.announcement(w,from,to)
    local a,b=data.states[from],data.states[to]
    if not a or not b then return nil end
    if b.kind~="dry" and a.kind=="dry" then return b.kind=="snow" and "SNOW STARTING" or "RAIN STARTING" end
    if b.kind~="dry" and b.precip>a.precip then return b.label end
    if a.kind~="dry" and b.kind=="dry" then
        if a.kind=="snow" then return w.snow_amount>.25 and "SNOW ON ROAD" or "CLEARING" end
        return w.road_wetness>.25 and "WET ROAD" or "CLEARING"
    end
    return nil
end
-- The road itself: the first time it gets properly wet ("TRACK GETTING WET") or white ("SNOW ON THE TRACK") while it is still falling. Called every step; says it once.
function M.surface_announcement(w)
    if not w.enabled then return nil end
    if not w.told_wet and w.rain_intensity>.05 and w.road_wetness>=.30 then w.told_wet=true;return "TRACK GETTING WET" end
    if not w.told_snow and w.snow_intensity>.05 and w.snow_amount>=.25 then w.told_snow=true;return "SNOW ON THE TRACK" end
    if not w.told_slush and w.snow_amount>.15 and w.road_wetness>=.30 and w.snow_intensity<=.05 then w.told_slush=true;return "SLUSH ON THE TRACK" end
    if not w.told_packed and w.snow_packed>=.60 and w.snow_amount>.30 then w.told_packed=true;return "PACKED SNOW" end
    return nil
end
-- Did the race stay dry enough for its lap times to be comparable? Personal bests and lap-time challenges count only then: a wet or snowy
-- road costs a little time for everybody, and a record or a challenge must not depend on the draw of the weather.
function M.clean(w)
    if not w or not w.enabled then return true end
    return w.peak_wetness<=data.records.max_wetness and w.peak_snow<=data.records.max_snow
end
-- The next planned change (for the debug overlay): {progress, state} or nil after the last keyframe.
function M.upcoming(w)
    local key=w.timeline and w.timeline.keyframes[w.key+1]
    return key and {progress=key.progress,state=key.state} or nil
end
function M.line(w)
    if not w.enabled then return "WEATHER off (dry)" end
    local next_key=M.upcoming(w)
    return string.format("WEATHER seed %d  %s  %s>%s  race %.2f  prec %.2f  wet %.2f  snow %.2f  packed %.2f  warm %.2f  grip %.3f%s",w.seed,string.upper(w.scenario),
        string.upper(w.current_state),string.upper(w.target_state),w.race_progress,w.precipitation,w.road_wetness,w.snow_amount,w.snow_packed or 0,w.warm or 0,
        w.gameplay.grip,next_key and string.format("  next %s @%.2f",next_key.state,next_key.progress) or "")
end
return M
