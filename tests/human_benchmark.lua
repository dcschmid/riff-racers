-- Development pace recorder (game/main/human_benchmark.lua): one RIFF_HUMAN line per finished human entrant, nothing otherwise,
-- and nothing in the game reads it back (no adaptive difficulty). The entrant is driven by AI controls through the human input path.
-- Optional: python3 tools/validation/run_lua.py tests/human_benchmark.lua TRACK [LAPS]  prints the line for a real track (feed it to human_vs_ai.py).
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local ai_driver=require "game.core.ai.driver"
local harness=require "tests.lap_harness"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local benchmark=require "game.main.human_benchmark"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local args=ARGS or {}
local track,environment
if args[1] then
    local catalog=require "game.content.catalog"
    local item=catalog.track(args[1]);world=catalog.world(item.world_id).config
    track=require(item.runtime_module);environment=harness.environment(track)
else track,environment=fixtures.loop(),fixtures.flat() end
local session=runtime.new(world,track,environment,{difficulty="headliner",seed=731,humans={{player_slot=1}}})
session.track.laps=tonumber(args[2]) or 2
check(session.seed==731,"the session remembers its race seed")
for i=2,#session.karts do session.race.drivers[i].finished=true;session.karts[i].x=2000+i*20;session.karts[i].z=2000 end
manager.start(session.race)
local lines={}
local original=print
print=function(...) local text=table.concat({...},"\t");if text:find("RIFF_HUMAN",1,true) then lines[#lines+1]=text else original(...) end end
local recorder=benchmark.new()
local k=session.karts[1]
for _=1,session.track.laps*150*60 do
    local controls=ai_driver.step(session.ai[1],k,session.track,session.karts,session.ai_config,session.race.drivers[1].laps,session.clock.time,session.race.drivers[1],1/60,session.profiles[1])
    runtime.step(session,controls,1/60,false)
    harness.clamp_walls(session.track,k,session,1);harness.clamp_corridor(session,k,1)
    benchmark.check(recorder,session,1/60)
    if session.race.drivers[1].finished then break end
end
benchmark.check(recorder,session,1/60);benchmark.check(recorder,session,1/60)
print=original
check(session.participants[1].type=="human","entrant 1 is a human entrant")
check(session.race.drivers[1].finished,"the human entrant finished the race")
check(#lines==1,"exactly one RIFF_HUMAN line is printed, once")
local line=lines[1]
for _,pattern in ipairs({'"v":1','"track":"[%w_]+"','"difficulty":"headliner"','"seed":731','"laps":%d+','"driver":"[%w_]+"','"kart":"[%w_]+"','"position":1',
    '"lap_times":%[[%d%.,]+%]','"segments":%[[%d%.,]*%]','"drift_boosts":%[%d+,%d+,%d+%]','"boost_share":[%d%.]+','"mean_speed":[%d%.]+'}) do
    check(line:find(pattern),"RIFF_HUMAN carries "..pattern)
end
-- The eight segments partition the flying lap: they add up to its time (a lap has `gates` crossings, the last one the finish line).
do
    local segments=require "game.core.race.segments"
    local gates=22
    local driver={laps=3,gate_times={[0]=0}}
    local t=0
    for crossing=1,3*gates do t=t+1+(crossing%5)*.1;driver.gate_times[crossing]=t end
    local out=segments.mean(driver,gates,8)
    local total=0;for _,v in ipairs(out) do total=total+v end
    local flying=((driver.gate_times[2*gates]-driver.gate_times[gates])+(driver.gate_times[3*gates]-driver.gate_times[2*gates]))/2
    check(#out==8 and math.abs(total-flying)<1e-9,"eight equal gate groups add up to the mean flying lap")
    local listed=line:match('"segments":%[([%d%.,]*)%]')
    if listed~="" then
        local sum=0;for v in listed:gmatch("[%d%.]+") do sum=sum+tonumber(v) end
        check(math.abs(sum-tonumber(line:match('"mean_flying":([%d%.]+)')))<.02,"the recorded segments add up to the recorded flying lap")
    end
end
if args[1] then original(line) end
-- A race without a benchmark recorder prints nothing: the recorder is created only when the development flag is set.
local build_info=require "game.core.build_info"
check(build_info.dev_config("racing.record_pace","0")=="0","the recorder flag is off outside a development engine")
original('HUMAN BENCHMARK PASS: '..checks..' recorder, single-line and dev-flag assertions')
