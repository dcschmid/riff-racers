-- FROSTFIRE RUN, LAVA VENT BYPASS (Sprint 6 F05-T06): the second way out of the lava loop. A walled corridor beside the lava kettle with two heat fields (grates with cue `heat`, on the route): each covers one half of
-- the lane, they glow half a cycle apart, and the other half is never hot. Its risk is reading: who drives round them gains, who drives through a hot one loses the speed, the wall and the boost. Pure Lua on the lap
-- harness's analytic ground; the real-engine confirmation is tools/validation/track_elements_engine.py.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local gimmicks=require 'game.core.track.gimmicks'
local util=require 'game.core.math'
local tuning=require 'game.core.kart.tuning'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.frostfire_run.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track); require('game.core.ai.special').prepare(track)
local points,marks=track.points,track.marks
local function route(id) for _,r in ipairs(track.shortcuts) do if r.id==id then return r end end end
local vents,leap=route('lava_vent_bypass'),route('hellfire_leap')
local Q=vents.points

-- 1. An own way: own id, own fork and merge inside the loop the leap jumps over, no gate on it or beside it, no part of it over the pit lane, no copy of the leap or of the ice cut
check(vents.kind=='corridor' and vents.name=='LAVA VENT BYPASS','the Lava Vent Bypass is a walled corridor with its own name')
check(leap.node<vents.node and vents.exit_node<leap.exit_node,'it leaves the road behind the fork of the Frostfire Leap and is back before the leap lands')
check(vents.entry_gate==leap.entry_gate,'both ways lie between the same two gates')
for _,g in ipairs(track.checkpoints) do check(not (vents.node<=g.node and g.node<=vents.exit_node),'no mandatory gate lies on the road it cuts off ('..g.id..')') end
local pit=track.pitlane
check(not (pit.entry_node<=vents.exit_node and pit.entry_node>=vents.node),'it has nothing to do with the pit lane')
for _,p in ipairs(Q) do check(math.abs(p.y-points[vents.node].y)<.01 and not p.air,'it stays on the level of the rift: no jump, no climb') end
check(vents.ice==nil,'no ice: that is the risk of the Glacier Cut')
local run={0}
for i=2,#Q do run[i]=run[i-1]+math.sqrt((Q[i].x-Q[i-1].x)^2+(Q[i].z-Q[i-1].z)^2) end
local LEN,main=run[#Q],0
for n=vents.node,vents.exit_node-1 do main=main+points[n].length end
check(LEN<main*.9 and LEN>main*.5,string.format('it is a real but not absurd shortcut (%.0f vs %.0f m)',LEN,main))
check(vents.width==8,'the lane is 8 m wide: a field and the free half beside it')
check(vents.wall_penalty and vents.wall_penalty.min_severity>=2.5 and vents.wall_penalty.speed_factor<.5,'the wall takes the route and more than half of the speed')
check(vents.ai_info and vents.ai_info.gain>=.6 and vents.ai_info.gain<=1.2,'the AI weighs it by what a clean run was measured to gain, about a second')
local function where(x,z)
    local best,s,l=math.huge,0,0
    for i=1,#Q-1 do
        local a,b=Q[i],Q[i+1]
        local dx,dz=b.x-a.x,b.z-a.z
        local n=math.sqrt(dx*dx+dz*dz)
        local u=util.clamp(((x-a.x)*dx+(z-a.z)*dz)/(n*n),0,1)
        local d=(x-a.x-dx*u)^2+(z-a.z-dz*u)^2
        if d<best then best,s,l=d,run[i]+n*u,((x-a.x)*dz-(z-a.z)*dx)/n end
    end
    return s,l
end

-- 2. The two fields: one on each side, never both hot, 3 m and more beside each of them that never are, a warning a driver can still act on
local heat={}
for _,h in ipairs(track.timed_hazards) do if h.route==vents.id then heat[#heat+1]=h end end
check(#heat==2 and heat[1].side==1 and heat[2].side==-1,'two heat fields, the first on the left half, the second on the right half')
for _,h in ipairs(heat) do
    check(h.kind=='grate' and h.cue=='heat' and h.penalty==nil and h.push==nil and h.carry==nil,h.id..' is the shared grate surface with the heat cue: nothing hits, pushes or carries the kart')
    check(h.grip>=.5 and h.traction>=.25 and h.lat>=3.5 and h.speed>=.5,h.id..' leaves the kart drivable')
    check(vents.width-h.width>=3.5,h.id..' leaves '..string.format('%.1f',vents.width-h.width)..' m of the lane free')
    check(math.abs(h.period/(60/140)-10)<.01,h.id..' cycles on ten beats of the 140 BPM')
    check(h.telegraph>=1.0,h.id..' warns for a second and more')
    local s,l=where(h.x,h.z)
    check(l*h.side>0 and math.abs(math.abs(l)-(vents.width-h.width)/2)<.35,h.id..' lies against its wall')
    -- what counts is the kart: on the free half (2 m beside the middle) it never burns, on the hot half it does, and only while the field is live
    local yaw=h.yaw
    for _,case in ipairs({{-h.side*1.9,false},{h.side*1.9,true}}) do
        local mid={x=h.x-math.cos(yaw)*l,z=h.z+math.sin(yaw)*l}
        local k={x=mid.x+math.cos(yaw)*case[1],z=mid.z-math.sin(yaw)*case[1],y=h.y+.28,grounded=true}
        local hot=0
        for t=0,h.period,.05 do if gimmicks.on_grate(track,h,k,t) then hot=hot+1 end end
        check((hot>0)==case[2],h.id..(case[2] and ' burns on its own half' or ' never burns on the free half'))
        if case[2] then
            check(hot*.05>=.6 and hot*.05<=2.2,h.id..' is hot for '..string.format('%.1f',hot*.05)..' s of a cycle')
            k.y=h.y+2.4; k.grounded=false
            local flying=0
            for t=0,h.period,.05 do if gimmicks.on_grate(track,h,k,t) then flying=flying+1 end end
            check(flying==0,h.id..' does not reach a kart in the air')
        end
    end
end
local both=0
for t=0,60,.02 do if gimmicks.extent(heat[1],t)>0 and gimmicks.extent(heat[2],t)>0 then both=both+1 end end
check(both==0,'the two fields are never hot at the same time')
do
    local a,b=where(heat[1].x,heat[1].z),where(heat[2].x,heat[2].z)
    check(b-a-heat[1].length>=10,'there are '..string.format('%.0f',b-a-heat[1].length)..' m to change over from one free half to the other')
    check(a-heat[1].length/2>=18,'the first field begins '..string.format('%.0f',a-heat[1].length/2)..' m behind the fork')
end
-- on the road beside it nobody meets the heat
for n=vents.node-2,vents.exit_node+2 do
    for _,l in ipairs({-9,-6,0,6,9}) do
        local p=points[n]
        local k={x=p.x+math.cos(p.yaw)*l,z=p.z-math.sin(p.yaw)*l,y=p.y+.28,grounded=true}
        for _,h in ipairs(heat) do
            local hot=false
            for t=0,h.period,.2 do hot=hot or gimmicks.on_grate(track,h,k,t) end
            check(not hot,h.id..' never reaches the road (node '..n..', '..l..' m)')
        end
    end
end

-- 3. The hardware shows it: one causeway, one kettle, a plate and glowing slots under each field, and a signal flame per field on the portal at the mouth, on the side of its field
local shown={}
for _,l in ipairs(track.landmarks) do local n=l.asset:match('([^/]+)%.glb$'); shown[n]=(shown[n] or 0)+1 end
check(shown['ff-vent-causeway']==1 and shown['ff-lava-kettle']==1 and shown['ff-vent-heat']==2,'the causeway, the kettle and two heat plates stand')
local life=require 'game.worlds.metal.frostfire_run.life'
local lamps={}
for _,h in ipairs(heat) do
    local glow
    for _,e in ipairs(life) do
        local a=e.environment_animation
        if a and a.hazard==h.id then
            check(a.type=='timed' and a.lamp and a.glow and a.fixed,e.id..' glows with the clock of its field')
            if e.id:find('_glow',1,true) then glow=e else lamps[h.id]=e end
        end
    end
    check(glow and math.sqrt((glow.position[1]-h.x)^2+(glow.position[3]-h.z)^2)<.35,h.id..': the slots glow on the field itself')
    check(lamps[h.id]~=nil,h.id..' has its signal flame')
end
do
    local a,b=Q[1],Q[2]
    local yaw=util.atan2(b.x-a.x,b.z-a.z)
    local function left(e) return (e.position[1]-a.x)*math.cos(yaw)-(e.position[3]-a.z)*math.sin(yaw) end
    check(left(lamps.vent_heat_1)-left(lamps.vent_heat_2)>5,'seen from the fork the left flame belongs to the left field and the right one to the right field')
    check(lamps.vent_heat_1.position[2]>vents.points[1].y+4.5,'the signal hangs over the karts')
end

-- 4. Driven: `phase` cold / hot = both fields the whole time; `round`: on the free half beside each field
local env=harness.environment(track)
local FROM,TO=139,196
local function road(n,l) local p=points[n]; return {x=p.x+math.cos(p.yaw)*l,z=p.z-math.sin(p.yaw)*l} end
local function trial(o)
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local k,d=s.karts[1],s.race.drivers[1]
    for i=2,#s.karts do s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end
    d.next_gate,d.last_gate=vents.entry_gate,vents.entry_gate-1
    local line={}
    if o.road then for n=FROM,TO+6 do line[#line+1]=road(n,n>=147 and n<=150 and -2 or 0) end
    else
        for n=FROM,vents.node-1 do line[#line+1]=road(n,-6.5*math.min(1,(n-FROM)/5)) end
        local i=1
        for s0=0,LEN,2.5 do
            while i<#Q-1 and run[i+1]<s0 do i=i+1 end
            local a,b=Q[i],Q[i+1]
            local u,yaw,l=(s0-run[i])/(run[i+1]-run[i]),util.atan2(b.x-a.x,b.z-a.z),0
            if o.round then for _,h in ipairs(heat) do local at=where(h.x,h.z); if s0>=at-13.5 and s0<=at+5.5 then l=-h.side*2.3 end end end
            line[#line+1]={x=a.x+(b.x-a.x)*u+math.cos(yaw)*l,z=a.z+(b.z-a.z)*u-math.sin(yaw)*l}
        end
        for n=vents.exit_node+1,TO+6 do line[#line+1]=road(n,-6*math.max(0,1-(n-vents.exit_node)/16)) end
    end
    k.x,k.z,k.y=line[1].x,line[1].z,6.28; k.yaw=util.atan2(line[2].x-line[1].x,line[2].z-line[1].z)
    k.vx,k.vz,k.speed=math.sin(k.yaw)*o.v,math.cos(k.yaw)*o.v,o.v
    for _,h in ipairs(heat) do h.solid=o.phase=='cold' and 2 or o.phase=='hot' and -1 or nil end
    local r={enter=0,complete=0,failed=0,recovery=0,hot=0,passed=d.passed}
    for name,key in pairs({special_route_enter='enter',special_route_complete='complete',special_route_failed='failed',recovery='recovery',grate_enter='hot'}) do
        events.on(s.bus,name,function(data) if data.driver_id==1 then r[key]=r[key]+1 end end)
    end
    for tick=1,60*26 do
        local best,seg,u0=math.huge,1,0
        for i=1,#line-1 do
            local a,b=line[i],line[i+1]
            local dx,dz=b.x-a.x,b.z-a.z
            local u=util.clamp(((k.x-a.x)*dx+(k.z-a.z)*dz)/(dx*dx+dz*dz),0,1)
            local q=(k.x-a.x-dx*u)^2+(k.z-a.z-dz*u)^2
            if q<best then best,seg,u0=q,i,u end
        end
        local i,u,rem=seg,u0,5+k.speed*.14
        local tx,tz
        while true do
            local a,b=line[i],line[i+1]
            local len=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)
            if len*(1-u)>=rem or i>=#line-1 then local f=math.min(1,u+rem/len); tx,tz=a.x+(b.x-a.x)*f,a.z+(b.z-a.z)*f; break end
            rem=rem-len*(1-u); i=i+1; u=0
        end
        local s0,l0=where(k.x,k.z)
        local cap=(not o.road and s0>=LEN-1) and 99 or o.v
        runtime.step(s,{throttle=k.speed<cap and 1 or 0,brake=k.speed>cap+2 and .35 or 0,steer=util.clamp(util.angle(util.atan2(tx-k.x,tz-k.z)-k.yaw)*2,-1,1),drift=false,jump=false},1/60,false)
        harness.clamp_walls(track,k,s)
        if not o.road and s0>18 and s0<LEN-14 and math.abs(l0)<9 then harness.clamp_corridor(setmetatable({routes={{active=setmetatable({exit_width=false},{__index=vents})}}},{__index=s}),k) end          -- the walls stand there for every kart
        local q=points[TO]
        if (k.x-q.x)^2+(k.z-q.z)^2<12^2 then r.time=tick/60; break end
    end
    for _,h in ipairs(heat) do h.solid=nil end
    r.gates=d.passed-r.passed
    return r
end
local base=99
for _,v in ipairs({20,22,24,28}) do base=math.min(base,trial{road=true,v=v}.time or 99) end
check(base<20,'the road beside it is driven ('..string.format('%.2f',base)..' s)')
local function gain(r) return base-(r.time or 99) end
for _,v in ipairs({20,22,25}) do
    local r=trial{v=v,phase='hot',round=true}
    check(r.enter==1 and r.complete==1 and r.failed==0 and r.recovery==0 and r.hot<=(v>20 and 1 or 0),v..' m/s round two hot fields: entered and completed once, a fast kart brushes the edge of a field at most (complete '..r.complete..', failed '..r.failed..', hot '..r.hot..')')
    check(gain(r)>.2,v..' m/s round two hot fields gains '..string.format('%.2f',gain(r))..' s')
    check(r.gates==trial{road=true,v=22}.gates,'it grants no gate the road does not')
end
do
    local cold=trial{v=22,phase='cold'}
    check(cold.complete==1 and gain(cold)>.6 and gain(cold)<2,'22 m/s over cold fields gains '..string.format('%.2f',gain(cold))..' s')
    check(gain(trial{v=18,phase='cold'})<.3,'rolling through at 18 m/s is no free bonus')
    local lost=0
    for _,v in ipairs({20,22,25}) do
        local r=trial{v=v,phase='hot'}
        check(r.hot>=1 and r.recovery==0,v..' m/s straight through hot fields: burnt, but never off the track')
        check(gain(r)<gain(trial{v=v,phase='hot',round=true})-.4,v..' m/s straight through costs at least 0.4 s against driving round them ('..string.format('%.2f',gain(r))..' s)')
        if r.failed>0 then lost=lost+1 end
    end
    check(lost>=1,'a fast kart that ignores the glow loses the route as well')
end

-- 5. The AI reads the fields as obstacles of its lane, hot or cold: it plans past each of them on the free half
do
    local special=require 'game.core.ai.special'
    local t=runtime.new(world,track,env).track
    special.prepare(t)
    local r
    for _,q in ipairs(t.shortcuts) do if q.id==vents.id then r=q end end
    check(r.ai_obstacles and #r.ai_obstacles==2,'the AI knows both fields ('..tostring(r.ai_obstacles and #r.ai_obstacles)..')')
    for i,o in ipairs(r.ai_obstacles) do
        local h=heat[i]
        check(o.offset*h.side<0,h.id..': the AI passes on the free half')
        check(math.abs(o.offset)+tuning.radius<=r.width/2+.05,h.id..': and stays off the wall')
    end
end

-- 6. The race AI in traffic: a short run of the field through the rift, six seeds, each a sixth of the heat cycle later (with one moment of arrival for the whole field the count says more about that moment than about the driving). Whoever takes the bypass comes through, and nobody is put back
do
    local entered,complete,failed,burnt,recovery=0,0,0,0,0
    for seed=1,6 do
        local s=runtime.new(world,track,env,{difficulty='headliner',seed=700+seed*17})
        manager.start(s.race); manager.step(s.race,3.1)
        s.clock.time=s.clock.time+(seed-1)/6*heat[1].period
        local touched={}
        for i,k in ipairs(s.karts) do
            local n=leap.node-2-math.floor((i-1)*1.2)          -- before the start of the leap, so that every kart still has the choice between both routes
            local l=(i%2==0 and 1 or -1)*(1.5+((seed+i)%3)*1.2)
            local q,yaw=road(n,l),points[n].yaw
            k.x,k.z,k.y,k.yaw=q.x,q.z,points[n].y+.28,yaw
            k.vx,k.vz,k.speed=math.sin(yaw)*20,math.cos(yaw)*20,20
            local d=s.race.drivers[i]
            d.next_gate,d.last_gate,d.passed,d.node=vents.entry_gate-1,vents.entry_gate-2,vents.entry_gate-3,n
        end
        events.on(s.bus,'special_route_enter',function(q) if q.route_id==vents.id then entered=entered+1 end end)
        events.on(s.bus,'special_route_complete',function(q) if q.route_id==vents.id then complete=complete+1 end end)
        events.on(s.bus,'special_route_failed',function(q) if q.route_id==vents.id then failed=failed+1 end end)
        events.on(s.bus,'grate_enter',function(q) if q.hazard_id:find('vent_heat',1,true) and not touched[q.driver_id] then touched[q.driver_id]=true; burnt=burnt+1 end end)
        events.on(s.bus,'recovery',function() recovery=recovery+1 end)
        for _=1,60*16 do
            runtime.step(s,nil,1/60,true)
            for i,k in ipairs(s.karts) do harness.clamp_walls(track,k,s,i); harness.clamp_corridor(s,k,i) end
        end
    end
    check(entered>=4,'the AI takes the Lava Vent Bypass ('..entered..' of 72 karts)')
    check(complete>=entered-1 and failed<=1,'and comes through (complete '..complete..', failed '..failed..')')
    check(burnt<=math.ceil(entered/2),'it drives round the hot fields, in traffic too ('..burnt..' of '..entered..' karts touched one)')
    check(recovery==0,'nobody has to be put back')
end
print('Frostfire vents checks: '..checks..' PASS')
