-- Off-track watchdog: a lost racer is put back on the road with no checkpoint credit; legal driving is never touched.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local offtrack=require 'game.core.track.offtrack'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.track'
local harness=require 'tests.lap_harness'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local idle={throttle=0,brake=0,steer=0,drift=false,jump=false}
local function fresh()
    local s=runtime.new(world,track,harness.environment(track))
    manager.start(s.race); manager.step(s.race,3.1)
    local count=0
    events.on(s.bus,"recovery",function(d) if d.driver_id==1 then count=count+1 end end)
    return s,function() return count end
end
local function run(s,seconds,k,keep)
    for _=1,math.floor(seconds*60) do
        if keep then keep(k) end
        runtime.step(s,idle,1/60,false)
    end
end
local cfg=offtrack.config
-- Terrain in the infield: lost after the off-road time, once, back on the road, gate state untouched.
local s,recoveries=fresh(); local k=s.karts[1]; local d=s.race.drivers[1]
local p=track.points[60]
local ix=p.x+math.cos(p.yaw)*(p.width/2+track.shoulder+14); local iz=p.z-math.sin(p.yaw)*(p.width/2+track.shoulder+14)
k.x,k.z,k.y,k.vx,k.vz=ix,iz,.28,0,0
local gate,passed=d.next_gate,d.passed
run(s,cfg.outside-.3,k); check(recoveries()==0,'no reset before the outside-the-barrier time has passed')
run(s,.6,k); check(recoveries()==1,'beyond the barrier line the racer is reset after about a second')
check(d.next_gate==gate and d.passed==passed,'the reset grants no checkpoint credit and keeps the gate order')
check(query.surface(track,k.x,k.z,k.y)=='road','the racer is back on a road surface')
check(s.banner and s.banner.text=='BACK ON TRACK' and s.banner.time>0,'the human driver is told')
run(s,5,k); check(recoveries()==1,'no repeated resets once back on the road')
-- Shoulder: inside the barrier line the off-road time applies (longer, forgiving).
s,recoveries=fresh(); k=s.karts[1]
local sx=p.x+math.cos(p.yaw)*(p.width/2+1.5); local sz=p.z-math.sin(p.yaw)*(p.width/2+1.5)
local hold=function(kk) kk.x,kk.z,kk.y,kk.vx,kk.vz=sx,sz,.28,0,0 end
run(s,cfg.off_road-.5,k,hold); check(recoveries()==0,'a short trip onto the shoulder is not punished')
run(s,1.0,k,hold); check(recoveries()==1,'staying on the terrain too long resets the racer')
-- Coming back drains the timer: brief excursions never add up.
s,recoveries=fresh(); k=s.karts[1]
for _=1,6 do run(s,1.5,k,hold); k.x,k.z,k.y=p.x,p.z,.28; run(s,2.5,k) end
check(recoveries()==0,'repeated short excursions with recovery time on the road never reset')
-- Airborne time does not count, and a corridor deck is road.
s,recoveries=fresh(); k=s.karts[1]
run(s,cfg.off_road+2,k,function(kk) kk.x,kk.z,kk.y,kk.grounded,kk.vy=ix,iz,6,false,0 end); check(recoveries()==0,'airborne racers are never reset by the watchdog')
for _,r in ipairs(track.shortcuts) do
    s,recoveries=fresh(); k=s.karts[1]
    local mid=r.points[math.ceil(#r.points/2)]
    run(s,cfg.off_road+2,k,function(kk) kk.x,kk.z,kk.y,kk.vx,kk.vz=mid.x,mid.z,(mid.y or 0)+.28,0,0 end)
    check(recoveries()==0,r.id..': standing in a shortcut corridor is road, not off-track')
end
-- Overpass: a kart on the ground under the deck is on the lower road; one on the deck stays on the deck.
local cross=track.crossings and track.crossings[1]
if cross then
    local best,bu,bl=math.huge
    for u=cross.upper[1],cross.upper[2] do for l=cross.lower[1],cross.lower[2] do
        local a,b=track.points[u],track.points[l]; local dd=(a.x-b.x)^2+(a.z-b.z)^2
        if dd<best then best,bu,bl=dd,u,l end end end
    local up,low=track.points[bu],track.points[bl]
    s,recoveries=fresh(); k=s.karts[1]
    run(s,cfg.off_road+2,k,function(kk) kk.x,kk.z,kk.y,kk.vx,kk.vz=low.x,low.z,(low.y or 0)+.28,0,0 end)
    check(recoveries()==0,'under the overpass the lower road is road')
    s,recoveries=fresh(); k=s.karts[1]
    run(s,cfg.off_road+2,k,function(kk) kk.x,kk.z,kk.y,kk.vx,kk.vz=up.x,up.z,(up.y or 0)+.28,0,0 end)
    check(recoveries()==0,'on the overpass deck the deck is road')
end
-- Races at normal pace never trigger it (bots stay on the road): covered by tests/lap_budget.lua (recovery==0).
print('OFFTRACK PASS: '..checks..' watchdog assertions')
return checks
