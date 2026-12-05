-- Sprint 5 S5-32: photo finish and result integrity on the REAL finish path (core/race/manager.lua progress -> core/rewind/detect.lua -> core/results/standings.lua ->
-- ui/championship/close_finish.lua), with finishing times set exactly by sub-tick gate crossings. Pure Lua, no engine. Read-only: it only drives the production modules.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local fixtures=require "tests.fixtures"
local query=require "game.core.track.query"
local manager=require "game.core.race.manager"
local recorder=require "game.core.rewind.recorder"
local detect=require "game.core.rewind.detect"
local events=require "game.core.audio.events"
local C=require "game.core.rewind.config"
local standings=require "game.core.results.standings"
local close_finish=require "game.ui.championship.close_finish"
local checks=0
local function check(v,msg) checks=checks+1;assert(v,msg) end
local DT=1/60
local track=fixtures.loop{laps=1};query.prepare(track)
local gate=track.checkpoints[1]
-- A session around a real race: n drivers on the last gate of their only lap, slot 1 human (as in a normal race), the rest AI.
local function session(n,human)
    local race=manager.new(track,n);race.phase="racing";race.elapsed=10
    local s={race=race,clock={time=10},track=track,karts={},participants={},entries={},weather={enabled=false},bus=events.new(),emitted={}}
    for i=1,n do
        s.karts[i]={x=i*3,y=.3,z=0,yaw=0,pitch=0,roll=0,speed=20,vx=0,vz=20,grounded=true}
        s.participants[i]={type=(human==nil and i==1 or human==i) and "human" or "ai"}
        s.entries[i]={driver="d"..i,kart="k"..i}
        race.drivers[i].next_gate=1;race.drivers[i].last_gate=#track.checkpoints;race.drivers[i].passed=#track.checkpoints*0;race.drivers[i].progress=-i
    end
    s.rewind=recorder.new();detect.bind(s)
    local emit=detect.emit
    return s
end
local function tick(s)
    local r=s.race
    manager.step(r,DT);s.clock.time=r.elapsed
    return r.elapsed
end
-- Cross the finish gate of driver `id` in the CURRENT tick at the absolute race time `t` (inside the tick that just ran).
local function cross(s,id,t)
    local r=s.race
    local f=1-(r.elapsed-t)/DT
    assert(f>=-1e-6 and f<=1+1e-6,"time not inside this tick: "..tostring(f))
    f=math.min(1,math.max(0,f))
    local L=.5
    manager.progress(r,id,gate.x-gate.nx*f*L,gate.z-gate.nz*f*L,gate.x+gate.nx*(1-f)*L,gate.z+gate.nz*(1-f)*L,.28)
end
-- Warm the recorder so a clip window exists, then run to the tick that holds time t0.
local function warm(s,seconds)
    for _=1,math.floor(seconds*60) do tick(s);recorder.step(s.rewind,s);detect.step(s,DT) end
end
local function run_ticks(s,seconds)
    for _=1,math.floor(seconds*60+.5) do tick(s);recorder.step(s.rewind,s);detect.step(s,DT) end
end
-- One finishing arrangement: times[id]=absolute finish time; each crossing is done in the tick that holds its time.
local function finish_all(s,times)
    local order={}
    for id,t in pairs(times) do order[#order+1]=id end
    table.sort(order,function(a,b) return times[a]<times[b] or times[a]==times[b] and a<b end)
    local last=times[order[#order]]
    local pending=1
    local guard=0
    while true do
        guard=guard+1;assert(guard<4000,"finish arrangement never completed")
        tick(s)
        local r=s.race
        for _,id in ipairs(order) do
            local t=times[id]
            if not r.drivers[id].finished and t<=r.elapsed+1e-9 and t>r.elapsed-DT-1e-9 then cross(s,id,t) end
        end
        recorder.step(s.rewind,s);detect.step(s,DT)
        if r.elapsed>last+DT or r.phase=="finished" then break end
    end
end
local function clips_of(s,kind)
    local list=recorder.finish(s.rewind,s)
    local out={}
    for _,c in ipairs(list) do if not kind or c.kind==kind then out[#out+1]=c end end
    return out,list
end
local function result_of(s)
    return {standings=standings.snapshot(s,true)}
end
local function one(times,n,human)
    local s=session(n or 12,human);warm(s,4)
    local base=s.race.elapsed
    local abs={}
    for id,gap in pairs(times) do abs[id]=base+.5+gap end
    finish_all(s,abs)
    return s,abs
end

-- ---- 1. two drivers, a real narrow gap: a photo finish, named once, the order follows the times ------------------------------------------------------------
do
    local s,abs=one({[2]=0,[3]=.031})
    local r=s.race
    check(r.finish_order[1]==2 and r.finish_order[2]==3,"1: finishing order follows the crossing times")
    check(r.drivers[2].position==1 and r.drivers[3].position==2,"1: positions follow the order")
    check(math.abs(r.drivers[2].finish_time-abs[2])<1e-9 and math.abs(r.drivers[3].finish_time-abs[3])<1e-9,"1: finish times are the exact sub-tick crossing times")
    local photo,all=clips_of(s,"photo")
    check(#photo==1,"1: exactly one photo-finish clip for one narrow pair (got "..#photo..")")
    check(photo[1].time>=abs[3]-DT-1e-9 and photo[1].time<=abs[3]+2*DT,"1: the clip is stamped at the second crossing")
    local call=close_finish.of(result_of(s))
    check(call and call.kind=="photo" and call.winner==s.entries[2].driver and call.other==s.entries[3].driver and call.place==1,"1: the result screen names the same pair and kind")
    check(math.abs(call.gap-(abs[3]-abs[2]))<1e-6,"1: the margin shown is the real gap of the stored finish times")
end
-- ---- 2. the strict limits, both kinds, on both detectors ------------------------------------------------------------------------------------------------
local function kind_for(gap)
    local s=one({[2]=0,[3]=gap},12)
    local call=close_finish.of(result_of(s))
    local clips=clips_of(s)
    local k
    for _,c in ipairs(clips) do if c.kind=="photo" or c.kind=="finish" then k=c.kind end end
    return k,call and call.kind
end
do
    local k,u=kind_for(C.photo_seconds-.002);check(k=="photo" and u=="photo","2: just under the photo limit is photo on both ("..tostring(k)..","..tostring(u)..")")
    k,u=kind_for(C.photo_seconds+.002);check(k=="finish" and u=="close","2: just over the photo limit is close on both ("..tostring(k)..","..tostring(u)..")")
    k,u=kind_for(C.close_finish_seconds-.01);check(k=="finish" and u=="close","2: just under the close limit is close on both ("..tostring(k)..","..tostring(u)..")")
    k,u=kind_for(C.close_finish_seconds+.01);check(k==nil and u==nil,"2: just over the close limit is an ordinary finish on both ("..tostring(k)..","..tostring(u)..")")
    k,u=kind_for(2.5);check(k==nil and u==nil,"2: clearly separated finishers are never called")
end
-- ---- 3. the same tick, and exactly equal times -----------------------------------------------------------------------------------------------------------
do
    local s,abs=one({[4]=0,[5]=.005})                -- two AI karts across the line inside one tick
    local r=s.race
    check(r.finish_order[1]==4 and r.finish_order[2]==5,"3: in the same tick the earlier sub-tick crossing wins")
    local photo=clips_of(s,"photo")
    check(#photo==1,"3: one photo clip for a same-tick pair, not two (got "..#photo..")")
    local s2,abs2=one({[4]=0,[5]=0})
    check(s2.race.finish_order[1]==4 and s2.race.finish_order[2]==5,"3: exactly equal times: the lower driver id is placed first (documented rule)")
    check(s2.race.drivers[4].position==1 and s2.race.drivers[5].position==2,"3: positions follow that rule")
    local call=close_finish.of(result_of(s2))
    check(call and call.kind=="photo" and call.detail=="SAME FINISHING TIME","3: equal times are shown as such, with no invented margin")
    local p2=clips_of(s2,"photo")
    check(#p2==1,"3: one photo clip for exactly equal times (got "..#p2..")")
end
-- ---- 4. human involved: the focus is the human, the clip is still one ------------------------------------------------------------------------------------
do
    local s=one({[1]=.02,[6]=0})
    local photo=clips_of(s,"photo")
    check(#photo==1 and photo[1].driver==1 and photo[1].other==6,"4: a photo finish with the human is focused on the human, once (got "..#photo..")")
end
-- ---- 5. a driver finished twice cannot happen: a second crossing changes nothing --------------------------------------------------------------------------
do
    local s,abs=one({[2]=0,[3]=.5})
    local r=s.race
    local snapshot={r.drivers[2].finish_time,r.drivers[2].laps,r.drivers[2].passed,#r.finish_order,r.drivers[3].finish_time}
    tick(s);cross(s,2,r.elapsed-DT*.5);cross(s,3,r.elapsed-DT*.5)
    check(r.drivers[2].finish_time==snapshot[1] and r.drivers[2].laps==snapshot[2] and r.drivers[2].passed==snapshot[3] and #r.finish_order==snapshot[4] and r.drivers[3].finish_time==snapshot[5],
        "5: a second crossing of a finished driver changes neither time, laps, passed gates nor the finishing order")
    local before=0
    local s2=one({[2]=0,[3]=.03})
    local n0=#s2.rewind.clips
    for _=1,120 do tick(s2);recorder.step(s2.rewind,s2);detect.step(s2,DT) end
    check(#s2.rewind.clips==n0,"5: running the detector on after the finish adds no second event")
end
-- ---- 6. twelve drivers, a pack, a contact close to the line ------------------------------------------------------------------------------------------------
do
    local t={}
    for i=1,12 do t[i]=i*.18 end                     -- 12 finishers 0.18 s apart: every neighbour pair is a close finish
    local s=one(t,12)
    local r=s.race
    for i=1,12 do check(r.finish_order[i]==i and r.drivers[i].position==i,"6: pack order follows the times ("..i..")") end
    check(r.phase=="finished","6: all twelve across the line ends the race")
    -- a contact event in the finishing seconds must not change times or order
    local s2=session(12);warm(s2,4)
    local base=s2.race.elapsed+.5
    local abs={}
    for i=1,12 do abs[i]=base+i*.18 end
    local fired=false
    local guard=0
    local last=abs[12]
    while true do
        guard=guard+1
        tick(s2)
        if not fired and s2.race.elapsed>base+.5 then
            fired=true
            events.emit(s2.bus,"significant_collision",{driver_id=3,other_id=4,impact_speed=12})
            events.emit(s2.bus,"recovery",{driver_id=5,reason="stuck"})
        end
        for id=1,12 do local rr=s2.race;if not rr.drivers[id].finished and abs[id]<=rr.elapsed+1e-9 and abs[id]>rr.elapsed-DT-1e-9 then cross(s2,id,abs[id]) end end
        recorder.step(s2.rewind,s2);detect.step(s2,DT)
        if s2.race.elapsed>last+DT or s2.race.phase=="finished" or guard>4000 then break end
    end
    local same=true
    for i=1,12 do if s2.race.finish_order[i]~=i or math.abs(s2.race.drivers[i].finish_time-abs[i])>1e-9 then same=false end end
    check(fired and same,"6: a contact and a recovery event near the line change no finishing time and no place")
    local list=recorder.finish(s2.rewind,s2)
    local finishclips=0;for _,c in ipairs(list) do if c.kind=="finish" or c.kind=="photo" then finishclips=finishclips+1 end end
    check(finishclips>=1,"6: a pack finishing 0.18 s apart yields at least one finish highlight")
    check(#list<=C.max_clips,"6: the clip list stays inside the Riff Rewind limit")
end
-- ---- 7. a new session (retry/restart) starts with no finish memory; an aborted race has no finishers and so no call -------------------------------------
do
    local s=one({[2]=0,[3]=.02})
    local fresh=session(12)
    check(next(fresh.rewind.cooldown)==nil and next(fresh.rewind.finish)==nil and #fresh.rewind.clips==0,"7: a fresh session carries no finish event of the previous race")
    local abort=session(12);warm(abort,6)
    abort.race.drivers[1].laps=0
    local res=result_of(abort)
    check(close_finish.of(res)==nil,"7: a race with nobody finished names no photo finish")
end
-- ---- 8. the restart path in the shell: the old Riff Rewind recorder is discarded and a NEW runtime session (new race, new recorder, empty finish memory) replaces it ----
do
    local f=assert(io.open("game/main/bootstrap.script","r"));local text=f:read("a");f:close()
    local body=text:match("local function restart%(self%)(.-)\nend\n")
    check(body~=nil,"8: the restart function exists in game/main/bootstrap.script")
    check(body:find(".discard(previous.rewind)",1,true)~=nil,"8: a restart discards the previous Riff Rewind recorder")
    check(body:find("bridge.current=runtime.new(",1,true)~=nil,"8: a restart builds a new runtime session")
    local g=assert(io.open("game/main/shell.lua","r"));local shell=g:read("a");g:close()
    check(shell:match('command=="retry" then(.-)\n    end')~=nil and shell:find("restart(self);session=bridge.current",1,true)~=nil,"8: the shell retry command calls restart before it starts the race")
end
-- ---- 9. a pair is named ONCE, also when both karts cross in the same tick (O-131) ----------------------------------------------------------------------------
do
    local calls=0
    local orig=detect.emit
    detect.emit=function(...) local k=select(2,...);if k=="photo" or k=="finish" then calls=calls+1 end;return orig(...) end
    local s=session(12);warm(s,4)
    local base=s.race.elapsed+.5
    finish_all(s,{[4]=base,[5]=base})                 -- exactly equal times: the same tick for sure
    detect.emit=orig
    check(calls==1,"9: two karts over the line in the same tick are named once, not twice (calls "..calls..")")
    check(s.race.finish_order[1]==4,"9: and the order is untouched")
end
-- ---- 10. a photo finish inside the podium keeps its place when the clip pool is full of better rated moments (O-132) -----------------------------------------------
local function full_pool_session()
    local s=session(12);warm(s,4)
    for _,kind in ipairs({"rivalry","tyre_pass","gamble","pileup","undercut","shortcut"}) do
        check(detect.emit(s,kind,1,2),"10: filler clip "..kind.." is accepted")
        run_ticks(s,8)
    end
    check(#s.rewind.clips==C.max_clips,"10: the pool is full ("..#s.rewind.clips..")")
    return s
end
do
    local s=full_pool_session()
    local base=s.race.elapsed+.5
    finish_all(s,{[2]=base,[3]=base+.02})             -- places 1 and 2, AI against AI, a photo finish
    local list=recorder.finish(s.rewind,s)
    local found
    for _,c in ipairs(list) do if c.kind=="photo" then found=c end end
    check(found and found.score==100,"10: a podium photo finish of two AI karts is kept with the full score even when the pool is full of better rated moments")
    check(#list<=C.max_clips,"10: the pool stays inside its limit")
    local t=full_pool_session()
    local b2=t.race.elapsed+.5
    -- places 1 to 6 first, then a photo finish for places 7 and 8: not a podium contest, the AI discount and the pool limit apply as before
    finish_all(t,{[2]=b2,[3]=b2+1,[4]=b2+2,[5]=b2+3,[6]=b2+4,[7]=b2+5,[8]=b2+5.02})
    local photo=0;for _,c in ipairs(recorder.finish(t.rewind,t)) do if c.kind=="photo" then photo=photo+1 end end
    check(photo==0,"10: a photo finish outside the podium still gives way to better rated moments in a full pool")
end
print("FINISH INTEGRITY PASS: "..checks.." assertions")
