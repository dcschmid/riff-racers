local M={}
-- Place the scene camera. The vertical fov keeps the 16:9 horizontal field in narrower windows (the GUI canvas is that 16:9 frame).
function M.set(pos,target,fov)
    local w,h=window.get_size();local aspect=w/math.max(h,1)
    if aspect<16/9 then fov=2*math.atan(math.tan(fov/2)*16/9/aspect) end
    local matrix=vmath.matrix4_look_at(vmath.vector3(pos[1],pos[2],pos[3]),vmath.vector3(target[1],target[2],target[3]),vmath.vector3(0,1,0))
    go.set_position(vmath.vector3(pos[1],pos[2],pos[3]),"/camera");go.set_rotation(vmath.quat_matrix4(vmath.inv(matrix)),"/camera")
    go.set("/camera#camera","fov",fov)
end
local function smooth(t) t=math.max(0,math.min(1,t));return t*t*(3-2*t) end
function M.update(mode,t,reduced,height)
    local w,h=window.get_size();local aspect=w/math.max(h,1)
    local fov=math.rad(36)
    if aspect<16/9 then fov=2*math.atan(math.tan(fov/2)*16/9/aspect) end
    local pos,target
    if mode=="ceremony" then
        local k=reduced and 1 or smooth((t-.5)/4.5)
        pos=vmath.vector3(3.3-2.1*k,4.3-.2*k,12-1.3*k);target=vmath.vector3(0,1.85+.25*k,0)
    else
        height=mode=="trophy" and 1.8 or height or 1.8
        local ratio=height/1.8
        target=vmath.vector3(0,height*.58,0);pos=target+vmath.vector3(1.9,.85,6.4)*ratio
        local direction=vmath.normalize(target-pos)
        local right=vmath.normalize(vmath.cross(direction,vmath.vector3(0,1,0)))
        local up=vmath.cross(right,direction)
        local distance=vmath.length(target-pos)*math.tan(fov/2)
        -- Match the GUI's FIT canvas, including pillarbox / letterbox regions.
        local k=(mode=="trophy" and -.67 or .67)*math.min(1,(16/9)/aspect)
        local ky=.10*math.min(1,aspect/(16/9))
        local shift=right*(-k*aspect*distance)+up*(-ky*distance)
        pos=pos+shift;target=target+shift
    end
    local matrix=vmath.matrix4_look_at(pos,target,vmath.vector3(0,1,0))
    go.set_position(pos,"/camera");go.set_rotation(vmath.quat_matrix4(vmath.inv(matrix)),"/camera")
    go.set("/camera#camera","fov",fov)
end
return M
