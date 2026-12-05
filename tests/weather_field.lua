-- Full-field weather races in the pure-Lua stand-in (the analytic ground and barrier clamp of tests/lap_harness.lua).
-- One call plays a whole race of twelve drivers under the weather the options ask for and returns per-driver and field measurements:
-- pace, slides, spins, steering oscillation, wall contacts, recoveries, finishing order. Used by tests/weather_ai.lua (fast, fixture
-- loop) and tests/weather_report.lua (real tracks). Native races (tools/validation/foundation_probe.py) stay authoritative for walls.
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local events=require "game.core.audio.events"
local M={}
local SPIN_ANGLE=1.15          -- radians between heading and travel: a kart that points this far off its direction is spinning, not sliding
local FLIP_STEER=.2            -- a steering command beyond this that changes sign counts as one correction
-- o: world, track, env, difficulty, seed, weather (runtime weather options), laps, max_seconds, on_tick(session,tick), telemetry
function M.run(o)
    local track=o.track
    if o.weather and o.laps then o.weather.laps=o.laps end        -- the timeline is generated for the race that is actually played
    local session=runtime.new(o.world,track,o.env or harness.environment(track),{difficulty=o.difficulty or "headliner",seed=o.seed or 731,
        telemetry=o.telemetry~=false,weather=o.weather,humans=o.humans})
    if o.slot_ai then session.participants[1].type="ai" end      -- measurement only: slot 1 takes the AI's pit and tyre decisions (the autopilot of a human slot never requests a stop)
    if o.laps then session.track.laps=o.laps end       -- bounded tuning run, never a production race format
    local race=session.race
    local n=#session.karts
    local rows={}
    for i=1,n do rows[i]={walls=0,spins=0,flips=0,slip=0,slip_ticks=0,drift_time=0,spinning=false,last_sign=0,max_slip=0,recoveries=0,peak_speed=0} end
    events.on(session.bus,"wall_contact",function(data)
        local row=rows[data.driver_id];if row and (data.impact_speed or 0)>=2 then row.walls=row.walls+1 end
    end)
    events.on(session.bus,"recovery",function(data) local row=rows[data.driver_id];if row then row.recoveries=row.recoveries+1 end end)
    manager.start(race)
    local dt=1/60
    local limit=math.floor((o.max_seconds or (session.track.laps*130))*60)
    local ticks=0
    for tick=1,limit do
        runtime.step(session,nil,dt,true)
        for i,k in ipairs(session.karts) do
            harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i)
            local row=rows[i]
            if not race.drivers[i].finished and k.grounded then
                if k.speed>8 then
                    local heading=math.atan(k.vx,k.vz)
                    local off=math.abs(math.atan(math.sin(heading-k.yaw),math.cos(heading-k.yaw)))
                    row.slip=row.slip+off;row.slip_ticks=row.slip_ticks+1;row.max_slip=math.max(row.max_slip,off)
                    local spinning=off>SPIN_ANGLE and not k.drifting
                    if spinning and not row.spinning then row.spins=row.spins+1 end
                    row.spinning=spinning
                end
                if k.drifting then row.drift_time=row.drift_time+dt end
                local steer=session.ai[i].steer or 0
                local sign=math.abs(steer)>FLIP_STEER and (steer>0 and 1 or -1) or 0
                if sign~=0 then
                    if row.last_sign~=0 and sign~=row.last_sign then row.flips=row.flips+1 end
                    row.last_sign=sign
                end
                row.peak_speed=math.max(row.peak_speed,k.speed)
            end
        end
        if o.on_tick then o.on_tick(session,tick) end
        ticks=tick
        if race.phase=="finished" then break end
    end
    local drivers={}
    for i,d in ipairs(race.drivers) do
        local row,t=rows[i],session.telemetry.rows[i] or {}
        local laps=#d.lap_times
        local race_seconds=d.finish_time or race.elapsed
        drivers[i]={id=i,driver=session.entries[i].driver,profile=t.profile,position=d.position,finished=d.finished==true,finish_time=race_seconds,
            laps=laps,best_lap=d.best_lap,walls=row.walls,spins=row.spins,recoveries=row.recoveries,
            flips_per_minute=row.flips/math.max(1,race_seconds/60),slip=row.slip_ticks>0 and row.slip/row.slip_ticks or 0,max_slip=row.max_slip,
            drift_time=row.drift_time,mistakes=t.mistakes or 0,severe=t.severe_mistakes or 0,contacts=t.contacts or 0,stuck=t.time_stuck or 0,
            hard_resets=t.hard_resets or 0}
    end
    return {session=session,drivers=drivers,finished=race.phase=="finished",elapsed=race.elapsed,ticks=ticks,
        weather=session.weather,track=session.track}
end
-- Field summary: mean / spread of finishing times and the totals the tests and reports compare.
function M.summary(result)
    local s={n=#result.drivers,finished=0,mean=0,best=math.huge,worst=0,walls=0,spins=0,recoveries=0,mistakes=0,contacts=0,flips=0,slip=0,stuck=0}
    for _,d in ipairs(result.drivers) do
        if d.finished then s.finished=s.finished+1 end
        s.mean=s.mean+d.finish_time;s.best=math.min(s.best,d.finish_time);s.worst=math.max(s.worst,d.finish_time)
        s.walls=s.walls+d.walls;s.spins=s.spins+d.spins;s.recoveries=s.recoveries+d.recoveries;s.mistakes=s.mistakes+d.mistakes
        s.contacts=s.contacts+d.contacts;s.flips=s.flips+d.flips_per_minute;s.slip=s.slip+d.slip;s.stuck=s.stuck+d.stuck
    end
    s.mean=s.mean/s.n;s.flips=s.flips/s.n;s.slip=s.slip/s.n
    s.spread=s.worst-s.best
    -- the front of the field: how far the winner is clear of the second and the third (a runaway winner shows here first)
    local times={}
    for _,d in ipairs(result.drivers) do times[#times+1]=d.finish_time end
    table.sort(times)
    s.gap12=(times[2] or times[1])-times[1];s.gap13=(times[3] or times[1])-times[1]
    return s
end
return M
