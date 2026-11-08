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
return M
