-- FROSTFIRE RUN, ICEFALL SIGNALS (Sprint 6 F05-T11, hazard H3, the secondary mechanic of the track): three jaws of ice over the inside of the left bend after the frozen lake (grates with cue `icefall`). The ice falls into a marked zone
-- after a warning of four beats and lies there for a second; it is brittle: the first kart that drives into it smashes it, loses speed once and drives on, and the zone is free for everybody behind it. The first jaw stands over the
-- shoulder only, so the signals can be learned with the whole road free. This file proves those rules on the race clock; the real-engine runs are in the task report.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local gimmicks=require 'game.core.track.gimmicks'
local zones=require 'game.core.track.zones'
local navigation=require 'game.core.ai.navigation'
local tuning=require 'game.core.kart.tuning'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.frostfire_run.track'
local life=require 'game.worlds.metal.frostfire_run.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local points=track.points
local BEAT=60/require('game.worlds.metal.frostfire_run.overlay').music.bpm
local falls={}
for _,h in ipairs(track.timed_hazards) do if h.cue=='icefall' then falls[#falls+1]=h end end
local V,A,B=falls[1],falls[2],falls[3]
local P=A.period
local function wall(h) local p=points[h.node]; return (p.width or track.width)/2+(p.shoulder or track.shoulder)-.25 end
local function road(h) local p=points[h.node]; return (p.width or track.width)/2 end
local MARGIN=tuning.radius*.5          -- how far the middle of a kart may lie outside a zone and still be in it (gimmicks.on_floor)

-- 1. The data: a practice zone and two real ones, on the inside of one bend, all with one behaviour
check(#falls==3 and V.id=='ice_fall_v' and A.id=='ice_fall_1' and B.id=='ice_fall_2','three jaws of ice, the practice jaw first')
for _,h in ipairs(falls) do
    check(h.kind=='grate' and h.brittle==true and not h.route and not h.push and not h.carry and not h.grip and not h.traction and not h.speed and not h.lat,h.id..': it hits, it does not hold, push or make the road slippery')
    check(h.penalty>=.3 and h.penalty<=.8,h.id..' costs speed once and never stops a kart')
    check(h.side==1,h.id..' stands on the inside of the left bend')
    check(h.period==P and h.telegraph==A.telegraph and h.telegraph>=4*BEAT-.01 and h.length==A.length,h.id..' runs the common cycle with four beats of warning')
end
check(V.verge and not A.verge and not B.verge,'only the first zone is a practice zone')
check(wall(V)-V.reach-MARGIN>=road(V)-.001,'a kart whose middle is on the road is never in the practice zone')
for _,h in ipairs({A,B}) do check(2*road(h)-(h.reach-(wall(h)-road(h)))>=11,h.id..' leaves 11 m of road free all the time') end
local at={0,0,0}
for i=2,3 do at[i]=at[i-1]; for n=falls[i-1].node,falls[i].node-1 do at[i]=at[i]+points[n].length end end
check(at[2]>=15 and at[2]<=30 and at[3]-at[2]>=20,'the practice zone lies 15 to 30 m before the first real one, the two real ones 20 m apart')

-- 2. The clock: rest, warning, fall, ice on the road, gone; nothing is live without its warning
for _,h in ipairs(falls) do
    local order,live={},0
    for i=0,math.floor(P/.01) do
        local t=h.offset+i*.01; local stage=gimmicks.stage(h,t)
        if order[#order]~=stage then order[#order+1]=stage end
        if gimmicks.extent(h,t)>0 then live=live+.01; check(stage~='idle' and stage~='telegraph',h.id..' is live only after its warning') end
    end
    check(table.concat(order,' '):find('idle telegraph strike extended retract',1,true)==1,h.id..' runs through its stages')
    check(live>=1 and live<=1.6 and P-live-h.telegraph>=1.2,string.format('%s lies on the road for %.2f s and rests',h.id,live))
end

-- 3. The learning phase and the fair chain: whoever the first real icefall could catch has seen the practice ice fall before it, and nobody who holds the inside line meets both real ones
local half=A.length/2+MARGIN
local function meets(h,first,last) for t=first,last,.01 do if gimmicks.extent(h,t)>0 then return t end end end
local caught=0
for _,v in ipairs({16,20,24,28,32,36,40}) do for i=0,199 do
    local T=20*P+P*i/200          -- the middle of the kart passes the practice zone
    local hit=meets(A,T+(at[2]-half)/v,T+(at[2]+half)/v)
    if hit then
        caught=caught+1
        local landed; for t=hit,hit-P,-.01 do if gimmicks.extent(V,t)>0 and gimmicks.extent(V,t-.01)==0 then landed=t; break end end
        check(landed and hit-landed>=1.2 and hit-landed<=3.2,string.format('the practice ice fell %.2f s before the ice that hits (v %d)',hit-(landed or 0),v))
        check(not meets(B,T+(at[3]-half)/v,T+(at[3]+half)/v),string.format('never both on the inside line (v %d, phase %.3f)',v,i/200))
        -- slowed by the hit: penalty, then the acceleration of a kart (measured 9 m/s^2 on the dry road; 6 for snow) back toward its speed
        for _,accel in ipairs({6,9}) do
            local t,s,speed,live=hit,at[2]-half,v*A.penalty,false
            while s<at[3]+half do t=t+.01; speed=math.min(v,speed+accel*.01); s=s+speed*.01; if s>at[3]-half and gimmicks.extent(B,t)>0 then live=true end end
            check(not live,string.format('a kart that smashed the first ice at %d m/s never drives into the second (phase %.3f)',v,i/200))
        end
    end
end end
check(caught>100,'the check met real hits ('..caught..')')

-- 4. The mechanic in the real session: the first kart smashes it, once; the zone is free for the next one and closed again in the next cycle
local env=harness.environment(track)
local s=runtime.new(world,track,env)
manager.start(s.race); manager.step(s.race,3.1)
local got={}
for _,name in ipairs({'hazard_hit','hazard_break','grate_enter'}) do events.on(s.bus,name,function(d) got[#got+1]={name=name,d=d} end) end
local function count(name) local n=0; for _,e in ipairs(got) do if e.name==name then n=n+1 end end return n end
local function put(id,h,lateral,speed,air)
    local k,p=s.karts[id],points[h.node]
    k.x,k.z=p.x+math.cos(p.yaw)*lateral,p.z-math.sin(p.yaw)*lateral; k.y=p.y+(air and 3 or .28); k.grounded=not air; k.yaw=p.yaw
    k.vx,k.vz,k.speed=math.sin(p.yaw)*speed,math.cos(p.yaw)*speed,speed
    return k
end
local function live_at(h) return h.offset+3*P-h.retract-.5 end          -- the ice lies on the road
local function pace(k) return math.sqrt(k.vx^2+k.vz^2) end
local inside=wall(A)-3
s.clock.time=live_at(A)
local k=put(1,A,inside,30); local x,z=k.x,k.z
gimmicks.collide(s,1)
check(math.abs(pace(k)-30*A.penalty)<1e-6 and math.abs(k.speed-pace(k))<1e-6,'the first kart loses its share of the speed ('..pace(k)..')')
check(k.x==x and k.z==z and math.abs(k.vx/math.sin(points[A.node].yaw)-pace(k))<1e-6,'it is not pushed, not turned and not stopped')
check(count('hazard_hit')==1 and count('hazard_break')==1 and got[2].d.hazard_id==A.id and got[2].d.speed==30,'one hit, one break')
for _=1,30 do s.clock.time=s.clock.time+1/60; gimmicks.collide(s,1) end
check(math.abs(pace(k)-30*A.penalty)<1e-6 and count('hazard_hit')==1,'it pays once, however long it stays')
local second=put(2,A,inside,30); gimmicks.collide(s,2)
check(pace(second)>29.99 and count('hazard_hit')==1,'the zone is free for the kart behind it')
check(gimmicks.broken(s,A,s.clock.time)>.4 and not gimmicks.broken(s,B,s.clock.time) and not gimmicks.broken(s,V,s.clock.time),'only this ice is broken')
s.clock.time=s.clock.time+P
check(not gimmicks.broken(s,A,s.clock.time),'a new mass of ice hangs there in the next cycle')
put(1,A,inside,30); s.clock.time=live_at(A)+P; gimmicks.collide(s,2)
put(2,A,inside,30); s.hazard_hits[2]={}; gimmicks.collide(s,2)
check(count('hazard_hit')==2,'and it hits again')
-- two karts in one tick: one of them pays, the other drives through the pieces
s.clock.time=live_at(B); put(1,B,wall(B)-3,30); put(2,B,wall(B)-5,30); gimmicks.collide(s,1); gimmicks.collide(s,2)
check(count('hazard_hit')==3 and pace(s.karts[2])>29.99,'two karts at once: one hit')
-- where it is harmless: on the free road, in the air, before it falls, on the road beside the practice zone
local before=count('hazard_hit')
s.hazard_breaks={}
for _,h in ipairs(falls) do
    s.clock.time=live_at(h); s.hazard_hits[1]={}
    put(1,h,wall(h)-h.reach-MARGIN-.05,30); gimmicks.collide(s,1)
    put(1,h,-3,30); gimmicks.collide(s,1)
    put(1,h,wall(h)-1.5,30,true); gimmicks.collide(s,1)
    for i=0,19 do s.clock.time=h.offset+4*P+(P-h.strike-h.extended-h.retract)*i/20; put(1,h,wall(h)-1.5,30); gimmicks.collide(s,1) end
end
check(count('hazard_hit')==before,'no hit on the free road, in the air, in the rest or in the warning')
s.clock.time=live_at(V); s.hazard_hits[1]={}; put(1,V,road(V)-.05,30); gimmicks.collide(s,1)
check(count('hazard_hit')==before,'the whole road is free at the practice zone')
put(1,V,wall(V)-1.6,30); gimmicks.collide(s,1)
check(count('hazard_hit')==before+1,'whoever leaves the road there meets the same rule')
-- it is no surface: the grip pipeline leaves it alone
s.hazard_breaks={}; s.clock.time=live_at(A); k=put(1,A,inside,30); k.grip_scale,k.traction_scale,k.speed_scale=1,1,1
zones.grates(s,1,1/60)
check(k.grip_scale==1 and k.traction_scale==1 and k.speed_scale==1 and count('grate_enter')==0,'the ice takes no grip')

-- a replay builds a scene of its own: it knows the same breaks, so the smashed ice goes to pieces there as well
s.clock.time=live_at(A)+5*P; s.hazard_hits[1]={}; put(1,A,inside,30); gimmicks.collide(s,1)
local scene=require('game.core.rewind.playback').new(s,{{}}).scene
check(gimmicks.broken(scene,A,s.clock.time+.1) and not gimmicks.broken(scene,A,s.clock.time-.1) and not gimmicks.broken(scene,B,s.clock.time),'the replay shows the break at its moment, not before')

-- 5. The AI goes round the two real zones and pays no attention to the practice zone
local function lane(h,time) return navigation.hazard_lane(track,h.node-4,3.1,28,time) end
local function arrival(h) return live_at(h)-4*4.8/28 end
local seen=false
for i=0,99 do local t=20*P+P*i/100; if navigation.hazard_lane(track,A.node-3,3.1,28,t)<0 then seen=true end end
check(seen,'an AI kart that would meet the ice changes to the free side')
local keep=track.timed_hazards; track.timed_hazards={V}
for i=0,99 do check(navigation.hazard_lane(track,V.node-3,3.1,28,20*P+P*i/100)==3.1,'nobody swerves for ice that falls beside the road') end
track.timed_hazards=keep

-- 6. What a driver sees: every zone has its ring, its mass of ice, its crack that grows a quarter a beat, and its beacon, all on the clock of their own hazard
for _,h in ipairs(falls) do
    local parts={}
    for _,e in ipairs(life) do local a=e.environment_animation; if a and a.hazard==h.id then parts[e.id:sub(#h.id+2)]=a end end
    check(parts.shadow and parts.shadow.shadow and parts.ice and parts.ice.fall and parts.beacon and parts.beacon.lamp,h.id..': ring, ice and beacon')
    check(parts.crack and parts.crack.grow and parts.crack.fill==4 and parts.crack.hide,h.id..': the crack grows in four steps and is gone while the ice rests')
    local begins=h.offset+P-h.telegraph-h.strike-h.extended-h.retract
    check(gimmicks.fill(h,begins-.01,4)==0,h.id..': no crack before the warning')
    for beat=0,3 do check(gimmicks.fill(h,begins+beat*h.telegraph/4+.01,4)==(beat+1)/4,h.id..': one quarter more on beat '..(beat+1)) end
end
print('FROSTFIRE ICEFALL PASS: '..checks..' checks')
