-- Sprint 6 C03-T09: the bell that you SEE is the bell that HITS. A swinging hazard has two halves: gimmicks.swing_state says where the head is (forward metres along the road, height of the rim),
-- and the scene module (environment/life.lua) turns the model about its own x axis by the same angle. Both must put the head on the same side of the pivot line: a positive angle moves it forward.
-- The Cathedral's pendulum faced forward and had no `sign`, so the visible bell swung against the one that struck (a kart was hit by a bell that hung seven metres behind its picture).
-- Nothing here is a second hazard engine: the rotation is the one the real scene module sets, run with real quaternions; the logic is gimmicks.swing_state.
--   luajit -e 'package.path="./?.lua;"..package.path' tests/hazard_orientation.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
-- real quaternions (x,y,z,w), Hamilton product: (a*b) turns by b first and then by a, like Defold's
local quat_meta={}
local function quat(x,y,z,w) return setmetatable({x=x,y=y,z=z,w=w},quat_meta) end
quat_meta.__mul=function(a,b)
    return quat(a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w,a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z)
end
local function rotate(q,v)          -- v' = q v q^-1
    local p=quat(v[1],v[2],v[3],0)
    local inverse=quat(-q.x,-q.y,-q.z,q.w)
    local r=q*p*inverse
    return {r.x,r.y,r.z}
end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
vmath={vector3=vec,vector4=vec,quat=quat,
    quat_rotation_x=function(a) return quat(math.sin(a/2),0,0,math.cos(a/2)) end,
    quat_rotation_y=function(a) return quat(0,math.sin(a/2),0,math.cos(a/2)) end,
    quat_rotation_z=function(a) return quat(0,0,math.sin(a/2),math.cos(a/2)) end}
local shown={}
local function record(id,property,value) shown[id]=shown[id] or {};shown[id][property]=value end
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
local query=require 'game.core.track.query'
local life=require 'game.core.environment.life'
local TRACKS={{'iron_chorus','game.worlds.metal.'},{'razorline_riot','game.worlds.metal.razorline_riot.'},{'cathedral_of_ash','game.worlds.metal.cathedral_of_ash.'},
    {'machine_reign','game.worlds.metal.machine_reign.'},{'frostfire_run','game.worlds.metal.frostfire_run.'}}
local STEP=1/60

-- Run the scene module on `parts` at race time t and return what it did to every object.
local function scene(track,parts,t,at,opts)
    opts=opts or {}
    shown={}
    local state=life.new(parts,vec(0,0,0,1),nil,{})
    local node=track.points[at]          -- the followed kart stands at the hazard: the scene module only moves what is near it
    local session={track=track,race={paused=false,phase='racing',elapsed=20,drivers={{laps=0,finished=false,position=1}}},humans={{entrant_id=1}},
        karts={{x=node.x,z=node.z,y=node.y or 0,remix_time=0,grounded=true}},clock={time=t},section='chorus',
        world={environment={section_energy={chorus=.1},solo_energy={},remix_energy=1.4},music={bpm=opts.bpm or 74}}}
    for _=1,opts.warm or 0 do life.step(state,session,opts.dt or STEP) end          -- earlier frames of another length: the picture must not depend on them
    life.step(state,session,opts.dt or STEP)
    local out={}          -- what was done to each entry, by the id of the entry (the scene module's own item ids are the factory's)
    for _,item in ipairs(state.objects) do
        local own,model=shown[item.id] or {},shown[item.model] or {}
        out[item.config.id]={rotation=own.rotation,position=own.position,scale=own.scale,tint=model.tint}
    end
    return out
end

-- Where the head hangs, along the road from the pivot line, according to the scene module: the model's hanging axis (0,-1,0) turned by the rotation the module set.
local function seen_forward(track,h,entry,t)
    local drawn=scene(track,{entry},t,h.node)
    local q=drawn[entry.id] and drawn[entry.id].rotation
    if not q then return nil end
    local d=rotate(q,{0,-1,0})
    local p=track.points[h.node]
    return d[1]*math.sin(p.yaw)+d[3]*math.cos(p.yaw)
end
local function swing_entries(track,entries)
    local out={}
    for _,e in ipairs(entries) do
        local c=e.environment_animation
        if c and c.type=='timed' and c.swing then
            for _,h in ipairs(track.timed_hazards or {}) do if h.id==c.hazard and h.kind=='swing' then out[#out+1]={h=h,entry=e} end end
        end
    end
    return out
end
-- The first disagreement between the picture and the hazard over one period, as text; nil when they agree.
local function disagreement(track,h,entry)
    for t=0,h.period,h.period/48 do
        local along=gimmicks.swing_state(h,t)
        local forward=seen_forward(track,h,entry,t)
        if not forward then return 'no rotation was set' end
        if math.abs(forward*h.arm-along)>.01 then return string.format('t=%.2f s: the bell hangs %.2f m along the road in the picture and %.2f m in the hazard',t,forward*h.arm,along) end
    end
end

local swings=0
for _,item in ipairs(TRACKS) do
    local track,entries=require(item[2]..'track'),require(item[2]..'life')
    query.prepare(track)
    for _,s in ipairs(swing_entries(track,entries)) do
        swings=swings+1
        local text=disagreement(track,s.h,s.entry)
        check(text==nil,item[1]..'/'..s.h.id..': '..tostring(text))
        -- the test would notice the old mistake: the same entry without its sign, or turned the wrong way, is a bell that swings against its collision
        local wrong={};for k,v in pairs(s.entry) do wrong[k]=v end
        wrong.environment_animation={};for k,v in pairs(s.entry.environment_animation) do wrong.environment_animation[k]=v end
        wrong.environment_animation.sign=-(s.entry.environment_animation.sign or 1)
        check(disagreement(track,s.h,wrong)~=nil,item[1]..'/'..s.h.id..': a mirrored copy is not reported')
    end
end
check(swings>=3,'the check covered the pendulum and both hammers ('..swings..' swinging hazards)')

-- The Cathedral's bell: the cues that need no sound follow the same bell.
local cathedral=require 'game.worlds.metal.cathedral_of_ash.track'
local entries=require 'game.worlds.metal.cathedral_of_ash.life'
query.prepare(cathedral)
local bell
for _,h in ipairs(cathedral.timed_hazards) do if h.id=='bell_pendulum' then bell=h end end
check(bell and bell.kind=='swing' and not bell.telegraph,'the Cathedral has a free pendulum')
local parts={}
for _,e in ipairs(entries) do if e.environment_animation and e.environment_animation.hazard==bell.id then parts[e.id]=e end end
local shadow,beacon=parts.bell_pendulum_shadow,parts.bell_pendulum_beacon
check(parts.bell_pendulum and shadow and beacon,'the bell has its pendulum, its shadow patch and its beacon')
local node=cathedral.points[bell.node]
local function frame(x,z) return (x-node.x)*math.sin(node.yaw)+(z-node.z)*math.cos(node.yaw),(x-node.x)*math.cos(node.yaw)-(z-node.z)*math.sin(node.yaw) end
local live,warned,dark=0,0,0
local patch_min,patch_max=math.huge,0
for t=0,bell.period*2,STEP do
    local along=gimmicks.swing_state(bell,t)
    -- the shadow patch lies on the road straight under the bell, in the node frame of the hazard
    local drawn=scene(cathedral,{shadow},t,bell.node)
    local p=drawn[shadow.id].position
    local forward,lateral=frame(p.x,p.z)
    check(math.abs(forward-along)<.01 and math.abs(lateral-bell.lateral)<.01,string.format('t=%.2f: the patch is %.2f m forward / %.2f m lateral, the bell %.2f / %.2f',t,forward,lateral,along,bell.lateral))
    local size=drawn[shadow.id].scale
    patch_min,patch_max=math.min(patch_min,size),math.max(patch_max,size)
    -- the beacon is lit exactly while the bell can hurt and for `lead` seconds before
    local lamp=scene(cathedral,{beacon},t,bell.node)
    local tint=lamp[beacon.id].tint
    check(tint~=nil,'the beacon was set at t='..t)
    local lit=tint.x>.5
    local active=gimmicks.extent(bell,t)>0
    local arriving=not active and gimmicks.extent(bell,t+bell.lead)>0
    check(lit==(active or arriving),string.format('t=%.2f: beacon lit=%s, bell active=%s arriving=%s',t,tostring(lit),tostring(active),tostring(arriving)))
    if active then live=live+1 elseif arriving then warned=warned+1 else dark=dark+1 end
end
check(live>0 and warned>0 and dark>0,'over two periods the bell is active, warned about and quiet ('..live..'/'..warned..'/'..dark..' frames)')
check(math.abs(warned*STEP/4-bell.lead)<.05,'each of the four low passes is announced for `lead` seconds')
check(patch_max/patch_min>=3,'the patch is at least three times as big while the bell hurts as while it is high ('..patch_max..'/'..patch_min..')')
-- while the bell can hurt, the patch is the whole footprint of the hit: the reach of the bell plus the radius of a kart, as wide as the model is
local tuning=require 'game.core.kart.tuning'
check((shadow.scale or 1)*5.7/2>=bell.radius+tuning.radius-.3,'the patch reaches the edge of the footprint')
-- Timing is the race clock and nothing else: the same moment gives the same bell, patch and beacon at any music tempo, after any history of frames, and the hazard logic never plays a sound.
-- (The toll of the bell is derived from the same clock by audio/ambience.lua: it reacts to the bell, the bell never waits for it.)
local function signature(drawn)
    local out={}
    for _,id in ipairs({'bell_pendulum','bell_pendulum_shadow','bell_pendulum_beacon'}) do
        local d=drawn[id] or {}
        local q,pos,tint=d.rotation,d.position,d.tint
        out[#out+1]=table.concat({q and string.format('%.5f,%.5f,%.5f,%.5f',q.x,q.y,q.z,q.w) or '-',pos and string.format('%.4f,%.4f,%.4f',pos.x,pos.y,pos.z) or '-',tostring(d.scale and string.format('%.5f',d.scale)),tint and string.format('%.3f',tint.x) or '-'},'|')
    end
    return table.concat(out,';')
end
local all={parts.bell_pendulum,shadow,beacon}
for _,t in ipairs({0,.31,.81,1.14,1.62,2.4,3.1}) do
    local reference=signature(scene(cathedral,all,t,bell.node))
    check(reference==signature(scene(cathedral,all,t,bell.node,{bpm=190})),string.format('t=%.2f: another music tempo changes the bell, patch or beacon',t))
    check(reference==signature(scene(cathedral,all,t,bell.node,{warm=5,dt=.05})),string.format('t=%.2f: the history of the frames changes the bell, patch or beacon',t))
end
-- The patch needs nothing but the points of the track: an unprepared track (the raw generated table, as several scene tests pass it) gives the same ground point as a prepared one.
local raw={points={}}
for i,p in ipairs(cathedral.points) do raw.points[i]={x=p.x,y=p.y,z=p.z} end
for _,t in ipairs({0,.2,.4,.81,1.2,1.62,2.0,2.43,3.0}) do
    local ax,ay,az=gimmicks.swing_ground(cathedral,bell,t)
    local bx,by,bz=gimmicks.swing_ground(raw,bell,t)
    check(math.abs(ax-bx)<1e-6 and math.abs(ay-by)<1e-6 and math.abs(az-bz)<1e-6,string.format('t=%.2f: the patch depends on prepared track fields',t))
end
local function source(path) local f=assert(io.open(path));local text=f:read('*a');f:close();return text end
local logic=source('game/core/track/gimmicks.lua')
check(not logic:find('sound%.') and not logic:find('audio%.play') and not logic:find('audio%.service') and not logic:find('audio%.voices'),'the hazard logic plays and reads no sound')
check(not logic:find('remix') and not logic:find('presentation') and not logic:find('energy'),'the hazard logic reads no music state')
print(string.format('hazard orientation OK: %d checks, %d swinging hazards, the bell warns %.3f s ahead',checks,swings,bell.lead))
