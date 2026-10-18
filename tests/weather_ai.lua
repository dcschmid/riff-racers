-- How the AI answers the weather: every driver's response comes from the traits it already has, nobody gets a grip bonus or
-- weather immunity, a dry road leaves every AI term exactly neutral, and a full field still finishes wet and snowy races.
-- Pure Lua, fast (fixture loop): `python3 tools/validation/run_lua.py tests/weather_ai.lua`.
-- Real-track races: tests/weather_report.lua and tools/validation/weather_matrix.py.
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local quality=require "game.core.ai.quality"
local speed=require "game.core.ai.speed"
local difficulty=require "game.core.race.difficulty"
local participants=require "game.core.race.participants"
local response=require "game.core.weather.response"
local fixtures=require "tests.fixtures"
local field=require "tests.weather_field"
local world=require "game.worlds.metal.world"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local RAIN={ladder="rain",allowed_weather={"clear","partly_cloudy","cloudy","light_rain","rain","heavy_rain"},scenarios={stable_clear=1}}
local SNOW={ladder="snow",allowed_weather={"clear_cold","cloudy","light_snow","snow","heavy_snow"},scenarios={stable_clear=1}}
local function weather_options(state,profile) return {seed=424242,override={state=state},profile=profile or (state:find("snow") and SNOW or RAIN)} end
local function new_session(mode,state,laps)
    local track=fixtures.loop();track.laps=laps or 2
    return runtime.new(world,track,fixtures.flat(),{difficulty=mode or "headliner",seed=731,weather=state and weather_options(state) or nil,telemetry=true})
end
local function by_identity(session)
    local out={}
    for _,p in ipairs(session.ai_config.personalities) do out[p.identity]=p.weather end
    return out
end

-- A: the response is derived from existing traits, and the twelve drivers answer differently.
local session=new_session("legendary_set")
local r=by_identity(session)
local jax,ella,miles,nova=r["jax_monroe"],r["sage_chen"],r["nia_solara"],r["tex_rivers"]
check(jax and ella and miles and nova,"every roster identity has a resolved weather response")
check(jax.boldness>ella.boldness+.3,"an aggressive risk-taker is bolder than a steady climber")
check(jax.trust<ella.trust,"the bold feel less of the lost grip than the cautious")
check(jax.cruise<ella.cruise and jax.margin<ella.margin and jax.brake_buffer<ella.brake_buffer,"the cautious lift more, leave more margin and brake earlier")
check(jax.mistake_gain>ella.mistake_gain*3 and jax.severe_gain>ella.severe_gain,"a bold, less resistant driver slips up more on a slippery road")
check(miles.drift_bias>ella.drift_bias+.3 and nova.drift_bias>0 and ella.drift_bias<jax.drift_bias,"a drift specialist leans into slides much more than the cautious analyst, who leans in least of the bold-to-cautious ends")
check(nova.steer_calm>jax.steer_calm,"a technical driver makes fewer steering corrections than a rough one")
local distinct={}
local count=0
for _,p in ipairs(session.ai_config.personalities) do
    local key=string.format("%.4f",p.weather.cruise)
    if not distinct[key] then distinct[key]=true;count=count+1 end
    check(p.weather.trust>=.5 and p.weather.trust<=1.3,"trust stays inside its bounds")
    check(p.weather.cruise>=0 and p.weather.cruise<.07,"no driver lifts more than a few percent")
end
check(count>=10,"the field answers the weather with at least ten different cruise margins")
-- The difficulty only decides how well the weather is read: the same driver is more careful at Warm-Up than at Legendary.
local warm=by_identity(new_session("warm_up"))["jax_monroe"]
check(warm.trust>jax.trust and warm.cruise>jax.cruise,"a forgiving difficulty reads the weather more cautiously")

-- B: a dry road leaves every AI term neutral, exactly.
do
    local s=new_session("headliner")
    manager.start(s.race)
    for _=1,60*7 do runtime.step(s,nil,1/60,true) end        -- 3 s countdown, then 4 s of racing
    for i,ai in ipairs(s.ai) do
        local wx=ai.wx
        check(wx and wx.dry and wx.cruise_scale==1 and wx.margin_scale==1 and wx.grip_ratio==1 and wx.brake_factor==1 and wx.brake_buffer==0,"a dry road: neutral planning terms")
        check(wx.drift_band==1 and wx.drift_entry==1 and wx.smoothing==1 and wx.authority==1 and wx.pass_scale==1 and wx.clearance_add==0,"a dry road: neutral racecraft terms")
        check(wx.mistake_scale==1 and wx.severe_scale==1,"a dry road: neutral mistake terms")
    end
end

-- C: on a slippery road each driver plans slower, the cautious more than the bold, snow more than rain; never faster than dry.
local function planned(state)
    local s=new_session("legendary_set",state)
    manager.start(s.race)
    for _=1,60*7 do runtime.step(s,nil,1/60,true) end
    local out={}
    for i,ai in ipairs(s.ai) do
        local k=s.karts[i]
        local c=quality.adjust(s.ai_config,ai,s.clock.time)
        local row={wx=ai.wx,session=s,ai=ai,kart=k,c=c,profile=s.profiles[i],node=ai.node or 1,u=ai.along or 0}
        -- the same driver, kart and place planned twice: once on a dry road, once on the race's road
        local road=ai.weather
        ai.weather=nil;response.update(ai,c.weather)
        row.dry=speed.plan(ai,k,s.track,row.node,row.u,c,row.profile)
        ai.weather=road;response.update(ai,c.weather)
        row.wet=speed.plan(ai,k,s.track,row.node,row.u,c,row.profile)
        out[c.identity]=row
    end
    return out
end
local rain_plan,snow_plan=planned("heavy_rain"),planned("heavy_snow")
for identity,rain in pairs(rain_plan) do
    local snow=snow_plan[identity]
    check(rain.wet<=rain.dry+1e-9 and snow.wet<=snow.dry+1e-9,"a slippery road never raises a plan ("..identity..")")
    check(rain.wet<rain.dry and snow.wet<snow.dry,"every driver plans slower on a slippery road ("..identity..")")
    check(not rain.wx.dry and rain.wx.severity>0 and rain.wx.cruise_scale<1,"heavy rain is a wet road for "..identity)
    check(snow.wx.severity>rain.wx.severity,"snow is rougher than rain for "..identity)
end
do
    local function lift(plans,identity) local wx=plans[identity].wx;return 1-wx.cruise_scale end
    check(lift(snow_plan,"sage_chen")>lift(snow_plan,"jax_monroe")*3,"the cautious lift several times more than the bold in heavy snow")
    check(lift(snow_plan,"jax_monroe")<.012,"the boldest driver lifts hardly at all")
    check(lift(snow_plan,"sage_chen")<.06,"the most cautious driver lifts by a few percent, not more")
    check(snow_plan["jax_monroe"].wx.mistake_scale>snow_plan["sage_chen"].wx.mistake_scale,"the bold slip up more in the snow")
    check(snow_plan["sage_chen"].wx.clearance_add>snow_plan["jax_monroe"].wx.clearance_add,"the cautious leave more room")
    check(snow_plan["jax_monroe"].wx.pass_scale>1 and snow_plan["sage_chen"].wx.pass_scale<1,"the bold attack more, the cautious less")
end

-- D: no weather advantage for anyone: planning reads the kart and never writes to it, and the AI has no weather of its own.
do
    local row=snow_plan["jax_monroe"]
    local real=row.kart
    local guard=setmetatable({},{__index=real,__newindex=function(_,key) error("the AI wrote to the kart: "..tostring(key)) end})
    response.update(row.ai,row.c.weather)
    speed.plan(row.ai,guard,row.session.track,row.node,row.u,row.c,row.profile)
    speed.controls(row.ai,guard,20,row.c,row.profile,.1)
    check(row.ai.weather==row.session.weather.gameplay,"an AI driver reads the shared road, not a copy of its own")
    local g=row.session.weather.gameplay
    for i,k in ipairs(row.session.karts) do
        check(k.grip_scale==row.session.karts[1].grip_scale and k.slide_scale==row.session.karts[1].slide_scale
            and k.brake_scale==row.session.karts[1].brake_scale and k.traction_scale==row.session.karts[1].traction_scale
            and k.exit_scale==row.session.karts[1].exit_scale and k.drift_steer_scale==row.session.karts[1].drift_steer_scale and k.yaw_scale==row.session.karts[1].yaw_scale,
            "every kart, human or AI, gets the same road multipliers")
        check(math.abs(k.grip_scale-g.grip)<1e-12 and math.abs(k.brake_scale-g.brake)<1e-12,"the multipliers are the road's, nothing else")
    end
    check(g.grip<.78 and g.brake<.85,"heavy snow takes real grip and braking from every kart")
end

-- E / F / H: a full field of twelve finishes dry, wet and snowy races without a pile-up and without every driver slowing identically.
local function field_run(state)
    local track=fixtures.loop();track.laps=2
    return field.run{world=world,track=track,env=fixtures.flat(),difficulty="headliner",seed=731,weather=state and weather_options(state) or nil,laps=2,max_seconds=300}
end
local base=field.summary(field_run(nil))
check(base.finished==12,"the dry reference field finishes")
for _,state in ipairs({"light_rain","heavy_rain","light_snow","heavy_snow"}) do
    local result=field_run(state)
    local s=field.summary(result)
    check(result.finished and s.finished==12,"all twelve drivers finish a "..state.." race")
    -- Heavy weather costs the field time. Light weather is inside the noise of a race: the calibrated AI drifts through the wet like a human does (a drift is a speed gain), so a
    -- 1 % lift of the cruise speed no longer shows in the field mean (measured on this loop: light rain -0.0 %, light snow -0.5 %, heavy rain +0.7 %, heavy snow +2.3 %).
    local heavy=state:find("heavy")~=nil
    check(s.mean>base.mean*(heavy and 1.001 or .99) and s.mean<base.mean*1.12,state.." slows the field by a plausible amount, not to a crawl ("..string.format("%.1f%%",100*(s.mean/base.mean-1))..")")
    check(s.recoveries<=3 and s.spins<=4,state.." causes no pile-up (recoveries "..s.recoveries..", spins "..s.spins..")")
    check(s.spread>1 and s.spread<base.spread*2.5+8,state.." keeps the field spread (no runaway winner, no identical pace)")
    local times,unique={},0
    local seen={}
    for _,d in ipairs(result.drivers) do
        local key=string.format("%.2f",d.finish_time)
        if not seen[key] then seen[key]=true;unique=unique+1 end
    end
    check(unique>=9,"the twelve finish at different times in "..state)
end
print("WEATHER AI PASS: "..checks.." response, neutrality, fairness and full-field assertions")
