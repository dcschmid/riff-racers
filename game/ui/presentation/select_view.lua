-- Pure framing of the driver stage (hub and driver select): where the actor, kart and trophy stand and where the camera looks,
-- so the 3D scene and the GUI (concept-art standee for drivers without a rig) agree. No gui/go here.
local podium=require "game.ui.presentation.podium"
local M={}
M.ACTOR={x=-.8,z=2.1,yaw=.32}
M.KART={x=1.95,z=1.7,yaw=-.62}
M.TROPHY={x=0,y=.98,z=0,scale=3.3}
local FOV=math.rad(34)
-- blend: 0 = driver select (close on the driver), 1 = hub (wide, trophy + driver + kart). Subjects sit right of the left text column.
function M.camera(height,blend,t,reduced)
    height=height or 1.85
    local d=math.max(7.8,height*3.5)*(1-blend)+9.8*blend
    local shift=(.15*(1-blend)+.23*blend)*d
    local cx=(-.4+.4*blend)-shift
    local sway=reduced and 0 or math.sin(t*.3)*.15
    local ty=(height*.5+.2)*(1-blend)+1.45*blend
    return {cx+sway,ty+.45,M.ACTOR.z+d},{cx,ty,M.ACTOR.z},FOV
end
-- Canvas position (feet) and pixels per metre of the actor, for a GUI standee.
function M.actor_screen(height,blend,t,reduced)
    local pos,target,fov=M.camera(height,blend,t,reduced)
    local x,y,depth=podium.project({M.ACTOR.x,0,M.ACTOR.z},pos,target,fov)
    if not x then return nil end
    return x,y,360/(math.tan(fov/2)*depth)
end
-- Where the settled show kart may reach on the right of the 1280 x 720 canvas: a 24 px margin plus room for the slow camera and kart sway (about 30 px).
M.KART_LIMIT=1280-56
-- Metres the kart has to move to the left (>= 0) so that the right edge of its local box (lo, hi = {x,y,z}, wheels included) lands on `limit`, seen from the
-- driver-select camera (pos, target, fov) with the kart turned by `yaw` at `origin`. Pure geometry: tests/ui_driver_select.lua.
function M.fit(lo,hi,yaw,origin,pos,target,fov,limit)
    local c,s=math.cos(yaw),math.sin(yaw)
    local function right_edge(dx)
        local edge=-math.huge
        for _,x in ipairs({lo[1],hi[1]}) do for _,y in ipairs({lo[2],hi[2]}) do for _,z in ipairs({lo[3],hi[3]}) do
            local px=podium.project({origin[1]+dx+x*c+z*s,origin[2]+y,origin[3]-x*s+z*c},pos,target,fov)
            if px and px>edge then edge=px end
        end end end
        return edge
    end
    local edge=right_edge(0)
    if edge<=limit then return 0 end
    local slope=(edge-right_edge(-.5))/.5       -- canvas pixels per metre at the kart's depth
    if slope<=0 then return 0 end
    return (edge-limit)/slope
end
-- The camera follows the driver's height; the height eases (time constant 0.12 s) so a change of driver moves the picture smoothly instead of cutting.
function M.ease(current,target,dt)
    if current==nil then return target end
    return current+(target-current)*math.min(1,dt/.12)
end
-- Retire the rigs on stage when the driver changes: a rig that is already leaving is removed at once (its timer must not be restarted: that re-inflated
-- every earlier rig on each step of a held direction and kept up to twelve alive); the others start to leave. Returns the rigs to delete now.
function M.retire(actors,leave)
    local gone={}
    for i=#actors,1,-1 do
        local a=actors[i]
        if a.leaving then gone[#gone+1]=a;table.remove(actors,i) else a.leaving=leave end
    end
    return gone
end
return M
