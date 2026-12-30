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
require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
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
check(material.wall_style(cath,30)=="stone" and material.wall_style(cath,70)=="rail" and material.wall_style(cath,150)=="rail" and material.wall_style(cath,330)=="stone","the Cathedral's named stretches")
-- Sprint 6 C03-T11: the Organ Shutters (node 342) get the reinforced barrier like every other timed hazard (the layout generator's heavy zone 336-347, over the stone stretch 322-360): node 340 was stone before
check(material.wall_style(cath,340)=="heavy" and material.wall_style(cath,347)=="heavy" and material.wall_style(cath,348)=="stone","the Organ Shutters' reinforced barrier stretch")
check(material.wall_style(cath,35)=="heavy" and material.wall_style(cath,50)=="heavy","the later zone wins where they overlap")
check(material.wall_style(cath,10)=="metal","outside every zone: the kit's metal")
for _,id in ipairs({"iron_chorus","razorline_riot","machine_reign"}) do check(material.wall_style(track_of(id),10)=="metal",id..": metal barrier") end
check(material.wall_style(track_of("frostfire_run"),10)=="ice","Frostfire Run: snow and ice blocks, not steel (vfx.json sparks.walls.tracks)")
for style,look in pairs(cfg.walls.styles) do check(look.effect=="sparks" or (look.effect=="chips" and #look.color==3),"wall style "..style.." has an effect") end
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
    -- the barrier decides the effect: a stone stretch of the Cathedral throws chips of stone (no sparks), its rail and heavy stretches and the metal tracks throw sparks, Frostfire Run's snow and ice blocks chips of ice
    local function wall_case(id,node,style)
        local s=session_on(id,{{node=node,lateral=0,speed=20}})
        local p2=s.track.points[node]
        local half2=(p2.width or s.track.width)/2+(p2.shoulder or s.track.shoulder)-.25
        local kk=s.karts[1];kk.track_lateral=half2-.5;kk.x,kk.z=p2.x+math.cos(p2.yaw)*kk.track_lateral,p2.z-math.sin(p2.yaw)*kk.track_lateral
        local o=recorder(s)
        events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=9,severity=9})
        check(#o==1,id.." node "..node..": a hard hit throws something ("..style..")")
        return o[1]
    end
    local stone=wall_case("cathedral_of_ash",30,"stone")
    check(stone.debris and stone.color[1]==cfg.walls.styles.stone.color[1],"stone: chips of stone, not sparks")
    for _,case in ipairs({{70,"rail"},{35,"heavy"},{10,"metal"}}) do
        local r=wall_case("cathedral_of_ash",case[1],case[2])
        check(not r.debris and r.color[1]>=r.color[3] and r.cool==cfg.look.cooling.warm,"cathedral "..case[2]..": warm sparks that cool to dark orange")
    end
    local ice=wall_case("frostfire_run",60,"ice")
    check(ice.debris and ice.color[3]>=ice.color[1],"Frostfire Run: pale chips of ice")
    check(ice.cool==nil and ice.accent and ice.accent_share==cfg.walls.styles.ice.accent_share,"chips do not cool; they carry the style's accent")
    check(stone.cool==nil and stone.accent[1]==cfg.walls.styles.stone.accent[1],"the stone's accent is a darker stone")
    check(ice.count<=math.floor(cfg.kinds.collision_wall.max_count*cfg.debris.share+.5),"chips are fewer than sparks")
    check(ice.speed<cfg.speed_base+cfg.speed_gain*ice.intensity,"and slower")
    check(not wall_case("iron_chorus",50,"metal").debris,"a metal barrier throws sparks")
end

-- 4b. The real contact: the Bullet script's events carry the contact point and the normal (px, pz, nx, nz). The burst uses them: it starts a hand's breadth out from the contact along the normal, runs along
-- the wall in the kart's direction of travel, inherits only the speed along the wall; a kart on a metal route throws white-blue sparks where it hits.
do
    local session=session_on("razorline_riot",{{node=60,lateral=0,speed=22}})
    local k=session.karts[1]
    local out=recorder(session)
    -- a wall whose normal points along -x (the kart is on its -x side, driving +z at 22 m/s and moving slightly into the wall): the real contact is at x = 12.4
    k.x,k.z=11.5,100;k.vx,k.vz=3,22
    events.emit(session.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=3,severity=3,px=12.4,py=.3,pz=100.2,nx=-1,nz=0})
    check(#out==0,"a harmless real contact (3 m/s into the wall) throws nothing")
    events.emit(session.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=9,severity=9,px=12.4,py=.3,pz=100.2,nx=-1,nz=0})
    check(#out==1,"a hard real contact throws a burst")
    local r=out[1]
    close(r.x,11.5+.85-.1,1e-9,"on the kart's side of the contact, one radius from its centre and a hand's breadth out (x)")
    close(r.z,100.2,1e-9,"at the contact's z")
    check(r.dz>.9 and r.dx<0 and r.dx>-.5,"along the wall in the direction of travel and a little away from it ("..r.dx..", "..r.dz..")")
    check(r.vx==0 and r.vz>10,"it inherits only the speed along the wall (none into it)")
    check(r.dx*(-1)>0,"and away from the wall, never into it")
    -- the same contact with the normal turned around (a wall on the other side): the burst follows the normal, not a guess
    local s2=session_on("razorline_riot",{{node=60,lateral=0,speed=22}})
    local o2=recorder(s2)
    s2.karts[1].x,s2.karts[1].z=-11.5,100;s2.karts[1].vx,s2.karts[1].vz=-3,22
    events.emit(s2.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=9,severity=9,px=-12.4,py=.3,pz=100.2,nx=1,nz=0})
    check(#o2==1 and o2[1].x>-12.4 and o2[1].x<-11.5 and o2[1].dx>0,"the other side: away from the wall again, between the kart and the wall")
    -- a contact point deep inside the wall (Bullet reports it in the barrier's thickness): the start stays on the kart's side
    local s2b=session_on("razorline_riot",{{node=60,lateral=0,speed=22}})
    local o2b=recorder(s2b)
    s2b.karts[1].x,s2b.karts[1].z=11.9,100;s2b.karts[1].vx,s2b.karts[1].vz=3,22
    events.emit(s2b.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=9,severity=9,px=13.02,py=.3,pz=100.4,nx=-1,nz=0})
    check(#o2b==1 and o2b[1].x<12.75 and o2b[1].x>11.9,"a contact point 1.1 m from the kart's centre (inside the wall): the burst still starts on the kart's side of the wall face (x "..o2b[1].x..")")
    -- a kart driving backwards along the wall: the sparks follow its travel
    local s3=session_on("razorline_riot",{{node=60,lateral=0,speed=22}})
    local o3=recorder(s3)
    s3.karts[1].vx,s3.karts[1].vz=3,-12
    events.emit(s3.bus,"wall_contact",{driver_id=1,kind="barrier",impact_speed=1,tangent_speed=12,px=12.4,py=.3,pz=100,nx=-1,nz=0})
    check(#o3==1 and o3[1].dz<-.9,"scraping backwards: along the wall the way the kart goes")
    -- a kart on a metal route: white-blue where it hits the wall; off the route the ordinary warm sparks
    local s4=session_on("razorline_riot",{{node=60,lateral=0,speed=22}})
    s4.tyres[1]={material="metal"}
    local o4=recorder(s4)
    events.emit(s4.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=9,severity=9,px=12.4,py=.3,pz=100.2,nx=-1,nz=0})
    check(#o4==1 and o4[1].metal and o4[1].color[3]>=o4[1].color[1],"on a metal route a wall hit throws white-blue sparks")
    check(o4[1].cool==cfg.look.cooling.metal,"white-blue sparks cool to a blue ember")
    -- ... but a stone or an ice wall throws chips of its own colour even on a metal route
    local s5=session_on("frostfire_run",{{node=60,lateral=0,speed=22}})
    s5.tyres[1]={material="metal"}
    local o5=recorder(s5)
    events.emit(s5.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=9,severity=9,px=12.4,py=.3,pz=100.2,nx=-1,nz=0})
    check(#o5==1 and o5[1].debris and not o5[1].metal,"ice chips stay ice chips")
end

-- 4b. A wall that is not the roadside barrier (a pit wall, a route wall, a ramp cheek): the real contact point is used wherever it lies, only an event WITHOUT contact data falls back to the kart's own position.
do
    local session=session_on("iron_chorus",{{node=60,lateral=0,speed=22}})
    local out,state=recorder(session)
    local k=session.karts[1]
    -- the kart is in the middle of the road, the contact is 2.4 m to its right (x+): no roadside wall within 2.2 m of the kart, so the geometry knows nothing of it
    events.emit(session.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=9,severity=9,px=k.x+2.4,py=.3,pz=k.z+.4,nx=-1,nz=0})
    check(#out==1 and out[1].x>k.x+.5 and out[1].x<k.x+tuning.radius+.2,"a pit or route wall: the burst starts on the contact side of the kart (x "..(out[1] and out[1].x-k.x or "none")..")")
    close(out[1].z,k.z+.4,1e-9,"at the contact's own place along the wall")
    local session2=session_on("iron_chorus",{{node=60,lateral=0,speed=22}})
    local out2=recorder(session2)
    local k2=session2.karts[1]
    events.emit(session2.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=9,severity=9})
    check(#out2==1 and out2[1].x==k2.x and out2[1].z==k2.z,"the same event without contact data: the kart's own position, as ever")
end

-- 4c. More than two karts: a pile-up of four through the real resolver. Every pair makes its own burst (a pair is one episode), the pool stays at its 18 objects and never holds more than 18 live sparks.
do
    local session=session_on("iron_chorus",{{node=40,lateral=0,speed=0},{node=40,lateral=0,speed=0},{node=40,lateral=0,speed=0},{node=40,lateral=0,speed=0}})
    local pool=effects.new(18)
    local created=calls.create
    local out={}
    hits.bind(session,function(r) out[#out+1]=r;effects.burst(pool,r) end)
    local ks=session.karts
    local x0,z0=ks[1].x,ks[1].z
    local r=tuning.radius
    ks[2].x,ks[2].z=x0+r*1.6,z0
    ks[3].x,ks[3].z=x0-r*1.6,z0
    ks[4].x,ks[4].z=x0,z0-r*1.6
    local peak=0
    for tick=1,90 do
        at(session,10+tick/60)
        ks[1].vx,ks[1].vz=0,0
        ks[2].vx,ks[2].vz=-8,0
        ks[3].vx,ks[3].vz=8,0
        ks[4].vx,ks[4].vz=0,14
        contacts.step(session)
        effects.advance(pool,1/60)
        local live=0;for _,p in ipairs(pool.pool) do if p.time>0 then live=live+1 end end
        if live>peak then peak=live end
    end
    local pairs_hit={}
    for _,req in ipairs(out) do pairs_hit[#pairs_hit+1]=req.kind end
    check(#out==3,"three karts against the one in the middle: one burst for each of the three pairs in contact ("..#out..")")
    check(#out<=9,"and never a burst per tick: "..#out.." bursts in 1.5 s for four karts")
    check(peak<=18 and peak>=6,"the pool holds the pile-up ("..peak.." live at the most)")
    check(calls.create==created,"no new object for it")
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
    -- chips (a stone or ice barrier): slower, heavier, smaller than sparks, their own colour
    local sd=effects.new(18)
    effects.burst(sd,request({debris=true,speed=3,count=6,color={.86,.93,1}}))
    local chip=nil;for _,q in ipairs(sd.pool) do if q.time>0 then chip=q;break end end
    check(chip and chip.g==cfg.debris.gravity and chip.life>=cfg.debris.life[1]*.7 and chip.life<=cfg.debris.life[2]+1e-9 and chip.size>=cfg.debris.size[1] and chip.size<=cfg.debris.size[2],"a chip: its own gravity, life and size")
    local shade=cfg.debris.shade
    check(calls.tint[chip.id].x>=.86*shade[1]-1e-9 and calls.tint[chip.id].x<=math.min(1,.86*shade[2])+1e-9 and calls.tint[chip.id].z>=shade[1]-1e-9,"in the wall's own colour, every piece in its own tone ("..calls.tint[chip.id].x..")")
    -- the look (vfx.json sparks.look): a chip is squat and tumbles; a spark stretches along its flight and cools
    local look=cfg.look
    check(chip.kind=="chip" and chip.width==cfg.debris.width and chip.length==cfg.debris.length and chip.spin~=0 and math.abs(chip.spin)>=cfg.debris.tumble[1] and math.abs(chip.spin)<=cfg.debris.tumble[2],"a chip: squat, with a turn rate in the data's range")
    effects.advance(sd,1/60)
    local r1=calls.rot[chip.id].ax
    effects.advance(sd,1/60)
    local r2=calls.rot[chip.id].ax
    close(math.abs(r2-r1),math.abs(chip.spin)/60,1e-9,"a chip tumbles at its turn rate")
    local sc=calls.scale[chip.id]
    check(sc.y<sc.x and sc.x/sc.y>1.5,"and is a wider piece than a long one (squat), unlike a streak")
    -- chips take the style's accent colour in the share the data names
    local ac=effects.new(18)
    effects.burst(ac,request({debris=true,speed=3,count=12,color={.7,.6,.5},accent={.4,.3,.2},accent_share=1}))
    for _,q in ipairs(ac.pool) do if q.time>0 then check(calls.tint[q.id].x<=.4*shade[2]+1e-9,"accent_share 1: every chip is the accent") end end
    local no=effects.new(18)
    effects.burst(no,request({debris=true,speed=3,count=12,color={.7,.6,.5},accent={.4,.3,.2},accent_share=0}))
    for _,q in ipairs(no.pool) do if q.time>0 then check(calls.tint[q.id].x>=.7*shade[1]-1e-9,"accent_share 0: none is") end end
    -- a spark: white-hot at the start, its colour a little later, an ember at the end; it stretches with its speed and is thinner than long
    local sp=effects.new(18)
    effects.burst(sp,request({count=1,color={1,.78,.35},cool=look.cooling.warm,speed=12}))
    local s=sp.pool[1]
    local start=calls.tint[s.id]
    check(start.y>.78+.1 and start.z>.35+.2,"a new spark is white-hot (its core is the colour mixed toward white: "..start.y..")")
    local sums={}
    local dtick=s.life/20
    for i=1,20 do
        effects.advance(sp,dtick)
        if s.time>0 then sums[#sums+1]={t=1-s.time/s.life,y=calls.tint[s.id].y,z=calls.tint[s.id].z,scale=calls.scale[s.id]} end
    end
    check(#sums>=15,"it lives for most of its life ("..#sums..")")
    local mid
    for _,m in ipairs(sums) do if m.t>=look.hot_until then mid=mid or m end end
    close(mid.y,.78,.12,"at the end of the hot phase it has its own colour (green channel)")
    local last=sums[#sums]
    check(last.y<.78*look.cooling.warm[2]+.12 and last.z<.35,"and at the end it is an ember (dark orange)")
    for i=2,#sums do if sums[i].t>look.hot_until then check(sums[i].y<=sums[i-1].y+1e-9,"after the core it only cools") end end
    check(mid.scale.y>mid.scale.x*1.5,"a spark is a streak: much longer than wide")
    local slow=effects.new(18);effects.burst(slow,request({count=1,speed=3}))
    local fast=effects.new(18);effects.burst(fast,request({count=1,speed=14}))
    effects.advance(slow,1/60);effects.advance(fast,1/60)
    check(calls.scale[fast.pool[1].id].y>calls.scale[slow.pool[1].id].y,"a faster spark is a longer streak")
    check(calls.scale[fast.pool[1].id].y<=fast.pool[1].size*look.stretch.max+1e-9,"but never longer than the data's maximum")
    -- the request knows what its sparks cool to: warm ones to a dark orange, white-blue ones (a metal route) to a blue, chips do not cool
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
    check(#playback.bus.listeners.significant_collision==1 and #playback.bus.listeners.land==3 and #playback.bus.listeners.jump==1,"one listener set per bus, however often it is bound")
    -- and the hits state of this bus is the one effects keeps
    check(state.hits~=nil,"the state keeps its hits")
end

-- 8b. Riff Rewind playback: the bus is empty, hits.derive recognises the contacts from the recorded kart states (a facade scene like game/core/rewind/playback.lua builds) and feeds the same handlers.
do
    local function scene_on(id,specs)
        local s=session_on(id,specs)
        s.bus=events.new();s.rewind_playback=true
        return s
    end
    local function frame(s,state,dt,fn) fn(s);hits.derive(state,s,dt) end
    -- landing: a kart falls at 13 m/s and the ground is found again
    local s=scene_on("iron_chorus",{{node=50,lateral=0,speed=22}})
    local out,state=recorder(s)
    local k=s.karts[1];k.grounded=false;k.y=2;k.airtime=1
    local DT=1/60
    for i=1,30 do k.y=k.y-13*DT;hits.derive(state,s,DT) end
    k.grounded=true;k.y=.28;hits.derive(state,s,DT)
    check(#out==2 and out[1].kind=="landing","a recorded hard landing: sparks at both rear wheels ("..#out..")")
    -- a soft landing: nothing
    local s2=scene_on("iron_chorus",{{node=50,lateral=0,speed=22}})
    local o2,st2=recorder(s2)
    local k2=s2.karts[1];k2.grounded=false;k2.y=1
    for i=1,10 do k2.y=k2.y-4*DT;hits.derive(st2,s2,DT) end
    k2.grounded=true;hits.derive(st2,s2,DT)
    check(#o2==0,"a 4 m/s landing: nothing")
    -- a cut (a jump of more than 7 m between frames) is no contact, and a frozen playback (dt = 0) looks at nothing
    local s3=scene_on("iron_chorus",{{node=50,lateral=0,speed=22},{node=50,lateral=1.2,speed=0}})
    local o3,st3=recorder(s3)
    hits.derive(st3,s3,DT)
    s3.karts[1].x=s3.karts[1].x+300;s3.karts[1].grounded=false
    hits.derive(st3,s3,DT);s3.karts[1].grounded=true;hits.derive(st3,s3,DT)
    hits.derive(st3,s3,0)
    check(#o3==0,"a cut and a frozen frame throw nothing")
    -- the roadside wall: a kart drives into it at 22 m/s and loses its speed toward it in one frame
    local s4=scene_on("razorline_riot",{{node=60,lateral=0,speed=22}})
    local o4,st4=recorder(s4)
    local k4=s4.karts[1];local p4=s4.track.points[60]
    local half=(p4.width or s4.track.width)/2+(p4.shoulder or s4.track.shoulder)-.25
    local ux,uz=math.cos(p4.yaw),-math.sin(p4.yaw)                       -- toward the + side wall
    local tx,tz=p4.dx/p4.length,p4.dz/p4.length
    local function place(lat,speed_in,speed_along)
        k4.x,k4.z=p4.x+ux*lat+tx*0,p4.z+uz*lat
        k4.vx,k4.vz=ux*speed_in+tx*speed_along,uz*speed_in+tz*speed_along
        k4.track_node=60
    end
    place(half-4,6,18);hits.derive(st4,s4,DT)
    place(half-1.0,6,18);hits.derive(st4,s4,DT)                          -- 0.15 m out of touch: nothing yet
    check(#o4==0,"a kart that does not touch the wall throws nothing")
    place(half-.9,6,18);hits.derive(st4,s4,DT)                           -- touching, still closing at 6
    place(half-.85,0,18);hits.derive(st4,s4,DT)                          -- the speed toward the wall is gone
    check(#o4>=1,"a recorded hit: the speed toward the wall lost at the wall throws a burst ("..#o4..")")
    check(o4[1].kind=="collision_wall" or o4[1].kind=="wall_scrape","wall kind")
    local lat=(o4[1].x-p4.x)*math.cos(p4.yaw)-(o4[1].z-p4.z)*math.sin(p4.yaw)
    check(lat<half and lat>half-1.5,"at the wall, on the road side ("..lat..")")
    -- a kart that drives along the road close to the wall without touching: nothing
    local s5=scene_on("razorline_riot",{{node=60,lateral=0,speed=22}})
    local o5,st5=recorder(s5)
    local k5=s5.karts[1]
    for i=1,60 do
        k5.x,k5.z=p4.x+ux*(half-1.6),p4.z+uz*(half-1.6)+i*.3
        k5.vx,k5.vz=tx*22,tz*22
        hits.derive(st5,s5,DT)
    end
    check(#o5==0,"driving close along the wall, a body width away: nothing")
    -- a kart on a shortcut route far beside the road (found in the engine: a catwalk 31 m from the road threw wall scrapes all along it): beyond the wall, no contact
    local s5b=scene_on("razorline_riot",{{node=60,lateral=0,speed=22}})
    local o5b,st5b=recorder(s5b)
    local k5b=s5b.karts[1]
    for i=1,60 do
        k5b.x,k5b.z=p4.x+ux*(half+22),p4.z+uz*(half+22)+i*.3
        k5b.vx,k5b.vz=tx*25,tz*25
        hits.derive(st5b,s5b,DT)
    end
    check(#o5b==0,"a kart 22 m beyond the wall (a shortcut route): no wall contact")
    -- a kart that merely CROSSES the wall band at speed (a route entrance): moving through it, not along it
    local s5c=scene_on("razorline_riot",{{node=60,lateral=0,speed=22}})
    local o5c,st5c=recorder(s5c)
    local k5c=s5c.karts[1]
    for i=1,40 do
        local lat=half-4+i*.25                                           -- 15 m/s sideways at 60 Hz: through the band in a few frames
        k5c.x,k5c.z=p4.x+ux*lat,p4.z+uz*lat+i*.3
        k5c.vx,k5c.vz=ux*15+tx*22,uz*15+tz*22
        hits.derive(st5c,s5c,DT)
    end
    check(#o5c==0,"a kart that crosses the band without losing its speed toward the wall is no scrape")
    -- two karts: they overlap and close at 9 m/s: one burst; they touch but do not close: nothing
    local s6=scene_on("razorline_riot",{{node=60,lateral=0,speed=22},{node=60,lateral=1.2,speed=22}})
    local o6,st6=recorder(s6)
    local a,b=s6.karts[1],s6.karts[2]
    b.x,b.z=a.x+1.5,a.z
    for i=1,30 do a.vx,a.vz,b.vx,b.vz=9,0,0,0;hits.derive(st6,s6,DT) end
    check(#o6==1 and o6[1].kind=="collision_kart","a recorded kart contact: one burst for the whole overlap ("..#o6..")")
    local s7=scene_on("razorline_riot",{{node=60,lateral=0,speed=22},{node=60,lateral=1.2,speed=22}})
    local o7,st7=recorder(s7)
    s7.karts[2].x,s7.karts[2].z=s7.karts[1].x+1.5,s7.karts[1].z
    for i=1,30 do s7.karts[1].vx,s7.karts[1].vz,s7.karts[2].vx,s7.karts[2].vz=22,0,22,0;hits.derive(st7,s7,DT) end
    check(#o7==0,"overlapping at the same speed (a pass, a draft): nothing")
    -- far from the followed kart nothing is looked at
    local s8=scene_on("razorline_riot",{{node=10,lateral=0,speed=22},{node=200,lateral=0,speed=22},{node=200,lateral=1.2,speed=0}})
    local o8,st8=recorder(s8)
    s8.karts[3].x,s8.karts[3].z=s8.karts[2].x+1.5,s8.karts[2].z
    for i=1,30 do s8.karts[2].vx,s8.karts[2].vz=9,0;hits.derive(st8,s8,DT) end
    check(#o8==0,"a contact 100 m from the followed kart throws nothing")
    -- through the effects: a playback bind and step feeds the pool; a cut (bind) forgets the previous frame
    local state=effects.new(18)
    local pb=scene_on("iron_chorus",{{node=50,lateral=0,speed=22}})
    pb.race.paused=false;pb.race.phase="racing"
    effects.bind(state,pb)
    local kp=pb.karts[1];kp.grounded=false;kp.y=2;kp.airtime=1;kp.drift_tier=0;kp.remix_time=0;kp.boost_time=0
    for i=1,30 do kp.y=kp.y-13*DT;effects.step(state,pb,DT) end
    kp.grounded=true;kp.y=.28;effects.step(state,pb,DT)
    local live=0;for _,q in ipairs(state.pool) do if q.time>0 and q.streak then live=live+1 end end
    check(live==12,"a playback landing sparks through effects.step ("..live..")")
    effects.bind(state,pb)
    check(state.hits.prev==nil,"a cut forgets the frame before it")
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


-- 10. The playback derivation against the live events: the same twelve-kart race (Razorline Riot, 60 s, seed 731) is recorded state by state and replayed through hits.derive as a playback would show it;
-- the live listeners and the derivation must find the same kart contacts and the same hard landings (the analytic harness has no Bullet walls: wall hits are not compared).
do
    local harness=require "tests.lap_harness"
    local runtime=require "game.main.runtime"
    local manager=require "game.core.race.manager"
    local item=catalog.track("razorline_riot")
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local session=runtime.new(world,track,harness.environment(track),{difficulty="headliner",seed=731})
    manager.start(session.race)
    local live={kind={},count=0}
    hits.bind(session,function(r) live.kind[r.kind]=(live.kind[r.kind] or 0)+1 end)
    local frames={}
    local DT=1/60
    for tick=1,60*60 do
        runtime.step(session,nil,DT,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
        local f={}
        for i,k in ipairs(session.karts) do f[i]={x=k.x,y=k.y,z=k.z,yaw=k.yaw,vx=k.vx,vz=k.vz,speed=k.speed,grounded=k.grounded,airtime=k.airtime or 0,surface=k.surface,ride=k.ride} end
        frames[tick]=f
    end
    local scene={bus=events.new(),karts={},track=session.track,race={drivers={},elapsed=0},humans={[1]={entrant_id=1}},tyres={},rewind_playback=true,mode="solo"}
    for i=1,#session.karts do scene.karts[i]={x=0,y=0,z=0,yaw=0,vx=0,vz=0,speed=0,grounded=true,airtime=0,surface="road",ride=.28};scene.race.drivers[i]={finished=false} end
    local derived={}
    local state=hits.bind(scene,function(r) derived[r.kind]=(derived[r.kind] or 0)+1 end)
    for tick,f in ipairs(frames) do
        scene.race.elapsed=tick*DT
        for i,s in ipairs(f) do for key,value in pairs(s) do scene.karts[i][key]=value end end
        hits.derive(state,scene,DT)
    end
    print(string.format("   live: kart %d landing %d wall %d | derived from the recorded states: kart %d landing %d wall %d (clamped corridor of the harness)",live.kind.collision_kart or 0,live.kind.landing or 0,(live.kind.collision_wall or 0)+(live.kind.wall_scrape or 0),derived.collision_kart or 0,derived.landing or 0,(derived.collision_wall or 0)+(derived.wall_scrape or 0)))
    check(math.abs((live.kind.landing or 0)-(derived.landing or 0))<=2,"the derivation finds the same hard landings as the live events ("..(live.kind.landing or 0).." / "..(derived.landing or 0)..")")
    check(math.abs((live.kind.collision_kart or 0)-(derived.collision_kart or 0))<=1,"and the same kart contacts ("..(live.kind.collision_kart or 0).." / "..(derived.collision_kart or 0)..")")
    check((live.kind.landing or 0)>=2,"the race really had hard landings to compare")
end

print("VFX SPARKS PASS: "..checks.." checks: wall style and wall point on five tracks, kart contact (one burst per episode, midpoint, sliding direction), light touch / overtake / finished / far throw nothing, wall hit and scrape, stone, hard landing and metal, quality and reduced flashing, the pool (no new object, short life, arc, parked), pause / restart / playback, the race unchanged")
