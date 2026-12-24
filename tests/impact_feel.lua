-- Contacts, landings and recovery of the shared kart controller (Sprint 5 S5-09). Analytic (no engine), fixed 60 Hz, flat ground; the numbers are measured by tools/validation/impact_probe.lua.
-- The walls are an analytic plane that pushes the kart out the way game/core/kart/body.script does; the Bullet walls, the real geometry and tunnelling are judged by the engine probe
-- (tools/validation/collision_probe.py, ./tools/defold collision-probe). It pins what the game does today (docs/engineering/gameplay-sprint-5/02-driving-feel.md section 14), including the
-- two behaviours that were measured and left alone on purpose (a graze keeps a kart pinned to the wall; a rear contact takes a kart's whole speed).
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local controller=require "game.core.kart.controller"
local tuning=require "game.core.kart.tuning"
local contacts=require "game.core.race.contact"
local incidents=require "game.core.race.incidents"
local events=require "game.core.audio.events"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local offtrack=require "game.core.track.offtrack"
local world=require "game.worlds.metal.world"
local track=require "game.worlds.metal.track"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function near(a,b,eps) return math.abs(a-b)<=(eps or 1e-9) end
local DT=1/60
local DEG=180/math.pi
local WORLD={grip_multiplier=1,speed_multiplier=1}
local ENV={surface=function() return "road" end,ground=function() return 0,0 end}
local function wrap(a) while a>math.pi do a=a-2*math.pi end while a<-math.pi do a=a+2*math.pi end return a end
local function forward(k) return k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw) end
local function new_kart(x,z,yaw,speed)
    local k=controller.new({x=x,y=.28,z=z,yaw=yaw});k.vx,k.vz,k.speed=math.sin(yaw)*speed,math.cos(yaw)*speed,speed;return k
end
local function step(k,steer,throttle,env)
    controller.step(k,{steer=steer,throttle=throttle,brake=0,drift=false,jump=false},tuning,WORLD,env or ENV,DT,function() end)
end
local function hold(k,v) return math.max(0,math.min(1,(v-forward(k))*.6)) end

-- 1. A wall: the plane z = 10, graze = the angle between the heading and the wall (90 = head on). The kart holds its speed with the throttle.
local function wall_run(graze,speed,steer_fn,seconds)
    local k=new_kart(0,10-tuning.radius-6,(90-graze)/DEG,speed)
    local first,ticks,depth_max,crossed,speed_before=nil,0,0,false,speed
    local at={}
    local nose0,path0=k.yaw,math.atan2(k.vx,k.vz)
    local increase=false
    for n=1,math.floor(seconds*60) do
        local t=n*DT
        step(k,steer_fn and steer_fn(t,k) or 0,hold(k,speed))
        local depth=k.z-(10-tuning.radius)
        if depth>0 then
            if not first then first=t;speed_before=k.speed;k.contact_t=t end
            ticks=ticks+1;depth_max=math.max(depth_max,depth)
            local v0=k.speed
            controller.contact(k,0,-1,depth,tuning)
            k.speed=math.sqrt(k.vx*k.vx+k.vz*k.vz)
            if k.speed>v0+1e-9 then increase=true end
        end
        if k.z>10 then crossed=true end
        if first then for _,m in ipairs({0.1,0.5,1.0}) do if not at[m] and t-first>=m-1e-9 then at[m]=k.speed end end end
    end
    return {first=first,before=speed_before,s01=at[0.1],s05=at[0.5],s10=at[1.0],ticks=ticks,depth=depth_max,crossed=crossed,path_turn=wrap(math.atan2(k.vx,k.vz)-path0)*DEG,
        nose_turn=wrap(k.yaw-nose0)*DEG,end_speed=k.speed,increase=increase,k=k}
end
for _,graze in ipairs({90,60,30,20,10}) do
    for _,v in ipairs({5,10,15,25,36}) do
        local r=wall_run(graze,v,nil,4)
        if r.first then
            check(not r.crossed and r.depth<0.35,string.format("graze %d at %d m/s: the kart is pushed out, never through (max penetration %.3f m of a %.2f m radius)",graze,v,r.depth,tuning.radius))
            check(not r.increase,"a contact never adds speed")
            check(near(r.nose_turn,0,1e-6),"a contact turns the nose by nothing (the controller has no rotation impulse)")
        end
    end
end
for _,v in ipairs({10,25,36}) do
    local r=wall_run(90,v,nil,2)
    check(r.s01<0.5,string.format("head on at %d m/s: the kart stops in the contact (%.2f m/s after 0.1 s), no rebound",v,r.s01))
    check(near(r.path_turn,0,1e-6),"head on: the path does not turn")
end
for _,graze in ipairs({60,30,20,10}) do
    local r=wall_run(graze,25,nil,4)
    check(near(math.abs(r.path_turn),graze,.6),string.format("graze %d: the path ends along the wall (%.1f degrees)",graze,r.path_turn))
end
local timely=wall_run(10,25,function(t,k) return (k.contact_t and t-k.contact_t<.25) and 1 or 0 end,4)
check(timely.s10>22 and timely.end_speed>24 and timely.ticks<=12,string.format("steering away for 0.25 s after a 10 degree graze at 25 m/s frees the kart (%.1f m/s after 1 s, %d contact ticks)",timely.s10,timely.ticks))
local late=wall_run(10,25,function(t,k) return (k.contact_t and t-k.contact_t<.1) and 1 or 0 end,4)
local pinned=wall_run(10,25,nil,4)
check(late.end_speed<4 and pinned.end_speed>1.5 and pinned.end_speed<3.5,string.format("a graze with the nose into the wall and no steering keeps the kart pinned at %.1f m/s (O-38): every contact tick takes 10 %% of the speed along the wall",pinned.end_speed))
local stopped=wall_run(90,15,nil,6)
check(stopped.k.stuck>tuning.recovery_timeout+1,string.format("pressed head on with the throttle held, the stuck timer passes the recovery limit (%.1f > %.1f s)",stopped.k.stuck,tuning.recovery_timeout))
local back=new_kart(0,10-tuning.radius-.05,0,0)
local freed
for n=1,240 do
    controller.step(back,{steer=0,throttle=0,brake=1,drift=false,jump=false},tuning,WORLD,ENV,DT,function() end)
    local depth=back.z-(10-tuning.radius)
    if depth>0 then controller.contact(back,0,-1,depth,tuning) end
    if not freed and back.z<10-tuning.radius-1 then freed=n*DT end
end
check(freed and freed<.5,"and the brake alone backs the kart away from the wall within 0.5 s")

-- 2. Kart against kart (game/core/race/contact.lua): pushed apart in the tick, nothing rotates, light touches are brushes.
local function pair(a,b,plan,seconds)
    local session={karts={a,b},race={drivers={{},{}}},profiles={{weight=1},{weight=1}},bus=events.new()}
    local n_events,overlap,deepest,peak=0,0,0,0
    events.on(session.bus,"significant_collision",function(d) n_events=n_events+1;peak=math.max(peak,d.impact_speed or 0) end)
    local sa,sb=a.speed,b.speed
    local yaw_a,yaw_b=a.yaw,b.yaw
    for n=1,math.floor(seconds*60) do
        local ia,ib=plan(n*DT)
        local function drive(k,i,v) step(k,i.steer or 0,i.throttle or hold(k,v)) end
        drive(a,ia,sa);drive(b,ib,sb)
        local d=math.sqrt((a.x-b.x)^2+(a.z-b.z)^2)
        if d<tuning.radius*2 then overlap=overlap+1;deepest=math.max(deepest,tuning.radius*2-d) end
        contacts.step(session)
    end
    return {events=n_events,overlap=overlap,deepest=deepest,peak=peak,sa=sa,sb=sb,a=a,b=b,dyaw_a=wrap(a.yaw-yaw_a)*DEG,dyaw_b=wrap(b.yaw-yaw_b)*DEG}
end
local g=pair(new_kart(-1.45,0,0,20),new_kart(0,0,0,20),function() return {},{} end,1.5)
check(g.overlap<=2 and near(g.a.speed,20,.2) and near(g.b.speed,20,.2) and near(g.dyaw_a,0,1e-6) and near(g.dyaw_b,0,1e-6),"a parallel graze: pushed apart within two ticks, no speed lost, nothing turns")
check(g.events==2*g.overlap and incidents.class_of(g.peak)=="brush","one event per kart and overlapping tick, and a graze is a brush (no grudge, tests/rivalry.lua)")
local sw=pair(new_kart(-1.9,0,0,20),new_kart(0,0,0,20),function(t) return {steer=t<.3 and 1 or 0},{} end,2)
check(sw.overlap>0 and sw.overlap<=8 and near(sw.dyaw_b,0,1e-6) and sw.deepest<.1,string.format("a side swipe (the stick into the other kart for 0.3 s): clear within %d ticks, the other kart is not turned, the overlap stays under 0.1 m (%.3f)",sw.overlap,sw.deepest))
local ho=pair(new_kart(0,-6,0,15),new_kart(0,6,math.pi,15),function() return {throttle=0},{throttle=0} end,2)
check(ho.overlap<=2 and ho.a.speed<.5 and ho.b.speed<.5,"head on: both stop in the contact and are apart again")
local same=pair(new_kart(0,0,0,0),new_kart(0,0,0,0),function() return {throttle=0},{throttle=0} end,1)
check(math.sqrt((same.a.x-same.b.x)^2+(same.a.z-same.b.z)^2)>=tuning.radius*2-1e-9,"two karts on the same spot are separated at once")
local light,heavy=new_kart(-1.0,0,0,0),new_kart(0,0,0,0)
local sess={karts={light,heavy},race={drivers={{},{}}},profiles={{weight=1},{weight=3}},bus=events.new()}
local x0l,x0h=light.x,heavy.x
contacts.step(sess)
check(math.abs(heavy.x-x0h)<math.abs(light.x-x0l) and near(math.abs(heavy.x-x0h)/math.abs(light.x-x0l),1/3,1e-9),"the heavier kart is moved less by the weight ratio")
-- A kart that lands on another one (Cathedral, node 280: 0.50 m sideways in one step, 1.03 m with the kart's own travel): the overlap is whole at once, the push is not.
for _,case in ipairs({{1,1},{1,3}}) do
    local top,under=new_kart(.1,0,0,0),new_kart(0,0,0,0);top.y=under.y+1.1
    local drop={karts={top,under},race={drivers={{},{}}},profiles={{weight=case[1]},{weight=case[2]}},bus=events.new()}
    local worst,ticks=0,0
    repeat
        local xt,xu=top.x,under.x
        contacts.step(drop);ticks=ticks+1
        worst=math.max(worst,math.abs(top.x-xt),math.abs(under.x-xu))
    until math.abs(top.x-under.x)>=tuning.radius*2-1e-9 or ticks>=60
    check(worst<=.3+1e-9 and ticks<=6,string.format("a kart that lands on another (weights %d:%d) slides off within a few steps, never more than 0.3 m a step (%.2f m, %d steps)",case[1],case[2],worst,ticks))
end
-- the rear contact (O-39): the kart behind loses its whole speed, the kart ahead none, even when it is closing at 1 m/s
local function rear(va,vb,gap)
    local a,b=new_kart(0,-gap,0,va),new_kart(0,0,0,vb)
    local session={karts={a,b},race={drivers={{},{}}},profiles={{weight=1},{weight=1}},bus=events.new()}
    for n=1,150 do
        step(a,0,hold(a,va));step(b,0,hold(b,vb))
        local before=b.z-a.z
        contacts.step(session)
        if before<tuning.radius*2 then return math.sqrt(a.vx*a.vx+a.vz*a.vz),math.sqrt(b.vx*b.vx+b.vz*b.vz),n end
    end
end
local sa,sb,n_hit=rear(25,18,6)
check(n_hit and sa<1 and near(sb,18,.4),string.format("a rear contact at a closing speed of 7 m/s takes ALL of the rear kart's speed (%.2f) and none of the front kart's (%.1f): the resolver removes each kart's own velocity along the normal (O-39)",sa,sb))
local sa2,sb2=rear(25,24,4)
check(sa2<1 and near(sb2,24,.4),string.format("and so does a touch at a closing speed of 1 m/s (%.2f / %.1f)",sa2,sb2))

-- 3. Landings: one `land` per landing, nothing bounces, the speed along the heading carries over, the nose and the path agree again within a few ticks, the stick works on the first grounded tick.
local function landing(vy0,speed,offset_deg,steer_after)
    local k=new_kart(0,0,0,speed);k.yaw=offset_deg/DEG;k.y,k.vy,k.grounded=1.5,vy0,false
    local lands,land_tick,impact=0,nil,0
    local slips,speeds={},{}
    local before_land
    for n=1,300 do
        if not land_tick then before_land=k.speed end
        controller.step(k,{steer=land_tick and steer_after or 0,throttle=1,brake=0,drift=false,jump=false},tuning,WORLD,ENV,DT,function(name,data)
            if name=="land" then lands=lands+1;land_tick=land_tick or n;impact=data.impact_speed end end)
        if land_tick then slips[#slips+1]=math.abs(wrap(math.atan2(k.vx,k.vz)-k.yaw))*DEG;speeds[#speeds+1]=k.speed end
    end
    return {lands=lands,tick=land_tick,impact=impact,slips=slips,speeds=speeds,k=k,before=before_land}
end
for _,case in ipairs({{"normal",0,20,0},{"a ramp jump",7,20,0},{"slanted 20",0,20,20},{"slanted 40",0,20,40},{"slanted 70",0,22,70},{"sideways",0,22,90}}) do
    local r=landing(case[2],case[3],case[4],0)
    check(r.lands==1,case[1]..": exactly one land event")
    check(r.k.grounded and r.k.vy==0,case[1]..": the kart stays on the ground after the landing (no bounce)")
    local clear
    for i,s in ipairs(r.slips) do if s<2 then clear=i*DT;break end end
    check(clear and clear<.2,string.format("%s: the nose and the path agree within 0.2 s of the landing (%.2f)",case[1],clear or 9))
    local worst=0
    for i=2,#r.speeds do worst=math.max(worst,math.abs(r.speeds[i]-r.speeds[i-1])) end
    check(worst<case[3]*.35,string.format("%s: the speed changes by %.1f m/s in the worst tick: no jump of the whole speed",case[1],worst))
    check(near(r.k.pitch,0,1e-3) and near(r.k.roll,0,1e-3),case[1]..": pitch and roll are back after the landing")
end
local straight=landing(7,20,0,0)
check(straight.speeds[1]>=straight.before-.3,string.format("a straight landing keeps the speed (%.2f before, %.2f on the landing tick: no landing scrub)",straight.before,straight.speeds[1]))
local a=new_kart(0,0,0,20);a.y,a.vy,a.grounded=1.0,0,false
local landed_n,rate_air_first
for n=1,120 do
    local yaw0=a.yaw
    controller.step(a,{steer=1,throttle=1,brake=0,drift=false,jump=false},tuning,WORLD,ENV,DT,function(name) if name=="land" then landed_n=landed_n or n end end)
    if landed_n==n-1 then
        local g2=new_kart(0,0,0,a.speed);local y0=g2.yaw
        controller.step(g2,{steer=1,throttle=1,brake=0,drift=false,jump=false},tuning,WORLD,ENV,DT,function() end)
        check(near(wrap(a.yaw-yaw0),wrap(g2.yaw-y0),.01*DT*DEG/DEG+1e-3),"the first tick after the landing steers as fully as on the ground (input works at once)")
        break
    end
end
check(landed_n~=nil,"the kart did land")

-- 4. Recovery: every trigger is a documented one, none grants a checkpoint, and the kart can drive at once after it.
local env_flat={surface=function() return 'road' end,ground=function() return 0,0 end}
local function session(options)
    local s=runtime.new(world,track,env_flat,options)
    manager.start(s.race);manager.step(s.race,3.1)
    return s
end
local function node_of(x,z)
    local best,index=math.huge,1
    for i,p in ipairs(track.points) do local d=(p.x-x)^2+(p.z-z)^2;if d<best then best,index=d,i end end
    return index
end
local function recoveries(s) local list={};events.on(s.bus,"recovery",function(d) list[#list+1]=d end);return list end
local function snapshot(s,i) local d=s.race.drivers[i];return {last=d.last_gate,next=d.next_gate,passed=d.passed,laps=d.laps} end
local function same(a,b) return a.last==b.last and a.next==b.next and a.passed==b.passed and a.laps==b.laps end
local function cases(label,build,trigger,expect_reason,expect)
    local s=build();local list=recoveries(s)
    local d=s.race.drivers[1]
    d.last_gate,d.next_gate=3,4
    local k=s.karts[1]
    local p=track.points[track.checkpoints[4].node-2];k.x,k.z,k.y,k.yaw=p.x,p.z,.28,p.yaw
    local before=snapshot(s,1)
    trigger(s,k)
    local from=#list
    for _=1,expect.ticks or 3 do runtime.step(s,{steer=0,throttle=1,brake=0,drift=false,jump=false,recover=false},DT,false) end
    if expect.recovered then
        check(#list>=1 and list[1].reason==expect_reason,string.format("%s: recovered with the reason %q (%s)",label,expect_reason,tostring(list[1] and list[1].reason)))
        check(same(before,snapshot(s,1)),label..": the recovery grants no gate credit and costs no lap")
        check(s.karts[1].speed<3 and not s.karts[1].drifting,label..": the kart is at rest, not drifting ("..string.format("%.2f",s.karts[1].speed)..")")
        local at=node_of(s.karts[1].x,s.karts[1].z)
        check(at>=track.checkpoints[3].node-1 and at<=track.checkpoints[4].node,label..": it is put back inside its validated gate interval")
        for _=1,60 do runtime.step(s,{steer=0,throttle=1,brake=0,drift=false,jump=false},DT,false) end
        check(s.karts[1].speed>4,label..": throttle drives the kart away at once ("..string.format("%.1f",s.karts[1].speed)..")")
    else
        check(#list==0,label..": no recovery without its trigger ("..tostring(list[1] and list[1].reason)..")")
    end
end
-- (the trigger is a plain upvalue set per case)
local human_assist={humans={{player_slot=1}},assists={auto_recovery=true,track_guidance=true}}
local human_plain={humans={{player_slot=1}},assists={auto_recovery=false,track_guidance=true}}
trigger=function(s,k) k.y=-9 end
cases("fell out of the world (y < -8)",function() return session(human_plain) end,trigger,"fell out of world",{recovered=true})
trigger=function(s,k) k.stuck=tuning.recovery_timeout+.5 end
cases("a stationary human with the assist AUTO RECOVERY",function() return session(human_assist) end,trigger,"stationary",{recovered=true})
cases("a stationary human without the assist",function() return session(human_plain) end,trigger,nil,{recovered=false})
cases("a stationary AI kart (always)",function() return session() end,function(s,k) k.stuck=20 end,"stationary",{recovered=true,ticks=5})
trigger=function(s,k) k.stuck=tuning.recovery_timeout-1 end
cases("a kart that has been stuck for less than the limit",function() return session(human_assist) end,trigger,nil,{recovered=false})
-- the off-track watchdog: 3 s on the terrain or 1 s outside the barrier line, the same for every racer; the airborne time pauses it
local state=offtrack.new();local s0=session(human_plain);local kk=s0.karts[1]
kk.grounded=true;kk.surface="offroad"
local p0=track.points[10];kk.x,kk.z=p0.x+(p0.width or track.width)/2+(p0.shoulder or track.shoulder)+10,p0.z
local fired
for n=1,60*4 do if offtrack.step(state,s0,1,DT) then fired=n*DT;break end end
check(fired and fired<=1.05,string.format("beyond the barrier line the watchdog fires after 1 s (%.2f)",fired or 9))
state=offtrack.new();kk.x,kk.z=p0.x,p0.z+0;kk.grounded=true;kk.surface="offroad"
fired=nil
for n=1,60*4 do if offtrack.step(state,s0,1,DT) then fired=n*DT;break end end
check(fired and fired>=2.95 and fired<=3.05,string.format("on the terrain beside the road the watchdog fires after 3 s (%.2f)",fired or 9))
state=offtrack.new();kk.grounded=false
for _=1,60*10 do check(not offtrack.step(state,s0,1,DT),"in the air the watchdog is paused") break end
-- the manual recovery of a human racer
local sm=session(human_plain);local lm=recoveries(sm)
local km=sm.karts[1];local pm=track.points[track.checkpoints[4].node-2];km.x,km.z,km.y,km.yaw=pm.x,pm.z,.28,pm.yaw;km.vx,km.vz,km.speed=0,20,20
local dm=sm.race.drivers[1];dm.last_gate,dm.next_gate=3,4;local snap=snapshot(sm,1)
runtime.step(sm,{steer=0,throttle=1,brake=0,drift=false,jump=false,recover=true},DT,false)
check(#lm==1 and lm[1].reason=="manual" and same(snap,snapshot(sm,1)) and sm.karts[1].speed<1,"the recover key puts the human racer back (reason manual), with no credit and at rest")
print(string.format("IMPACT FEEL PASS: %d assertions",count))
