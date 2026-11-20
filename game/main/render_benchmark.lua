-- Opt-in real wall-clock frame measurements; normal play has no timing overhead.
local M={}
local diagnostics=require "game.render.diagnostics"
local quality=require "game.render.quality"
function M.new()
    local config=require("game.core.build_info").dev_config
    -- Opt-in engine profile: dumps Defold's own scope timings and counters (draw calls, components, memory) for a few frames.
    if config('racing.profile_dump','0')=='1' then
        -- (Sprint 3, AP-19) racing.profile_static=1: the settled start grid of twelve karts, the race frozen in the countdown (like racing.benchmark_static): the same scene in every run, whatever the machine does.
        -- racing.profile_at=10,14,18,22: dump at these RACE seconds instead of at wall-clock seconds, so that runs of different speed look at the same moment of the (seeded, deterministic) race.
        local times={}
        for v in string.gmatch(config('racing.profile_at',''),"[%d%.]+") do times[#times+1]=tonumber(v) end
        return {profile=true,started=socket.gettime(),dumps=0,full_race=config('racing.profile_full_race','0')=='1',next_race_dump=20,
            static=config('racing.profile_static','0')=='1',times=#times>0 and times or nil}
    end
    -- Opt-in census (development only, Sprint 3 AP-05): every `racing.profile_census` seconds, whatever the race is doing, one FX_CENSUS line and one profiler dump
    -- (rmtp_ParticleFx = particle effects the engine is running right now, rmtp_GOInstances, component counts). Read-only; the race, its restarts and the menus are untouched.
    local census=tonumber(config('racing.profile_census','0')) or 0
    if census>0 then return {census=math.max(.5,census),started=socket.gettime(),dumps=0} end
    if config('racing.benchmark','0')~='1' then return nil end
    return {started=socket.gettime(),last=nil,samples={},seconds=tonumber(config('racing.benchmark_seconds','15')) or 15,
        warmup=math.max(0,math.min(60,tonumber(config('racing.benchmark_warmup','3')) or 3)),
        racing=config('racing.benchmark_racing','0')=='1',
        static=require("game.core.build_info").dev_config('racing.benchmark_static','0')=='1'}
end
local function profile_step(state)
    local session=require("game.core.session").current
    local race=session and session.race
    -- Software rendering can stretch the countdown beyond the old wall-clock
    -- capture window. Measure twelve driving karts rather than an idle grid.
    if state.static then
        if not state.racing_started then
            if not race or race.phase~="countdown" or race.countdown>1 then return end
            race.paused=true;state.started=socket.gettime();state.racing_started=true
        end
    elseif not state.racing_started then
        if not race or race.phase~="racing" or race.elapsed<2 then return end
        state.started=socket.gettime();state.racing_started=true
    end
    local elapsed=socket.gettime()-state.started
    -- (with race-second targets the profiler goes on one race second before the first of them: the race may run faster than the wall clock)
    if not state.enabled and (state.times and race.elapsed>=state.times[1]-1 or not state.times and elapsed>6) then profiler.enable(true);state.enabled=true end
    local due
    local limit=state.full_race and 12 or 4
    if state.times then limit=#state.times;due=race.elapsed>=(state.times[state.dumps+1] or 1e9)
    else due=state.full_race and race.elapsed>=state.next_race_dump or not state.full_race and elapsed>8+state.dumps*1.5 end
    if state.enabled and due and state.dumps<limit then
        state.dumps=state.dumps+1
        state.next_race_dump=race.elapsed+math.max(30,session.track.laps*6)
        print(string.format("PROFILE_FRAME %d phase=%s racers=%d race_time=%.3f",state.dumps,race.phase,#session.karts,race.elapsed))
        profiler.dump_frame()
        local memory=profiler.get_memory_usage()
        print("PROFILE_STATS "..json.encode({cpu=profiler.get_cpu_usage(),memory=memory,lua_kb=collectgarbage("count")}))
    end
    if not state.full_race and state.dumps>=(state.times and #state.times or 4) and elapsed>(state.times and 1e9 or 16) then sys.exit(0) end
end
local function census_step(state)
    local now=socket.gettime()
    if not state.enabled then profiler.enable(true);state.enabled=true;state.next=now+1;return end
    if now<state.next then return end
    state.next=now+state.census;state.dumps=state.dumps+1
    local session=require("game.core.session").current
    local race=session and session.race
    print(string.format("FX_CENSUS %d wall=%.2f phase=%s elapsed=%.2f paused=%s",state.dumps,now,race and race.phase or "none",race and race.elapsed or 0,tostring(race and race.paused)))
    profiler.dump_frame()
end
function M.step(state)
    if not state then return end
    if state.census then return census_step(state) end
    if state.profile then return profile_step(state) end
    local now=socket.gettime()
    local session=require("game.core.session").current or {}
    if state.racing and not state.racing_started then
        if not session.race or session.race.phase~="racing" or session.race.elapsed<2 then return end
        state.racing_started=true;state.started=now;state.last=nil
        print("RENDER_BENCHMARK_WARMUP "..json.encode({race_elapsed=session.race.elapsed,seconds=state.warmup}))
    end
    if state.static and not state.frozen then
        -- Same settled grid/cameras, independent of race progress on a busy machine.
        local race=session.race
        if not race or race.phase~="countdown" or race.countdown>1 then return end
        race.paused=true;state.frozen=true;state.started=now;state.last=nil
    end
    local elapsed=now-state.started
    if elapsed>state.warmup and state.last then
        state.race_start=state.race_start or (session.race and session.race.elapsed)
        if state.racing and (not session.race or session.race.phase~="racing" or session.race.paused) then state.invalid_racing=true end
        state.samples[#state.samples+1]=(now-state.last)*1000
    end
    state.last=now
    if elapsed>state.seconds then
        local s=state.samples; local sum=0
        for _,v in ipairs(s) do sum=sum+v end
        table.sort(s)
        assert(#s>10,'Too few benchmark frames')
        print('RENDER_BENCHMARK '..json.encode({frames=#s,seconds=sum/1000,fps=#s*1000/sum,
            median_ms=s[math.ceil(#s*.5)],p95_ms=s[math.ceil(#s*.95)],p99_ms=s[math.ceil(#s*.99)],max_ms=s[#s],
            warmup_seconds=state.warmup,sample_scope=state.racing and "racing" or state.static and "static" or "startup",
            racing_valid=state.racing and not state.invalid_racing or false,
            race_elapsed_start=state.race_start,race_elapsed_end=session.race and session.race.elapsed,
            backend=(diagnostics.info or {}).family,width=diagnostics.window_width,height=diagnostics.window_height,
            render_width=diagnostics.render_width,render_height=diagnostics.render_height,
            auto_changes=require("game.render.diagnostics").auto and require("game.render.auto_quality").snapshot(require("game.render.diagnostics").auto).changes or 0,
            tier=quality.current().tier,render_scale=quality.current().render_scale,pressure=quality.pressure(),
            quality=quality.get(),engine=(diagnostics.engine or {}).version,debug=(diagnostics.engine or {}).is_debug,
            hardware=diagnostics.hardware,mode=session.mode or "solo",racers=#(session.karts or {}),
            views=session.mode=="coop" and 2 or 1,static=state.static}))
        sys.exit(0)
    end
end
return M
