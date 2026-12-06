-- Sprint 3 / AP-22: the benchmark module game/main/render_benchmark.lua keeps the result of AP-03 and adds, for the before/after comparison (tools/vfx_baseline.py ab), the number of slow frames, the slowest eight
-- frames with their race second and the median and the largest frame time of every whole race second of the window. Against the REAL module with a scripted series of frame times:
--   * the fields of AP-03 (frames, fps, median_ms, p95_ms, p99_ms, max_ms ...) are still there and are computed from the same sorted samples
--   * over_20_ms / over_25_ms / over_33_ms count the frames above 20, 25 and 33.4 ms; worst holds the slowest eight with their race second; per second: median and max of each whole race second
--   * a series without race seconds (the menu measurement of the old scenarios) still works (no `worst` race second, no per-second line values)
--   python3 tools/validation/run_lua.py tests/perf_benchmark.lua
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number" and math.abs(a-b)<=(eps or 1e-9),(why or "").." ("..tostring(a).." vs "..tostring(b)..")") end
-- the engine as far as the module uses it
local now=1000
socket={gettime=function() return now end}
json=json or {}
local encode=json.encode
json.encode=function(value)
    local function enc(v)
        local t=type(v)
        if t=="number" then return string.format("%.12g",v) elseif t=="string" then return string.format("%q",v) elseif t=="boolean" then return tostring(v) elseif t=="nil" then return "null" end
        local n=0 for _ in pairs(v) do n=n+1 end
        if n==#v then local out={} for i=1,#v do out[i]=enc(v[i]) end return "["..table.concat(out,",").."]" end
        local keys={} for k in pairs(v) do keys[#keys+1]=k end table.sort(keys)
        local out={} for _,k in ipairs(keys) do out[#out+1]=string.format("%q",k)..":"..enc(v[k]) end
        return "{"..table.concat(out,",").."}"
    end
    return enc(value)
end
package.loaded["game.render.diagnostics"]={info={family="vulkan"},window_width=1280,window_height=800,render_width=1280,render_height=800,engine={version="1.14.1",is_debug=true},hardware="hardware"}
package.loaded["game.render.quality"]={current=function() return {tier="HIGH",render_scale=1} end,pressure=function() return 0 end,get=function() return "HIGH" end}
package.loaded["game.core.build_info"]={dev_config=function(_,default) return default end}
local session={race={phase="racing",elapsed=0,paused=false},karts={1,2,3,4,5,6,7,8,9,10,11,12},mode="solo"}
package.loaded["game.core.session"]={current=session}
local benchmark=require "game.main.render_benchmark"
local lines
local function run(samples,stamps,racing)
    lines={}
    local old_print,old_exit=print,sys and sys.exit
    print=function(text) lines[#lines+1]=tostring(text) end
    sys=sys or {};sys.exit=function() end
    local state={started=now-100,last=now-.008,samples=samples,stamps=stamps,warmup=0,seconds=1,racing=racing,racing_started=racing,race_start=stamps and stamps[1]}
    if session.race then session.race.elapsed=stamps and stamps[#stamps] or 0 end
    local ok,err=pcall(benchmark.step,state)
    print=old_print;if old_exit then sys.exit=old_exit end
    assert(ok,tostring(err))
    local result,seconds,parts
    parts={}
    for _,line in ipairs(lines) do
        local text=line:match("^RENDER_BENCHMARK (.*)$");if text then result=text end
        local sec=line:match("^RENDER_BENCHMARK_SECONDS (.*)$");if sec then seconds=sec end
        local part=line:match("^RENDER_BENCHMARK_SECONDS_PART (.*)$");if part then parts[#parts+1]=part end
    end
    return result,seconds,parts
end
local function field(text,name) return tonumber(text:match('"'..name..'":(-?[%d%.e%-%+]+)')) end
-- 1. a scripted window: 240 frames over four race seconds (10 .. 13), 8 ms each, one slow frame of 40 ms in race second 11, a 21 ms and a 26 ms frame, a 34 ms frame in second 12
local samples,stamps={},{}
for i=1,240 do samples[i]=8;stamps[i]=10+(i-1)/60 end
samples[70]=40;samples[71]=21;samples[130]=26;samples[150]=34;samples[200]=20.5
local result,seconds=run(samples,stamps,true)
check(result~=nil and seconds~=nil,"the result line and the per-second line are printed")
-- the fields of AP-03 are still computed from the sorted samples
close(field(result,"frames"),241,0,"frames: the 240 scripted ones and the frame of the step itself (8 ms)")
close(field(result,"max_ms"),40,1e-9,"max_ms")
close(field(result,"median_ms"),8,1e-9,"median_ms")
close(field(result,"p99_ms"),26,1e-9,"p99_ms: the 239th of 241 sorted frame times")
close(field(result,"p95_ms"),8,1e-9,"p95_ms")
close(field(result,"fps"),241*1000/(40+21+26+34+20.5+236*8),1e-6,"fps = frames / sum of the frame times")
-- the additive fields
close(field(result,"over_20_ms"),5,0,"frames above 20 ms: 40, 21, 26, 34 and 20.5")
close(field(result,"over_25_ms"),3,0,"frames above 25 ms: 40, 26, 34")
close(field(result,"over_33_ms"),2,0,"frames above 33.4 ms: 40 and 34")
close(field(result,"p999_ms"),40,1e-9,"p99.9 of 241 frames is the slowest")
local worst=result:match('"worst":(%b[])')
check(worst~=nil,"worst is printed")
local first=worst:match('^%[(%b{})')
close(field(first,"ms"),40,1e-9,"the slowest frame first")
close(field(first,"race_t"),10+69/60,1e-9,"with its race second")
local count=0;for _ in worst:gmatch("{") do count=count+1 end
close(count,8,0,"eight frames")
-- per race second: first second, medians and maxima
close(tonumber(seconds:match('"first":(%d+)')),10,0,"the window starts in race second 10")
local med=seconds:match('"median":(%b[])');local max=seconds:match('"max":(%b[])')
local meds,maxs={},{}
for v in med:gmatch("[%d%.]+") do meds[#meds+1]=tonumber(v) end
for v in max:gmatch("[%d%.]+") do maxs[#maxs+1]=tonumber(v) end
close(#meds,4,0,"four whole race seconds");close(#maxs,4,0,"four maxima")
close(maxs[2],40,1e-9,"second 11 holds the 40 ms frame");close(maxs[3],34,1e-9,"second 12 holds the 34 ms frame")
close(meds[1],8,1e-9,"an undisturbed second has the median 8 ms");close(meds[2],8,1e-9,"a second with one slow frame still has the median 8 ms: the median is not the maximum")
-- 2. a series without race seconds (the menu measurement): the AP-03 fields work, nothing is invented
local plain={};for i=1,60 do plain[i]=16 end
local saved_race=session.race;session.race=nil          -- a window without a race (the menu measurement)
local result2,seconds2=run(plain,nil,false)
session.race=saved_race
check(result2~=nil,"the old measurement still prints its result")
close(field(result2,"median_ms"),16,1e-9,"median_ms without race seconds")
close(field(result2,"over_20_ms"),0,0,"no slow frame")
check(seconds2~=nil and not seconds2:match('"first":%d'),"no race second is invented for the per-second line")
-- 3. (S5-35, O-146) a race of eleven laps: 130 race seconds. The engine log cuts a printed line at about 3.9 kB, so a window of more than 100 seconds is printed again in whole parts of 60 seconds;
--    a short window (case 1) has no part
local _,_,short_parts=run(samples,stamps,true)
close(#short_parts,0,0,"a window of four seconds prints no parts")
local long,long_stamps={},{}
for i=1,260 do long[i]=8;long_stamps[i]=10+(i-1)/2 end
long[200]=40          -- race second 109 (stamp 10+199/2 = 109.5)
local _,long_seconds,long_parts=run(long,long_stamps,true)
check(long_seconds~=nil,"the whole line is still printed")
close(#long_parts,3,0,"130 seconds: parts of 60, 60 and 10 seconds")
local firsts,count_med,max_all={},0,0
for _,part in ipairs(long_parts) do
    firsts[#firsts+1]=tonumber(part:match('"first":(%d+)'))
    for _ in part:match('"median":(%b[])'):gmatch("[%d%.]+") do count_med=count_med+1 end
    for v in part:match('"max":(%b[])'):gmatch("[%d%.]+") do max_all=math.max(max_all,tonumber(v)) end
end
check(firsts[1]==10 and firsts[2]==70 and firsts[3]==130,"each part names the race second of its first entry")
close(count_med,130,0,"all 130 whole race seconds (10 .. 139) are in the parts")
close(max_all,40,1e-9,"the slow frame is in one of the parts")
print(string.format("perf_benchmark PASS: %d checks",checks))
