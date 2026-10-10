-- Main-road elevation: spawn/surface height, analytic ground following, fall recovery, route ramps.
-- Uses synthetic stadium loops (tests/fixtures.lua), so it covers the engine rules, not one circuit.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local fixtures=require 'tests.fixtures'
local harness=require 'tests.lap_harness'
local query=require 'game.core.track.query'
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local world=require 'game.worlds.metal.world'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local function bots()
    local c={}; for k,v in pairs(world.ai) do c[k]=v end
    local p={speed=1.2}; c.personalities={p,p,p,p,p}; return c
end

-- Flat tracks are unchanged: no height key, spawn at 0.28, terrain below a flat road still reads "road".
local flat=fixtures.loop{}; query.prepare(flat)
check(not flat.elevated and flat.points[1].y==nil,'flat tracks never write y')
check(query.spawn(flat,10,0).y==.28,'flat spawn height is the legacy 0.28')
check(query.surface(flat,flat.points[10].x,flat.points[10].z,-5)=="road",'flat surface ignores height')

local track,n=fixtures.loop{rise=9}; query.prepare(track)
check(track.elevated,'a node with y marks the track elevated')
local top=math.floor(n*.4)
local p=track.points[top]
check(p.y>8.5,'fixture climbs')
check(math.abs(query.spawn(track,top,0).y-(p.y+.28))<1e-9,'spawn and respawn follow the road height')
check(query.surface(track,p.x,p.z,p.y+.28)=="road",'a kart on the deck is on the road')
check(query.surface(track,p.x,p.z,p.y-5)=="offroad",'a kart on the terrain under the deck is offroad')
check(math.abs(query.height(track,top,.5)-(p.y+track.points[top+1].y)/2)<1e-9,'height interpolates along a segment')

-- A bot laps the elevated loop on analytic ground: no recoveries, and the kart rides the surface.
local off,samples=0,0
local r=harness.run{world=world,track=track,ai=bots(),laps=2,max_time=200,on_tick=function(session,k)
    if k.grounded and session.race.phase=="racing" then
        local node,along=query.nearest(track,k.x,k.z)
        samples=samples+1
        if math.abs(k.y-(query.height(track,node,along)+.28))>.6 then off=off+1 end
    end
end}
check(r.finished and r.events.recovery==0,'bot finishes an elevated lap with no recovery')
check(samples>1000 and off<=samples*.01,'kart rides the sloped surface ('..off..'/'..samples..' off)')

-- Falling off an elevated run: grounded on the terrain far below the road recovers after a short grace.
local s=runtime.new(world,track,fixtures.flat(0))
manager.start(s.race); manager.step(s.race,3.1)
local k=s.karts[1]; k.x,k.z,k.y=p.x,p.z,.28
local gate=s.race.drivers[1].next_gate
local recovered=0
events.on(s.bus,"recovery",function(d) if d.driver_id==1 then recovered=recovered+1 end end)
local idle={throttle=0,brake=0,steer=0,drift=false,jump=false}
for _=1,60 do runtime.step(s,idle,1/60,false) end
check(recovered==0,'a short fall does not recover immediately')
for _=1,60 do runtime.step(s,idle,1/60,false) end
check(recovered>=1 and s.race.drivers[1].next_gate==gate,'terrain under the deck recovers without checkpoint credit')
check(s.karts[1].y>1,'recovery puts the kart back on the elevated road')

-- A validated shortcut can legitimately run below the nearest main-road deck.
local lower=fixtures.loop{rise=9};query.prepare(lower)
local lp=lower.points[top]
lower.shortcuts={{id='lower',node=top,exit_node=top+3,width=6,entry_gate=1,timeout=8,
    points={{x=lp.x-15,z=lp.z,y=2,speed=20},{x=lp.x+15,z=lp.z,y=2,speed=20}}}}
s=runtime.new(world,lower,fixtures.flat(2));manager.start(s.race);manager.step(s.race,3.1)
local route=s.track.shortcuts[1];route.entry_gate=s.race.drivers[1].next_gate
s.routes[1].active,s.routes[1].next,s.routes[1].time=route,2,0
k=s.karts[1];k.x,k.z,k.y=lp.x,lp.z,2.28
recovered=0;events.on(s.bus,'recovery',function(d) if d.driver_id==1 then recovered=recovered+1 end end)
for _=1,120 do runtime.step(s,idle,1/60,false) end
check(recovered==0 and s.routes[1].active==route,'a lower validated deck never triggers the elevated-road fall watchdog')
local routes=require 'game.core.track.routes'
k.y=0
check(not routes.grounded_on_deck(k,s.routes[1]),'terrain underneath the lower deck is not protected')
k.y=2.28;route.points[1].air=true
check(not routes.grounded_on_deck(k,s.routes[1]),'ground contact during an air leg is not protected')

-- Ramps can sit on a route deck: the frame comes from the route points and carries their height.
local routed=fixtures.loop{rise=9,shortcuts={{id="hi",name="HIGH",node=5,exit_node=12,width=6,kind="bridge",entry_gate=1,timeout=8,
    points={{x=0,z=24,y=0,speed=20},{x=2,z=40,y=3,speed=20},{x=4,z=60,y=3,speed=20},{x=0,z=72,y=0,speed=20}}}},
    ramps={{id="hi_ramp",route="hi",point=1,offset=0,length=8,width=5,height=1.2,impulse=6}}}
query.prepare(routed)
local f=routed.ramps[1].frame
check(f.x==2 and f.z==40 and f.y==3 and math.abs(f.yaw-math.atan2(2,20))<1e-9,'route ramps derive their frame from route points')
local legacy=fixtures.loop{ramps={{id="r",node=8,offset=0,length=8,width=6,height=1,impulse=6}}}; query.prepare(legacy)
check(legacy.ramps[1].frame.y==0 and legacy.ramps[1].frame.x==legacy.points[8].x,'node ramps keep the node frame')
print(string.format('ELEVATION PASS: %d spawn, surface, slope-following, fall-recovery and route-ramp assertions',checks))
return checks
