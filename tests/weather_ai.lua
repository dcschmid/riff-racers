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
    -- The temperament alone (a neutral weather skill): the cautious lift several times more than the bold. Jax Monroe has no touch for snow (snow_skill .10), so he also
    -- loses pace to his own corrections and lifts more than a neutral bold driver would; Sage Chen is neutral and shows the cautious end.
    local neutral_bold=response.resolve(setmetatable({snow_skill=.5,rain_skill=.5},{__index=require("game.content.foundation.personalities").jax_monroe}),nil)
    check(neutral_bold.cruise*3<response.resolve(require("game.content.foundation.personalities").sage_chen,nil).cruise,"the cautious lift several times more than the bold (the temperament alone)")
    check(lift(snow_plan,"jax_monroe")>neutral_bold.cruise,"a driver without the touch for snow lifts more than his temperament alone would ("..lift(snow_plan,"jax_monroe")..")")
    check(lift(snow_plan,"sage_chen")<.06,"the most cautious driver lifts by a few percent, not more")
    for identity,plan in pairs(snow_plan) do check(lift(snow_plan,identity)<.09,identity..": nobody lifts by more than a few percent on straights, not even without the touch") end
    check(snow_plan["jax_monroe"].wx.mistake_scale>snow_plan["sage_chen"].wx.mistake_scale,"the bold slip up more in the snow")
    check(snow_plan["sage_chen"].wx.clearance_add>snow_plan["jax_monroe"].wx.clearance_add,"the cautious leave more room")
    check(snow_plan["jax_monroe"].wx.pass_scale>1 and snow_plan["sage_chen"].wx.pass_scale<1,"the bold attack more, the cautious less")
end

-- C2: nobody plans a wet bend faster than the road holds. The controller turns a kart no harder than `lat_limit`, so a plan at or above it (all twelve did that: 32.7 m/s where 30.5 was possible) runs
-- wide into the wall; the drift bonus and the wide line do not count, because the limit knows neither.
do
    local reserve=require("game.content.foundation.weather").ai.corner.reserve
    check(reserve>.5 and reserve<1,"a driver keeps a reserve, and not the whole road")
    for _,state in ipairs({"rain","heavy_rain","heavy_snow"}) do
        local s=new_session("legendary_set",state)
        manager.start(s.race)
        for _=1,60*7 do runtime.step(s,nil,1/60,true) end
        local g,nodes=s.weather.gameplay,0
        for i,ai in ipairs(s.ai) do
            local k,c=s.karts[i],quality.adjust(s.ai_config,ai,s.clock.time)
            response.update(ai,c.weather)
            check(math.abs(ai.wx.hold-g.lat_limit*reserve)<1e-9,"the same road and the same reserve for every driver")
            local real={speed=0,yaw_scale=k.yaw_scale,grip_scale=k.grip_scale,boost_time=1,boost_strength=13}             -- boosting: the bend is the only thing left that can hold the plan down
            for node,d in ipairs(s.track.ai_path) do
                local bend=math.abs(d.curvature)
                if bend>.01 then
                    local plan=speed.plan(ai,real,s.track,node,0,c,s.profiles[i])
                    check(plan<=math.max(8,math.sqrt(g.lat_limit*reserve/bend))+1e-6,state..": the plan stays inside what the road holds (node "..node..")")
                    nodes=nodes+1
                end
            end
        end
        check(nodes>100,"the loop has bends to check")
    end
    local dry={dry=true}
    check(speed.held(30,.05,dry)==30 and speed.held(30,.05,nil)==30,"a dry road has no such limit")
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
-- I: weather skill (rain_skill / snow_skill): decisions only, neutral at .5, true perception for a master, exaggeration for a driver without the touch.
do
    local gameplay=require "game.core.weather.gameplay"
    local personalities=require "game.content.foundation.personalities"
    local function road(o)
        local w={road_wetness=o.wet or 0,snow_amount=o.snow or 0,rain_intensity=0,snow_intensity=0,snow_packed=o.packed or 0,wet_cap=0,snow_cap=0,cloud_amount=.9,gameplay=gameplay.new()}
        gameplay.update(w)
        return w.gameplay
    end
    local function wx_of(base,rain_skill,snow_skill,g)
        local p=setmetatable({rain_skill=rain_skill,snow_skill=snow_skill},{__index=personalities[base]})
        local r=response.resolve(p,nil)
        local ai={weather=g}
        response.update(ai,r)
        return ai.wx,r
    end
    local rain,snow,slush=road({wet=1}),road({snow=1}),road({snow=.75,wet=.65})
    for _,base in ipairs({"jax_monroe","sage_chen","daniel_stormforge"}) do
        local n,r=wx_of(base,.5,.5,rain)
        local s=rain.severity
        check(math.abs(n.cruise_scale-(1-r.cruise*s))<1e-12 and math.abs(n.margin_scale-(1-r.margin*s))<1e-12,base..": a neutral driver lifts exactly as before the skill existed")
        check(math.abs(n.grip_ratio-(1-(1-rain.grip)*r.trust)/rain.grip)<1e-12 and math.abs(n.mistake_scale-(1+s*r.mistake_gain))<1e-12,base..": and perceives and slips up exactly as before")
        local m=wx_of(base,.95,.95,rain)
        local u=wx_of(base,.05,.05,rain)
        check(m.cruise_scale>n.cruise_scale and n.cruise_scale>u.cruise_scale,base..": a master keeps more pace than the neutral driver, the driver without the touch less ("..string.format("%.3f / %.3f / %.3f",m.cruise_scale,n.cruise_scale,u.cruise_scale)..")")
        check(m.margin_scale>n.margin_scale and n.margin_scale>u.margin_scale,base..": the same in the corners")
        check(m.mistake_scale<n.mistake_scale and n.mistake_scale<u.mistake_scale,base..": a master slips up less, the driver without the touch more")
        check(math.abs(m.grip_ratio-1)<math.abs(n.grip_ratio-1) and math.abs(n.grip_ratio-1)<=math.abs(u.grip_ratio-1)+1e-12,base..": a master perceives the road truer, the temperament's bias grows without the touch")
        check(u.brake_buffer>=n.brake_buffer and n.brake_buffer>=m.brake_buffer,base..": and brakes earlier without the touch")
    end
    -- the kind of road decides which skill counts
    local a=wx_of("daniel_stormforge",.95,.5,snow)
    local b=wx_of("daniel_stormforge",.5,.5,snow)
    check(a.cruise_scale==b.cruise_scale and a.margin_scale==b.margin_scale and a.mistake_scale==b.mistake_scale,"a rain master is a neutral driver on a snowy road")
    local c=wx_of("daniel_stormforge",.5,.95,snow)
    local d=wx_of("daniel_stormforge",.5,.95,rain)
    local e=wx_of("daniel_stormforge",.5,.5,rain)
    check(c.cruise_scale>b.cruise_scale and d.cruise_scale==e.cruise_scale,"a snow master is a master on snow only")
    local sm,sn,su=wx_of("daniel_stormforge",.95,.95,slush),wx_of("daniel_stormforge",.5,.5,slush),wx_of("daniel_stormforge",.05,.05,slush)
    check(sm.cruise_scale>sn.cruise_scale and sn.cruise_scale>su.cruise_scale,"on slush (snow and water) the skills mix")
    check(slush.snow_share>0 and slush.snow_share<1 and snow.snow_share>.99 and rain.snow_share==0,"the share of snow in what the road takes: 0 rain, between for slush, 1 snow ("..slush.snow_share..")")
    -- a dry road is dry for everybody, whatever they are
    local dry=road({})
    local dm=wx_of("jax_monroe",.05,.05,dry)
    check(dm.dry and dm.cruise_scale==1 and dm.margin_scale==1 and dm.mistake_scale==1 and dm.grip_ratio==1,"on a dry road the skill changes nothing")
    -- the road itself is untouched by anybody's skill
    local before={rain.grip,rain.brake,rain.slide,rain.traction,rain.steer,rain.severity}
    wx_of("jax_monroe",.05,.05,rain);wx_of("tex_rivers",.95,.95,rain)
    local after={rain.grip,rain.brake,rain.slide,rain.traction,rain.steer,rain.severity}
    local same=true
    for i=1,#before do same=same and before[i]==after[i] end
    check(same,"the shared road (grip, brakes, traction, steering) is the same table for everybody, whatever their skill")
    -- the roster: four specialists among the drivers who rarely win a dry race, three who lose their edge, the rest neutral
    local rain_masters,snow_masters,weak,neutral_count={}, {}, {}, 0
    for id,p in pairs(personalities) do
        check(p.rain_skill and p.snow_skill and p.rain_skill>=0 and p.rain_skill<=1 and p.snow_skill>=0 and p.snow_skill<=1,id..": both skills are numbers between 0 and 1")
        if p.rain_skill>=.85 then rain_masters[#rain_masters+1]=id end
        if p.snow_skill>=.85 then snow_masters[#snow_masters+1]=id end
        if p.rain_skill<=.3 or p.snow_skill<=.3 then weak[#weak+1]=id end
        if p.rain_skill==.5 and p.snow_skill==.5 then neutral_count=neutral_count+1 end
    end
    table.sort(rain_masters);table.sort(snow_masters);table.sort(weak)
    check(table.concat(rain_masters,",")=="luca_moretti,tex_rivers","the rain specialists: Luca Moretti and Tex Rivers ("..table.concat(rain_masters,",")..")")
    check(table.concat(snow_masters,",")=="rhythm_kaur,valen_koa","the snow specialists: Rhythm Kaur and Valen Koa ("..table.concat(snow_masters,",")..")")
    check(table.concat(weak,",")=="jax_monroe,mika_blaze,zoe_volt","the three hard attackers lose their edge when the road lets go ("..table.concat(weak,",")..")")
    check(neutral_count==5,"five drivers are neutral")
    local ranked={}
    for id,p in pairs(personalities) do ranked[#ranked+1]={id,p.raw_skill} end
    table.sort(ranked,function(x,y) return x[2]<y[2] end)
    local median=(ranked[6][2]+ranked[7][2])/2
    for _,id in ipairs({"tex_rivers","luca_moretti","rhythm_kaur","valen_koa"}) do check(personalities[id].raw_skill<=median+1e-9,id..": a specialist is a driver whose dry pace is at or below the field's median (so it changes who has a chance)") end
end
print("WEATHER AI PASS: "..checks.." response, neutrality, fairness and full-field assertions")
