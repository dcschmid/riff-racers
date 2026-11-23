-- S4-13: the listener model against a recording of the REAL engine (tests/fixtures/audio_listener_engine_iron_chorus.csv): the real chase camera's quaternion, the kart and the rivals within
-- earshot, 60 s at 20 Hz (Defold 1.14.1, Bullet 3D, an AI driver). What it proves on real data that the synthetic tests cannot:
--   * the camera's screen-right axis (its quaternion) agrees with the independent look_at convention (forward x up), so the listener's pan is on the side where the rival is on screen;
--   * the pan law the game used until S4-13 pointed the other way (the kart's local +x axis is the screen's left);
--   * how far the camera's heading is from the kart's (drifts, the lag of the chase rig) and what that does to the pan: the reason the camera, not the kart, gives the direction;
--   * the pan never jumps between two recorded ticks and stays inside [-1, 1].
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
local L=require "game.core.audio.listener"

local handle=assert(io.open("tests/fixtures/audio_listener_engine_iron_chorus.csv","r"),"the recorded fixture is missing")
local expect,listeners,rivals={},{},{}
for line in handle:lines() do
    if line:sub(1,1)=="#" then
        local e=line:match("^# expect (.+)$")
        if e then for key,v in e:gmatch("([%w_]+)=([^%s]+)") do expect[key]=tonumber(v) end end
    else
        local f={};for v in line:gmatch("[^,]+") do f[#f+1]=v end
        if f[1]=="L" then
            listeners[#listeners+1]={t=tonumber(f[2]),kx=tonumber(f[3]),kz=tonumber(f[4]),yaw=tonumber(f[5]),cx=tonumber(f[6]),cy=tonumber(f[7]),cz=tonumber(f[8]),q={x=tonumber(f[9]),y=tonumber(f[10]),z=tonumber(f[11]),w=tonumber(f[12])},rivals={}}
        elseif f[1]=="O" then
            local last=listeners[#listeners]
            assert(last and tonumber(f[2])==last.t,"a rival row follows the listener row of its tick")
            last.rivals[#last.rivals+1]={id=tonumber(f[3]),x=tonumber(f[4]),z=tonumber(f[5]),vx=tonumber(f[6]),vz=tonumber(f[7])}
            rivals[#rivals+1]=last.rivals[#last.rivals]
        end
    end
end
handle:close()
check(#listeners==expect.listener_rows and #rivals==expect.rival_rows and #listeners>1000,"the fixture is complete ("..#listeners.." listener rows, "..#rivals.." rival rows)")

-- the camera's pose, served to the listener through the engine API stand-in it reads
local current
go={get_world_position=function() return {x=current.cx,y=current.cy,z=current.cz} end,get_world_rotation=function() return current.q end}

local l=L.new()
local agree,disagree_old,counted,old_counted=0,0,0,0
local max_angle,worst_hold=0,0
local previous_pan={}
local worst_jump,max_kart_vs_camera,bad_range=0,0,0
local kart_listener=L.new()
for index,row in ipairs(listeners) do
    current=row
    local kart={x=row.kx,z=row.kz,yaw=row.yaw,vx=0,vz=0}
    check(L.sync(l,kart,false)=="camera+kart","the camera pose of tick "..index.." is usable")
    check(l.x==row.kx and l.z==row.kz,"the listener sits at the kart")
    -- independent screen-right: forward (local -z of the quaternion) x up, from the OpenGL look_at convention
    local fx,_,fz=L.rotate(row.q,0,0,-1)
    local flen=math.sqrt(fx*fx+fz*fz)
    local rx,rz=-fz/flen,fx/flen                                -- right = forward x up(0,1,0) = (-fz, fx)
    check(math.abs(l.rx*rx+l.rz*rz-1)<2e-2 or flen<.05,"the quaternion's right axis equals forward x up on tick "..index)
    L.from_kart(kart_listener,kart)
    local angle=math.deg(math.acos(math.max(-1,math.min(1,l.rx*kart_listener.rx+l.rz*kart_listener.rz))))
    max_angle=math.max(max_angle,angle)
    for _,rival in ipairs(row.rivals) do
        local _,lateral=L.locate(l,rival.x,rival.z)
        local pan=L.pan(l,rival.x,rival.z)
        if pan~=pan or pan<-1 or pan>1 then bad_range=bad_range+1 end
        -- independent geometry: the rival is on the screen's right when (rival - kart) . right > 0
        local independent=(rival.x-row.kx)*rx+(rival.z-row.kz)*rz
        if math.abs(independent)>2 then
            counted=counted+1
            if (pan>0)==(independent>0) then agree=agree+1 end
        end
        -- the old law (kart's local +x): (dx cos yaw - dz sin yaw) / max(8, d)
        local dx,dz=rival.x-row.kx,rival.z-row.kz
        local old_pan=(dx*math.cos(row.yaw)-dz*math.sin(row.yaw))/math.max(8,math.sqrt(dx*dx+dz*dz))
        if math.abs(independent)>6 and math.abs(old_pan)>.05 then
            old_counted=old_counted+1
            if (old_pan>0)~=(independent>0) then disagree_old=disagree_old+1 end
        end
        local kart_pan=L.pan(kart_listener,rival.x,rival.z)
        max_kart_vs_camera=math.max(max_kart_vs_camera,math.abs(pan-kart_pan))
        local before=previous_pan[rival.id]
        if before and before.index==index-1 then worst_jump=math.max(worst_jump,math.abs(pan-before.pan)) end
        previous_pan[rival.id]={pan=pan,index=index}
    end
end

check(counted>300,"enough rival samples more than 2 m off the line of sight to mean something ("..counted..")")
check(agree==counted,"on the real recording the pan is on the screen's side of every rival ("..agree.."/"..counted..")")
check(old_counted>200 and disagree_old==old_counted,"the pan law used until S4-13 pointed the OTHER way on every one of "..old_counted.." samples with a clear side: it was mirrored")
check(bad_range==0,"no pan is NaN or outside [-1, 1]")
check(worst_jump<.25,string.format("the raw pan moves by at most %.3f between two recorded ticks (50 ms) even with the real camera",worst_jump))
check(max_angle>8 and max_angle<40,string.format("the chase camera's heading is up to %.1f degrees away from the kart's (drifts, the lag of the rig): that is why the camera gives the direction",max_angle))
check(max_kart_vs_camera>.05 and max_kart_vs_camera<.8,string.format("a kart-based pan would be off by up to %.2f against the camera-based one",max_kart_vs_camera))

print(string.format("AUDIO LISTENER REPLAY PASS: %d checks on %d real ticks and %d rival samples (camera heading up to %.1f deg off the kart; old pan mirrored on %d/%d samples; pan on the screen's side on %d/%d; largest raw pan step %.3f per 50 ms; a kart-based pan up to %.2f off)",checks,#listeners,#rivals,max_angle,disagree_old,old_counted,agree,counted,worst_jump,max_kart_vs_camera))
