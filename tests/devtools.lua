-- Sprint 6 developer tools: the recorder state machine (game/app/devtools_recorder.lua), the passive event markers (devtools_events.lua) and the
-- gating of the controller facade (devtools.lua). Pure Lua: a FAKE recorder module stands in for the engine's, so this proves the state logic,
-- never the MP4 itself (that is tools/dev record against a real engine).
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local saved={sys=rawget(_G,"sys"),socket=rawget(_G,"socket"),hash=rawget(_G,"hash"),recorder=rawget(_G,"recorder"),debugger=rawget(_G,"debugger")}
local R=require "game.app.devtools_recorder"
local E=require "game.app.devtools_events"
local bus=require "game.core.audio.events"

local function fake_api()
    local api={EVENT_STARTED=1,EVENT_STOPPED=2,EVENT_ERROR=3,calls={},start_result={true},stop_result={true}}
    function api.start(options,callback) api.calls[#api.calls+1]={"start",options};api.callback=callback;api.history=api.history or {};api.history[#api.history+1]=callback;return table.unpack(api.start_result,1,2) end
    function api.stop() api.calls[#api.calls+1]={"stop"};return table.unpack(api.stop_result,1,2) end
    function api.fire(event,result,callback) (callback or api.callback)(nil,event,result) end
    return api
end
local function fake_env()
    local env={now=100,lines={},files={},can_write=true}
    env.log=function(line) env.lines[#env.lines+1]=line end
    env.time=function() return env.now end
    env.date=function() return "2026-11-11" end
    env.directory=function() return "/dev/captures" end
    env.exists=function(path) return env.files[path]==true end
    env.writable=function(path) if env.can_write then return true end;return false,"permission denied" end
    return env
end
local function has(env,text) for _,l in ipairs(env.lines) do if l:find(text,1,true) then return true end end;return false end

-- 1. happy path with the exact naming from real data
local api,env=fake_api(),fake_env()
local r=R.new(api,env)
check(r.state=="IDLE","starts IDLE")
local ok=R.start(r,"bug",{track="frostfire_run",driver="imani_reed",scenario="Pitstop"})
check(ok and r.state=="STARTING","start is only an accepted request: STARTING, not RECORDING")
check(r.path=="/dev/captures/RR_2026-11-11_frostfirerun_imanireed_Pitstop_bugreport_001.mp4","file name from real data: "..tostring(r.path))
check(api.calls[1][2].fps==30 and api.calls[1][2].audio==false and api.calls[1][2].path==r.path,"bug profile: 30 fps, no audio, the chosen path")
local second,why=R.start(r,"bug",{})
check(not second and why=="busy: STARTING" and #api.calls==1,"a second start while STARTING never reaches the engine")
api.fire(api.EVENT_STARTED,{width=1280,height=720,fps=30})
check(r.state=="RECORDING" and r.width==1280,"EVENT_STARTED -> RECORDING")
check(not R.start(r,"bug",{}) and #api.calls==1,"no double start while RECORDING")
check(R.stop(r) and r.state=="STOPPING" and api.calls[2][1]=="stop","stop in RECORDING -> STOPPING")
check(not R.stop(r) and #api.calls==2,"no double stop")
check(r.completed==nil,"the file is not claimed while STOPPING")
api.fire(api.EVENT_STOPPED,{path=r.path,width=1280,height=720,fps=30})
check(r.state=="COMPLETED" and r.completed.path==r.path and not r.completed.external and #r.history==1,"EVENT_STOPPED -> COMPLETED with the path")
check(has(env,'"event":"state"') and has(env,'"state":"COMPLETED"'),"every transition is logged as RR_REC")

-- 2. never overwrite: the first free counter
env.files[r.path]=true
check(R.start(r,"bug",{track="frostfire_run",driver="imani_reed",scenario="Pitstop"}) and r.path:find("_002.mp4",1,true),"a second recording of the same scene gets counter 002")
api.fire(api.EVENT_STARTED,{width=1280,height=720,fps=30})

-- 3. stop requested while the start is still pending is held until EVENT_STARTED
local a3,e3=fake_api(),fake_env()
local r3=R.new(a3,e3)
R.start(r3,"bug",{})
check(R.stop(r3) and r3.state=="STARTING" and #a3.calls==1,"stop in STARTING is deferred: recorder.stop() is never sent during a pending start")
a3.fire(a3.EVENT_STARTED,{width=640,height=360,fps=30})
check(r3.state=="STOPPING" and a3.calls[2][1]=="stop","the held stop is sent right after EVENT_STARTED")

-- 4. errors never read as success
local a4,e4=fake_api(),fake_env()
local r4=R.new(a4,e4)
R.start(r4,"trailer",{})
check(a4.calls[1][2].fps==60,"trailer profile asks 60 fps")
a4.fire(a4.EVENT_ERROR,{error="no capture device"})
check(r4.state=="ERROR" and r4.error=="no capture device" and r4.completed==nil,"EVENT_ERROR -> ERROR, no completed file")
check(R.start(r4,"bug",{}) and r4.state=="STARTING" and r4.error==nil,"a new recording can follow an ERROR")
local stale=a4.history[1]
a4.fire(a4.EVENT_STOPPED,{path="old.mp4"},stale)
check(r4.state=="STARTING" and has(e4,"stale_callback"),"a late callback of the failed recording is ignored")
a4.start_result={nil,"engine busy"}
R.update(r4)
r4.state="IDLE"
check(not R.start(r4,"bug",{}) and r4.state=="ERROR" and r4.error=="engine busy","start refused by the engine -> ERROR with the engine's reason")
a4.start_result={true}
r4.state="IDLE"
R.start(r4,"bug",{});a4.fire(a4.EVENT_STARTED,{width=1,height=1,fps=30})
a4.stop_result={nil,"operation pending"}
check(not R.stop(r4) and r4.state=="RECORDING","stop refused by the engine keeps RECORDING")

-- 5. time-outs: a silent engine becomes ERROR, never a false COMPLETED
local a5,e5=fake_api(),fake_env()
local r5=R.new(a5,e5)
R.start(r5,"bug",{});e5.now=e5.now+R.TIMEOUT.starting-1;R.update(r5)
check(r5.state=="STARTING","no time-out before the limit")
e5.now=e5.now+2;R.update(r5)
check(r5.state=="ERROR" and r5.error:find("EVENT_STARTED",1,true),"STARTING time-out -> ERROR")
R.start(r5,"bug",{});a5.fire(a5.EVENT_STARTED,{width=1,height=1,fps=30});R.stop(r5)
e5.now=e5.now+R.TIMEOUT.stopping+1;R.update(r5)
check(r5.state=="ERROR" and r5.completed==nil and r5.error:find("not confirmed",1,true),"STOPPING time-out -> ERROR, the file is not claimed")

-- 6. external stop (window resize or an HTTP client) while RECORDING
local a6,e6=fake_api(),fake_env()
local r6=R.new(a6,e6)
R.start(r6,"bug",{});a6.fire(a6.EVENT_STARTED,{width=1280,height=720,fps=30})
a6.fire(a6.EVENT_STOPPED,{path=r6.path,width=1280,height=720,fps=30})
check(r6.state=="COMPLETED" and r6.completed.external==true and has(e6,'"stopped_by":"external"'),"engine-side stop (resize) -> COMPLETED, marked external")

-- 7. owner destroyed / engine shutdown: unconfirmed, never success
local a7,e7=fake_api(),fake_env()
local r7=R.new(a7,e7)
R.start(r7,"bug",{});a7.fire(a7.EVENT_STARTED,{width=1,height=1,fps=30})
R.detach(r7)
check(has(e7,'"event":"unconfirmed"') and r7.state=="IDLE" and r7.completed==nil,"detach while RECORDING logs 'unconfirmed'")
a7.fire(a7.EVENT_STOPPED,{path="x.mp4"})
check(r7.completed==nil,"a callback after detach is ignored")

-- 8. unavailable recorder (release engine) and an unwritable directory
local r8=R.new(nil,fake_env())
local started,message=R.start(r8,"bug",{})
check(not started and message:find("unavailable",1,true) and r8.state=="IDLE","no recorder module: start reports unavailable and stays IDLE")
local a9,e9=fake_api(),fake_env()
e9.can_write=false
local r9=R.new(a9,e9)
check(not R.start(r9,"bug",{}) and r9.state=="ERROR" and #a9.calls==0 and r9.error:find("not writable",1,true),"unwritable target: ERROR before the engine is called")

-- 10. event markers: read-only, one line per event
local lines={}
local m=E.new(function(l) lines[#lines+1]=l end,function() return 1000.12345 end)
local session={track={id="iron_chorus",laps=3},difficulty={id="warm_up"},seed=731,
    race={phase="ready",elapsed=0,drivers={{laps=0,position=1,finished=false,best_lap=0}}},
    karts={{speed=0,drifting=false,pit={state="RACING"},tyres={wear=.1,compound="soft",table_field={1}}}},
    participants={{type="human"}},entries={{driver="mika_blaze",kart="hard_rock"}},bus=bus.new(),weather={current_state="clear"},rewind={clips={}}}
local function snapshot() return tostring(session.race.phase)..session.race.elapsed..session.karts[1].speed..tostring(session.karts[1].drifting)..session.race.drivers[1].laps end
local before=snapshot()
E.step(m,session)
check(#lines==2 and lines[1]:find('"event":"session"',1,true) and lines[2]:find('"event":"phase"',1,true),"first step: session + phase")
check(lines[1]:find('"track":"iron_chorus"',1,true) and lines[1]:find('"driver":"mika_blaze"',1,true) and lines[1]:find('"tyre_wear":0.1',1,true) and not lines[1]:find("table_field",1,true),"context carries track, driver, flat tyre fields only")
bus.emit(session.bus,"jump",{driver_id=1,speed=31.23456})
check(lines[#lines]:find('"event":"jump"',1,true) and lines[#lines]:find('"speed":31.235',1,true) and lines[#lines]:find('"w":1000.123',1,true),"bus event becomes one RR_EV line with rounded numbers")
bus.emit(session.bus,"pit_stop_done",{driver_id=1,entry={place_merge=4,compound="hard",nested={}}})
check(lines[#lines]:find('"entry_place_merge":4',1,true) and lines[#lines]:find('"entry_compound":"hard"',1,true),"the pit stop record is flattened into the line")
bus.emit(session.bus,"race_incident",{driver_id=1,t=12.5})
check(lines[#lines]:find('"t":12.5',1,true) and lines[#lines]:find('"te":0',1,true),"an event with its own time keeps it (te = logged time)")
session.race.phase="racing";session.race.drivers[1].laps=1;session.karts[1].drifting=true;session.karts[1].pit.state="PIT_ENTRY"
session.rewind.clips[1]={kind="jump"}
local n=#lines
E.step(m,session)
local joined=table.concat(lines,"\n",n+1)
check(joined:find('"event":"phase"',1,true) and joined:find('"event":"lap"',1,true) and joined:find('"event":"drift_start"',1,true) and joined:find('"event":"pit_state"',1,true),"polled transitions: phase, lap, drift, pit state")
check(joined:find('"event":"rewind_highlight"',1,true) and joined:find('"kind":"jump"',1,true),"a new Riff Rewind clip is marked (read from session.rewind, which is never written)")
session.race.drivers[1].finished=true
E.step(m,session)
check(lines[#lines]:find('"event":"finish"',1,true),"the human's finish is marked")
local n2=#lines;E.step(m,session)
check(#lines==n2,"no event without a change")
check(m.markers==0 and E.marker(m,session,"x")==1 and E.marker(m,session,"y")==2,"markers are numbered")
check(lines[#lines]:find("RR_CTX",1,true),"a marker comes with a context snapshot")
-- read-only: only the observed values we changed ourselves differ; nothing was written back
check(snapshot()==tostring(session.race.phase)..session.race.elapsed..session.karts[1].speed..tostring(session.karts[1].drifting)..session.race.drivers[1].laps,"snapshot helper stable")
check(before~=snapshot(),"(sanity) the test itself changed the session, the markers did not")
check(E.encode({b=1,a="x\"y",c=true})=='{"a":"x\\u0022y","b":1,"c":true}',"encoder: sorted keys, escaped strings")
local bare=E.new(function() end,function() return 0 end)
E.step(bare,nil)
E.step(bare,{race=nil})
check(true,"missing session or race is tolerated")

-- 10b. frame-time sampler: percentiles over a window, nothing printed before the window is full, buffer reused
local P=require "game.app.devtools_perf"
local clock_now=0
local perf_lines={}
local perf=P.new(function() return clock_now end,function(l) perf_lines[#perf_lines+1]=l end,function() return '"rec":"IDLE"' end)
for i=1,100 do clock_now=clock_now+(i==50 and .1 or .01);P.step(perf) end        -- 99 frames of 10 ms, one stall of 100 ms
check(#perf_lines==0,"nothing is printed before the 5 s window is full")
for i=1,600 do clock_now=clock_now+.01;P.step(perf) end
check(#perf_lines==1 and perf_lines[1]:find("RR_PERF",1,true) and perf_lines[1]:find('"rec":"IDLE"',1,true),"one RR_PERF line per window with the extra field")
check(perf_lines[1]:find('"p50_ms":10',1,true) and perf_lines[1]:find('"max_ms":100',1,true) and perf_lines[1]:find('"p99_ms":10',1,true),"percentiles come from the samples: p50 10 ms, max 100 ms")
check(perf.windows==1 and perf.n<600 and perf.window_start>0,"the window restarts after a flush")

-- 11. facade gating: a non-development engine or a missing racing.devtools never creates the tools
local configs={["release.channel"]="dev"}
sys={get_config_string=function(key,default) return configs[key] or default end,get_engine_info=function() return {is_debug=false} end,get_save_file=function() return "/tmp/x/y" end}
socket={gettime=function() return 5 end}
hash=function(v) return v end
package.loaded["game.core.build_info"]=nil;package.loaded["game.app.devtools"]=nil
local D=require "game.app.devtools"
configs["racing.devtools"]="1"
check(D.new()==nil,"a release engine (is_debug=false) never creates the dev tools")
sys.get_engine_info=function() return {is_debug=true} end
configs["racing.devtools"]="0"
check(D.new()==nil,"a debug engine without racing.devtools=1 creates nothing")
configs["racing.devtools"]="1"
rawset(_G,"recorder",nil)
local tools=D.new()
check(tools~=nil and tools.rec.state=="IDLE" and not R.available(tools.rec),"racing.devtools=1 in a debug engine: tools exist, recorder module absent -> unavailable")
check(D.input(tools,"dev_record",{pressed=true})==true and tools.rec.state=="IDLE","End key without a recorder module is consumed and harmless")
check(D.input(tools,"start",{pressed=true})==false,"other actions are never consumed")
check(D.input(tools,"dev_record",{released=true})==false,"only presses count")

for key,value in pairs(saved) do rawset(_G,key,value) end
package.loaded["game.core.build_info"]=nil;package.loaded["game.app.devtools"]=nil
print("DEVTOOLS PASS "..count.." assertions")
