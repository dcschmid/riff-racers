-- What the weather costs per frame in Lua (no engine): the manager step, the per-kart multipliers, the AI's per-decision terms, the shader
-- constants, the puddles, the GPU rain / snow / spray constants and the tyre marks, for twelve karts. Asserts the design rules: no table is allocated per frame, and the whole thing stays far
-- below a millisecond. Prints the breakdown; `python3 tools/validation/run_lua.py tests/weather_perf.lua` (the engine's render and particle cost is measured
-- natively: docs/weather.md, tools/render_audit/benchmark.py).
local saved={}
for _,name in ipairs({"vmath","render","buffer","resource","go","hash"}) do saved[name]=_G[name] end
local saved_quality=package.loaded["game.render.quality"]
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return {a=a} end}
render={constant_buffer=function() return {} end}
hash=function(name) return name end
local stored={}
buffer={VALUE_TYPE_FLOAT32=1,create=function(n,streams) local b={streams={}};for _,st in ipairs(streams) do local a={};for i=1,n*st.count do a[i]=0 end;b.streams[st.name]=a end;return b end,      -- streams are fixed arrays, as in the engine
    get_stream=function(b,name) return b.streams[name] end}
resource={create_buffer=function(path,t) stored[path]=t.buffer;return path end,get_buffer=function(path) return stored[path] end,set_buffer=function() end}
go={set=function() end}
local tier={prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1}
package.loaded["game.render.quality"]={current=function() return tier end}        -- the real one returns a cached table too
for _,name in ipairs({"game.render.weather_look","game.render.weather_fx","game.render.weather_spray","game.render.weather_marks","game.core.weather.puddles"}) do package.loaded[name]=nil end
local manager=require "game.core.weather.manager"
local gameplay=require "game.core.weather.gameplay"
local response=require "game.core.weather.response"
local fx=require "game.render.weather_fx"
local marks=require "game.render.weather_marks"
local puddles=require "game.core.weather.puddles"
local events=require "game.core.audio.events"
local look=require "game.render.weather_look"
local difficulty=require "game.core.race.difficulty"
local personalities=require "game.content.foundation.personalities"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end

local DT=1/60
local FRAMES=60*120                      -- two minutes of racing
local w=manager.new("machine_reign",{seed=483927,laps=5,lap_seconds=95,scenario="rain_front",peak="heavy_rain"})
local karts,ais,responses={},{},{}
local names={}
for name in pairs(personalities) do names[#names+1]=name end
table.sort(names)
for i=1,12 do
    karts[i]={x=i*5,y=.28,z=i*3,yaw=0,vx=0,vz=22,speed=22,grounded=true,surface="road",drifting=i%3==0}
    ais[i]={weather=w.gameplay}
    responses[i]=response.resolve(personalities[names[(i-1)%#names+1]],difficulty.get("headliner").ai)
end
local session={karts=karts,weather=w,race={paused=false,drivers={}},humans={[1]={entrant_id=1}},clock={time=0},bus=events.new(),puddle_state={},shelter={}}
for i=1,12 do session.race.drivers[i]={finished=false} end
local catalog=require "game.content.catalog"
local query=require "game.core.track.query"
local track=require(catalog.track("machine_reign").runtime_module)
query.prepare(track)
session.puddles=puddles.build(track)
local state_fx=fx.new()
local state_marks=marks.new("#wx_marks")
local state_look=look.new()
local buffers={rain={},snow={},spray={},burst={}}
local constants={cam_world=vec(0,6,-10,1)}
local function timed(label,fn)
    collectgarbage("collect");collectgarbage("stop")
    local before=collectgarbage("count")
    local started=os.clock()
    for frame=1,FRAMES do fn(frame) end
    local seconds=os.clock()-started
    local grown=collectgarbage("count")-before
    collectgarbage("restart")
    return seconds/FRAMES*1e6,grown
end
local rows={}
local function measure(label,fn,allocation_free)
    local micro,grown=timed(label,fn)
    rows[#rows+1]=string.format("  %-34s %7.2f us/frame   memory growth %7.1f KB over %d frames",label,micro,grown,FRAMES)
    if allocation_free then check(grown<48,label.." allocates nothing per frame ("..string.format("%.1f",grown).." KB over "..FRAMES.." frames)") end
    return micro
end
local total=0
total=total+measure("weather step",function(f) manager.step(w,DT,(f%FRAMES)/FRAMES) end,true)
total=total+measure("kart multipliers x12",function() for i=1,12 do gameplay.apply(karts[i],w.gameplay) end end,true)
total=total+measure("AI weather terms x2 per frame",function(f) for i=1,2 do local n=(f*2+i)%12+1;response.update(ais[n],responses[n]) end end,true)
total=total+measure("shader constants + puddles",function(f) session.clock.time=f*DT;look.sample(state_look,session,f*DT);look.apply(state_look,constants,session,karts[1]) end,true)
total=total+measure("puddles: fill, 12 karts, events",function(f) puddles.update(session.puddles,w);for i=1,12 do puddles.kart(session,i,karts[i],DT) end end,true)
total=total+measure("rain, snow, spray x12 (sample)",function(f) fx.sample(state_fx,session,DT) end,true)
total=total+measure("per view: constants",function(f) fx.apply(state_fx,buffers,constants,karts[1],session) end,true)
total=total+measure("tyre marks x24 wheels",function(f) for i=1,12 do karts[i].z=karts[i].z+22*DT end;marks.step(state_marks,session,f*DT) end,true)
check(total<250,"the whole weather costs less than a quarter of a millisecond per frame in Lua ("..string.format("%.1f",total).." us)")
-- Resolving a driver's response is a one-off at session start.
local started=os.clock()
for _=1,2000 do for i=1,12 do response.resolve(personalities[names[(i-1)%#names+1]],difficulty.get("headliner").ai) end end
local resolve_us=(os.clock()-started)/(2000*12)*1e6
check(resolve_us<30,"resolving a driver's weather response is a few microseconds")
-- Generating a whole race timeline is a one-off at race start.
local timeline=require "game.core.weather.timeline"
local profile=require("game.core.weather.profile").for_track("machine_reign")
started=os.clock()
for seed=1,500 do timeline.generate(profile,seed,7,{lap_seconds=95}) end
local timeline_us=(os.clock()-started)/500*1e6
check(timeline_us<3000,"a race's whole weather timeline takes a few milliseconds at most")
print("WEATHER PERF (Lua, per frame, 12 karts, 2 minutes of heavy rain):")
for _,row in ipairs(rows) do print(row) end
print(string.format("  %-34s %7.2f us/frame",  "TOTAL",total))
print(string.format("  one-off: driver response %.1f us, timeline %.0f us",resolve_us,timeline_us))
for name,value in pairs(saved) do _G[name]=value end
package.loaded["game.render.quality"]=saved_quality
for _,name in ipairs({"game.render.weather_look","game.render.weather_fx","game.render.weather_spray","game.render.weather_marks","game.core.weather.puddles"}) do package.loaded[name]=nil end
print("WEATHER PERF PASS: "..checks.." cost and allocation assertions")
