-- Read-only native QA evidence. No fixture-generated highlight events or altered finishing times.
local build=require "game.core.build_info"
local snapshot=require "game.core.rewind.snapshot"
local M={}
function M.enabled() return build.dev_config("racing.rewind_probe","0")=="1" end
-- Development fixture for the UI packages (never in normal play): racing.rewind_fixture="12:pass:2;24:close:3;36:shortcut" labels REAL recorded
-- moments of a real race. At race time <t> seconds the production emitter (core/rewind/detect.lua emit: score, cooldown, recorder.event) is called for the
-- human racer (kind, optional second racer). The snapshots, the ring buffer, the selection and the playback are the real ones; only the label of the
-- moment is injected, so a one-lap race with the expert bot reaches the offer in about 100 s instead of a three-lap race in 285 s.
-- It needs racing.menu_probe=1 (a QA profile), like every other fixture, and prints REWIND_FIXTURE lines.
function M.bind(s)
    local spec=build.dev_config("racing.rewind_fixture","")
    if spec=="" or build.dev_config("racing.menu_probe","0")~="1" then return end
    -- "none": a quiet race. The recorder is closed from the start, so the race ends with no highlight (the natural empty list, forced).
    if spec=="none" then s.rewind.closed=true;return end
    local list={}
    for t,kind,other in spec:gmatch("([%d%.]+):([%a_]+):?(%d*)") do list[#list+1]={time=tonumber(t),kind=kind,other=tonumber(other)} end
    s.rewind_fixture=list
end
function M.step(s)
    local list=s.rewind_fixture
    while list and list[1] and s.race.elapsed>=list[1].time do
        local e=table.remove(list,1)
        local taken=require("game.core.rewind.detect").emit(s,e.kind,1,e.other,0,nil)
        print(string.format("REWIND_FIXTURE kind=%s at=%.2f other=%s accepted=%s",e.kind,s.race.elapsed,tostring(e.other),tostring(taken)))
    end
end
local function evidence(s)
    local values={snapshot.capture(s),{}, {},{}, {},{}}
    for i,d in ipairs(s.race.drivers) do values[2][i]={d.laps,d.finish_time,d.position,d.passed} end
    for i,score in ipairs(s.scoring) do values[3][i]={score.total,score.collisions,score.respawns} end
    for i,row in ipairs(s.rivalry and s.rivalry.rows or {}) do
        values[4][i]={};for j=1,#s.karts do values[4][i][j]=row[j] and row[j].v or 0 end
    end
    for i,k in ipairs(s.karts) do
        local t=k.tyres or {};values[5][i]={t.compound or false,t.condition or false,t.damage or false,t.set or false,t.damage_cause or false,t.damage_time or false}
    end
    for i,sec in ipairs(s.surface and s.surface.sec or {}) do
        values[6][i]={sec.wet[1],sec.wet[2],sec.snow[1],sec.snow[2],sec.packed[1],sec.packed[2],sec.traffic,sec.ice}
    end
    return json.encode(values)
end
function M.start(p,s)
    if not M.enabled() then return end
    p.before=evidence(s);p.qa_time=socket.gettime();p.qa_frames=0;p.qa_sum=0;p.qa_peak=0
    p.qa_heap=collectgarbage("count")
    for i,c in ipairs(s.rewind.clips) do
        print(string.format("REWIND_NATIVE clip=%d kind=%s score=%.1f samples=%d moment=%.3f",i,c.kind,c.score,#c.frames,c.time))
    end
    print(string.format("REWIND_NATIVE start track=%s laps=%d racers=%d clips=%d accounted_peak_KiB=%.2f",s.track.id,s.track.laps,#s.karts,#s.rewind.clips,s.rewind.peak/1024))
end
-- NEXT HIGHLIGHT (game/main/rewind.lua next): which clip the cursor left and where it went. Printed only while the QA evidence is on.
function M.skipped(p,from)
    if not p.before then return end
    print(string.format("REWIND_NATIVE next from=%d to=%d done=%s",from,p.index,tostring(p.done==true)))
end
function M.frame(p,seconds)
    if not p.before then return end
    p.qa_frames=p.qa_frames+1;p.qa_sum=p.qa_sum+seconds;p.qa_peak=math.max(p.qa_peak,seconds)
    local pit=p.scene.karts[p.clip.driver].pit
    if p.clip.kind=="pit" and pit and pit.state=="PIT_SERVICING" and pit.service>.3 and not p.qa_crew then
        p.qa_crew=true;print("REWIND_NATIVE crew progress="..pit.service)
    end
    if p.time>=p.clip.time and p.qa_seen~=p.index then
        p.qa_seen=p.index
        local k=p.scene.karts[p.clip.driver]
        print(string.format("REWIND_NATIVE peak=%d kind=%s recorded_time=%.3f speed=%.2f",p.index,p.clip.kind,p.time,k.speed))
    end
    if p.qa_frames==30 then print("REWIND_NATIVE playing kind="..p.clip.kind.." camera=recorded_transforms") end
end
function M.stop(p,s)
    if not p.before then return end
    assert(p.before==evidence(s),"Replay mutated completed race")
    print(string.format("REWIND_NATIVE isolation=PASS frames=%d mean_ms=%.3f peak_ms=%.3f heap_delta_KiB=%.2f wall_seconds=%.2f",p.qa_frames,p.qa_sum/math.max(1,p.qa_frames)*1000,p.qa_peak*1000,collectgarbage("count")-p.qa_heap,socket.gettime()-p.qa_time))
end
return M
