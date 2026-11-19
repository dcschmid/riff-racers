-- Sprint 3 / AP-08: what happens to the wheel spray (wet road, snow) and what a trail behind a kart gets wrong, measured on real races without an engine (analytic harness, twelve AI karts).
--   1. Contact edges: a kart lands, takes off, starts or ends a drift, leaves the road: how the spray cloud changes in the frames around it. The vertex program of game/render/wx_spray.vp is
--      re-computed on the CPU for the rear pair (2 wheels x 40 puffs, fixed random numbers), once as the game does it (a puff exists with the spray of THIS moment: `now`) and once with the
--      spray of the moment the puff was emitted (`emit`: now - its age), the way the smoke has done it since AP-07. W = summed alpha of the puffs (the density of the cloud).
--   2. Position: where the straight back-extrapolation of the vertex program puts a puff (wheel - velocity x age, at the ground height under the kart NOW) against where the kart really
--      was (its position and ground height `age` seconds earlier), for karts that throw spray.
--   python3 tools/validation/run_lua.py tools/vfx_surface_census.lua [SECONDS] [WEATHER_STATE] [TRACK,TRACK]       (e.g. 100 heavy_rain razorline_riot; snow only on frostfire_run)
-- Read-only. The shader itself is not run; engine pictures are in docs/engineering/vfx-sprint-3/03-driving-effects.md.
local saved={}
for _,name in ipairs({"vmath","render","buffer","resource","go","hash"}) do saved[name]=_G[name] end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end}
local tier={rain=1,particles=1}
package.loaded["game.render.quality"]={current=function() return tier end}
local spray=require "game.render.weather_spray"
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local args=ARGS or {}
local SECONDS=tonumber(args[1]) or 100
local state_name=args[2] or "heavy_rain"
local wanted={};for name in tostring(args[3] or "razorline_riot"):gmatch("[^,]+") do wanted[#wanted+1]=name end
local DT=1/60
local snow=state_name:find("snow") and 1 or 0
local PUFFS={}
do
    local s=20261020
    local function rnd() s=(s*1103515245+12345)%2147483648 return s/2147483648 end
    for i=1,80 do local p={r1=rnd(),r2=rnd(),r3=rnd(),r4=rnd(),r5=rnd()};p.droplet=p.r4>=(.68-.08*snow) and 1 or 0
        p.life=(.50+.45*p.r2)*(1+.55*snow)*(p.droplet==1 and .8 or 1);PUFFS[i]=p end
end
local function smoothstep(a,b,x) local t=(x-a)/(b-a) t=t<0 and 0 or t>1 and 1 or t return t*t*(3-2*t) end
-- summed alpha of the cloud of one kart's rear pair and the farthest visible puff behind it; `power_at(age)` = the spray the puff gets
local function cloud(time,speed,power_at)
    local w,reach=0,0
    for i=1,80 do
        local p=PUFFS[i]
        local age=((time/p.life+p.r1)%1)*p.life
        local power=power_at(age)
        local exist=smoothstep(p.r3*.9,p.r3*.9+.14,power)
        if exist>=.01 then
            local k=math.min(1,age/p.life)
            local alpha=(1-k)*(.85+.1*snow)*smoothstep(0,.06,k)*exist
            w=w+alpha
            if exist>.5 and alpha>.02 then local d=age*speed*.7;if d>reach then reach=d end end
        end
    end
    return w,reach
end
local function q(a,f) table.sort(a) return a[math.max(1,math.min(#a,math.floor(#a*f+.5)))] or 0 end
local function mean(a) local s=0 for _,v in ipairs(a) do s=s+v end return #a>0 and s/#a or 0 end
local EVENTS={"landing","takeoff","drift start","drift end","leaves the road"}
local all={};for _,e in ipairs(EVENTS) do all[e]={now_dw={},emit_dw={},now_w1={},emit_w1={},now_reach={},emit_reach={},n=0} end
local err_h={[.5]={},[1]={}};local err_v={[.5]={},[1]={}}
for _,id in ipairs(wanted) do
    local item=catalog.track(id)
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local session=runtime.new(world,track,harness.environment(track),{difficulty="headliner",seed=731,weather={seed=1,race_seed=731,override={state=state_name}}})
    manager.start(session.race)
    local n=#session.karts
    local S={}
    for i=1,n do S[i]={p={},grounded={},drifting={},road={},x={},y={},z={},now={},emit={},reach_now={},reach_emit={},speed={}} end
    local ticks=0
    while session.race.phase~="finished" and session.race.elapsed<SECONDS and ticks<(SECONDS+30)*60 do
        runtime.step(session,nil,DT,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
        ticks=ticks+1
        local w=session.weather
        for i,k in ipairs(session.karts) do
            local s=S[i]
            local standing=session.puddle_state and session.puddle_state[i] and session.puddle_state[i].depth or 0
            local road=k.road_local or w
            local p=spray.power(k,road,standing)
            s.p[ticks]=p;s.grounded[ticks]=k.grounded and true or false;s.drifting[ticks]=k.drifting and true or false;s.road[ticks]=(k.surface=="road")
            s.x[ticks],s.y[ticks],s.z[ticks]=k.x,k.y-(k.ride or .28),k.z;s.speed[ticks]=k.speed
        end
    end
    local time=function(f) return f*DT end
    for i=1,n do
        local s=S[i]
        for f=1,ticks do
            local t=time(f)
            s.now[f],s.reach_now[f]=cloud(t,s.speed[f],function() return s.p[f] end)
            s.emit[f],s.reach_emit[f]=cloud(t,s.speed[f],function(age)
                local g=f-math.floor(age/DT+.5)
                return g>=1 and s.p[g] or 0
            end)
        end
        -- events
        for f=40,ticks-70 do
            local kind
            if s.grounded[f] and not s.grounded[f-1] then
                local air=0;local g=f-1 while g>1 and not s.grounded[g] do air=air+1;g=g-1 end
                if air>=9 then kind="landing" end
            elseif not s.grounded[f] and s.grounded[f-1] and s.p[f-1]>.3 then kind="takeoff"
            elseif s.drifting[f] and not s.drifting[f-1] and s.grounded[f] and s.p[f]>.2 then kind="drift start"
            elseif not s.drifting[f] and s.drifting[f-1] and s.grounded[f] and s.p[f-1]>.2 then kind="drift end"
            elseif not s.road[f] and s.road[f-1] and s.grounded[f] and s.p[f-1]>.3 then kind="leaves the road" end
            if kind then
                local e=all[kind];e.n=e.n+1
                local function dmax(a) local m=0 for g=f,f+30 do local d=math.abs(a[g]-a[g-1]) if d>m then m=d end end return m end
                table.insert(e.now_dw,dmax(s.now));table.insert(e.emit_dw,dmax(s.emit))
                local ref_now,ref_emit=math.max(s.now[f+60],.5),math.max(s.emit[f+60],.5)
                table.insert(e.now_w1,s.now[f+6]/ref_now);table.insert(e.emit_w1,s.emit[f+6]/ref_emit)
                table.insert(e.now_reach,s.reach_now[f+6]);table.insert(e.emit_reach,s.reach_emit[f+6])
            end
        end
        -- position errors for a kart that throws spray
        for f=100,ticks do
            if s.p[f]>.3 and s.grounded[f] and s.speed[f]>10 then
                for age,list in pairs(err_h) do
                    local g=f-math.floor(age/DT+.5)
                    -- the vertex program puts a puff at wheel - V_now x age + v0 x age, v0 = .35 V_now (inherit): .65 of speed x age straight back along the velocity of NOW, at the ground height of NOW.
                    -- A puff that was emitted `age` ago stands at P_then + .35 V_then x age (it keeps a third of the speed it had when it left), on the ground height of THEN.
                    local vx,vz=(s.x[f]-s.x[f-1])/DT,(s.z[f]-s.z[f-1])/DT
                    local ux,uz=(s.x[g]-s.x[g-1])/DT,(s.z[g]-s.z[g-1])/DT
                    local px,pz=s.x[f]-.65*vx*age,s.z[f]-.65*vz*age
                    local tx,tz=s.x[g]+.35*ux*age,s.z[g]+.35*uz*age
                    table.insert(list,math.sqrt((px-tx)^2+(pz-tz)^2))
                    table.insert(err_v[age],math.abs(s.y[f]-s.y[g]))
                end
            end
        end
    end
end
print(string.format("== %s on %s, %d s, twelve AI karts",state_name,table.concat(wanted,","),SECONDS))
print(string.format("%-16s %5s | %-22s | %-22s | %-24s","contact edge","n","max |dW| per frame, .5 s","W(+0.1)/W(+1.0)","reach at +0.1 s (m)"))
print(string.format("%-16s %5s | %-10s %-11s | %-10s %-11s | %-11s %-11s","","","now","emit","now","emit","now","emit"))
for _,name in ipairs(EVENTS) do
    local e=all[name]
    print(string.format("%-16s %5d | %-10.2f %-11.2f | %-10.2f %-11.2f | %-11.1f %-11.1f",name,e.n,mean(e.now_dw),mean(e.emit_dw),mean(e.now_w1),mean(e.emit_w1),mean(e.now_reach),mean(e.emit_reach)))
end
for _,age in ipairs({.5,1}) do
    print(string.format("position error of a puff of age %.1f s (spray thrown, speed > 10 m/s): horizontal p50 %.2f p90 %.2f max %.2f m | vertical (ground height now vs then) p50 %.2f p90 %.2f p99 %.2f max %.2f m | n=%d",
        age,q(err_h[age],.5),q(err_h[age],.9),q(err_h[age],1),q(err_v[age],.5),q(err_v[age],.9),q(err_v[age],.99),q(err_v[age],1),#err_h[age]))
end
for name,value in pairs(saved) do _G[name]=value end
