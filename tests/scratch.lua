-- game/core/scratch.lua: the reused rotations are the same rotations as the products of vmath quaternions they replace, and a reused vector always carries the numbers asked for.
local made=0
local function quat(x,y,z,w) return {x=x or 0,y=y or 0,z=z or 0,w=w or 1} end
_G.vmath={
    vector3=function(x,y,z) made=made+1;return {x=x,y=y,z=z} end,
    vector4=function(x,y,z,w) made=made+1;return {x=x,y=y,z=z,w=w} end,
    quat=function() made=made+1;return quat() end,
}
local function mul(a,b)
    return quat(a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w,a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z)
end
local function rx(a) return quat(math.sin(a/2),0,0,math.cos(a/2)) end
local function ry(a) return quat(0,math.sin(a/2),0,math.cos(a/2)) end
local function rz(a) return quat(0,0,math.sin(a/2),math.cos(a/2)) end
local scratch=require "game.core.scratch"
local checks=0
local function same(a,b,what)
    for _,n in ipairs({"x","y","z","w"}) do assert(math.abs((a[n] or 0)-(b[n] or 0))<1e-12,what.." "..n..": "..tostring(a[n]).." instead of "..tostring(b[n])) end
    checks=checks+1
end
local angles={0,.3,-.7,1.9,-2.8,math.pi,4.6,-6}
for _,yaw in ipairs(angles) do for _,pitch in ipairs(angles) do
    for _,roll in ipairs(angles) do same(scratch.rotation(yaw,pitch,roll),mul(mul(ry(yaw),rx(pitch)),rz(roll)),"rotation") end
    local base=mul(rx(pitch),rz(.4))
    same(scratch.turned(scratch.parts(base),yaw),mul(base,ry(yaw)),"turned")
end end
-- one vector of each kind, whatever is asked for, and never an old number left in it
for i=1,50 do
    local a,b,c,d=i%3,i%5*.5,-i%7,i%2
    local v=scratch.vector3(a,b,c);assert(v.x==a and v.y==b and v.z==c)
    local w=scratch.vector4(a,b,c,d);assert(w.x==a and w.y==b and w.z==c and w.w==d)
    checks=checks+2
end
assert(made==3,"one vector3, one vector4 and one rotation, not "..made)
print("scratch: "..checks.." checks OK")
