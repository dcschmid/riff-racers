-- S4-13: the listener model (game/core/audio/listener.lua). Mathematical contracts: the pan follows the screen (not the kart's local x axis), continuity, zero distance, front/back/left/right,
-- camera cuts and rotations, non-finite input, the distance law, the behind cue, Doppler bounds, and what a mono downmix of the sound system's pan law does.
-- Ground truth for "the screen's right": the camera of the game is built as go.set_rotation(quat_matrix4(inv(look_at(eye, target, up)))), i.e. the camera's world orientation has the
-- columns right, up, back, with right = forward x up (OpenGL convention). Here that is built independently and a point's screen side is read off the view-space x.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
local function near(a,b,tol) return math.abs(a-b)<=tol end
local L=require "game.core.audio.listener"

-- an independent camera: eye, look direction (horizontal heading `yaw`, pitch down `pitch`), up = +y; returns the orientation quaternion of the camera object and the view-space x of a point
local function camera(eye,yaw,pitch)
    local fx,fy,fz=math.sin(yaw)*math.cos(pitch),-math.sin(pitch),math.cos(yaw)*math.cos(pitch)
    local rx,ry,rz=-fz,0,fx                                   -- right = forward x up(0,1,0)
    local rl=math.sqrt(rx*rx+rz*rz);rx,rz=rx/rl,rz/rl
    local ux,uy,uz=ry*fz-rz*fy,rz*fx-rx*fz,rx*fy-ry*fx          -- camera up = right x forward  (columns of the orientation: right, up, back)
    local bx,by,bz=-fx,-fy,-fz
    local m={{rx,ux,bx},{ry,uy,by},{rz,uz,bz}}                -- rotation matrix, columns = the camera's axes in the world
    local trace=m[1][1]+m[2][2]+m[3][3]
    local q
    if trace>0 then local s=math.sqrt(trace+1)*2;q={w=s/4,x=(m[3][2]-m[2][3])/s,y=(m[1][3]-m[3][1])/s,z=(m[2][1]-m[1][2])/s}
    elseif m[1][1]>m[2][2] and m[1][1]>m[3][3] then local s=math.sqrt(1+m[1][1]-m[2][2]-m[3][3])*2;q={w=(m[3][2]-m[2][3])/s,x=s/4,y=(m[1][2]+m[2][1])/s,z=(m[1][3]+m[3][1])/s}
    elseif m[2][2]>m[3][3] then local s=math.sqrt(1+m[2][2]-m[1][1]-m[3][3])*2;q={w=(m[1][3]-m[3][1])/s,x=(m[1][2]+m[2][1])/s,y=s/4,z=(m[2][3]+m[3][2])/s}
    else local s=math.sqrt(1+m[3][3]-m[1][1]-m[2][2])*2;q={w=(m[2][1]-m[1][2])/s,x=(m[1][3]+m[3][1])/s,y=(m[2][3]+m[3][2])/s,z=s/4} end
    return q,function(px,pz) return (px-eye.x)*rx+(pz-eye.z)*rz end
end

-- 1. rotation basics -----------------------------------------------------------------------------------------------------------------------------------------------------
do
    local identity={x=0,y=0,z=0,w=1}
    local x,y,z=L.rotate(identity,1,0,0)
    check(x==1 and y==0 and z==0,"the identity keeps the vector")
    local q=camera({x=0,y=5,z=0},0,0)                           -- looking along +z
    local rx,_,rz=L.rotate(q,1,0,0)
    check(near(rx,-1,1e-9) and near(rz,0,1e-9),"a camera looking along +z has the screen's right at -x (right-handed, y up)")
    local fx,_,fz=L.rotate(q,0,0,-1)
    check(near(fx,0,1e-9) and near(fz,1,1e-9),"and its forward (local -z) is +z")
    local l=L.new()
    check(L.from_camera(l,{x=3,y=5,z=4},q) and l.source=="camera" and near(l.rx,-1,1e-9) and near(l.fz,1,1e-9),"from_camera reads the sideways axis off the orientation")
    check(L.from_kart(l,{x=0,z=0,yaw=0,vx=0,vz=0}) and l.source=="kart" and near(l.rx,-1,1e-9) and near(l.rz,0,1e-9),"a kart heading +z has the screen's right at -x as well")
    check(L.from_kart(l,{x=0,z=0,yaw=math.pi/2}) and near(l.rx,0,1e-9) and near(l.rz,1,1e-9),"a kart heading +x has the screen's right at +z")
end

-- the engine hands over its vector3 and quat as USERDATA, which a type() == "table" check refuses (the first engine run of S4-13 fell back to the kart for exactly that reason, `listener=kart`).
-- Only an interpreter with newproxy (LuaJIT, the engine's VM) can make a userdata with fields; there it is tested, under Lua 5.4 the check is skipped and says so.
do
    local q=camera({x=0,y=5,z=0},.4,0)
    if newproxy then
        local function userdata(fields) local u=newproxy(true);getmetatable(u).__index=function(_,key) return fields[key] end;return u end
        local l=L.new()
        check(type(userdata({}))=="userdata" and L.from_camera(l,userdata({x=7,y=5,z=-3}),userdata(q)) and l.x==7 and l.z==-3 and l.source=="camera","a camera pose held in userdata is read (the way the engine delivers it)")
        local seen
        go={get_world_position=function() return userdata({x=1,y=5,z=2}) end,get_world_rotation=function() return userdata(q) end}
        seen=L.sync(l,{x=10,z=20,yaw=0},false)
        check(seen=="camera+kart" and l.x==10 and l.z==20,"sync reads a userdata camera too ("..tostring(seen)..")")
        go=nil
    else
        check(true,"no newproxy here: the userdata case runs under LuaJIT")
    end
    check(not L.from_camera(L.new(),42,"x") and not L.from_camera(L.new(),nil,q),"things that are not a pose are refused without raising")
end

-- 2. the pan follows the screen: random cameras, random sources ---------------------------------------------------------------------------------------------------------
do
    local seed=1234
    local function rnd() seed=(seed*1103515245+12345)%2147483648;return seed/2147483648 end
    local tested,bad=0,0
    for _=1,4000 do
        local eye={x=(rnd()-.5)*400,y=2+rnd()*8,z=(rnd()-.5)*400}
        local yaw=(rnd()-.5)*2*math.pi
        local pitch=rnd()*.9                                     -- up to ~50 degrees down
        local q,screen_x=camera(eye,yaw,pitch)
        local l=L.new()
        check(L.from_camera(l,eye,q),"a valid camera gives a listener")
        local sx,sz=eye.x+(rnd()-.5)*160,eye.z+(rnd()-.5)*160
        local lateral=screen_x(sx,sz)
        if math.abs(lateral)>.5 then
            tested=tested+1
            local pan=L.pan(l,sx,sz)
            if (pan>0)~=(lateral>0) or math.abs(pan)>1 then bad=bad+1 end
        end
    end
    check(tested>3500 and bad==0,"the pan is on the side where the source appears on screen for "..tested.." random cameras and sources ("..bad.." wrong)")
end

-- 3. directions: left, right, in front, behind, on top ------------------------------------------------------------------------------------------------------------------
do
    local l=L.new();L.from_kart(l,{x=0,z=0,yaw=0})              -- looking along +z, the screen's right is -x
    check(L.pan(l,-20,0)>.9 and L.pan(l,20,0)<-.9,"20 m to the screen's right: right speaker; 20 m to its left: left speaker")
    check(near(L.pan(l,0,20),0,1e-12) and near(L.pan(l,0,-20),0,1e-12),"straight ahead and straight behind are in the middle (stereo cannot tell them apart)")
    check(near(L.pan(l,-10,10),L.pan(l,-10,-10),1e-12),"front-right and back-right pan the same")
    local front=select(1,L.spatial(l,{x=0,z=20},42,L.BEHIND));local back=select(1,L.spatial(l,{x=0,z=-20},42,L.BEHIND));local side=select(1,L.spatial(l,{x=20,z=0},42,L.BEHIND))
    check(near(side,front,1e-12),"the behind cue leaves the sides untouched")
    check(near(back,front*(1-L.BEHIND),1e-9),"and takes exactly BEHIND (a "..string.format("%.1f",-20*math.log(1-L.BEHIND)/math.log(10)).." dB cue) off a source straight behind")
    check(select(1,L.spatial(l,{x=0,z=20},42,0))==select(1,L.spatial(l,{x=0,z=-20},42,0)),"without the cue front and back are equal")
    -- turn the listener around: everything swaps sides
    local r=L.new();L.from_kart(r,{x=0,z=0,yaw=math.pi})
    check(near(L.pan(r,-20,0),-L.pan(l,-20,0),1e-9),"turning the listener by 180 degrees swaps the sides")
    -- mirror the world: negated pan
    for _,p in ipairs{{-12,7},{5,-9},{30,30},{-3,4}} do check(near(L.pan(l,p[1],p[2]),-L.pan(l,-p[1],p[2]),1e-12),"mirroring x negates the pan") end
end

-- 4. zero distance, continuity, no NaN ------------------------------------------------------------------------------------------------------------------------------------
do
    local l=L.new();L.from_kart(l,{x=5,z=-3,yaw=.7})
    local g,p=L.spatial(l,{x=5,z=-3},42,L.BEHIND)
    check(g==1 and p==0,"on the listener: full gain, centred, no NaN")
    check(near(L.pan(l,5.0001,-3),0,1e-3),"a hair away it is still nearly centred (the pan narrows inside "..L.PAN_RADIUS.." m)")
    -- a rival driving past at 30 m/s relative, 2 m to the side, sampled at 60 Hz: the pan never jumps
    local worst,previous=0
    for step=-600,600 do
        local along=step*.5
        local pan=L.pan(l,l.x-l.rx*2+l.fx*along,l.z-l.rz*2+l.fz*along)
        if previous then worst=math.max(worst,math.abs(pan-previous)) end
        previous=pan
    end
    check(worst<.26,string.format("a fast pass-by moves the pan by at most %.3f per 0.5 m step",worst))
    -- the whole pass: ahead-right -> beside -> behind-right keeps its side
    local sign_changes=0
    local last=nil
    for step=-100,100 do
        local pan=L.pan(l,l.x-l.rx*3+l.fx*step,l.z-l.rz*3+l.fz*step)
        if last and (pan>0)~=(last>0) then sign_changes=sign_changes+1 end
        last=pan
    end
    check(sign_changes==0,"a rival 3 m to the right stays on the right for the whole pass")
    -- crossing over to the left changes the side exactly once
    sign_changes=0;last=nil
    for step=-100,100 do
        local pan=L.pan(l,l.x-l.rx*(step*.2)+l.fx*5,l.z-l.rz*(step*.2)+l.fz*5)
        if last and (pan>0)~=(last>0) and pan~=0 and last~=0 then sign_changes=sign_changes+1 end
        last=pan
    end
    check(sign_changes==1,"a rival that cuts across in front changes the side once")
    local nan,inf=0/0,math.huge
    for _,bad in ipairs{{x=nan,z=0},{x=0,z=inf},{x=-inf,z=nan}} do
        local gain,pan=L.spatial(l,bad,42,L.BEHIND)
        check(gain==0 and pan==0,"a non-finite source is silent and centred, not NaN")
    end
    check(select(1,L.spatial(l,{x=1,z=1},0,0))==0 and select(1,L.spatial(l,{x=1,z=1},nan,0))==0,"a broken radius is silent")
    local kept=L.new();L.from_kart(kept,{x=1,z=2,yaw=.3})
    check(not L.aim(kept,nan,0,1,0) and not L.aim(kept,0,0,0,0) and kept.x==1 and near(kept.rx,-math.cos(.3),1e-12),"a bad pose is refused and the old one stays")
    check(not L.from_camera(kept,{x=0,z=0},{x=nan,y=0,z=0,w=1}) and not L.from_camera(kept,nil,nil) and not L.from_kart(kept,nil),"non-finite or missing camera and kart are refused")
    -- a camera rolled by 90 degrees has no horizontal right: refused, the old pose stays
    local rolled={x=0,y=0,z=math.sin(math.pi/4),w=math.cos(math.pi/4)}
    check(not L.from_camera(kept,{x=0,y=0,z=0},rolled),"a camera whose right axis is vertical is not usable")
end

-- 5. the distance law ---------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local l=L.new();L.from_kart(l,{x=0,z=0,yaw=0})
    local previous=2
    for d=0,50,1 do
        local gain=select(1,L.spatial(l,{x=0,z=d},42,0))
        check(gain<=previous+1e-12 and gain>=0 and gain<=1,"the gain falls monotonically with the distance")
        previous=gain
    end
    check(near(select(1,L.spatial(l,{x=0,z=21},42,0)),.25,1e-12) and select(1,L.spatial(l,{x=0,z=42},42,0))==0,"the old law: a quarter at half the radius, silent at the radius")
end

-- 6. Doppler: bounded, continuous, closing is higher ----------------------------------------------------------------------------------------------------------------------
do
    local l=L.new();L.from_kart(l,{x=0,z=0,yaw=0,vx=0,vz=20})
    check(L.doppler(l,0,-30,0,40)>1,"a rival behind that overtakes us is higher while it closes in")
    check(near(L.doppler(l,0,30,0,20),1,1e-12),"the same velocity: no shift")
    check(L.doppler(l,0,30,0,0)>1,"a rival ahead that we close in on is higher")
    check(L.doppler(l,0,-30,0,0)<1,"a rival behind that we pull away from is lower")
    local lo,hi=1,1
    for v=-200,200,5 do local f=L.doppler(l,0,30,0,v);lo,hi=math.min(lo,f),math.max(hi,f) end
    check(lo>=1-L.DOPPLER_MAX-1e-12 and hi<=1+L.DOPPLER_MAX+1e-12,string.format("the shift stays within +-%.1f %% even at absurd speeds (%.3f..%.3f)",L.DOPPLER_MAX*100,lo,hi))
    check(L.doppler(l,0,0,0,20)==1 and L.doppler(l,0,.0001,0,0)>.9999 and L.doppler(l,0,.0001,0,0)<1.0001,"at zero distance the shift is zero, with no jump just beside it")
    check(L.doppler(l,0,30,0/0,0)==1,"a non-finite velocity gives no shift")
    local worst,previous=0
    for step=-400,400 do                                        -- a rival at 12 km/h faster passing the listener at 2 m
        local f=L.doppler(l,-2,step*.25,0,28)
        if previous then worst=math.max(worst,math.abs(f-previous)) end
        previous=f
    end
    check(worst<.002,string.format("the shift moves by at most %.5f per 0.25 m step through a pass-by",worst))
end

-- 7. what the sound system does with the pan, and the mono downmix ---------------------------------------------------------------------------------------------------------
do
    -- Defold 1.14.1 sound.cpp: pan in [-1,1] -> theta = (pan+1)/2 * pi/2, left = cos(theta), right = sin(theta) (constant power)
    local function channels(pan) local theta=(math.max(-1,math.min(1,pan))+1)/2*math.pi/2;return math.cos(theta),math.sin(theta) end
    local lowest,highest=math.huge,0
    for step=-100,100 do
        local left,right=channels(step/100)
        check(near(left*left+right*right,1,1e-12),"constant power")
        lowest=math.min(lowest,left+right);highest=math.max(highest,left+right)
    end
    check(lowest>=1-1e-12 and highest<=math.sqrt(2)+1e-12,string.format("the mono sum of a panned mono source is %.3f..%.3f of its centre level: it never gets quieter than the source",lowest,highest))
    local left,right=channels(-1)
    check(near(left,1,1e-12) and near(right,0,1e-12),"pan -1 is the left speaker")
    -- two rivals on opposite sides playing the same loop: nothing cancels in mono (no negative gain anywhere)
    local a_left,a_right=channels(-.8);local b_left,b_right=channels(.8)
    check(a_left+b_left>=math.max(a_left,b_left) and a_right+b_right>=math.max(a_right,b_right),"two sources at opposite pans add up in each channel and in the mono sum")
end

print("AUDIO LISTENER PASS: "..checks.." checks")
