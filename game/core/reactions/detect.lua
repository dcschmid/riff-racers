-- Event adapter: turns what the race really knows into reaction events. It only trusts evidence the race code already established:
--   * blamed contacts come from core/race/incidents.lua (`race_incident`: conservative blame with a confidence; an ambiguous contact is NOT blamed on anyone),
--   * passes need a progress lead that held for LIMITS.pass_stable seconds between two racers that are really racing (no pit lane, no recent recovery),
--   * a pass is "clean" only when the pair did not touch for LIMITS.clean_gap seconds,
--   * duels and near misses are measured from kart positions and velocities, sampled at LIMITS.sample_hz and only for drivers near a human player.
-- Nothing here writes to the session. Events fire for both drivers of a pair with the partner's driver id, so the relationship table can answer.
local data=require "game.content.foundation.reactions"
local events=require "game.core.audio.events"
local driver_motion=require "game.core.racers.driver_motion"
local L=data.limits
local M={}
local function key(i,j) return i*64+j end
local function pair_state(rc,i,j)
    local k=key(i,j)
    local p=rc.pairs[k]
    if not p then p={side=0,candidate=0,age=0,duel=0,claimed=false,near_d2=nil,near_rel=0,touch=-1e9};rc.pairs[k]=p end
    return p
end
local function in_pit(k) return k.pit~=nil and k.pit.state~=nil and k.pit.state~="RACING" end
local function id_of(session,i) return session.entries[i] and session.entries[i].driver end
local function grudge_level(session,holder,target)
    local rv=session.rivalry
    local rec=rv and rv.rows[holder] and rv.rows[holder][target]
    return rec and require("game.core.ai.rivalry").level(rec.v) or 1
end
-- Listeners on the race's own bus (a restarted race brings a new bus; the controller is rebuilt with it).
function M.bind(session,rc,emit)
    rc.pairs,rc.recovered,rc.start_pos,rc.final_lap={}, {}, {},{}
    -- The listeners are registered once per bus and look the controller up when they fire, so releasing and re-binding it (settings changed) never doubles them.
    if session.reaction_bus==session.bus then return end
    session.reaction_bus=session.bus
    local bus=session.bus
    events.on(bus,"significant_collision",function(d)
        local rc=session.reactions
        if rc and type(d)=="table" and d.kind=="kart" and type(d.other_id)=="number" and type(d.driver_id)=="number" then pair_state(rc,math.min(d.driver_id,d.other_id),math.max(d.driver_id,d.other_id)).touch=rc.t end
    end)
    events.on(bus,"recovery",function(d) local rc=session.reactions;if rc and type(d)=="table" and type(d.driver_id)=="number" then rc.recovered[d.driver_id]=rc.t end end)
    events.on(bus,"race_incident",function(inc)
        local rc=session.reactions
        if not rc or type(inc)~="table" or type(inc.a)~="number" or type(inc.b)~="number" or type(inc.rank)~="number" or inc.rank<L.incident_min_rank then return end
        local a,b=inc.a,inc.b
        local ia,ib=id_of(session,a),id_of(session,b)
        if not ia or not ib then return end
        local blamed=type(inc.offender)=="number" and type(inc.victim)=="number" and id_of(session,inc.offender)~=nil and id_of(session,inc.victim)~=nil
            and type(inc.confidence)=="number" and inc.confidence>=L.incident_confidence
        local function side(from,to) return driver_motion.side_of(session.karts[from],session.karts[to]) end
        if (inc.rank or 0)>=L.hard_rank then
            emit(session,"hard_collision",a,{partner=ib,side=side(a,b),grudge=grudge_level(session,a,b)})
            emit(session,"hard_collision",b,{partner=ia,side=side(b,a),grudge=grudge_level(session,b,a)})
        elseif blamed then
            local victim,offender=inc.victim,inc.offender
            emit(session,"collision_received",victim,{partner=id_of(session,offender),side=side(victim,offender),grudge=grudge_level(session,victim,offender)})
            emit(session,"collision_caused",offender,{partner=id_of(session,victim),side=side(offender,victim),grudge=grudge_level(session,offender,victim)})
        else
            -- touched, but nobody can be blamed: a startled glance, never an accusation
            emit(session,"near_miss",a,{partner=ib,side=side(a,b),contact=true})
            emit(session,"near_miss",b,{partner=ia,side=side(b,a),contact=true})
        end
    end)
end
-- Human players' karts decide who is worth animating: inside the radius of the current level, and nearer drivers react more often at level 2.
local function visibility(session,rc)
    local radius=L.radius[rc.level]
    local r2=radius*radius
    local near_limit=(radius*.5)^2
    local humans=session.humans
    for i=1,rc.n do
        local k=session.karts[i]
        local best=math.huge
        if humans and #humans>0 then
            for _,p in ipairs(humans) do
                local h=session.karts[p.entrant_id]
                if p.entrant_id==i then best=0;break end
                local dx,dz=k.x-h.x,k.z-h.z
                best=math.min(best,dx*dx+dz*dz)
            end
        else
            local h=session.karts[1];local dx,dz=k.x-h.x,k.z-h.z;best=dx*dx+dz*dz
        end
        rc.vis[i]=best<=r2
        rc.scale[i]=(rc.level>=3 or best<=near_limit) and 1 or .6
    end
end
local function nearest_partner(session,rc,i)
    local id=id_of(session,i)
    local k=session.karts[i]
    local best,best_d,related,related_d
    for j=1,rc.n do
        if j~=i then
            local o=session.karts[j]
            local d=(k.x-o.x)^2+(k.z-o.z)^2
            if d<144 then
                if not best_d or d<best_d then best,best_d=j,d end
                if require("game.core.reactions.relationships").get(id,id_of(session,j)) and (not related_d or d<related_d) then related,related_d=j,d end
            end
        end
    end
    return related or best
end
local function pre_race(session,rc,emit)
    rc.pre_done=true
    for i=1,rc.n do rc.start_pos[i]=session.race.drivers[i].position end
    for i=1,rc.n do
        if rc.vis[i] then
            local j=nearest_partner(session,rc,i)
            emit(session,"pre_race",i,{partner=j and id_of(session,j),side=j and driver_motion.side_of(session.karts[i],session.karts[j]) or 0})
        end
    end
end
-- One sample (LIMITS.sample_hz): phases, passes, duels, near misses, last-lap leader.
function M.sample(session,rc,emit)
    local race=session.race
    if race.paused then return end
    visibility(session,rc)
    local phase=race.phase
    local intro=race.intro
    if not rc.pre_done and (phase=="countdown" or (phase=="ready" and intro and intro.phase=="grid")) then pre_race(session,rc,emit) end
    if phase~="racing" then return end
    if not rc.started then
        rc.started=true
        for i=1,rc.n do if rc.vis[i] then emit(session,"race_start",i) end end
    end
    local dt=1/L.sample_hz
    local now=rc.t
    for i=1,rc.n do
        local d=race.drivers[i]
        if d.laps>=session.track.laps-1 and not rc.final_lap[i] then rc.final_lap[i]={leader=d.position==1} end
    end
    for i=1,rc.n-1 do
        local a,da=session.karts[i],race.drivers[i]
        for j=i+1,rc.n do
            if rc.vis[i] or rc.vis[j] then
                local b,db=session.karts[j],race.drivers[j]
                local p=pair_state(rc,i,j)
                local dx,dz=a.x-b.x,a.z-b.z
                local d2=dx*dx+dz*dz
                local valid=not da.finished and not db.finished and not in_pit(a) and not in_pit(b) and a.grounded~=false and b.grounded~=false
                    and now-(rc.recovered[i] or -1e9)>3 and now-(rc.recovered[j] or -1e9)>3 and math.abs(a.y-b.y)<L.duel_height
                if not valid then p.side,p.candidate,p.age,p.duel,p.near_d2=0,0,0,0,nil
                elseif d2<L.pass_distance^2 then
                    local gap=(da.progress or 0)-(db.progress or 0)
                    local side=gap>.015 and 1 or gap<-.015 and -1 or 0
                    if side~=0 then
                        if p.candidate~=side then p.candidate,p.age=side,0 end
                        p.age=p.age+dt
                        if p.age>=L.pass_stable then
                            if p.side~=0 and p.side~=side then
                                local passer,passed=side==1 and i or j,side==1 and j or i
                                local ip,iq=id_of(session,passer),id_of(session,passed)
                                emit(session,"overtake_completed",passer,{partner=iq,side=driver_motion.side_of(session.karts[passer],session.karts[passed])})
                                emit(session,"position_lost",passed,{partner=ip,side=driver_motion.side_of(session.karts[passed],session.karts[passer])})
                                if now-p.touch>L.clean_gap then
                                    emit(session,"clean_pass",passer,{partner=iq,side=driver_motion.side_of(session.karts[passer],session.karts[passed])})
                                    emit(session,"clean_pass",passed,{partner=ip,side=driver_motion.side_of(session.karts[passed],session.karts[passer])})
                                end
                            end
                            p.side=side
                        end
                    else p.age=0 end
                end
                -- duel: side by side and close for a while
                if valid and d2<L.duel_distance^2 then
                    p.duel=p.duel+dt
                    if p.duel>=L.duel_seconds and not p.claimed then
                        p.claimed=true
                        emit(session,"close_duel",i,{partner=id_of(session,j),side=driver_motion.side_of(a,b),grudge=grudge_level(session,i,j)})
                        emit(session,"close_duel",j,{partner=id_of(session,i),side=driver_motion.side_of(b,a),grudge=grudge_level(session,j,i)})
                    end
                else p.duel=0;if d2>L.duel_distance^2*2.25 then p.claimed=false end end
                -- near miss: closed in fast to arm's length and went past without touching
                if valid then
                    if d2<36 then
                        if not p.near_d2 or d2<p.near_d2 then
                            local rx,rz=(a.vx or 0)-(b.vx or 0),(a.vz or 0)-(b.vz or 0)
                            p.near_d2,p.near_rel,p.near_t=d2,math.sqrt(rx*rx+rz*rz),now
                        end
                    elseif p.near_d2 and d2>L.near_clear^2 then
                        local closest=math.sqrt(p.near_d2)
                        if closest>=L.near_min and closest<=L.near_max and p.near_rel>=L.near_closing and p.touch<p.near_t-.3 and now-p.near_t<=L.near_window+1.5 then
                            emit(session,"near_miss",i,{partner=id_of(session,j),side=driver_motion.side_of(a,b)})
                            emit(session,"near_miss",j,{partner=id_of(session,i),side=driver_motion.side_of(b,a)})
                        end
                        p.near_d2=nil
                    end
                end
            end
        end
    end
end
return M
