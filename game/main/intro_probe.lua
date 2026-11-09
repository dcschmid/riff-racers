-- Read-only, development-only evidence from the real session; no test clock or race control.
local build=require "game.core.build_info"
local M={}
function M.frame(session)
    if build.dev_config("racing.intro_probe","0")~="1" then return end
    local now=socket.gettime()
    local stats=session.intro_frames
    if not stats then stats={last=now,frames=0,sum=0,peak=0};session.intro_frames=stats end
    local ms=(now-stats.last)*1000;stats.last=now
    stats.frames=stats.frames+1;stats.sum=stats.sum+ms;stats.peak=math.max(stats.peak,ms)
end
function M.step(session)
    if build.dev_config("racing.intro_probe","0")~="1" then return end
    local p=session.intro
    local phase=session.race.phase=="ready" and p and p.phase or session.race.phase
    if session.intro_probe_phase==phase then return end
    local stats=session.intro_frames
    if stats and stats.frames>0 then
        print(string.format("RACE_INTRO_PERF phase=%s frames=%d mean_ms=%.3f peak_ms=%.3f lua_kb=%.1f",session.intro_probe_phase or "loading",stats.frames,stats.sum/stats.frames,stats.peak,collectgarbage("count")))
        stats.frames,stats.sum,stats.peak=0,0,0
    end
    session.intro_probe_phase=phase
    if p and not p.finished then
        for _,k in ipairs(session.karts) do assert(k.speed==0 and k.vx==0 and k.vz==0,"Intro moved a kart") end
        assert(session.race.elapsed==0,"Intro advanced race time")
    end
    print(string.format("RACE_INTRO phase=%s t=%.3f elapsed=%.3f countdown=%.3f count=%d seen=%s skipped=%s path=%s track=%s",phase,
        p and p.t or 0,session.race.elapsed,session.race.countdown,#session.karts,tostring(p and p.seen),tostring(p and p.skipped),tostring(p and p.path_index),session.track.id))
end
return M
