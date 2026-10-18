-- Derived racing information only; never changes authored geometry/speeds/gates.
local util=require "game.core.math"
local query=require "game.core.track.query"
local C=require "game.content.foundation.ai"
local M={}
function M.prepare(track)
    local nodes,n=track.points,#track.points
    local data={}
    for i,p in ipairs(nodes) do
        local before,after=nodes[(i-3)%n+1],nodes[(i+1)%n+1]
        local ds=(after.distance-before.distance)%track.length
        local curve=util.angle(after.yaw-before.yaw)/math.max(ds,1)
        local prev,nextp=nodes[(i-2)%n+1],nodes[i%n+1]
        data[i]={curvature=curve,width=p.width or track.width,x=(prev.x+p.x*2+nextp.x)/4,z=(prev.z+p.z*2+nextp.z)/4,
            yaw=util.angle(p.yaw+util.angle(nodes[(i-2)%n+1].yaw-p.yaw)*.5)}
    end
    for i,d in ipairs(data) do
        local next,prev=data[(i+3)%n+1],data[(i-5)%n+1]
        local sign=d.curvature>=0 and 1 or -1
        local amount=math.min(C.line_max_offset,d.width*C.line_apex_width)
        if math.abs(next.curvature)>.008 and math.abs(d.curvature)<math.abs(next.curvature)*.7 then
            amount=-math.min(C.line_max_offset,d.width*C.line_entry_width);sign=next.curvature>=0 and 1 or -1
        elseif math.abs(prev.curvature)>.008 and math.abs(d.curvature)<math.abs(prev.curvature)*.7 then
            amount=-math.min(C.line_max_offset,d.width*C.line_entry_width);sign=prev.curvature>=0 and 1 or -1
        elseif math.abs(d.curvature)<.004 then amount=0 end
        d.lane=amount*sign
    end
    -- Drift opportunity: an authored hint, or any sustained bend inside the band the controller drifts in. A human drifts wherever the road
    -- bends; the hint exists only on the tracks that were drawn with it (two of the five have none), so it grants a drift, it does not gate one.
    local start=1
    for i,d in ipairs(data) do if not (math.abs(d.curvature)>=C.drift_curve_min and math.abs(d.curvature)<=C.drift_curve_max) then start=i;break end end
    local run,length,runs={},0,0
    for step=1,n+1 do
        local i=(start+step-2)%n+1
        local d,p=data[i],nodes[i]
        local inside=step<=n and math.abs(d.curvature)>=C.drift_curve_min and math.abs(d.curvature)<=C.drift_curve_max and (p.speed or 99)>=18
        if inside then run[#run+1]=d;length=length+p.length
        else
            if length>=C.drift_run_min then runs=runs+1 end
            for _,r in ipairs(run) do
                r.drift=r.drift or length>=C.drift_run_min
                if length>=C.drift_run_min then r.run=runs end        -- one id per bend: a driver decides once, when it reaches the bend
            end
            run,length={},0
        end
    end
    for i,d in ipairs(data) do d.drift=d.drift or nodes[i].drift==true end
    track.ai_path=data
end
function M.advance(track,index,u,meters)
    local remaining=meters;local n=#track.points
    for _=1,n do
        local p=track.points[index];local left=p.length*(1-u)
        if left>=remaining then return index,u+remaining/p.length end
        remaining=remaining-left;index=index%n+1;u=0
    end
    return index,u
end
function M.sample(track,index,u,meters,lane)
    local i,a=M.advance(track,index,u,meters)
    local p,q=track.points[i],track.points[i%#track.points+1]
    local yaw=p.yaw
    if track.ai_path then
        local d,e=track.ai_path[i],track.ai_path[i%#track.points+1]
        yaw=util.angle(d.yaw+util.angle(e.yaw-d.yaw)*a)
    end
    local x,z=p.x+p.dx*a,p.z+p.dz*a
    if track.ai_path then local d,e=track.ai_path[i],track.ai_path[i%#track.points+1];x,z=d.x+(e.x-d.x)*a,d.z+(e.z-d.z)*a end
    return x+math.cos(yaw)*(lane or 0),z-math.sin(yaw)*(lane or 0),yaw,
        p.speed+(q.speed-p.speed)*a,i,a
end
function M.lateral(track,index,u,k)
    local p=track.points[index]
    return (k.x-p.x-p.dx*u)*math.cos(p.yaw)-(k.z-p.z-p.dz*u)*math.sin(p.yaw)
end
function M.corner(track,index,u,distance)
    local i=M.advance(track,index,u,distance or 18)
    local best=track.ai_path[index].curvature
    for _=1,8 do
        local curve=track.ai_path[i].curvature
        if math.abs(curve)>math.abs(best) then best=curve end
        i=i%#track.points+1
    end
    return best
end
function M.locate(ai,kart,track)
    return query.nearest_local(track,kart.x,kart.z,kart.y,not ai.route and ai.node or nil)
end
return M
