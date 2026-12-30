-- Existing symmetric kart contact resolution; Bullet walls remain in kart/body.script.
local tuning=require "game.core.kart.tuning"
local controller=require "game.core.kart.controller"
local events=require "game.core.audio.events"
local M={}
-- Metres one contact moves a kart in one step at most. Karts that meet on the road overlap by less than 0.2 m a step; only a kart that comes down on
-- top of another one (their heights suddenly meet) overlaps it wholly, and used to throw it aside by up to 0.85 m in a single step. It now slides off within a few steps.
local PUSH=0.30
function M.step(session)
    for i=1,#session.karts-1 do
        for j=i+1,#session.karts do
            local a,b=session.karts[i],session.karts[j]
            local dx,dz=a.x-b.x,a.z-b.z
            local distance=math.sqrt(dx*dx+dz*dz)
            -- A racer that has taken the flag is out of the race: it rolls to a stop and never blocks or hits one that is still racing
            -- (a lapped driver behind the winners' stack could otherwise never reach the line).
            local drivers=session.race.drivers
            if distance<tuning.radius*2 and math.abs(a.y-b.y)<1.2 and not (drivers[i].finished or drivers[j].finished) then
                local nx,nz=1,0
                if distance>0.001 then nx,nz=dx/distance,dz/distance end
                local depth=tuning.radius*2-distance
                local closing=math.max(0,-(a.vx-b.vx)*nx-(a.vz-b.vz)*nz)
                local contact_id="kart:"..i..":"..j
                local wa,wb=session.profiles[i].weight,session.profiles[j].weight
                depth=math.min(depth,PUSH*(wa+wb)/math.max(wa,wb))          -- the lighter kart moves furthest; the weight ratio stays exact
                events.emit(session.bus,"significant_collision",{driver_id=i,other_id=j,kind="kart",contact_id=contact_id,impact_speed=closing,severity=math.max(0,-a.vx*nx-a.vz*nz)})
                events.emit(session.bus,"significant_collision",{driver_id=j,other_id=i,kind="kart",contact_id=contact_id,impact_speed=closing,severity=math.max(0,b.vx*nx+b.vz*nz)})
                controller.contact(a,nx,nz,depth*wb/(wa+wb),tuning)
                controller.contact(b,-nx,-nz,depth*wa/(wa+wb),tuning)
            end
        end
    end
end
return M
