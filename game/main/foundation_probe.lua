-- Opt-in real-Bullet field validation. Does not write the player's profile.
local M={}
function M.new(session)
    for i,a in ipairs(session.karts) do
        for j=1,i-1 do
            local b=session.karts[j]
            assert((a.x-b.x)^2+(a.z-b.z)^2>2.6^2,"unsafe grid spacing")
        end
    end
    print("FOUNDATION_READY difficulty="..session.difficulty.id.." grid="..#session.karts)
    return {done=false,time=0}
end
function M.check(probe,session,dt)
    if probe.done then return end
    probe.time=probe.time+dt
    if session.race.phase=="finished" then
        probe.done=true
        for i,d in ipairs(session.race.drivers) do
            local s=session.scoring[i]
            assert(d.finished and d.laps==session.track.laps and d.finish_time and d.best_lap,"missing valid finish")
            print(string.format("FOUNDATION_DRIVER entrant=%d driver=%s time=%.3f lap=%.3f riff=%d recoveries=%d routes=%s",
                i,session.entries[i].driver,d.finish_time,d.best_lap,s.total,s.respawns,next(s.routes) or "none"))
        end
        print("FOUNDATION_PASS difficulty="..session.difficulty.id.." grid="..#session.karts.." time="..session.race.elapsed)
        sys.exit(0)
    elseif probe.time>420 then
        probe.done=true
        for i,d in ipairs(session.race.drivers) do print("FOUNDATION_STUCK",i,d.laps,d.next_gate,session.karts[i].x,session.karts[i].z) end
        print("FOUNDATION_FAIL timeout");sys.exit(1)
    end
end
return M
