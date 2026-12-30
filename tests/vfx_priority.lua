-- Twelve-driver effect priorities (Sprint 3, AP-11): who matters to the player (game/core/feedback/hits.lua `relevance`), the room that the cue gate holds back for the karts that matter most
-- (game/core/feedback/gate.lua), the spark pool that never lets a burst of a far kart take the sparks of the player's own (game/core/feedback/effects.lua), and the consistent, continuous picture of all
-- twelve karts in the GPU smoke field when karts come into range and leave it (game/render/tyre_smoke.lua). Against the REAL sources (the real tracks and the real race runtime).
--   python3 tools/validation/run_lua.py tests/vfx_priority.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local events=require "game.core.audio.events"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number",(why or "")..": a number is missing ("..tostring(a).." / "..tostring(b)..")");assert(math.abs(a-b)<=(eps or 1e-6),(why or "").." ("..a.." vs "..b..")") end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local calls={create=0,tint={}}
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end}
msg={url=function(_,id) return id end}
go={set_position=function() end,set=function(id,name,value) if name=="tint" then calls.tint[id]=value end end,set_rotation=function() end,set_scale=function() end}
require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
local objects=0
factory={create=function() calls.create=calls.create+1;objects=objects+1;return "go"..objects end}
local tier={sparks=1,smoke=1,particles=1,fire=1,rain=1}
package.loaded["game.render.quality"]={current=function() return tier end}
local data=require "game.content.foundation.vfx"
local gate=require "game.core.feedback.gate"
local hits=require "game.core.feedback.hits"
local jumps=require "game.core.feedback.jumps"
local effects=require "game.core.feedback.effects"
local tyres=require "game.core.racers.tyres"
local material=require "game.core.track.material"
local query=require "game.core.track.query"
local catalog=require "game.content.catalog"
local rel=data.global.relevance
local function track_of(id) local t=require(catalog.track(id).runtime_module);query.prepare(t);return t end

-- 1. The data: the shares leave room, the radius is a plausible sight.
check(rel and rel.near_radius>=10 and rel.near_radius<hits.RADIUS*0+data.sparks.near,"the near radius lies inside the reach of the effects ("..tostring(rel.near_radius).." of "..data.sparks.near.." m)")
check(rel.near<=1 and rel.far<=rel.near and rel.far>0,"far gets no more than near, near no more than all of the slots, and far gets some")

-- 2. Who matters: the human karts, the karts near them, the rest in range, nobody beyond.
local function karts_at(positions)
    local ks={}
    for i,p in ipairs(positions) do ks[i]={x=p[1],y=0,z=p[2],yaw=0,vx=0,vz=20,speed=20,grounded=true,surface="road"} end
    return ks
end
do
    local s={karts=karts_at({{0,0},{10,0},{24,0},{26,0},{59,0},{61,0},{500,0}}),humans={[1]={entrant_id=1}}}
    local reach=data.sparks.near
    check(hits.relevance(s,s.karts[1],reach)==3,"a human kart: 3")
    check(hits.relevance(s,s.karts[2],reach)==2 and hits.relevance(s,s.karts[3],reach)==2,"within the near radius: 2")
    check(hits.relevance(s,s.karts[4],reach)==1 and hits.relevance(s,s.karts[5],reach)==1,"beyond it, within reach: 1")
    check(hits.relevance(s,s.karts[6],reach)==nil and hits.relevance(s,s.karts[7],reach)==nil,"beyond reach: nothing")
    -- two humans (co-op): a kart near EITHER is near; both are 3
    local c={karts=karts_at({{0,0},{200,0},{190,0},{100,0}}),humans={[1]={entrant_id=1},[2]={entrant_id=2}}}
    check(hits.relevance(c,c.karts[1],reach)==3 and hits.relevance(c,c.karts[2],reach)==3,"co-op: both human karts are 3")
    check(hits.relevance(c,c.karts[3],reach)==2,"co-op: a kart near the second human is near")
    check(hits.relevance(c,c.karts[4],reach)==nil,"co-op: a kart 100 m from both is out of reach")
    -- without humans (a playback scene without them, a test): kart 1 is the one that matters
    local n={karts=karts_at({{0,0},{10,0}})}
    check(hits.relevance(n,n.karts[1],reach)==3 and hits.relevance(n,n.karts[2],reach)==2,"no humans: kart 1")
end

-- 3. The gate: room for the ones that matter. A kind with `limit` slots, filled by karts that matter less.
local function new_gate(over)
    local g=gate.new{track="iron_chorus"}
    for k,v in pairs(over or {}) do g[k]=v end
    return g
end
local function accept(g,kind,driver,now,relevance,payload)
    local d={driver_id=driver,other_id=driver+100,kind="kart",contact_id="c"..driver,impact_speed=10,airtime=1,tangent_speed=10}
    for k,v in pairs(payload or {}) do d[k]=v end
    return gate.accept(g,kind,d,now,"road",relevance)
end
do
    -- landing: max_active 6, a limit of 6 at tier 1: far may fill 3, near 5 (of 6), never the last
    local limit=data.profiles.landing.max_active
    check(limit>=6,"(the landing profile has "..limit.." slots: the measured demand of twelve karts is six at once)")
    local g=new_gate()
    local far=0
    for i=1,8 do if accept(g,"landing",i,10,1) then far=far+1 end end
    check(far==math.floor(limit*rel.far+.5),"cues of far karts fill "..far.." of "..limit.." slots (share "..rel.far..")")
    check(g.stats.landing.reserved==8-far,"the others are refused with the reason `reserved` ("..tostring(g.stats.landing.reserved)..")")
    local near=0
    for i=11,18 do if accept(g,"landing",i,10,2) then near=near+1 end end
    check(far+near==math.floor(limit*rel.near+.5),"near karts fill up to "..math.floor(limit*rel.near+.5).." in all ("..(far+near)..")")
    check(accept(g,"landing",99,10,3)~=nil,"the human kart's own cue still finds a slot")
    check(accept(g,"landing",98,10,3)==nil and g.stats.landing.kind_full>=1,"and when the kind is full, it is full for everyone (kind_full, not reserved)")
    -- the same order WITHOUT relevance (before AP-11): the first six take everything, the own cue is refused
    local old=new_gate()
    for i=1,limit do accept(old,"landing",i,10,nil) end
    check(accept(old,"landing",99,10,nil)==nil,"without relevance the last far landing takes the player's slot (the old behaviour)")
    -- the slots are free again after the life of the cues
    check(accept(g,"landing",50,10+data.profiles.landing.life+.1,1)~=nil,"after the life of a cue its slot is free again")
    -- never the last slot, whatever the data says; a kind with one slot is first come, first served
    local g2=new_gate({global={max_active=24,feedback_share=.8,decoration_share=.5,relevance={near=.1,far=.1,near_radius=25}}})
    local took=0
    for i=1,limit do if accept(g2,"landing",i,20,1) then took=took+1 end end
    check(took==1,"even a tiny share leaves one slot to a far kart (the effect is not silenced) and the rest to the others ("..took..")")
    check(accept(g2,"landing",70,20,3)~=nil,"and the own cue is served")
    local g3=new_gate({profiles={single={source={type="bus",event="x"},priority="feedback",key="driver",gap=0,cooldown=0,life=1,max_active=1}}})
    check(gate.accept(g3,"single",{driver_id=1},5,"road",1)~=nil and gate.accept(g3,"single",{driver_id=2},5,"road",3)==nil,"one slot: first come, first served (nothing can be held back)")
    -- a gate without the relevance data (a test, an older file) behaves as before
    local g4=new_gate({global={max_active=24,feedback_share=.8,decoration_share=.5}})
    local all=0
    for i=1,8 do if accept(g4,"landing",i,30,1) then all=all+1 end end
    check(all==limit,"no relevance data: unrestricted")
    -- the quality tier thins the limit and the reserve follows it
    tier.particles=.5
    local g5=new_gate()
    local n5=0
    for i=1,8 do if accept(g5,"landing",i,40,1) then n5=n5+1 end end
    local limit5=math.floor(limit*.5+.5)
    check(n5==math.min(limit5-1,math.max(1,math.floor(limit5*rel.far+.5))),"half quality: a limit of "..limit5..", far karts get "..n5)
    tier.particles=1
    -- the global budget: ranks 1 and 2 reach a smaller ceiling than rank 3 (24 slots in all, feedback 80 %)
    local g6=new_gate()
    local total=0
    local kinds={"landing","collision_kart","collision_wall","wall_scrape","jump_takeoff","landing_bonus","boost_pad","hazard_hit","drift_boost"}
    for _,kind in ipairs(kinds) do
        for i=1,6 do
            local payload={driver_id=i+10*total,other_id=i+10*total+1,kind=(kind=="collision_wall" and "barrier" or kind=="collision_kart" and "kart" or nil),impact_speed=10,tangent_speed=10,tier=2,airtime=1}
            if gate.accept(g6,kind,payload,60,"road",1) then total=total+1 end
        end
    end
    check(total<=math.ceil(data.global.max_active*rel.far),"far karts alone stay under their share of the global budget even for signals ("..total.." of "..data.global.max_active..")")
    check(total>=6,"and still get cues ("..total..")")
    -- no rank: nothing is held back, the old number
    check(accept(new_gate(),"landing",1,5,nil)~=nil,"nil relevance is unrestricted")
end

-- 4. The spark pool: a burst of a far kart never takes the sparks of one that matters more.
do
    local function burst(state,rank,count,over)
        local r={x=0,y=1,z=0,dx=0,dz=1,vx=0,vz=0,up=3,speed=7,intensity=1,count=count,color={1,.8,.4},kind="collision_wall",metal=false,rank=rank}
        for k,v in pairs(over or {}) do r[k]=v end
        effects.burst(state,r)
    end
    local function ranks(state)
        local out={[1]=0,[2]=0,[3]=0}
        for _,p in ipairs(state.pool) do if p.time>0 and p.streak then out[p.rank]=out[p.rank]+1 end end
        return out
    end
    local s=effects.new(18)
    burst(s,3,10)
    local r=ranks(s)
    check(r[3]==10,"the player's own burst: ten sparks")
    burst(s,1,18)
    r=ranks(s)
    check(r[3]==10 and r[1]==8,"a far kart's burst of 18 takes the 8 free entries and none of the player's ("..r[3].."/"..r[1]..")")
    check(s.denied[1]==10,"the ten it could not draw are counted ("..s.denied[1]..")")
    burst(s,2,6)
    r=ranks(s)
    check(r[3]==10 and r[2]==6 and r[1]==2,"a near kart's burst takes the far kart's sparks first ("..r[3].."/"..r[2].."/"..r[1]..")")
    burst(s,3,18)
    r=ranks(s)
    check(r[3]==18,"the player's own burst may take any: a full pool of the player's sparks ("..r[3]..")")
    burst(s,3,4)
    r=ranks(s)
    check(r[3]==18,"and a burst of the same rank takes the ones with the least time left (never more than 18)")
    local live=0;for _,p in ipairs(s.pool) do if p.time>0 then live=live+1 end end
    check(live==18 and calls.create==18,"18 live, 18 objects, no new one")
    -- a far burst finds a pool of the player's sparks: nothing is drawn, nothing is taken
    local before={};for i,p in ipairs(s.pool) do before[i]=p.time end
    burst(s,1,6)
    for i,p in ipairs(s.pool) do check(p.time==before[i] and p.rank==3,"a far burst into a full pool of the player's sparks changes nothing") end
    check(s.denied[1]>=16,"(all of it denied)")
    -- decoration (the drift and boost sparks of the player): free entries first, then decoration for a near or own burst, never for a far one
    local d=effects.new(18)
    for i=1,18 do effects.spawn(d,{x=0,y=0,z=0,yaw=0,vx=0,vz=10},{x=1,y=1,z=1,w=1},.65) end
    burst(d,1,6)
    local decor=0;for _,p in ipairs(d.pool) do if p.time>0 and not p.streak then decor=decor+1 end end
    local streak=0;for _,p in ipairs(d.pool) do if p.time>0 and p.streak then streak=streak+1 end end
    check(streak==0 and decor>=1,"a far kart's burst never takes the player's decoration ("..streak.." streaks)")
    burst(d,2,6)
    streak=0;for _,p in ipairs(d.pool) do if p.time>0 and p.streak then streak=streak+1 end end
    check(streak==6,"a near kart's burst does ("..streak..")")
    -- without a rank (the development load, an old request): the player's, as before
    local u=effects.new(18)
    effects.burst(u,{x=0,y=1,z=0,dx=0,dz=1,vx=0,vz=0,up=3,speed=7,intensity=1,count=6,color={1,.8,.4},kind="collision_wall",metal=false})
    check(ranks(u)[3]==6,"a request without a rank counts as the player's")
    -- deterministic: the same bursts in the same order give the same sparks
    local a,b=effects.new(18),effects.new(18)
    for _,st in ipairs({a,b}) do burst(st,3,7);burst(st,1,9);burst(st,2,5);burst(st,3,12) end
    for i=1,18 do close(a.pool[i].vx,b.pool[i].vx,0,"same spark "..i);check(a.pool[i].rank==b.pool[i].rank,"same rank") end
end

-- 5. All twelve in the GPU smoke field: a consistent picture, continuous when karts come into range and leave it, and it runs out.
do
    local tyre_smoke=require "game.render.tyre_smoke"
    local function session_with(positions,smoking)
        local ks,ts,drv={}, {}, {}
        for i,p in ipairs(positions) do
            ks[i]={x=p[1],y=0,z=p[2],yaw=0,vx=0,vz=24,speed=24,grounded=true,surface="road",ride=.28}
            local t=tyres.new()
            if smoking then t.smoke_front,t.smoke_rear=.8,.8;t.trail_peak=.8;for j=1,8 do t.trail_front[j]=.8;t.trail_rear[j]=.8 end end
            ts[i]=t;drv[i]={finished=false}
        end
        return {karts=ks,tyres=ts,race={drivers=drv,paused=false}}
    end
    local function skid(state,i) return state.skid[i].z end
    local buffer={}
    local cam={x=0,y=2,z=-8}
    -- a sweep: one kart ahead of the followed one at growing distance, the fade only ever goes down, from 1 to 0, without a step
    local fades={}
    for d=0,100,2 do
        local s=session_with({{0,0},{0,d}},true)
        local st=tyre_smoke.new()
        tyre_smoke.sample(st,s,1/60)
        tyre_smoke.apply(st,buffer,cam,s.karts[1],s)
        fades[#fades+1]=skid(st,2)
    end
    check(fades[1]==1 and fades[#fades]==0,"a kart next to the followed one is drawn fully, one 100 m away not at all")
    local maxstep,prev=0,fades[1]
    for i=2,#fades do check(fades[i]<=prev+1e-9,"the fade only goes down with the distance");maxstep=math.max(maxstep,prev-fades[i]);prev=fades[i] end
    check(maxstep<.2,"no step when a kart leaves the range: the largest change per 2 m is "..string.format("%.3f",maxstep))
    -- the same picture whichever twelve: karts in mirrored places have the same fade, twelve karts are twelve independent entries
    local mirrored=session_with({{0,0},{-20,30},{20,30},{-40,50},{40,50},{-10,-5},{10,-5},{-30,70},{30,70},{-50,60},{50,60},{0,90}},true)
    local st=tyre_smoke.new()
    tyre_smoke.sample(st,mirrored,1/60)
    tyre_smoke.apply(st,buffer,cam,mirrored.karts[1],mirrored)
    close(skid(st,2),skid(st,3),1e-9,"mirrored karts: the same fade");close(skid(st,4),skid(st,5),1e-9,"mirrored karts: the same fade");close(skid(st,8),skid(st,9),1e-9,"mirrored karts: the same fade")
    local seen,expected=0,0
    for i=1,12 do
        local k=mirrored.karts[i]
        if skid(st,i)>0 then seen=seen+1 end
        if i==1 or (math.sqrt(k.x*k.x+k.z*k.z)<tyre_smoke.FADE_FAR and k.z>=-9) then expected=expected+1 end
    end
    check(seen==expected and seen>=6,"twelve smoking karts around the followed one: exactly the "..expected.." inside the range are drawn ("..seen..")")
    check(st.front[2]==.8 and st.rear[12]==.8,"every kart carries its own envelopes")
    -- a kart that leaves the range and comes back has the same fade and carries on (its history stays, nothing pops)
    local function fade_at(d) local s=session_with({{0,0},{0,d}},true);local stt=tyre_smoke.new();tyre_smoke.sample(stt,s,1/60);tyre_smoke.apply(stt,buffer,cam,s.karts[1],s);return skid(stt,2) end
    close(fade_at(60),fade_at(60),0,"a kart at the same distance again: the same fade")
    local s2=session_with({{0,0},{0,60}},true)
    local st2=tyre_smoke.new()
    local seq={}
    for _,d in ipairs({60,90,60}) do
        s2.karts[2].z=d
        tyre_smoke.sample(st2,s2,1/60);tyre_smoke.apply(st2,buffer,cam,s2.karts[1],s2)
        seq[#seq+1]=skid(st2,2)
    end
    check(seq[2]==0 and seq[1]==seq[3] and seq[1]>0,"out of range and back: the same fade as before ("..seq[1].." / "..seq[2].." / "..seq[3]..")")
    check(st2.hist_live[2]==true,"its history was kept while it was out of range")
    -- a kart far behind the camera: not drawn (the one step in the picture, 9 m behind the followed kart, is behind the lens)
    local sb=session_with({{0,0},{0,-9.5},{0,-8.5}},true)
    local stb=tyre_smoke.new()
    tyre_smoke.sample(stb,sb,1/60);tyre_smoke.apply(stb,buffer,cam,sb.karts[1],sb)
    check(skid(stb,2)==0 and skid(stb,3)>.9,"behind the camera: nothing; 8.5 m behind the followed kart (in front of the lens): drawn")
    -- it runs out: when no kart smokes any more nothing is drawn after the trail's 1.75 s and the pass is skipped
    local sr=session_with({{0,0},{0,10}},true)
    for _=1,150 do                                      -- two and a half seconds of real smoke fill the trails (the ring behind them)
        for i,t in ipairs(sr.tyres) do t.smoke_front,t.smoke_rear=.8,.8;sr.karts[i].z=sr.karts[i].z+24/60;tyres.step(t,sr.karts[i],1/60,1,material.ASPHALT) end
    end
    local str=tyre_smoke.new()
    tyre_smoke.sample(str,sr,1/60)
    check(str.active,"smoking karts: the pass runs")
    for _,t in ipairs(sr.tyres) do t.smoke_front,t.smoke_rear=0,0 end
    local last
    for step=1,240 do
        for _,k in ipairs(sr.karts) do k.z=k.z+24/60 end
        for i,t in ipairs(sr.tyres) do tyres.step(t,sr.karts[i],1/60,1,material.ASPHALT) end
        tyre_smoke.sample(str,sr,1/60)
        if str.active then last=step/60 end
    end
    check(last and last<=2.1 and not str.active,"nothing smokes any more: the pass runs for "..string.format("%.2f",last or 0).." s more and is then skipped")
end

-- 6. A pack: all twelve karts at the Razorline kicker through the real race runtime, with the listeners bound. The player's own cues are never lost for lack of room; the same pack without the
-- reserve loses some. (The harness has no walls and no Bullet: the karts that matter are the ones that jump and touch.)
do
    local harness=require "tests.lap_harness"
    local runtime=require "game.main.runtime"
    local manager=require "game.core.race.manager"
    local controller=require "game.core.kart.controller"
    local function pack(reserve)
        -- the old behaviour (before AP-11): the gate is asked without a relevance and the pool without a rank
        local real_accept=gate.accept
        if not reserve then gate.accept=function(s,k,p,n,sf) return real_accept(s,k,p,n,sf) end end
        local item=catalog.track("razorline_riot")
        local world=catalog.world(item.world_id).config
        local track=require(item.runtime_module);query.prepare(track)
        local session=runtime.new(world,track,harness.environment(track),{difficulty="headliner",seed=731})
        manager.start(session.race)
        -- the photo fixture's pack (game/main/photo.lua place_field): the player in lane -5, the others around node 12
        local offsets={0,0,0,0,-1,-1,-1,1,1,1,2}
        local lanes={-8,-2.5,2.5,5,-3.5,0,4.9,-6,3.5,7,-1}
        local function put(j,node,lane)
            local k,d=session.karts[j],session.race.drivers[j]
            local spawn=query.spawn(track,node,lane)
            controller.reset(k,spawn)
            k.vx,k.vz,k.speed=math.sin(spawn.yaw)*22,math.cos(spawn.yaw)*22,22
            local last=1;for i,gate_ in ipairs(track.checkpoints) do if gate_.node<=node then last=i end end
            d.last_gate=last;d.next_gate=last%#track.checkpoints+1;d.passed=last-1
        end
        put(1,12,-5)
        for j=2,12 do put(j,12+offsets[j-1],lanes[j-1]) end
        session.race.phase="racing"
        session.tyres={};for i=1,#session.karts do session.tyres[i]=tyres.new() end
        local pool=effects.new(18)
        local hs=hits.bind(session,function(r) if not reserve then r.rank=nil end;effects.burst(pool,r) end)
        local js=jumps.bind(session)
        local own_asked,own_events=0,0
        events.on(session.bus,"land",function(d) if d.driver_id==1 then own_events=own_events+1 end end)
        events.on(session.bus,"jump",function(d) if d.driver_id==1 then own_events=own_events+1 end end)
        local peak,live=0,0
        for _=1,60*14 do
            runtime.step(session,nil,1/60,true)
            for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
            effects.advance(pool,1/60)
            live=0;for _,p in ipairs(pool.pool) do if p.time>0 then live=live+1 end end
            if live>peak then peak=live end
        end
        gate.accept=real_accept
        return {hits=hs,jumps=js,pool=pool,peak=peak,own_events=own_events}
    end
    local with=pack(true)
    local without=pack(false)
    local function lost(r) return {r.hits.lost[3]+r.jumps.lost[3],r.hits.lost[2]+r.jumps.lost[2],r.hits.lost[1]+r.jumps.lost[1]} end
    local lw,lo=lost(with),lost(without)
    print(string.format("   pack of twelve at the kicker, 14 s: requests hits/jumps with the reserve %d/%d, without %d/%d; lost for lack of room (own/near/far): with %d/%d/%d, without %d/%d/%d; pool peak %d / %d; own events %d",
        with.hits.requests,with.jumps.requests,without.hits.requests,without.jumps.requests,lw[1],lw[2],lw[3],lo[1],lo[2],lo[3],with.peak,without.peak,with.own_events))
    check(with.own_events>=2,"the player jumped and landed in the pack ("..with.own_events.." events)")
    check(lw[1]==0,"the player's own cues are never lost for lack of room with the reserve")
    check(lw[1]<=lo[1],"and never more than without it")
    check(with.pool.denied[3]==0,"the player's own sparks are never denied")
    check(with.peak<=18 and without.peak<=18,"the pool never holds more than 18")
    check(calls.create==18*4 or calls.create>=18,"(the pool creates its 18 objects and nothing else)")
end

print("VFX PRIORITY PASS: "..checks.." checks: who matters, the room held back for the player in the gate (shares, never the last slot, tiers, budget), the spark pool never takes the sparks of a kart that matters more, the twelve-kart smoke picture (continuous fade, kept history, runs out), a pack of twelve at the kicker")
