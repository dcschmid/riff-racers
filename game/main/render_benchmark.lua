-- Opt-in real wall-clock frame measurements; normal play has no timing overhead.
local M={}
local diagnostics=require "game.render.diagnostics"
local quality=require "game.render.quality"
function M.new()
    if require("game.core.build_info").dev_config('racing.benchmark','0')~='1' then return nil end
    return {started=socket.gettime(),last=nil,samples={},
        static=require("game.core.build_info").dev_config('racing.benchmark_static','0')=='1'}
end
function M.step(state)
    if not state then return end
    local now=socket.gettime()
    local session=require("game.core.session").current or {}
    if state.static and not state.frozen then
        -- Same settled grid/cameras, independent of race progress on a busy machine.
        local race=session.race
        if not race or race.phase~="countdown" or race.countdown>1 then return end
        race.paused=true;state.frozen=true;state.started=now;state.last=nil
    end
    local elapsed=now-state.started
    if elapsed>3 and state.last then state.samples[#state.samples+1]=(now-state.last)*1000 end
    state.last=now
    if elapsed>15 then
        local s=state.samples; local sum=0
        for _,v in ipairs(s) do sum=sum+v end
        table.sort(s)
        assert(#s>10,'Too few benchmark frames')
        print('RENDER_BENCHMARK '..json.encode({frames=#s,seconds=sum/1000,fps=#s*1000/sum,
            median_ms=s[math.ceil(#s*.5)],p95_ms=s[math.ceil(#s*.95)],max_ms=s[#s],
            backend=(diagnostics.info or {}).family,width=diagnostics.render_width,height=diagnostics.render_height,
            quality=quality.get(),engine=(diagnostics.engine or {}).version,debug=(diagnostics.engine or {}).is_debug,
            hardware=diagnostics.hardware,mode=session.mode or "solo",racers=#(session.karts or {}),
            views=session.mode=="coop" and 2 or 1,static=state.static}))
        sys.exit(0)
    end
end
return M
