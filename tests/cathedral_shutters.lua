-- Cathedral Circuit H3 ORGAN SHUTTERS (Sprint 6 C03-T11): two banks of organ pipes on stone lofts, one on each side of the west run, that close TOGETHER on a marked corridor. Nothing here is a
-- second hazard engine: the phases come from gimmicks.stage/extent, the contact from the real gimmicks.collide (the shared `gate` solid), the picture from the real scene module (environment/life.lua) and
-- the AI's dodge from the real nav.hazard_lane.
-- 1. where (the west run, a straight, clear of every gate, respawn, pad, ramp, shortcut and other trap, well before the pit entry)  2. timing (whole beats, a long warning in which nothing is solid,
-- a heavy slide)  3. fairness (a corridor of at least 10 m stays open, the contact never stops the race)  4. the picture is where the solid is (the pipes' edge IS the footprint's edge)
-- 5. the lamp, the loft and the case  6. the AI keeps to the middle  7. the pair is silent  8. the nearest other trap and the pit entry.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
-- the scene module runs without an engine: the same stand-ins as tests/hazard_contract.lua
local shown={}
local function record(id,property,value) shown[id]=shown[id] or {};shown[id][property]=value end
local function quat(a) return setmetatable({a=a or 0},{__mul=function(x,y) return quat(x.a+y.a) end}) end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
vmath={vector3=vec,vector4=vec,quat=quat,quat_rotation_x=quat,quat_rotation_y=quat,quat_rotation_z=quat}
go={get=function() return 0 end,set=function(url,property,v) record(url,property,v) end,set_position=function(v,id) record(id,'position',v) end,
    set_scale=function(v,id) record(id,'scale',v) end,set_rotation=function(v,id) record(id,'rotation',v) end,set_parent=function() end,animate=function() end,cancel_animations=function() end}
require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
msg={url=function(_,id) return 'model:'..id end,post=function() end}
local made=0
factory={create=function() made=made+1;return made end}
particlefx={play=function() end,stop=function() end,set_constant=function() end}
sys={get_config_string=function(_,default) return default end,get_engine_info=function() return {is_debug=true} end}
package.loaded['game.render.quality']={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=60,deco=1,storm=1} end}
local gimmicks=require 'game.core.track.gimmicks'
local events=require 'game.core.audio.events'
local tuning=require 'game.core.kart.tuning'
local query=require 'game.core.track.query'
local life=require 'game.core.environment.life'
local nav=require 'game.core.ai.navigation'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.cathedral_of_ash.track'
local entries=require 'game.worlds.metal.cathedral_of_ash.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local beat=120/world.music.bpm          -- the Cathedral's beat is the 74 BPM of the Doom Metal: the metal world counts 148 (half-time)
local pair={}
for _,h in ipairs(track.timed_hazards) do if h.id:find('^organ_shutter_') then pair[#pair+1]=h end end
check(#pair==2,'the Cathedral Circuit has two Organ Shutters (H3)')
local a,b=pair[1],pair[2]
local p=track.points[a.node]
local width,shoulder=(p.width or track.width),(p.shoulder or track.shoulder)
local wall=width/2+shoulder-.25
local function frame(q,x,z) return (x-q.x)*math.cos(q.yaw)-(z-q.z)*math.sin(q.yaw),(x-q.x)*math.sin(q.yaw)+(z-q.z)*math.cos(q.yaw) end     -- lateral, forward
local lap=0
for i=1,#track.points do local u,v=track.points[i],track.points[i%#track.points+1];lap=lap+math.sqrt((v.x-u.x)^2+(v.z-u.z)^2) end
local function distance(n0,n1)          -- metres of road between two nodes, the short way round the lap
    local d=0
    for i=math.min(n0,n1),math.max(n0,n1)-1 do local u,v=track.points[i],track.points[i+1];d=d+math.sqrt((v.x-u.x)^2+(v.z-u.z)^2) end
    return math.min(d,lap-d)
end

-- 1. Where: the west run of the final nave, on one node, one shutter on each side, on a straight, clear of everything else.
check(a.node==b.node and a.side==-b.side,'the pair stands on one node, one shutter on each side of the road')
for _,h in ipairs(pair) do
    check(h.kind=='gate' and h.cue=='organ','the Organ Shutters are the shared `gate` solid with the silent organ marker, not a new mechanism ('..h.id..')')
    local zone
    for _,z in ipairs(track.art_zones) do if z.nodes[1]<=h.node and h.node<=z.nodes[2] then zone=z.id end end
    check(zone=='final_nave',h.id..': on the west run of the final nave ('..tostring(zone)..')')
    local turn=0
    for i=h.node-5,h.node+5 do
        local q0,q1,q2=track.points[(i-1)%#track.points+1],track.points[i%#track.points+1],track.points[(i+1)%#track.points+1]
        turn=turn+math.abs(((math.atan2(q2.x-q1.x,q2.z-q1.z)-math.atan2(q1.x-q0.x,q1.z-q0.z))+math.pi)%(2*math.pi)-math.pi)
    end
    check(turn<.02,string.format('%s: on a straight (%.3f rad of turn over 11 nodes)',h.id,turn))
    for _,g in ipairs(track.checkpoints) do check(math.abs(g.node-h.node)>=3,h.id..': three nodes from every gate ('..g.node..')') end
    for _,r in ipairs(track.respawns) do check(math.abs(r.node-h.node)>=3,h.id..': three nodes from every respawn ('..r.node..')') end
    for _,pad in ipairs(track.boost_pads) do if pad.node then check(math.abs(pad.node-h.node)>=10,h.id..': a boost pad is at least 10 nodes away') end end
    for _,ramp in ipairs(track.ramps) do if ramp.node then check(math.abs(ramp.node-h.node)>=20,h.id..': no road ramp within 20 nodes') end end
    for _,route in ipairs(track.shortcuts) do check(h.node<route.node-3 or h.node>route.exit_node+3,h.id..': clear of the shortcut '..route.id) end
    check(h.node>=track.marks.jump_landing+10,h.id..': after the landing of the Bell Tower Jump')
end
local run_up=0
for _,r in ipairs(track.respawns) do if r.kind=='shutter_run' then run_up=r.node end end
check(run_up==a.node-8,'the run-up respawn stands 8 nodes before the pair (the pair\'s window drops the interval respawn that was there)')
check(distance(run_up,a.node)>=40 and distance(run_up,a.node)<=60,'the run-up respawn is 40-60 m before the pair')

-- 2. Timing: whole beats of 74 BPM, a three beat warning in which nothing is solid, both at once, a heavy slide.
check(math.abs(a.period/beat-16)<.02 and math.abs(a.telegraph/beat-3)<.02,'16 beats per cycle, 3 beats of warning')
check((a.offset or 0)==0 and (b.offset or 0)==0,'both shutters run on the same clock: they close together on a corridor, they do not alternate')
for _,key in ipairs({'period','telegraph','strike','extended','retract','creep','length','reach'}) do check(a[key]==b[key],'both shutters have the same '..key) end
local function live_window(h)
    local first,last,live
    live=0
    for t=0,h.period,.005 do
        if gimmicks.extent(h,t+(h.offset or 0))>0 then live=live+.005;first=first or t;last=t end
    end
    return first,last,live
end
local first,last,live=live_window(a)
check(a.telegraph>=1.0,string.format('a warning of %.2f s',a.telegraph))
check(live>=3 and live<=4.5,string.format('closed or closing %.2f s per cycle (3-4.5 s)',live))
check(a.period-live-a.telegraph>=3,string.format('at least 3 s of open road per cycle (%.2f s)',a.period-live-a.telegraph))
local idle=a.period-a.telegraph-a.strike-a.extended-a.retract
check(gimmicks.extent(a,idle+.05)==0 and gimmicks.extent(a,idle+a.telegraph-.01)==0,'nothing is solid through the whole warning')
check(a.creep<=shoulder-.25-.5,'the pipes only creep over the shoulder while they warn (creep '..a.creep..' m, the shoulder is '..(shoulder-.25)..' m)')
check(select(2,gimmicks.piston(a,idle+.05)) and not select(2,gimmicks.piston(a,.05)),'the lamp is lit while the pair warns and dark in the cooldown')
-- the pipes never slam: the speed of the solid's edge, from the real extent, stays under 10 m/s in both directions
local peak,previous=0,0
for t=0,a.period,.01 do
    local e=gimmicks.piston(a,t)*a.reach
    peak=math.max(peak,math.abs(e-previous)/.01);previous=e
end
check(peak<=10 and peak>=3,string.format('the pipes slide at most %.1f m/s (a bank of pipes does not slam, and it is not a crawl)',peak))

-- 3. Fairness: closed, a corridor of at least 10 m stays open in the middle; the real collide never stops a kart that holds it; a kart in a footprint is pushed out, never held.
local free=width-2*(a.reach-(wall-width/2))
check(free>=10 and free<=12,string.format('a corridor of %.2f m of the %.0f m road stays open (10-12 m)',free,width))
check(a.reach>=7 and a.reach<=8,'each shutter covers a margin of the road (reach '..a.reach..' m)')
check(a.penalty==nil and b.penalty==nil,'a shutter is a contact (a push), not a hit with a speed penalty')
local k={x=0,z=0,y=0,vx=0,vz=0,speed=0,yaw=p.yaw,grounded=true}
local session={karts={k},track={points=track.points,width=track.width,shoulder=track.shoulder,timed_hazards=pair},clock={time=0},hazard_hits={{}},zone_state={{}},bus=events.new()}
local hits=0
events.on(session.bus,'hazard_hit',function() hits=hits+1 end)
local function stand(lateral,forward)
    k.x,k.z,k.y=p.x+math.cos(p.yaw)*lateral+math.sin(p.yaw)*(forward or 0),p.z-math.sin(p.yaw)*lateral+math.cos(p.yaw)*(forward or 0),(p.y or 0)+.28
    k.vx,k.vz,k.speed=math.sin(p.yaw)*26,math.cos(p.yaw)*26,26
end
local closed=idle+a.telegraph+a.strike+.3                 -- a moment into the extended stage: both banks stand out
local function touch(lateral,t,forward)
    session.clock.time=t;session.hazard_hits[1]={};hits=0
    stand(lateral,forward)
    local x,z=k.x,k.z
    gimmicks.collide(session,1)
    return k.x~=x or k.z~=z,hits
end
local clear=wall-a.reach-tuning.radius
for _,lateral in ipairs({-clear+.05,-2,0,2,clear-.05}) do
    local moved,h=touch(lateral,closed)
    check(not moved and h==0,string.format('a kart at lateral %.2f m in the open corridor is not touched while both banks stand out',lateral))
end
for _,side in ipairs({1,-1}) do
    local moved,h=touch(side*(clear+.4),closed)
    check(moved and h==1,'a kart whose edge is 0.4 m inside the footprint of the bank on side '..side..' is pushed out and counted once')
    local lateral=side*(wall-a.reach/2)
    local moved2=touch(lateral,idle+a.telegraph*.5)
    check(not moved2,'the same kart is not touched while the pair only creeps (warning)')
    local moved3=touch(lateral,.2)
    check(not moved3,'nor in the cooldown')
    -- a kart that passes the bank's length is not held: 1 m beyond its end along the road is clear
    local moved4=touch(side*(clear+.4),closed,a.length/2+tuning.radius+1)
    check(not moved4,'a kart 1 m past the pipes along the road is not in the footprint')
end
-- the real solid, swept: the band of lateral positions that no bank ever touches is the whole corridor, whatever the clock says
local lo,hi=math.huge,-math.huge
for lateral=-wall,wall,.05 do
    local touched=false
    for t=0,a.period,.1 do if touch(lateral,t) then touched=true;break end end
    if not touched then lo,hi=math.min(lo,lateral),math.max(hi,lateral) end
end
check(hi-lo>=free-2*tuning.radius-.15,string.format('a safe line of %.2f m of kart-centre positions that no phase of the pair ever touches (corridor %.2f m)',hi-lo,free))
check(lo<-4 and hi>4,string.format('the safe line is the middle of the road (%.2f .. %.2f m)',lo,hi))

-- 4. The picture is where the solid is: the pipes' edge nearest the middle of the road IS the edge of the footprint, at every moment it can hurt, and the pipes are parked behind the barrier line.
local STEP=1/60
local function pipes_of(h)
    for _,e in ipairs(entries) do if e.id==h.id..'_pipes' then return e end end
end
local function observer(h)
    local pipes=pipes_of(h)
    local parts={}
    for _,e in ipairs(entries) do if e.environment_animation and e.environment_animation.hazard==h.id then parts[#parts+1]=e end end
    local state=life.new(parts,vec(0,0,0,1),nil,{})
    local node=track.points[h.node]
    local session={track=track,race={paused=false,phase='racing',elapsed=20,drivers={{laps=0,finished=false,position=1}}},humans={{entrant_id=1}},
        karts={{x=node.x,z=node.z,y=node.y or 0,remix_time=0,grounded=true}},clock={time=0},section='chorus',
        world={environment={section_energy={chorus=.1},solo_energy={},remix_energy=1.4},music={bpm=60}}}
    local index
    for i,e in ipairs(parts) do if e.id==pipes.id then index=i end end
    return function(t)
        shown={};session.clock.time=t;life.step(state,session,STEP)
        local item=state.objects[index]
        local v=shown[item.id] and shown[item.id].position
        return v and frame(node,v.x,v.z)
    end
end
for _,h in ipairs(pair) do
    local pipes=pipes_of(h)
    check(pipes~=nil and pipes.asset=='cath-organ-shutter','the pipes of '..h.id..' are the A07 `cath-organ-shutter`, bound to the hazard')
    local c=pipes.environment_animation
    check(c.type=='timed' and c.axis=='x' and c.travel==h.reach and math.abs(c.sign)==1,h.id..': the pipes slide the whole reach on the hazard\'s own clock')
    check(math.abs((pipes.scale or 1)*5.0-h.reach)<.01,h.id..': the bank is modelled 5.0 m wide and scaled to the reach, so closed it fills the footprint exactly')
    local half=2.5*(pipes.scale or 1)
    local want=((p.yaw+math.pi-pipes.yaw+math.pi)%(2*math.pi))-math.pi
    check(math.abs(want)<.08,h.id..': the pipes and their case face the oncoming traffic ('..string.format('%.3f rad off',want)..')')
    local look=observer(h)
    local parked=look(.05)
    check(h.side*parked-half>=wall-.01 and h.side*parked-half<=wall+.15,string.format('%s: parked, the pipes stand behind the barrier line (edge %.2f m, barrier face %.2f m)',h.id,h.side*parked-half,wall))
    local worst,seen=0,0
    for t=idle,h.period,.02 do
        local edge=h.side*look(t)-half
        local extent=gimmicks.extent(h,t)
        if extent>0 then
            seen=seen+1
            worst=math.max(worst,math.abs(edge-(wall-extent)))
        elseif t<idle+h.telegraph then
            check(edge>=wall-h.creep-.01,string.format('%s: while it warns the pipes are over the shoulder by at most the creep (%.2f m)',h.id,wall-edge))
        end
    end
    check(seen>150 and worst<.01,string.format('%s: the edge of the pipes is the edge of the solid at all %d moments it can hurt (worst %.4f m)',h.id,seen,worst))
    local shut=h.side*look(idle+h.telegraph+h.strike+.3)-half
    check(math.abs(shut-(wall-h.reach))<.01,string.format('%s: closed, the pipes end exactly at the footprint (%.2f m)',h.id,shut))
end

-- 5. The lamp, the loft and the case: one lamp on the barrier line before each bank, one loft and one case behind the barrier at it, facing the traffic.
local function entries_of(id,pattern)
    local out={}
    for _,e in ipairs(entries) do if e.environment_animation and e.environment_animation.hazard==id and e.id:find(pattern) then out[#out+1]=e end end
    return out
end
for _,h in ipairs(pair) do
    local beacons=entries_of(h.id,'_beacon$')
    check(#beacons==1 and #entries_of(h.id,'.')==2,h.id..': one lamp and one bank of pipes')
    local e=beacons[1]
    check(e.asset=='cath-beacon-lamp' and e.environment_animation.lamp and e.environment_animation.fixed,h.id..': the lamp is a `lamp` bound to the hazard')
    local bx,bz,near,near_d=e.position[1],e.position[3],nil,math.huge
    for i=h.node-10,h.node do local q=track.points[i];local d=(q.x-bx)^2+(q.z-bz)^2;if d<near_d then near,near_d=i,d end end
    local q=track.points[near]
    local lateral=frame(q,bx,bz)
    local before=distance(near,h.node)
    check(before>=h.length/2+14 and before<=h.length/2+30 and math.abs(h.side*lateral-((q.width or track.width)/2+(q.shoulder or track.shoulder)-.25))<.5,
        string.format('%s: the lamp stands on the barrier line %.1f m before the pipes',h.id,before-h.length/2))
    local loft,case
    for _,l in ipairs(track.landmarks) do
        local lat,fwd=frame(p,l.position.x,l.position.z)
        if math.abs(fwd)<3 and h.side*lat>wall then
            if l.asset:find('cath-organ-loft',1,true) then loft=l;check(math.abs(h.side*lat-(wall+.2))<.05,h.id..': the loft starts 0.2 m behind the barrier line') end
            if l.asset:find('cath-organ-shutter-frame',1,true) then case=l;check(math.abs(h.side*lat-(wall+.2+4.7))<.05,h.id..': the case stands 4.7 m out on the loft') end
        end
    end
    check(loft~=nil and case~=nil,h.id..': a loft and a case stand behind the barrier at the bank')
    check(case.scale and case.scale[1]==1.25,h.id..': the case is the A07 frame at 1.25')
    check(math.abs(((p.yaw+math.pi-case.yaw+math.pi)%(2*math.pi))-math.pi)<.08,h.id..': the case faces the traffic')
    check(math.abs(case.position.y-loft.position.y)<.2,h.id..': the case stands on the deck of the loft')
    check(math.abs(loft.position.y-(p.y or 0))<.05,h.id..': the deck of the loft is the height of the road')
end

-- 6. The AI: it reads the pair through the shared hazard_lane. With both banks closing on its arrival the only open line is the middle; with the pair idle it keeps its lane.
local both=nav.hazard_lane(track,a.node-6,3.0,26,closed-.9)
check(both==0,'a driver that arrives while both banks close takes the middle (lane '..tostring(both)..')')
local idle_lane=nav.hazard_lane(track,a.node-6,3.0,26,idle*.4)
check(idle_lane==3.0,'a driver that arrives at an idle pair keeps its lane ('..tostring(idle_lane)..')')
local far=nav.hazard_lane(track,a.node-20,3.0,26,closed-2.2)
check(far==3.0,'a driver 20 nodes before the pair does not move yet ('..tostring(far)..')')

-- 7. The sound: none. Both banks close on one beat and every cue the Cathedral's bank has is cue-free (rule R11: two sounds of one kind from one place are refused); ambience.lua has an explicit
-- silent branch and tests/audio_hazard_cues.lua knows it.
local ambience_source=assert(io.open('game/core/audio/ambience.lua')):read('*a')
check(ambience_source:find('elseif h.kind=="gate" and h.cue=="organ" then',1,true)~=nil,'an organ gate has its own (silent) branch in the hazard cues')
local cue_source=assert(io.open('tests/audio_hazard_cues.lua')):read('*a')
check(cue_source:find('hazard.kind=="gate" and hazard.cue=="organ" then return {} end',1,true)~=nil,'the cue test knows that the organ shutters play nothing')

-- 8. The nearest other trap is hundreds of metres away (so the pair is a row of its own), and the pit entry is far enough behind it. (C03-T12: Stone Drips are the nearest, about 225 m after the pair,
-- on the last bend; the rule was 250 m while the pair was the last trap of the lap and is 200 m now: a kart that leaves the corridor never meets the next field before it has had a full cycle of 8 s.)
local nearest=math.huge
for _,o in ipairs(track.timed_hazards) do if not o.id:find('^organ_shutter_') then nearest=math.min(nearest,distance(o.node,a.node)) end end
check(nearest>=200,string.format('the nearest other trap is %.0f m of road away (at least 200 m)',nearest))
local entry_gap=distance(a.node,track.pitlane.entry_node)
check(entry_gap>=60,string.format('the pit entry is %.0f m behind the pair (at least 60 m)',entry_gap))
check(distance(a.node,track.marks.finale_chicane)>=150,'the finale chicane is at least 150 m behind the pair')

print('CATHEDRAL SHUTTERS PASS: '..checks..' assertions on placement, timing, fairness, the picture against the solid, the hardware, the AI lane and the silence')
return checks
