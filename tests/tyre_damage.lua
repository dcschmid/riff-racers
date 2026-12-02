-- Tyre damage (game/core/pit/damage.lua): every damage has a cause, normal driving and normal jumps cause none, the
-- cost is capped so the kart stays controllable, and only a service repairs it.
local events=require "game.core.audio.events"
local damage=require "game.core.pit.damage"
local tyres=require "game.core.pit.tyres"
local data=require "game.content.foundation.pitstop"
local D=data.damage
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end

local function session()
    local s={bus=events.new(),clock={time=10},karts={},race={phase="racing",drivers={{laps=1,position=4,finished=false},{laps=1,position=5,finished=false}}}}
    for i=1,2 do s.karts[i]={tyres=tyres.new("dry"),speed=20,grounded=true,surface="road"} end
    damage.bind(s)
    s.log={}
    events.on(s.bus,"tyre_damage",function(d) s.log[#s.log+1]=d end)
    return s
end
local s=session()
-- 1. soft contact and normal jumps: nothing
events.emit(s.bus,"significant_collision",{driver_id=1,other_id=2,kind="kart",impact_speed=4})
events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=8})
events.emit(s.bus,"land",{driver_id=1,impact_speed=15.9,airtime=1.2})     -- the hardest authored risk-ramp landing measured (Thunderforge hammer_risk)
check(s.karts[1].tyres.damage==0 and #s.log==0,"soft contact and a risk-ramp landing damage nothing")
-- 2. a hard wall hit damages, with its cause, and is capped; one contact is one event
events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=18})
local first=s.karts[1].tyres.damage
check(first>0 and s.log[1].cause=="wall hit","a hard wall hit damages and says why")
for _=1,30 do events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=18}) end
check(s.karts[1].tyres.damage==first,"sixty ticks of the same contact are one event")
s.clock.time=s.clock.time+D.cooldown+.1
events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=25})
check(s.karts[1].tyres.damage>first,"a new hit later damages again")
check(s.karts[1].tyres.damage<=D.max,"damage never exceeds its cap")
-- 3. kart against kart is milder than the wall; both karts take it
local a=damage.collision(18,D.kart_scale);local b=damage.collision(18,D.barrier_scale)
check(a<b and a>0,"kart contact costs less than a wall")
-- 4. landings only from far above the risk ramps
check(damage.landing(D.landing_min-.1)==0 and damage.landing(D.landing_min)>0 and damage.landing(30)<=D.landing_gain+1e-9,"landing threshold and cap")
-- 5. scrub on rough ground: needs time, is capped well below the pit threshold
s=session()
local k=s.karts[1];k.surface="offroad";k.speed=22
for _=1,60*10 do damage.step(s,1,k,1/60);s.clock.time=s.clock.time+1/60 end
local scrubbed=k.tyres.damage
check(scrubbed>0 and scrubbed<=D.scrub_cap+1e-9 and scrubbed<D.pit_threshold,"a long cut costs a little, never a stop: "..scrubbed)
k.surface="road"; damage.step(s,1,k,1/60)
check(s.scrub[1].time==0,"back on the road ends the episode")
check(#s.log==0,"gradual scrub makes no event below the warning level")
check(k.tyres.scrub<=D.scrub_cap+1e-9,"a set is scrubbed at most scrub_cap in all, however many cuts")
s.routes={[1]={active={id="shortcut"}}};k.surface="offroad"
local before=k.tyres.damage
for _=1,60*5 do damage.step(s,1,k,1/60) end
check(k.tyres.damage==before,"an authorised shortcut never scrubs")
s=session();k=s.karts[1];k.surface="offroad";k.speed=22
for _=1,45 do damage.step(s,1,k,1/60) end                            -- a short cut inside the grace time
check(k.tyres.damage==0,"a short cut across the grass costs nothing")
-- 6. overload: only on worn-out rubber, deterministic
s=session();k=s.karts[1];k.speed=25;k.tyres.condition=.5
for _=1,600 do damage.step(s,1,k,1/60) end
check(k.tyres.damage==0,"healthy rubber never overloads")
k.tyres.condition=.05
for _=1,600 do damage.step(s,1,k,1/60) end
check(k.tyres.damage>0 and k.tyres.damage_cause=="worn out","a spent set gives up, and says so")
for _=1,60*120 do damage.step(s,1,k,1/60) end
check(k.tyres.damage<=D.overload_cap+1e-9,"a spent set gives up at most overload_cap in all: "..k.tyres.damage)
local fast_t=tyres.new("dry");fast_t.condition=0;fast_t.damage=1
local sp,tr=tyres.pace(fast_t,{dry=true,term=0,snow_share=0})
check(sp>=1-data.tyres.pace_speed*data.tyres.pace_loss_cap-1e-9 and tr>0.5,"the pace loss saturates: a driver who never stops is slow, never stranded ("..sp.." / "..tr..")")
-- 7. the cost: smooth, capped, controllable
local t=tyres.new("dry")
local g0=tyres.scale(t,{dry=true,term=0,snow_share=0});t.damage=1
local g1=tyres.scale(t,{dry=true,term=0,snow_share=0})
local slide,steer=tyres.damage_scales(t)
check(g1/g0>=1-D.grip_loss-1e-9 and g1/g0>.7,"full damage costs at most the data cap of grip")
check(slide>.8 and steer>.85,"the kart stays controllable at full damage")
t.damage=0;local s0,y0=tyres.damage_scales(t)
check(s0==1 and y0==1,"a healthy set is untouched")
local w1=tyres.new("dry");local w2=tyres.new("dry");w2.damage=.5
local kart={speed=25,visual_steer=0,grounded=true,drifting=false,brake=0}
for _=1,600 do tyres.step(w1,kart,nil,1/60);tyres.step(w2,kart,nil,1/60) end
check(w2.condition<w1.condition,"damaged rubber wears out faster")
-- 8. only the service repairs
t.damage=.6;t.damage_cause="wall hit"
tyres.reset(t,"wet")
check(t.damage==0 and t.damage_cause==nil and t.condition==1 and t.compound=="wet","a new set repairs the damage")
-- 9. no lane, no tyres, no damage (lane-less sessions stay exactly as they were)
s=session();s.karts[1].tyres=nil
events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=25})
check(#s.log==0,"a kart without a tyre set takes no damage")
-- 10. a racer in the bay or one that has finished takes none
s=session();s.karts[1].pit_halt=true
events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=25})
s.race.drivers[2].finished=true
events.emit(s.bus,"significant_collision",{driver_id=2,kind="barrier",impact_speed=25})
check(#s.log==0,"nothing happens to a racer in the bay or past the flag")
-- 11. S5-12: a slow cause never swallows or renames a real hit. Rough ground and a spent set add damage every tick; before, each tick started the quiet gap, so a wall hit within 1.5 s
-- of a cut across the grass (or at any time on a spent set) cost nothing and the next gradual tick renamed the damage.
s=session();k=s.karts[1];k.surface="offroad";k.speed=22
for _=1,120 do damage.step(s,1,k,1/60);s.clock.time=s.clock.time+1/60 end
k.surface="road"
local before_hit=k.tyres.damage
check(before_hit>0 and k.tyres.damage_cause=="rough ground" and k.tyres.damage_time==nil,"rough ground names its damage and starts no quiet gap")
s.clock.time=s.clock.time+.5
events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=22})
check(math.abs(k.tyres.damage-before_hit-damage.collision(22,D.barrier_scale))<1e-9,"a wall hit half a second after a cut costs its full damage")
check(k.tyres.damage_cause=="wall hit" and k.tyres.damage_time==s.clock.time,"and names itself")
k.surface="offroad"
for _=1,120 do damage.step(s,1,k,1/60) end
check(k.tyres.damage_cause=="wall hit","a later cut does not rename the hit")
s=session();k=s.karts[1];k.tyres.condition=.1;k.speed=22
for _=1,60 do damage.step(s,1,k,1/60);s.clock.time=s.clock.time+1/60 end
local worn=k.tyres.damage
events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=22})
check(worn>0 and math.abs(k.tyres.damage-worn-damage.collision(22,D.barrier_scale))<1e-9,"a wall hit while a spent set is giving up costs its full damage")
check(k.tyres.damage<=D.max,"and the cap holds")
-- one contact is still one event: the quiet gap of a discrete hit holds against every other discrete cause, and a repeated tick adds nothing
local hits=#s.log
for _=1,30 do events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=22}) end
events.emit(s.bus,"land",{driver_id=1,impact_speed=24})
check(#s.log==hits,"thirty more ticks of the contact and a landing right after it are no further event")
-- 12. S5-12: one incident, one damage. A wall hit on a shortcut is two events of one contact (the failed shortcut from wall_contact first, then the wall); whatever order the bus delivers
-- them in, the graver cause counts in full and the milder one is topped up, never added. A hit at the shortcut's own threshold (below the wall damage) still costs the 0.1 of the failed shortcut.
for _,speed in ipairs({8,14,22}) do
    local want=math.max(damage.collision(speed,D.barrier_scale),D.route_fail_gain)
    for order=1,2 do
        s=session();k=s.karts[1]
        local function route() events.emit(s.bus,"special_route_failed",{driver_id=1,route_id="r",reason="wall",impact=speed}) end
        local function hit() events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=speed}) end
        if order==1 then route();hit() else hit();route() end
        check(math.abs(k.tyres.damage-want)<1e-9,"a wall hit at "..speed.." m/s on a shortcut costs "..want.." in both orders ("..order.."): "..k.tyres.damage)
        check(k.tyres.damage_cause==(want>D.route_fail_gain and "wall hit" or "failed shortcut"),"and names the graver cause")
        check(k.tyres.damage<=D.max and #s.log<=2,"at most two events, never a sum")
    end
end
s=session();k=s.karts[1]
events.emit(s.bus,"significant_collision",{driver_id=1,other_id=2,kind="kart",impact_speed=14})
events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=22})
check(math.abs(k.tyres.damage-damage.collision(22,D.barrier_scale))<1e-9 and k.tyres.damage_cause=="wall hit","a kart touch and a wall in one tick cost the wall, whichever comes first")
local after=k.tyres.damage
for _=1,30 do events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=25});events.emit(s.bus,"significant_collision",{driver_id=1,other_id=2,kind="kart",impact_speed=25}) end
check(k.tyres.damage==after,"the graver cause is not topped up again by a later or a milder one")
s.clock.time=s.clock.time+D.cooldown+.1
tyres.reset(k.tyres)
check(k.tyres.damage_incident==nil,"a change of set clears the incident")
events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=22})
check(math.abs(k.tyres.damage-damage.collision(22,D.barrier_scale))<1e-9,"and the next hit is a hit like any other")
print(string.format("TYRE DAMAGE PASS: %d assertions",count))
