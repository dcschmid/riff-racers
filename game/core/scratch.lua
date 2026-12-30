-- Reused vectors and rotations for code that runs every frame (docs/performance.md, "Garbage").
-- A new vmath vector or quaternion is a small object the garbage collector has to find again. A race made several hundred per frame, and the one step of a collection that cannot be split walks over all of
-- them: every few seconds a single frame took 15 to 20 ms longer. The functions here hand out ONE vector each, filled with the numbers asked for.
-- The rule: the value is only good as an argument of the very next engine call (go.set, go.set_position, go.set_rotation, go.set_scale copy it). Never keep it, never ask for two of the same kind in one call.
-- A component is only written when its number changed: a run of props with the same light writes nothing.
local M={}
local sin,cos=math.sin,math.cos
local v3,ax,ay,az
function M.vector3(x,y,z)
    if not v3 then v3=vmath.vector3(x,y,z);ax,ay,az=x,y,z;return v3 end
    if x~=ax then v3.x=x;ax=x end
    if y~=ay then v3.y=y;ay=y end
    if z~=az then v3.z=z;az=z end
    return v3
end
local v4,bx,by,bz,bw
function M.vector4(x,y,z,w)
    if not v4 then v4=vmath.vector4(x,y,z,w);bx,by,bz,bw=x,y,z,w;return v4 end
    if x~=bx then v4.x=x;bx=x end
    if y~=by then v4.y=y;by=y end
    if z~=bz then v4.z=z;bz=z end
    if w~=bw then v4.w=w;bw=w end
    return v4
end
local q4,qx,qy,qz,qw
local function quat(x,y,z,w)
    if not q4 then q4=vmath.quat();qx,qy,qz,qw=nil,nil,nil,nil end
    if x~=qx then q4.x=x;qx=x end
    if y~=qy then q4.y=y;qy=y end
    if z~=qz then q4.z=z;qz=z end
    if w~=qw then q4.w=w;qw=w end
    return q4
end
-- The same rotation as vmath.quat_rotation_y(yaw)*vmath.quat_rotation_x(pitch)*vmath.quat_rotation_z(roll).
function M.rotation(yaw,pitch,roll)
    local sy,cy=sin(yaw*.5),cos(yaw*.5)
    local sx,cx=sin(pitch*.5),cos(pitch*.5)
    local x,y,z,w=cy*sx,sy*cx,-sy*sx,cy*cx
    if roll==0 then return quat(x,y,z,w) end
    local s,c=sin(roll*.5),cos(roll*.5)
    return quat(x*c+y*s,y*c-x*s,w*s+z*c,w*c-z*s)
end
-- The same rotation as `base`*vmath.quat_rotation_y(yaw); `base` is a plain table {x,y,z,w} (M.parts of a quaternion, taken once).
function M.turned(base,yaw)
    local s,c=sin(yaw*.5),cos(yaw*.5)
    local x,y,z,w=base[1],base[2],base[3],base[4]
    return quat(x*c-z*s,w*s+y*c,z*c+x*s,w*c-y*s)
end
function M.parts(q) return {q.x,q.y,q.z,q.w} end
return M
