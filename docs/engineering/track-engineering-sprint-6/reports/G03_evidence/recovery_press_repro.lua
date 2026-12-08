-- Reproduction (Sprint 6 G03): pressing RECOVER at the right moment on a shortcut. Pure Lua approximation, not an engine run.
-- From the repository root:  python3 -B tools/validation/run_lua.py <this file>
-- road = safe loop, fall = same too-slow attempt without pressing, press = recover pressed `at` metres past the mouth. Seconds until the next gate counts.
package.path='./?.lua;'..package.path
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local util=require 'game.core.math'
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local CASES={machine_reign={broken_bridge={{22,72},{14,72}}},frostfire_run={glacier_cut={{22,60}}},cathedral_of_ash={broken_gallery={{14,72}}},razorline_riot={catwalk_cut={{14,78}}}}
for _,id in ipairs{'razorline_riot','cathedral_of_ash','machine_reign','frostfire_run'} do
    local track=require('game.worlds.metal'..(id=='iron_chorus' and '' or '.'..id)..'.track')
    local env=harness.environment(track)
    local function road_from(n,count) local out={} for i=0,count do local p=track.points[(n+i-1)%#track.points+1];out[#out+1]={x=p.x,z=p.z,speed=p.speed} end return out end
    for _,route in ipairs(track.shortcuts) do
        local function trial(mode,press)
            local s=runtime.new(world,track,env)
            manager.start(s.race);manager.step(s.race,3.1)
            local k,d=s.karts[1],s.race.drivers[1]
            for i=2,#s.karts do s.race.drivers[i].finished=true;s.karts[i].x,s.karts[i].z=3000+i*20,3000 end
            d.next_gate,d.last_gate=route.entry_gate,route.entry_gate-1
            local p0,p1=route.points[1],route.points[2]
            local yaw=util.atan2(p1.x-p0.x,p1.z-p0.z)
            k.x,k.z,k.y,k.yaw=p0.x-math.sin(yaw)*36,p0.z-math.cos(yaw)*36,(p0.y or 0)+.28,yaw
            local V=SLOW or 22
            k.vx,k.vz,k.speed=math.sin(yaw)*V,math.cos(yaw)*V,V
            local start=track.checkpoints[route.entry_gate-1] and route.node-5
            local line
            if mode=='safe' then line=road_from(route.node-4,#track.points/3)
            else
                line={{x=k.x,z=k.z,speed=22}}
                for _,p in ipairs(route.points) do line[#line+1]={x=p.x,z=p.z,speed=p.speed or 22} end
                for _,p in ipairs(road_from(route.exit_node+1,40)) do line[#line+1]=p end
            end
            local along,pressed,t=0,false,0
            local air=false
            local recovered=0
            require('game.core.audio.events').on(s.bus,'recovery',function(e) if e.driver_id==1 and e.reason~='manual' then recovered=recovered+1 end end)
            local lx,lz=k.x,k.z
            for tick=1,60*60 do
                local best,seg,u0=math.huge,1,0
                for i=1,#line-1 do
                    local a,b=line[i],line[i+1];local dx,dz=b.x-a.x,b.z-a.z
                    local u=util.clamp(((k.x-a.x)*dx+(k.z-a.z)*dz)/math.max(dx*dx+dz*dz,1e-6),0,1)
                    local dd=(k.x-a.x-dx*u)^2+(k.z-a.z-dz*u)^2
                    if dd<best then best,seg,u0=dd,i,u end
                end
                local i,u,remaining=seg,u0,5+k.speed*.12
                local tx,tz
                while true do
                    local a,b=line[i],line[i+1];local len=math.max(math.sqrt((b.x-a.x)^2+(b.z-a.z)^2),1e-3)
                    if len*(1-u)>=remaining or i>=#line-1 then local f=math.min(1,u+remaining/len);tx,tz=a.x+(b.x-a.x)*f,a.z+(b.z-a.z)*f;break end
                    remaining=remaining-len*(1-u);i=i+1;u=0
                end
                local want=math.max(line[seg].speed or 22,14)
                if SLOW and mode=='route' and not pressed then want=SLOW end
                local steer=util.clamp(util.angle(util.atan2(tx-k.x,tz-k.z)-k.yaw)*2,-1,1)
                local before=d.passed
                runtime.step(s,{throttle=k.speed<want and 1 or 0,brake=k.speed>want+2 and .35 or 0,steer=steer,drift=false,jump=false},1/60,false)
                harness.clamp_walls(track,k,s)
                t=tick/60
                if d.passed>before then return t,pressed end
                along=along+math.sqrt((k.x-lx)^2+(k.z-lz)^2);lx,lz=k.x,k.z
                air=not k.grounded
                if recovered>0 and not pressed then pressed=true;AIR=false;local n=require('game.core.track.query').nearest(track,k.x,k.z,k.y);line=road_from(n,#track.points/3) end
                if press and not pressed and along>=36+press then
                    pressed=true
                    runtime.respawn(s,1,'manual');lx,lz=k.x,k.z
                    AIR=air
                    local n=require('game.core.track.query').nearest(track,k.x,k.z,k.y)
                    line=road_from(n,#track.points/3)
                end
            end
            return nil,pressed
        end
        for _,case in ipairs(CASES[id] and CASES[id][route.id] or {}) do
            local v,at=case[1],case[2]
            local safe=trial('safe')
            SLOW=v~=22 and v or nil
            local honest,press=trial('route'),trial('route',at)
            SLOW=nil
            print(string.format('%-16s %2d m/s: road %.2f s | %s %.2f s | press at %d m %.2f s',route.id,v,safe,v==22 and 'clean route' or 'fall',honest,at,press))
        end
    end
end
