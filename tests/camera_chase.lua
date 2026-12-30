-- game/core/camera/chase.lua: the camera is worked out in plain numbers (no vectors thrown away in every frame). It must stand and look exactly where the vector version of the same rules puts it: over a drive
-- with drifts, jumps, a respawn (snap) and a wall behind the kart. The vector version below is the code it replaced on 2026-12-23.
local saved={};for _,n in ipairs({"vmath","go","physics","hash"}) do saved[n]=rawget(_G,n) end
local V={}
V.__index=V
local function vec(x,y,z) return setmetatable({x=x or 0,y=y or 0,z=z or 0},V) end
V.__add=function(a,b) return vec(a.x+b.x,a.y+b.y,a.z+b.z) end
V.__sub=function(a,b) return vec(a.x-b.x,a.y-b.y,a.z-b.z) end
V.__mul=function(a,b) if type(a)=="number" then a,b=b,a end return vec(a.x*b,a.y*b,a.z*b) end
local made=0
local placed,seen
vmath={vector3=function(x,y,z) made=made+1;return vec(x,y,z) end,length=function(v) return math.sqrt(v.x^2+v.y^2+v.z^2) end,lerp=function(t,a,b) return a+(b-a)*t end,
    matrix4_look_at=function(eye,target,up) return {eye=vec(eye.x,eye.y,eye.z),target=vec(target.x,target.y,target.z),up=up.y} end,inv=function(m) return m end,quat_matrix4=function(m) return m end}
hash=function(s) return s end
local fov
go={set_position=function(p) placed=vec(p.x,p.y,p.z) end,set_rotation=function(m) seen=m end,set=function(_,_,v) fov=v end}
-- a wall across the road at z = 40: whoever looks through it from the front is stopped there
physics={raycast=function(from,to,groups)
    assert(groups[1]=="wall")
    if from.z>40 and to.z<40 then local u=(from.z-40)/(from.z-to.z);return {position=vec(from.x+(to.x-from.x)*u,from.y+(to.y-from.y)*u,40),normal=vec(0,0,1)} end
end}
package.loaded["game.core.preferences.runtime"]={get=function() return "FULL" end}
package.loaded["game.core.environment.comfort"]={motion=function() return false end}
package.loaded["game.core.camera.chase"]=nil
local chase=require "game.core.camera.chase"
local util=require "game.core.math"
local c={distance=7.1,speed_distance=.065,height=3.8,follow=8,heading_follow=5,look_ahead=4,speed_look=.10,drift_frame=.75,base_fov=58,speed_fov=.16,boost_fov=3,fov_follow=5,jump_follow=3,pit_fov=6,snap_distance=30}
local old={}
local function vectors(state,kart,dt)
    state.yaw=state.yaw or kart.yaw
    state.yaw=state.yaw+util.angle(kart.yaw-state.yaw)*(1-math.exp(-c.heading_follow*dt))
    state.height=state.height or kart.y
    state.height=state.height+(kart.y-state.height)*(1-math.exp(-(kart.grounded and c.follow or c.jump_follow)*dt))
    local forward,side=vec(math.sin(state.yaw),0,math.cos(state.yaw)),vec(math.cos(state.yaw),0,-math.sin(state.yaw))
    local origin=vec(kart.x,state.height+1.1,kart.z)
    local frame=kart.drifting and -kart.roll*c.drift_frame*5 or 0
    local desired=origin-forward*(c.distance+math.min(kart.speed,38)*c.speed_distance)+vec(0,c.height,0)+side*frame
    if not state.position then state.position=desired end
    if vmath.length(desired-state.position)>c.snap_distance then state.position=desired;state.height=kart.y end
    local position=vmath.lerp(1-math.exp(-c.follow*dt),state.position,desired)
    local hit=physics.raycast(origin,position,{"wall"})
    if hit then position=hit.position+hit.normal*.6 end
    state.position=position
    return position,origin+forward*(c.look_ahead+kart.speed*c.speed_look)+side*frame*.5
end
local camera=chase.new("/camera","/camera#camera")
local kart={x=0,y=.28,z=0,yaw=0,speed=0,roll=0,grounded=true,drifting=false,boost_time=0}
local walls,snaps,before=0,0,nil
for i=1,3000 do
    local t=i/60
    kart.speed=math.min(38,t*6);kart.yaw=math.sin(t*.7)*1.9;kart.drifting=i%400>250;kart.roll=math.sin(t*3)*.2
    kart.grounded=i%300<240;kart.y=.28+(kart.grounded and 0 or 1.5)+math.sin(t*.2)*4
    kart.x,kart.z=kart.x+math.sin(kart.yaw)*kart.speed/60,kart.z+math.cos(kart.yaw)*kart.speed/60
    if i%700==0 then kart.x,kart.z=kart.x+90,30;snaps=snaps+1 end
    local dt=i%5==0 and 1/30 or 1/97
    chase.step(camera,kart,dt,c)
    local eye,target=vectors(old,kart,dt)
    if eye.z==40.6 then walls=walls+1 end
    for _,n in ipairs({"x","y","z"}) do
        assert(math.abs(placed[n]-eye[n])<1e-9,"eye "..n.." in step "..i);assert(math.abs(seen.eye[n]-eye[n])<1e-9);assert(math.abs(seen.target[n]-target[n])<1e-9,"target "..n.." in step "..i)
    end
    if i==1 then before=made end
end
assert(walls>5 and snaps==4,"the drive meets the wall and the respawns: "..walls.." "..snaps)
assert(made==before,"no vector is made after the first step")
for n,v in pairs(saved) do rawset(_G,n,v) end
for _,n in ipairs({"vmath","go","physics","hash"}) do if saved[n]==nil then rawset(_G,n,nil) end end
package.loaded["game.core.preferences.runtime"]=nil;package.loaded["game.core.environment.comfort"]=nil;package.loaded["game.core.camera.chase"]=nil
print("CAMERA CHASE PASS: 3000 steps equal to the vector version, "..walls.." steps at a wall")
