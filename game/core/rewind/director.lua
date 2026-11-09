-- One deliberate shot per clip. Wall/road checks use the existing chase-camera contract.
local query=require "game.core.track.query"
local M={}
local STYLE={pass="chase",multi_pass="chase",winning_pass="side",rivalry="side",jump="jump",airtime="jump",
    photo="finish",finish="finish",pit="pit",drift="low",pileup="trackside",save="chase",collision="trackside",shortcut="trackside",close="chase"}
function M.pose(p)
    local c=p.clip;local a=p.scene.karts[c.driver]
    if not a then return end
    local b=c.other and p.scene.karts[c.other]
    local style=STYLE[c.kind] or "chase"
    local sx,sz=math.cos(a.yaw),-math.sin(a.yaw)
    local fx,fz=math.sin(a.yaw),math.cos(a.yaw)
    local tx,ty,tz=a.x,a.y+1,a.z
    if b and (style=="side" or style=="finish") and (a.x-b.x)^2+(a.z-b.z)^2<400 then tx,tz=(a.x+b.x)/2,(a.z+b.z)/2 end
    local x,y,z,fov=tx-fx*8,ty+3.2,tz-fz*8,58
    if style=="side" then x,y,z=tx+sx*10,ty+2.5,tz+sz*10
    elseif style=="low" then x,y,z=tx+sx*5-fx*5,ty+.3,tz+sz*5-fz*5;fov=64
    elseif style=="jump" then x,y,z=tx+sx*11-fx*3,ty+4,tz+sz*11-fz*3
    elseif style=="pit" then x,y,z=tx+sx*7,ty+4,tz+sz*7
    elseif style=="finish" or style=="trackside" then
        if not p.anchor then
            local frame=c.frames[1]
            for _,f in ipairs(c.frames) do if math.abs(f.t-c.time)<math.abs(frame.t-c.time) then frame=f end end
            local k=frame.k[c.driver]
            local gate=p.scene.track.checkpoints and p.scene.track.checkpoints[1]
            local line=style=="finish" and gate and p.scene.track.points[gate.node]
            if line then
                local yaw=line.yaw or 0
                p.anchor={line.x+math.cos(yaw)*11,(line.y or 0)+4,line.z-math.sin(yaw)*11}
            else p.anchor={k[1]+math.cos(k[4])*11,k[2]+4,k[3]-math.sin(k[4])*11} end
        end
        x,y,z=p.anchor[1],p.anchor[2],p.anchor[3];fov=64
        if (x-tx)^2+(z-tz)^2>1600 then x,y,z=tx-fx*9,ty+4,tz-fz*9 end
    end
    p.pose=p.pose or {};local out=p.pose
    out.x,out.y,out.z,out.tx,out.ty,out.tz,out.fov=x,y,z,tx,ty,tz,fov
    return out
end
function M.step(p,dt)
    if p.cut then p.anchor=nil;p.eye=nil;p.cut=false end
    local v=M.pose(p);if not v then return end
    local eye=vmath.vector3(v.x,v.y,v.z);local target=vmath.vector3(v.tx,v.ty,v.tz)
    if p.eye then eye=vmath.lerp(1-math.exp(-6*dt),p.eye,eye) end
    local hit=physics.raycast(target,eye,{hash("wall")})
    if hit then eye=hit.position+hit.normal*.65 end
    local node,along=query.nearest(p.scene.track,eye.x,eye.z)
    eye.y=math.max(eye.y,query.height(p.scene.track,node,along)+.85)
    if vmath.length(eye-target)<2.5 then
        local k=p.scene.karts[p.clip.driver]
        eye=target-vmath.vector3(math.sin(k.yaw)*5,-3,math.cos(k.yaw)*5)
        local wall=physics.raycast(target,eye,{hash("wall")})
        if wall then eye=target+vmath.vector3(0,6,.1) end
    end
    p.eye=eye
    local view=vmath.matrix4_look_at(eye,target,vmath.vector3(0,1,0))
    go.set_position(eye,"/camera");go.set_rotation(vmath.quat_matrix4(vmath.inv(view)),"/camera")
    go.set("/camera#camera","fov",math.rad(v.fov))
end
return M
