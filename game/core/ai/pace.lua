-- Pack pace (docs/ai-pressure.md section 7): the running order decides how hard a driver pushes. A driver far behind the kart ahead drives nearer
-- to the limit of its own kart, and the driver at the head of the race lifts a little when the pack behind it is far away. Nothing here makes a kart faster than the kart can go:
-- the chase moves the driver's execution traits (corner, brake, throttle, boost, drift) toward a flawless driver and quiets its mistakes, and the
-- lift only lowers the throttle target. The strength is the difficulty's `rubber_band` (0..1); 0 is exactly the plain driver.
-- Inputs are the standings every kart publishes (gates passed, finished or not), so every entrant is treated alike.
local util=require "game.core.math"
local C=require "game.content.foundation.ai"
local quality=require "game.core.ai.quality"
local M={}
local TRAITS={"cornering","braking","raw_skill","throttle","boost_skill","drift_exec","precision","shortcut_skill","jump_skill"}
-- Race distance in metres of a gate score (gates passed plus the share of the interval to the next gate): the lap length times the laps done,
-- plus where the last gate sits on the lap. The table of gate positions is built once per track.
local function course(track)
    local c=track.pace_course
    if c then return c end
    local gates=track.checkpoints;local n=#gates
    local base=track.points[gates[1].node].distance
    c={n=n}
    for j=0,n-1 do c[j]=(track.points[gates[j+1].node].distance-base)%track.length end
    c[n]=track.length
    track.pace_course=c
    return c
end
function M.metres(track,score)
    local c=course(track);local n=c.n
    local k=math.floor(score);local lap=math.floor(k/n);local j=k-lap*n
    return lap*track.length+c[j]+(score-k)*(c[j+1]-c[j])
end
-- The gap in seconds (at the nominal race pace) to the nearest unfinished kart ahead and behind in the running order; math.huge where there is none.
function M.sense(ai,kart,karts,track)
    ai.pace_ahead,ai.pace_behind=math.huge,math.huge
    if not kart.race_progress then return end
    local here=M.metres(track,kart.race_progress)
    local ahead,behind=math.huge,math.huge
    for id,k in ipairs(karts) do
        if id~=ai.id and k.race_progress and not k.race_finished then
            local d=M.metres(track,k.race_progress)-here
            if d>0 then if d<ahead then ahead=d end elseif -d<behind then behind=-d end
        end
    end
    ai.pace_ahead,ai.pace_behind=ahead/C.pace_speed,behind/C.pace_speed
end
-- One decision step: how much of a chase (0..1) and how much of a lift (0..1) the gaps ask for, followed with a short lag so the pace never jumps.
function M.update(ai,p,dt)
    local s=p.pace or 0
    if s<=0 then ai.pace_chase,ai.pace_lift=0,0;return end
    local tight=ai.final_lap and C.pace_final_scale or 1         -- the last lap: the free gaps shrink, the flag is what the race is about
    local chase=ai.pace_ahead<math.huge and util.clamp((ai.pace_ahead-C.pace_chase_free*tight)/(C.pace_chase_range*tight),0,1) or 0
    -- Only the kart at the head of the race lifts for the pack behind it; a kart with another in front is busy catching that one, and lifting for its own
    -- followers would hold the whole chain back from the kart in front.
    local lift=ai.pace_ahead==math.huge and ai.pace_behind<math.huge and util.clamp((ai.pace_behind-C.pace_lift_free*tight)/(C.pace_lift_range*tight),0,1) or 0
    local k=1-math.exp(-dt/C.pace_response)
    ai.pace_chase=(ai.pace_chase or 0)+(chase-(ai.pace_chase or 0))*k
    ai.pace_lift=(ai.pace_lift or 0)+(lift-(ai.pace_lift or 0))*k
    ai.stats.chased=(ai.stats.chased or 0)+ai.pace_chase*dt
    ai.stats.lifted=(ai.stats.lifted or 0)+ai.pace_lift*dt
end
-- The driver's resolved traits for this step: the plain traits, moved toward a flawless driver by the chase. `c` is the driver's own resolved copy
-- (ai/quality.lua), so the untouched traits are kept aside and rebuilt on every call.
function M.apply(ai,c)
    local s=c.pace or 0
    if s<=0 then return end
    local base=ai.pace_base
    if not base then
        base={mistake_rate=c.mistake_rate,drift_delay=c.drift_delay,reaction=c.reaction,severe=c.severe,routes={}}
        for id,value in pairs(c.routes or {}) do base.routes[id]=value end
        ai.pace_routes={}          -- the driver's own table: the profile's routes (shared with the config) are never written
        for _,key in ipairs(TRAITS) do base[key]=c[key] end
        ai.pace_base=base
    end
    local f=util.clamp(s*(ai.pace_chase or 0),0,1)
    for _,key in ipairs(TRAITS) do c[key]=base[key]+(1-base[key])*f end
    c.mistake_rate=base.mistake_rate*(1-C.pace_calm*f)
    c.severe=base.severe*(1-f)
    c.reaction=base.reaction*(1-C.pace_calm*f)
    c.drift_delay=base.drift_delay*(1-f)
    -- A route's appetite is its trait share of the competence (ai/special.lua), so the route table moves with the competence and the appetite stays.
    local scale=math.max(c.shortcut_skill,.05)/math.max(base.shortcut_skill,.05)
    c.routes=ai.pace_routes
    for id,value in pairs(base.routes) do c.routes[id]=value*scale end
    c.drift=c.drift_exec>.05
    quality.derive(c)         -- a sharper line is a longer look, a firmer hand and a thinner braking margin
end
-- The throttle target of a driver that is far ahead: a little below its plan (brakes keep the plan, so a lift never brakes on the straight).
function M.hold(ai,c,target)
    local s=c.pace or 0
    if s<=0 or (ai.pace_lift or 0)<=0 then return target end
    return target*(1-s*(c.lift_scale or 1)*C.pace_lift_max*ai.pace_lift)
end
return M
