local util=require "game.core.math"
local C=require "game.core.rewind.config"
local events=require "game.core.audio.events"
local recorder=require "game.core.rewind.recorder"
local strategy=require "game.core.rewind.strategy"
local M={}
local function in_pit(k) return k.pit and k.pit.state~="RACING" end
function M.emit(s,kind,id,other,bonus,moment)
    local r=s.rewind;if not r or r.closed then return end
    id=id or 1
    local now=s.race.elapsed;local key=kind..":"..id
    if now-(r.cooldown[key] or -100)<C.cooldown then return end
    local human=s.participants[id].type=="human" or other and s.participants[other].type=="human"
    local score=math.min(100,math.max(0,(C.scores[kind] or 0)+(bonus or 0)-(human and 0 or C.ai_penalty)))
    local accepted=recorder.event(r,{kind=kind,driver=id,other=other,score=score,time=moment or now,lap=math.min(s.track.laps,s.race.drivers[id].laps+1)})
    if accepted then r.cooldown[key]=now end
    return accepted
end
function M.bind(s)
    local r=s.rewind;r.cooldown={};r.pairs={};r.finish={};r.drifts={};r.passes={};r.recovered={};r.contacts={};r.control={};r.touch={};r.pitmarks={};r.drift_claimed={}
    local function on(name,fn)
        events.on(s.bus,name,function(d)
            if r.closed or s.race.phase~="racing" then return end
            local actor=d.driver_id or d.holder
            if actor and s.race.drivers[actor] and s.race.drivers[actor].finished then return end
            if name=="rivalry_resolved" and s.race.drivers[d.target].finished then return end
            fn(d)
        end)
    end
    on("significant_collision",function(d)
        r.touch[d.driver_id]=s.race.elapsed
        if (d.impact_speed or 0)<C.collision_speed then return end
        local id=d.driver_id;local recent=r.contacts[id]
        if not recent or s.race.elapsed-recent.time>1.2 then recent={time=s.race.elapsed,others={}};r.contacts[id]=recent end
        if d.other_id then recent.others[d.other_id]=true end
        local count=0;for _ in pairs(recent.others) do count=count+1 end
        M.emit(s,count>=2 and "pileup" or "collision",id,d.other_id)
    end)
    on("land",function(d)
        if d.ramp_id and (d.airtime or 0)>1.2 and (d.impact_speed or 0)<7 then
            M.emit(s,"airtime",d.driver_id,nil,0,s.race.elapsed-d.airtime*.5)
        end
    end)
    on("jump_landing",function(d) if d.quality=="perfect" then M.emit(s,"jump",d.driver_id) end end)
    on("special_route_complete",function(d) M.emit(s,"shortcut",d.driver_id) end)
    on("special_route_failed",function(d) if d.reason~="recovery" and (s.karts[d.driver_id].speed>8 or not s.karts[d.driver_id].grounded) then M.emit(s,"close",d.driver_id) end end)
    on("rivalry_resolved",function(d) M.emit(s,"rivalry",d.holder,d.target) end)
    on("pit_release",function(d) strategy.release(s,d,M.emit) end)
    on("pit_stop_done",function(d) strategy.done(s,d) end)
    require("game.core.rewind.tactics").bind(s,r,M.emit)      -- strategy highlights (undercut, overcut, weather call, bad stop, damage, tyre pass, rival split)
    on("recovery",function(d) r.recovered[d.driver_id]=s.race.elapsed;r.drifts[d.driver_id]=nil;r.drift_claimed[d.driver_id]=nil end)
end
function M.step(s,dt)
    local r=s.rewind;if r.closed then return end
    require("game.core.rewind.tactics").step(s,r,M.emit)
    local now=s.race.elapsed
    for i,a in ipairs(s.karts) do
        local d=s.race.drivers[i]
        strategy.step(s,i)
        if d.finished and not r.finish[i] then
            r.finish[i]=true
            for j,other in ipairs(s.race.drivers) do
                -- A pair is named once: by the later of the two in this loop (the other one has been seen already, r.finish[j]), so two karts across the line in the same
                -- tick give one call, not two. A photo finish inside the podium (both places 1 to 3) is never an "AI only" moment: it is the result of the race, so it
                -- does not take the AI discount and cannot lose its place in the clip pool to lower rated moments.
                if j~=i and r.finish[j] and other.finish_time and d.finish_time then
                    local gap=math.abs(other.finish_time-d.finish_time)
                    local focus,second=i,j
                    if s.participants[j].type=="human" then focus,second=j,i end
                    local podium=(d.position or 99)<=3 and (other.position or 99)<=3
                    if gap<C.photo_seconds then M.emit(s,"photo",focus,second,podium and C.ai_penalty or nil)
                    elseif gap<C.close_finish_seconds then M.emit(s,"finish",focus,second) end
                end
            end
        end
        local control=r.control[i] or {lost=0,stable=0};r.control[i]=control
        local drift=r.drifts[i]
        local angle=math.abs(((util.atan2(a.vx or 0,a.vz or 0)-a.yaw)+math.pi)%(2*math.pi)-math.pi)
        if not d.finished and now-(r.recovered[i] or -100)>3 then
            if angle>1.1 and a.speed>10 and a.grounded and not a.drifting then
                control.lost=control.lost+dt;control.stable=0;control.last=now
            elseif angle<.25 and a.speed>8 and a.grounded and control.lost>.3 and now-(control.last or -100)<2.8 then
                control.stable=control.stable+dt
                if control.stable>.3 then M.emit(s,"save",i);control.lost=0 end
            elseif now-(control.last or -100)>2.8 then control.lost=0;control.stable=0 end
        end
        if a.drifting and a.grounded and a.speed>C.drift_speed and angle>.18 and angle<1.1 and not d.finished then
            drift=(drift or 0)+dt;r.drifts[i]=drift
            if drift>C.drift_seconds and not r.drift_claimed[i] then r.drift_claimed[i]=M.emit(s,"drift",i,nil,math.min(15,(drift-C.drift_seconds)*4)) end
        else r.drifts[i]=nil;r.drift_claimed[i]=nil end
        for j=i+1,#s.karts do
            local b=s.karts[j];local e=s.race.drivers[j];local key=i*64+j
            local p=r.pairs[key] or {side=0,age=0,duel=0};r.pairs[key]=p
            local gap=(d.progress or 0)-(e.progress or 0)
            local side=gap>.015 and 1 or gap<-.015 and -1 or 0
            local distance=(a.x-b.x)^2+(a.z-b.z)^2
            -- A checkpoint-verified finish confirms a pending pass even when there was less than
            -- the ordinary stability window left before the line. Backmarkers never change progress side.
            if p.side~=0 and d.finished~=e.finished and distance<225 and not in_pit(a) and not in_pit(b) then
                local id,other,finisher
                if d.finished and p.side==-1 and gap>0 then id,other,finisher=i,j,d
                elseif e.finished and p.side==1 and gap<0 then id,other,finisher=j,i,e end
                if finisher and finisher.finish_time and math.abs(now-finisher.finish_time)<=dt+.001 then
                    M.emit(s,finisher.position==1 and "winning_pass" or "pass",id,other,0,finisher.finish_time)
                end
            end
            local valid=not d.finished and not e.finished and not in_pit(a) and not in_pit(b)
                and now-(r.recovered[i] or -100)>3 and now-(r.recovered[j] or -100)>3
            if valid and distance<100 and math.abs(a.y-b.y)<2 then p.duel=p.duel+dt else p.duel=0 end
            if valid and math.abs(a.y-b.y)<1.2 and distance>3.24 and distance<10.24
                and ((a.vx or 0)-(b.vx or 0))^2+((a.vz or 0)-(b.vz or 0))^2>36 then p.near=now end
            if p.near and distance>16 then
                if valid and now-p.near<.8 and now-(r.touch[i] or -100)>1 and now-(r.touch[j] or -100)>1 then M.emit(s,"close",i,j) end
                p.near=nil
            end
            local grudge=s.rivalry and (s.rivalry.rows[i][j] or s.rivalry.rows[j][i])
            if p.duel==0 then p.duel_claimed=nil end
            if p.duel>C.duel_seconds and not p.duel_claimed and grudge and grudge.v>=C.rival_value then p.duel_claimed=M.emit(s,"rivalry",i,j) end
            if not valid then p.side=0;p.age=0;p.candidate=0
            elseif side~=0 then
                if p.candidate~=side then p.candidate=side;p.age=0 end
                p.age=p.age+dt
                if p.age>=C.stable then
                    if p.side~=0 and p.side~=side and distance<225 then
                        local id,other=side==1 and i or j,side==1 and j or i
                        local pass=r.passes[id];local multi=pass and now-pass<C.pass_window
                        local last=s.race.drivers[id].laps>=s.track.laps-1
                        local kind=multi and "multi_pass" or last and s.race.drivers[id].position==1 and "winning_pass" or "pass"
                        local row=s.rivalry and s.rivalry.rows[id][other]
                        if row and row.v>=C.rival_value and p.duel>3 then kind="rivalry" end
                        M.emit(s,kind,id,other);r.passes[id]=now
                        require("game.core.rewind.tactics").pass(s,id,other,M.emit)
                    end
                    p.side=side
                end
            else p.age=0 end
        end
    end
end
return M
