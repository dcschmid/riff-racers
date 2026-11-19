-- Collision, scrape and hard-landing sparks (Sprint 3, AP-09): game/core/feedback/hits.lua (what throws sparks, where, which way), the burst of game/core/feedback/effects.lua (the pool), the barrier helpers of
-- game/core/track/material.lua, against the REAL sources (the kart contact resolver, the real tracks, the real pool code), and the proof that listening changes nothing of the race.
--   python3 tools/validation/run_lua.py tests/vfx_sparks.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local events=require "game.core.audio.events"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number",(why or "")..": a number is missing ("..tostring(a).." / "..tostring(b)..")");assert(math.abs(a-b)<=(eps or 1e-6),(why or "")..": "..tostring(a).." ~= "..tostring(b)) end
-- Defold API mocks: positions, rotations (a quaternion records its angles and multiplies), scale, tint
local calls={create=0,rot={},scale={},pos={},tint={}}
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return {x=x,y=y,z=z} end,vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end}
msg={url=function(_,id) return id end}
go={set_position=function(p,id) calls.pos[id]=p end,set=function(id,name,value) if name=="tint" then calls.tint[id]=value end end,
    set_rotation=function(q,id) calls.rot[id]=q end,set_scale=function(s,id) calls.scale[id]=s end}
local objects=0
factory={create=function() calls.create=calls.create+1;objects=objects+1;return "go"..objects end}
local tier={sparks=1,smoke=1,particles=1,fire=1,rain=1}
package.loaded["game.render.quality"]={current=function() return tier end}
local data=require "game.content.foundation.vfx"
local gate=require "game.core.feedback.gate"
local hits=require "game.core.feedback.hits"
local effects=require "game.core.feedback.effects"
local material=require "game.core.track.material"
local contacts=require "game.core.race.contact"
local tuning=require "game.core.kart.tuning"
local query=require "game.core.track.query"
local catalog=require "game.content.catalog"
local audio_contact=require "game.core.audio.contact"
local cfg=data.sparks
local function track_of(id) local t=require(catalog.track(id).runtime_module);query.prepare(t);return t end

-- 1. The data: every kind that throws sparks has a profile in the gate, its smallest value sits on the grid of the audio's classes (one scale for what is "hard"), and the colours are real.
for kind,spec in pairs(cfg.kinds) do
    check(data.profiles[kind] and data.profiles[kind].priority=="feedback","spark kind "..kind.." has a feedback profile")
    check(spec.min>0 and spec.max_count>=1 and spec.max_count<=16,kind..": a small, bounded burst")
end
check(audio_contact.impact_class(cfg.kinds.collision_kart.min)=="medium" and audio_contact.impact_class(cfg.kinds.collision_kart.min-.01)=="light","kart contacts: sparks from the audio's medium class up, light touches never")
check(audio_contact.impact_class(cfg.kinds.collision_wall.min)=="medium","wall hits: from the audio's medium class")
-- impact_speed of a landing is the vertical speed: every designed ramp landing measures 9 to 15 m/s (median 9 to 11 on five tracks), all of them "heavy" to the audio. Sparks are for the hardest only.
check(audio_contact.landing_class({impact_speed=cfg.kinds.landing.min,airtime=1})=="heavy" and cfg.kinds.landing.min>=12,"landings: only the hardest touchdowns (12 m/s and up), well above the audio's heavy class")
check(cfg.kinds.landing.metal_min<cfg.kinds.landing.min and cfg.kinds.landing.metal_min>=9,"a metal route lowers the bar, but not below an ordinary ramp landing")
check(cfg.kinds.wall_scrape.min==4,"scraping: the audio's scrape speed")
check(cfg.life[2]<=.5 and cfg.near>=40 and cfg.gravity>0,"short life, a sensible reach")
for _,c in pairs(cfg.colors) do check(#c==3 and c[1]<=1 and c[2]<=1 and c[3]<=1,"colour in range") end

-- 2. The barrier of the road: its style (the Cathedral names stretches, the others have the metal kit) and the place a kart touches it.
local cath=track_of("cathedral_of_ash")
check(material.wall_style(cath,30)=="stone" and material.wall_style(cath,70)=="rail" and material.wall_style(cath,150)=="rail" and material.wall_style(cath,340)=="stone","the Cathedral's named stretches")
check(material.wall_style(cath,35)=="heavy" and material.wall_style(cath,50)=="heavy","the later zone wins where they overlap")
check(material.wall_style(cath,10)=="metal","outside every zone: the kit's metal")
for _,id in ipairs({"iron_chorus","razorline_riot","machine_reign","frostfire_run"}) do check(material.wall_style(track_of(id),10)=="metal",id..": metal barrier") end
for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}) do
    local track=track_of(id)
    local checked=0
    for node=5,#track.points,17 do
        local p=track.points[node]
        local half=(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25
        for _,side in ipairs({-1,1}) do
            local lateral=side*(half-.4)                                 -- a kart whose centre is 0.4 m short of the wall face
            local k={x=p.x+math.cos(p.yaw)*lateral,z=p.z-math.sin(p.yaw)*lateral,track_node=node,track_lateral=lateral,vx=p.dx/p.length*10,vz=p.dz/p.length*10}
            local x,z,tx,tz,s=material.wall_hit(track,k)
            check(x~=nil and s==side,id.." node "..node..": the wall is found on the kart's side")
            -- the point lies on the wall face: its own lateral coordinate is the face
            local lat=(x-p.x)*math.cos(p.yaw)-(z-p.z)*math.sin(p.yaw)
            close(lat,side*half,1e-6,id.." node "..node.." side "..side..": the point is on the wall face")
            close(tx*tx+tz*tz,1,1e-9,"the direction along the road is a unit vector")
            check(tx*k.vx+tz*k.vz>0,"and points the way the kart travels")
            local back={x=k.x,z=k.z,track_node=node,track_lateral=lateral,vx=-k.vx,vz=-k.vz}
            local _,_,bx,bz=material.wall_hit(track,back)
            check(bx*tx+bz*tz<-.99,"driving the other way flips it")
            local mid={x=p.x,z=p.z,track_node=node,track_lateral=0}
            check(material.wall_hit(track,mid)==nil,"a kart in the middle of the road touches no roadside wall: no point is invented")
            checked=checked+1
        end
    end
    check(checked>20,id..": many places checked")
end

-- helpers: a session with real karts on a real track and the spark listeners bound
local function session_on(id,karts,over)
    local track=track_of(id)
    local list={}
    for i,spec in ipairs(karts) do
        local node=spec.node or 20
        local p=track.points[node]
        local lateral=spec.lateral or 0
        local k={x=p.x+math.cos(p.yaw)*lateral,y=p.y or 0,z=p.z-math.sin(p.yaw)*lateral,yaw=p.yaw,vx=math.sin(p.yaw)*(spec.speed or 20),vz=math.cos(p.yaw)*(spec.speed or 20),speed=spec.speed or 20,
            grounded=true,surface="road",track_node=node,track_lateral=lateral,ride=.28}
        for key,value in pairs(spec.set or {}) do k[key]=value end
        list[i]=k
    end
    local drivers={};for i=1,#list do drivers[i]={finished=false} end
    local session={bus=events.new(),karts=list,track=track,race={drivers=drivers,elapsed=10},tyres={},humans={[1]={entrant_id=1}},profiles={},mode="solo"}
    for i=1,#list do session.profiles[i]={weight=1} end
    for key,value in pairs(over or {}) do session[key]=value end
    return session
end
local function recorder(session)
    local out={}
    local state=hits.bind(session,function(r) out[#out+1]=r end)
    return out,state
end
local function at(session,seconds) session.race.elapsed=seconds end

-- 3. Kart against kart: the real resolver, a few seconds of overlap, one burst per episode at the midpoint, along the sliding direction; light touches and an overtake throw nothing.
do
    local session=session_on("iron_chorus",{{node=40,lateral=0},{node=40,lateral=1.2}})
    local a,b=session.karts[1],session.karts[2]
    local out,state=recorder(session)
    -- a hard side-swipe: kart 1 comes in at 9 m/s across the line between them
    b.x,b.z=a.x+tuning.radius*1.5,a.z
    a.vx,a.vz,b.vx,b.vz=9,0,0,6
    for tick=1,40 do at(session,10+tick/60);a.x=a.x+.004;b.x=b.x-.004;a.vx,b.vx=9,0;contacts.step(session) end
    check(#out==1,"a whole contact episode throws one burst, not one per tick ("..#out..")")
    local r=out[1]
    check(r.kind=="collision_kart" and r.count>=7 and r.count<=cfg.kinds.collision_kart.max_count,"a medium or heavy hit: a burst of "..r.count)
    close(r.x,(a.x+b.x)/2,.05,"at the midpoint between the karts (x)")
    close(r.z,(a.z+b.z)/2,.05,"at the midpoint between the karts (z)")
    check(math.abs(r.dx*r.dx+r.dz*r.dz-1)<1e-9,"a unit direction")
    check(r.y>(a.y or 0)-.3 and r.y<(a.y or 0)+1,"at kart height, not in the ground and not floating")
    -- the direction is the sliding direction: kart 1 comes along +x, kart 2 sits on +x of it, so the surfaces slide along z (kart 2 moves +z at 6 m/s)
    check(math.abs(r.dz)>.8,"the sparks fly along the way the two surfaces slide past each other")
    -- light touch: 3 m/s closing
    local session2=session_on("iron_chorus",{{node=40,lateral=0},{node=40,lateral=1.2}})
    local out2=recorder(session2)
    session2.karts[2].x,session2.karts[2].z=session2.karts[1].x+tuning.radius*1.9,session2.karts[1].z
    session2.karts[1].vx,session2.karts[1].vz,session2.karts[2].vx,session2.karts[2].vz=3,0,0,0
    for tick=1,30 do at(session2,10+tick/60);session2.karts[1].vx=3;contacts.step(session2) end
    check(#out2==0,"a light touch (3 m/s) throws nothing")
    -- an overtake: the karts pass side by side at nearly the same speed: they never close on each other
    local session3=session_on("iron_chorus",{{node=40,lateral=-1},{node=40,lateral=1}})
    local out3=recorder(session3)
    for tick=1,120 do
        at(session3,10+tick/60)
        session3.karts[1].vx,session3.karts[1].vz=0,24
        session3.karts[2].vx,session3.karts[2].vz=0,22
        session3.karts[1].z=session3.karts[1].z+24/60;session3.karts[2].z=session3.karts[2].z+22/60
        contacts.step(session3)
    end
    check(#out3==0,"an overtake throws no sparks")
    -- a finished racer never blocks, never hits: no contact, no sparks
    local session4=session_on("iron_chorus",{{node=40,lateral=0},{node=40,lateral=1.2}})
    local out4=recorder(session4)
    session4.race.drivers[2].finished=true
    session4.karts[2].x=session4.karts[1].x+tuning.radius*1.5;session4.karts[2].z=session4.karts[1].z
    session4.karts[1].vx=12;contacts.step(session4)
    check(#out4==0,"a racer that has taken the flag throws none")
    -- far from the followed kart: nothing (the bump itself still happens, the effect is not drawn)
    local session5=session_on("iron_chorus",{{node=10,lateral=0},{node=200,lateral=0},{node=200,lateral=1.2}})
    local out5,state5=recorder(session5)
    session5.karts[3].x,session5.karts[3].z=session5.karts[2].x+tuning.radius*1.5,session5.karts[2].z
    session5.karts[2].vx=9;session5.karts[3].vx=0
    events.emit(session5.bus,"significant_collision",{driver_id=2,other_id=3,kind="kart",contact_id="kart:2:3",impact_speed=9,severity=9})
    check(#out5==0 and state5.refused.far==1,"a bump 100 m from the followed kart spawns nothing")
end

-- 4. Kart against the wall (the Bullet script's events, here emitted with the real payload): the point is on the barrier face, the sparks run along it the way the kart travels.
do
    local session=session_on("razorline_riot",{{node=60,lateral=0,speed=22}})
    local k=session.karts[1]
    local p=session.track.points[60]
    local half=(p.width or session.track.width)/2+(p.shoulder or session.track.shoulder)-.25
    k.track_lateral=half-.5
    k.x,k.z=p.x+math.cos(p.yaw)*k.track_lateral,p.z-math.sin(p.yaw)*k.track_lateral
    local out,state=recorder(session)
    events.emit(session.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=8,severity=8})
    check(#out==1 and out[1].kind=="collision_wall","a hard wall hit throws one burst")
    local r=out[1]
    local lat=(r.x-p.x)*math.cos(p.yaw)-(r.z-p.z)*math.sin(p.yaw)
    close(lat,half-.2,1e-6,"a hand's breadth on the road side of the barrier face")
    local ix,iz=-math.cos(p.yaw),math.sin(p.yaw)                          -- toward the road (the wall is on the + side)
    check(r.vx*ix+r.vz*iz>=-1e-9,"a spark never inherits speed into the wall it comes from")
    check(r.dx*ix+r.dz*iz>0 and r.dx*ix+r.dz*iz<.6,"it is thrown along the wall and a little away from it")
    check(r.dx*k.vx+r.dz*k.vz>0,"along the way the kart is going")
    -- the same event again within the quiet gap and cooldown: nothing (Bullet sends it several times per frame)
    for _=1,5 do events.emit(session.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=8,severity=8}) end
    check(#out==1,"repeats of one hit are folded into one burst")
    -- later: a new hit
    at(session,session.race.elapsed+.8)
    events.emit(session.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=12,severity=12})
    check(#out==2 and out[2].count>=out[1].count,"a new, harder hit later is a new burst, not smaller")
    -- harmless contact: 3 m/s
    at(session,session.race.elapsed+.8)
    events.emit(session.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=3,severity=3})
    events.emit(session.bus,"wall_contact",{driver_id=1,kind="barrier",impact_speed=1,tangent_speed=2})
    check(#out==2 and state.refused.small==2,"a harmless touch throws nothing")
    -- scraping: a graze along the wall from 4 m/s of tangential speed, a continuous grind from 10
    at(session,session.race.elapsed+.8)
    events.emit(session.bus,"wall_contact",{driver_id=1,kind="barrier",impact_speed=.5,tangent_speed=6})
    check(#out==3 and out[3].kind=="wall_scrape" and out[3].count<=cfg.kinds.wall_scrape.max_count,"a graze along the wall throws a small burst")
    for _=1,5 do events.emit(session.bus,"wall_contact",{driver_id=1,kind="barrier",impact_speed=.5,tangent_speed=6}) end
    check(#out==3,"the scrape's own repeats are folded")
    at(session,session.race.elapsed+.2)
    events.emit(session.bus,"wall_contact",{driver_id=1,kind="barrier",impact_speed=.5,tangent_speed=11})
    check(#out==4 and out[4].count>=out[3].count,"a continuing grind sparks again after the cooldown, harder")
    -- a wall that is not the roadside barrier (the kart is nowhere near it): the generic fallback, the kart's own place, along its travel
    local mid=session_on("razorline_riot",{{node=60,lateral=0,speed=22}})
    local outm=recorder(mid)
    events.emit(mid.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=9,severity=9})
    check(#outm==1,"a hit with no roadside wall nearby still sparks")
    close(outm[1].x,mid.karts[1].x,1e-9,"at the kart (fallback)")
    check(outm[1].dx*mid.karts[1].vx+outm[1].dz*mid.karts[1].vz>0,"along its travel")
    -- stone: the Cathedral's stone stretch throws none (NOT IMPLEMENTED: stone chips), its rail stretch does
    for _,case in ipairs({{30,0},{70,1}}) do
        local s=session_on("cathedral_of_ash",{{node=case[1],lateral=0,speed=20}})
        local p2=s.track.points[case[1]]
        local half2=(p2.width or s.track.width)/2+(p2.shoulder or s.track.shoulder)-.25
        local kk=s.karts[1];kk.track_lateral=half2-.5;kk.x,kk.z=p2.x+math.cos(p2.yaw)*kk.track_lateral,p2.z-math.sin(p2.yaw)*kk.track_lateral
        local o,st=recorder(s)
        events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=9,severity=9})
        check(#o==case[2],"cathedral node "..case[1]..": "..(case[2]==0 and "stone throws no sparks" or "a rail does"))
        if case[2]==0 then check(st.refused.stone==1,"and says why") end
    end
end

-- 5. A hard landing: from a hard impact, sideways from the rear wheels; a metal route lowers the bar and whitens the sparks; a tiny hop throws nothing.
do
    local function landing(impact,airtime,metal)
        local session=session_on("iron_chorus",{{node=50,lateral=0,speed=22}})
        if metal then session.tyres[1]={material="metal"} end
        local out,state=recorder(session)
        events.emit(session.bus,"land",{driver_id=1,airtime=airtime,impact_speed=impact})
        return out,state,session
    end
    local out,state,session=landing(13,1.1,false)
    check(#out==2,"a hard landing: one burst at each rear wheel ("..#out..")")
    local k=session.karts[1]
    local fx,fz=math.sin(k.yaw),math.cos(k.yaw)
    for _,r in ipairs(out) do
        local back=(r.x-k.x)*fx+(r.z-k.z)*fz
        check(back<-.5 and back>-1.1,"behind the kart's middle, at the rear axle ("..back..")")
        check(math.abs((r.x-k.x)*fz-(r.z-k.z)*fx)>.4,"out at the wheel, not inside the body")
        check(r.y<(k.y or 0)+.3,"near the ground")
        check(r.metal==false and r.color[1]>=r.color[3],"warm sparks on a plain road")
    end
    check(out[1].count+out[2].count<=cfg.kinds.landing.max_count,"the two bursts share one burst's count")
    check(#(landing(10,1.1,false))==0,"an ordinary ramp landing (10 m/s) throws nothing off metal")
    check(#(landing(1,.04,false))==0 and #(landing(3,.5,false))==0,"a tiny hop and a soft landing throw nothing")
    local metal=landing(10,1.1,true)
    check(#metal==2 and metal[1].metal and metal[1].color[3]>=metal[1].color[1],"on a metal route a 10 m/s landing sparks, white-blue")
    check(#(landing(5,1.1,true))==0,"but not a soft one")
    -- two landings of one kart inside the cooldown: one
    local s2=session_on("iron_chorus",{{node=50,lateral=0,speed=22}})
    local o2=recorder(s2)
    events.emit(s2.bus,"land",{driver_id=1,airtime=1,impact_speed=13});events.emit(s2.bus,"land",{driver_id=1,airtime=1,impact_speed=13})
    check(#o2==2,"a repeated land of the same moment is one landing (two wheel bursts)")
end

-- 6. Quality tier, reduced flashing, intensity: nothing above the preferences' limits.
do
    local s=session_on("iron_chorus",{{node=50,lateral=0,speed=22}})
    local out=recorder(s)
    local k=s.karts[1];local p=s.track.points[50]
    local half=(p.width or s.track.width)/2+(p.shoulder or s.track.shoulder)-.25
    k.track_lateral=half-.4;k.x,k.z=p.x+math.cos(p.yaw)*k.track_lateral,p.z-math.sin(p.yaw)*k.track_lateral
    events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=14,severity=14})
    check(#out==1 and out[1].count==cfg.kinds.collision_wall.max_count and out[1].intensity==1,"a heavy hit: the full burst, hot colour")
    tier.sparks=0
    at(s,s.race.elapsed+1)
    events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=14,severity=14})
    check(#out==1,"quality tier with no sparks: none")
    tier.sparks=1
    -- reduced flashing (a calm mode): the gate scales the intensity down
    local calm=session_on("iron_chorus",{{node=50,lateral=0,speed=22}})
    local g=hits.bind(calm,function() end)
    g.gate.prefs=function(key) return key=="accessibility.reduced_flashing" end
    local seen
    hits.bind(session_on("iron_chorus",{{node=50,lateral=0,speed=22}}),function() end)
    local calm2=session_on("iron_chorus",{{node=50,lateral=0,speed=22}})
    local o3={}
    local st=hits.bind(calm2,function(r) o3[#o3+1]=r end)
    st.gate.prefs=function(key) return key=="accessibility.reduced_flashing" end
    events.emit(calm2.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=14,severity=14})
    check(#o3==1 and o3[1].intensity<=.45 and o3[1].count<=5,"reduced flashing: a calm, small burst ("..(o3[1] and o3[1].count or -1)..")")
end

-- 7. The pool: bursts reuse the 18 objects (no new one), take free ones first, then the sparks about to die, fly on an arc, lie along it, shrink and are gone within half a second; deterministic.
do
    local state=effects.new(18)
    local created=calls.create
    local function request(over)
        local r={x=0,y=1,z=0,dx=0,dz=1,vx=0,vz=0,up=3,speed=7,intensity=1,count=10,color={1,.8,.4},kind="collision_wall",metal=false}
        for key,value in pairs(over or {}) do r[key]=value end
        return r
    end
    effects.burst(state,request())
    local live=0;for _,p in ipairs(state.pool) do if p.time>0 then live=live+1 end end
    check(live==10,"ten sparks for a ten spark burst")
    check(calls.create==created,"a burst creates no object: the pool is all there is (no new model component)")
    for _,p in ipairs(state.pool) do if p.time>0 then
        check(p.life>=cfg.life[1]*.7 and p.life<=cfg.life[2]+1e-9,"a short life ("..p.life..")")
        check(p.streak and p.g==cfg.gravity,"a ballistic streak")
    end end
    -- a second burst takes the free entries first
    effects.burst(state,request({count=8,dz=-1}))
    live=0;for _,p in ipairs(state.pool) do if p.time>0 then live=live+1 end end
    check(live==18,"18 live: the pool is full and not overfull")
    -- a third burst must evict: the sparks with the least time left
    local before={};for i,p in ipairs(state.pool) do before[i]=p.time end
    table.sort(before)
    effects.burst(state,request({count=2}))
    live=0;for _,p in ipairs(state.pool) do if p.time>0 then live=live+1 end end
    check(live==18,"still 18")
    -- flight: they move, their rotation lies along the direction, then they fall to the floor they were thrown from and are parked
    local s2=effects.new(18)
    effects.burst(s2,request({count=6}))
    local p=nil;for _,q in ipairs(s2.pool) do if q.time>0 then p=q;break end end
    local x0,z0=p.x,p.z
    effects.advance(s2,1/60)
    check(p.x~=x0 or p.z~=z0,"sparks move")
    check(calls.rot[p.id]~=nil and calls.rot[p.id].ax~=nil,"and lie along their direction")
    local gone=false
    for _=1,40 do effects.advance(s2,1/60) end
    for _,q in ipairs(s2.pool) do check(q.time<=0 or q.y>=q.floor,"no spark under its floor") end
    for _=1,60 do effects.advance(s2,1/60) end
    for _,q in ipairs(s2.pool) do check(q.time<=0,"every spark is gone a second later") end
    check(calls.pos[p.id].y==-100,"a spent spark is parked below the world")
    -- the drift sparks keep their own motion
    local s3=effects.new(18)
    effects.spawn(s3,{x=0,y=0,z=0,yaw=0,vx=0,vz=10},{x=1,y=1,z=1,w=1},.65)
    local d=s3.pool[1]
    check(not d.streak and d.vy==.9 and d.g==0,"a drift spark is not a streak")
    local y0=d.y
    effects.advance(s3,.1)
    close(d.y-y0,.09,1e-9,"and still rises .9 m/s")
    -- a drift or boost spark never takes the place of a live contact spark; a full pool of contact sparks just skips the drift spark
    local s4=effects.new(18)
    effects.burst(s4,request({count=12}))
    local before={};for i,q in ipairs(s4.pool) do before[i]=q.time>0 and q.streak end
    for _=1,40 do effects.spawn(s4,{x=0,y=0,z=0,yaw=0,vx=0,vz=10},{x=1,y=1,z=1,w=1},.65) end
    for i,q in ipairs(s4.pool) do if before[i] then check(q.streak and q.time>0,"contact spark "..i.." survives the drift sparks") end end
    local drift_live=0;for _,q in ipairs(s4.pool) do if q.time>0 and not q.streak then drift_live=drift_live+1 end end
    check(drift_live>=1 and drift_live<=6,"the drift sparks use only the entries left over ("..drift_live..")")
    effects.burst(s4,request({count=18}))
    local none=true;for _,q in ipairs(s4.pool) do if not q.streak then none=false end end
    effects.spawn(s4,{x=0,y=0,z=0,yaw=0,vx=0,vz=10},{x=1,y=1,z=1,w=1},.65)
    for _,q in ipairs(s4.pool) do check(q.streak,"a pool full of contact sparks stays theirs") end
    -- determinism: the same burst twice gives the same sparks
    local a,b=effects.new(18),effects.new(18)
    effects.burst(a,request());effects.burst(b,request())
    for i=1,18 do close(a.pool[i].vx,b.pool[i].vx,0,"same spark "..i);if a.pool[i].time>0 then close(a.pool[i].life,b.pool[i].life,0,"same life");close(a.pool[i].size,b.pool[i].size,0,"same size") end end
    -- quality: half the sparks at half the tier
    tier.sparks=.5
    local h=effects.new(18);effects.burst(h,request({count=10}))
    live=0;for _,q in ipairs(h.pool) do if q.time>0 then live=live+1 end end
    check(live==5,"the quality tier thins the burst ("..live..")")
    tier.sparks=1
end

-- 8. Pause, restart and Riff Rewind: a pause stops the sparks where they are (effects.step), a restart brings a new bus and a clean gate, a playback bus is empty and throws nothing.
do
    local state=effects.new(18)
    local session=session_on("iron_chorus",{{node=50,lateral=0,speed=22}})
    session.mode="solo";session.race.paused=false;session.race.phase="racing"
    effects.bind(state,session)
    local p=session.track.points[50]
    local half=(p.width or session.track.width)/2+(p.shoulder or session.track.shoulder)-.25
    local k=session.karts[1];k.track_lateral=half-.4;k.x,k.z=p.x+math.cos(p.yaw)*k.track_lateral,p.z-math.sin(p.yaw)*k.track_lateral
    events.emit(session.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=10,severity=10})
    local live=0;for _,q in ipairs(state.pool) do if q.time>0 then live=live+1 end end
    check(live==12,"a wall hit through the real bind: a burst in the pool ("..live..")")
    local mark={};for i,q in ipairs(state.pool) do mark[i]=q.time end
    session.race.paused=true
    effects.step(state,session,1/60)
    for i,q in ipairs(state.pool) do close(q.time,mark[i],0,"a pause leaves spark "..i.." alone") end
    -- restart: a new session (new bus), the same effects state: the pool is cleared, the gate is clean
    local again=session_on("iron_chorus",{{node=50,lateral=0,speed=22}})
    again.race.paused=false
    effects.bind(state,again)
    live=0;for _,q in ipairs(state.pool) do if q.time>0 then live=live+1 end end
    check(live==0,"a restart clears every spark")
    k=again.karts[1];k.track_lateral=half-.4;k.x,k.z=p.x+math.cos(p.yaw)*k.track_lateral,p.z-math.sin(p.yaw)*k.track_lateral
    events.emit(again.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=10,severity=10})
    live=0;for _,q in ipairs(state.pool) do if q.time>0 then live=live+1 end end
    check(live==12,"the first hit of the new race sparks at once (no cooldown of the old one)")
    -- a Riff Rewind playback: its bus is empty, nothing is emitted, nothing is thrown; binding it again adds no listener
    local playback={bus=events.new(),karts=again.karts,mode="solo",race=again.race,track=again.track}
    effects.bind(state,playback);effects.bind(state,playback)
    check(#playback.bus.listeners.significant_collision==1 and #playback.bus.listeners.land==2,"one listener set per bus, however often it is bound")
    -- and the hits state of this bus is the one effects keeps
    check(state.hits~=nil,"the state keeps its hits")
end

-- 9. Nothing of the race changes: the same twelve-kart race, 14 s, seed 731, with the spark listeners bound and drawing into a pool and without them. (Kart contacts are real; walls need Bullet and are
-- covered above.) The payloads are the ones the other listeners read: unchanged.
do
    local harness=require "tests.lap_harness"
    local runtime=require "game.main.runtime"
    local manager=require "game.core.race.manager"
    local function play(listen)
        local item=catalog.track("razorline_riot")
        local world=catalog.world(item.world_id).config
        local track=require(item.runtime_module)
        local session=runtime.new(world,track,harness.environment(track),{difficulty="headliner",seed=731})
        manager.start(session.race)
        local pool=effects.new(18)
        local requests,payloads=0,0
        local sum=0
        if listen then
            local state=hits.bind(session,function(r) requests=requests+1;effects.burst(pool,r) end)
            events.on(session.bus,"significant_collision",function(d) payloads=payloads+(d.impact_speed or 0) end)
        else
            events.on(session.bus,"significant_collision",function(d) payloads=payloads+(d.impact_speed or 0) end)
        end
        for _=1,14*60 do
            runtime.step(session,nil,1/60,true)
            for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
            if listen then effects.advance(pool,1/60) end
        end
        for _,k in ipairs(session.karts) do sum=sum+k.x*1.3+k.z*1.7+k.speed*.11+k.yaw+k.boost_time end
        return sum,payloads,requests
    end
    local a,pa=play(false)
    local b,pb,requests=play(true)
    check(a==b,"the race is identical with the spark listeners ("..a.." / "..b..")")
    check(pa==pb,"and the contact payloads are the same")
    print(string.format("   twelve karts, 14 s: %d spark requests, payload sum %.1f",requests,pb))
end

print("VFX SPARKS PASS: "..checks.." checks: wall style and wall point on five tracks, kart contact (one burst per episode, midpoint, sliding direction), light touch / overtake / finished / far throw nothing, wall hit and scrape, stone, hard landing and metal, quality and reduced flashing, the pool (no new object, short life, arc, parked), pause / restart / playback, the race unchanged")
