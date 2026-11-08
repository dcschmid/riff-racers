-- Development only: the application channel of the Automation Bridge (docs/automation-bridge.md).
-- The extension is a debug-only native module that exists in `./tools/defold build --bridge` engines when `[automation_bridge] application_api = 1`;
-- everywhere else the global `automation_bridge` is nil, `new()` returns nil and this module costs nothing.
-- It only READS the running session and publishes plain data under the project prefix `riff_racers.`:
--   states    riff_racers.race / .ai / .balance / .telemetry / .rivalry   (latest value, published twice a simulated second)
--   events    riff_racers.race.session / .phase / .lap / .finish  (once per fact)
--   commands  riff_racers.race.snapshot / riff_racers.ai.drivers / riff_racers.balance.ladder / riff_racers.telemetry.report / riff_racers.rivalry.report   (named, parameterless, read-only)
-- There is no evaluation of Lua, no command with a parameter that selects behaviour, no write to a kart, an AI, the race, a setting or a save, and nothing here
-- draws from a random stream, so a race with the channel attached is the same race frame for frame (tests/automation_bridge.lua pins that).
local difficulty=require "game.core.race.difficulty"
local rivalry=require "game.core.ai.rivalry"
local M={}
local PUBLISH_EVERY=.5        -- seconds of simulation time between state publications
M.names={
    states={"riff_racers.race","riff_racers.ai","riff_racers.balance","riff_racers.telemetry","riff_racers.rivalry"},
    events={"riff_racers.race.session","riff_racers.race.phase","riff_racers.race.lap","riff_racers.race.finish"},
    commands={"riff_racers.race.snapshot","riff_racers.ai.drivers","riff_racers.balance.ladder","riff_racers.telemetry.report","riff_racers.rivalry.report"},
}
local function r3(v) return v and math.floor(v*1000+.5)/1000 or nil end
local function driver_name(session,i) local e=session.entries and session.entries[i];return e and e.driver or ("slot"..i) end
local function is_human(session,i) local p=session.participants and session.participants[i];return p~=nil and p.type=="human" end

function M.race_state(session)
    local race,out=session.race,{}
    for i,d in ipairs(race.drivers) do
        local k,e=session.karts[i],session.entries[i]
        out[i]={slot=i,driver=e.driver,kart=e.kart,human=is_human(session,i),position=d.position,lap=math.min(d.laps+1,session.track.laps),laps_done=d.laps,gates=d.passed,
            finished=d.finished==true,finish_time=r3(d.finish_time),best_lap=r3(d.best_lap),progress=r3(d.progress),speed=r3(k.speed),boost=(k.boost_time or 0)>0,
            drifting=k.drifting==true,grounded=k.grounded~=false,node=k.track_node,vehicle=require("game.main.automation_inspect").vehicle(k)}
    end
    local order={};for place,i in ipairs(race.order or {}) do order[place]=i end
    return {track=session.track.id,difficulty=session.difficulty and session.difficulty.id,seed=session.seed,laps=session.track.laps,racers=#race.drivers,phase=race.phase,
        elapsed=r3(race.elapsed),countdown=r3(race.countdown),order=order,drivers=out,weather=require("game.main.automation_inspect").weather(session),scenario=require("game.main.qa_observe").snapshot(session)}
end

function M.ai_state(session)
    local out={}
    for i,ai in ipairs(session.ai) do
        if not is_human(session,i) then
            local traits=session.ai_config and session.ai_config.personalities and session.ai_config.personalities[i]
            out[#out+1]={slot=i,driver=driver_name(session,i),identity=type(traits)=="table" and traits.identity or nil,state=ai.state,reason=ai.reason,lane=r3(ai.lane),target_lane=r3(ai.target_lane),
                speed_target=r3(ai.speed_target),planned_speed=r3(ai.planned_speed),mistake=ai.mistake,route=type(ai.route)=="table" and ai.route.id or nil,drift=ai.drift==true,
                boost=ai.boost==true,jump_approach=ai.jump_approach==true,ramp_speed=r3(ai.ramp_speed),pressure=r3(ai.pressure),near=ai.near_count}
        end
    end
    return {drivers=out}
end

-- Race shape right now: the order, the gap to the car ahead at the last gate both have passed, and how many cars sit within 0.8 s of the car ahead (a "train").
function M.balance_state(session)
    local race=session.race
    local order,gaps,tight={},{},0
    for place,i in ipairs(race.order or {}) do
        order[place]=driver_name(session,i)
        if place>1 then
            local ahead,me=race.drivers[race.order[place-1]],race.drivers[i]
            local gate=math.min(ahead.passed,me.passed)
            local a,b=ahead.gate_times and ahead.gate_times[gate],me.gate_times and me.gate_times[gate]
            local gap=a and b and r3(b-a) or nil
            gaps[#gaps+1]={place=place,driver=order[place],gap=gap}      -- a list of objects: a Lua array with holes is not a JSON array
            if gap and gap<=.8 then tight=tight+1 end
        end
    end
    local finished=0;for _,d in ipairs(race.drivers) do if d.finished then finished=finished+1 end end
    local leader=race.order and race.order[1] and race.drivers[race.order[1]]
    return {phase=race.phase,elapsed=r3(race.elapsed),racers=#race.drivers,finished=finished,leader_lap=leader and math.min(leader.laps+1,session.track.laps) or nil,order=order,gaps_to_car_ahead=gaps,within_0_8s_of_car_ahead=tight}
end

local COUNTERS={"contacts","kart_contacts","wall_contacts","significant_impacts","hard_resets","shortcut_attempts","shortcut_successes","shortcut_failures","risky_jump_attempts",
    "risky_jump_successes","boost_uses","start_contacts","time_leading","time_in_battles","position_gains"}
function M.telemetry_state(session)
    local t=session.telemetry
    if not (t and t.enabled) then return {enabled=false,hint="start the engine with --config=racing.ai_telemetry=1"} end
    local rows={}
    for i,row in ipairs(t.rows) do
        local out={slot=i,driver=row.driver,profile=row.profile}
        for _,key in ipairs(COUNTERS) do out[key]=type(row[key])=="number" and r3(row[key]) or 0 end
        rows[i]=out
    end
    return {enabled=true,rows=rows}
end

-- The live grudges of the race (docs/rivalry.md): who holds what against whom, strongest first, and the incident totals. Plain data, a copy.
function M.rivalry_state(session)
    local rv=session.rivalry
    if not rv then return {enabled=false} end
    local rows={}
    for holder,row in pairs(rv.rows) do
        for target,rec in pairs(row) do
            rows[#rows+1]={holder=driver_name(session,holder),target=driver_name(session,target),value=r3(rec.v),level=rivalry.levels[rivalry.level(rec.v)],incidents=rec.incidents,
                bond=rivalry.bond(rv,holder,target),
                last_incident=r3(rec.last_incident),class=rec.class,reason=rec.reason}
        end
    end
    table.sort(rows,function(a,b) return a.value>b.value or (a.value==b.value and (a.holder..a.target)<(b.holder..b.target)) end)
    local totals=session.incidents and session.incidents.totals or {}
    local copy={};for key,value in pairs(totals) do copy[key]=value end
    return {enabled=true,rivalries=rows,incidents=copy,hazard_pressure=#rv.log,difficulty=session.difficulty and session.difficulty.id}
end

-- The five difficulty rows as authored: format, rewards, AI capability block. A copy, so a caller can never reach the data the game reads.
function M.ladder()
    local out={}
    for i,d in ipairs(difficulty.data) do
        local ai={};for key,value in pairs(d.ai or {}) do if type(value)=="number" then ai[key]=value end end
        out[i]={id=d.id,name=d.name,laps=d.lap_count,racers=d.racer_count,reward_multiplier=d.reward_multiplier,ai_skill=d.ai_skill,ai_consistency=d.ai_consistency,
            ai_aggression_modifier=d.ai_aggression_modifier,mistake_modifier=d.mistake_modifier,rubber_band=d.rubber_band,ai=ai}
    end
    return {difficulties=out}
end

function M.drivers_static(session)
    local out={}
    for i,traits in ipairs(session.ai_config and session.ai_config.personalities or {}) do
        if type(traits)=="table" then
            local row={slot=i,driver=driver_name(session,i)}
            for key,value in pairs(traits) do if type(value)=="number" or type(value)=="string" or type(value)=="boolean" then row[key]=type(value)=="number" and r3(value) or value end end
            out[#out+1]=row
        end
    end
    return {seed=session.seed,drivers=out}
end

-- api: the bridge's Lua module (tests pass a fake). Returns nil when there is none (release engines, engines without the bridge, racing.automation=0)
-- or when the bridge refuses a registration (a development aid never stops the game from starting).
function M.new(api)
    api=api or rawget(_G,"automation_bridge")
    if not api then return nil end
    if require("game.core.build_info").dev_config("racing.automation","1")~="1" then return nil end
    local ok,a=pcall(M.register,api)
    if not ok then print("AUTOMATION_ERROR registration failed, channel off: "..tostring(a));return nil end
    return a
end
function M.register(api)
    local a={api=api,session=nil,clock=0,publish_at=0,laps={},finished={},phase=nil}
    local function current() return a.session end
    -- Commands take no argument that selects behaviour: the payload is ignored on purpose.
    api.command("riff_racers.race.snapshot",function() return a.session and M.race_state(a.session) or {phase="none"} end)
    api.command("riff_racers.ai.drivers",function() return a.session and M.drivers_static(a.session) or {drivers={}} end)
    api.command("riff_racers.balance.ladder",function() return M.ladder() end)
    api.command("riff_racers.telemetry.report",function() return a.session and M.telemetry_state(a.session) or {enabled=false} end)
    api.command("riff_racers.rivalry.report",function() return a.session and M.rivalry_state(a.session) or {enabled=false} end)
    local describe=api.describe
    if describe then
        describe("command","riff_racers.race.snapshot",{description="Read-only snapshot of the running race: track, difficulty, seed, phase and every racer's position, lap, speed and flags."})
        describe("command","riff_racers.ai.drivers",{description="Read-only: the resolved traits and capabilities of every AI driver of the running race."})
        describe("command","riff_racers.balance.ladder",{description="Read-only: the five authored difficulty rows (laps, racers, rewards, AI capability block)."})
        describe("command","riff_racers.telemetry.report",{description="Read-only: per-driver telemetry counters; needs the engine option racing.ai_telemetry=1, otherwise enabled=false."})
        describe("command","riff_racers.rivalry.report",{description="Read-only: the live grudges of the running race (holder, target, value, level, incidents), the incident totals and the hazard-side pressure count."})
        describe("state","riff_racers.rivalry",{description="Latest live grudges and incident totals of the running race."})
        describe("state","riff_racers.race",{description="Latest race snapshot (same shape as the riff_racers.race.snapshot command), published twice a simulated second."})
        describe("state","riff_racers.ai",{description="Latest AI state per driver: state machine, reason, lanes, target speeds, route, drift, boost."})
        describe("state","riff_racers.balance",{description="Latest race shape: order, gap to the car ahead in seconds, cars within 0.8 s of the car ahead."})
        describe("state","riff_racers.telemetry",{description="Per-driver telemetry counters when racing.ai_telemetry=1."})
        describe("event","riff_racers.race.session",{description="A race session was attached: track, difficulty, seed, laps, racers."})
        describe("event","riff_racers.race.phase",{description="The race phase changed (ready, countdown, racing, finished)."})
        describe("event","riff_racers.race.lap",{description="A racer completed a lap: slot, driver, lap, lap_time, position."})
        describe("event","riff_racers.race.finish",{description="A racer finished the race: slot, driver, position, finish_time."})
    end
    a.current=current
    return a
end

local function attach(a,session)
    a.session=session;a.laps={};a.finished={};a.phase=nil;a.publish_at=0
    for i,d in ipairs(session.race.drivers) do a.laps[i]=d.laps;a.finished[i]=d.finished==true end
    a.api.emit("riff_racers.race.session",{track=session.track.id,difficulty=session.difficulty and session.difficulty.id,seed=session.seed,laps=session.track.laps,racers=#session.race.drivers})
end

local function step(a,session,dt)
    if a.session~=session then attach(a,session) end
    local race=session.race
    if race.phase~=a.phase then
        a.phase=race.phase
        a.api.emit("riff_racers.race.phase",{phase=race.phase,elapsed=r3(race.elapsed)})
    end
    for i,d in ipairs(race.drivers) do
        if d.laps>a.laps[i] then
            a.laps[i]=d.laps
            a.api.emit("riff_racers.race.lap",{slot=i,driver=driver_name(session,i),lap=d.laps,lap_time=r3(d.lap_times[#d.lap_times]),position=d.position})
        end
        if d.finished and not a.finished[i] then
            a.finished[i]=true
            a.api.emit("riff_racers.race.finish",{slot=i,driver=driver_name(session,i),position=d.position,finish_time=r3(d.finish_time)})
        end
    end
    a.clock=a.clock+dt
    if a.clock>=a.publish_at then
        a.publish_at=a.clock+PUBLISH_EVERY
        a.api.publish("riff_racers.race",M.race_state(session))
        a.api.publish("riff_racers.ai",M.ai_state(session))
        a.api.publish("riff_racers.balance",M.balance_state(session))
        a.api.publish("riff_racers.telemetry",M.telemetry_state(session))
        a.api.publish("riff_racers.rivalry",M.rivalry_state(session))
    end
end
-- A development aid must never break a race: the first error switches the channel off for this run and prints one line.
function M.check(a,session,dt)
    if a.dead then return end
    local ok,err=pcall(step,a,session,dt)
    if not ok then a.dead=true;print("AUTOMATION_ERROR the riff_racers.* channel is off for this run: "..tostring(err)) end
end
return M
