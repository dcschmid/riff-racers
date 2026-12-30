-- Visibility LOD of the scenery (Sprint 3, AP-19; docs/engineering/vfx-sprint-3/08-lod-and-budgets.md): the classed props (fire, deco, storm, crowd) of game/core/environment/life.lua are shown inside a reach of 280 m
-- times the tier's `prop_distance`; AP-19 turns the hard pop at that distance into a soft transition (a band of 30 m, a rate limit) and makes the distance the one to the NEAREST human kart
-- (game/core/environment/viewers.lua, also read by fx.lua). Against the REAL life.step, the REAL entries of the five tracks and the REAL fx code. No test here reads the music clock.
--   python3 tools/validation/run_lua.py tests/vfx_lod.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number",(why or "")..": a number is missing ("..tostring(a).." / "..tostring(b)..")");assert(math.abs(a-b)<=(eps or 1e-6),(why or "").." ("..a.." vs "..b..")") end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end,quat_rotation_z=function(a) return quat(0,a) end,
    quat=function() return quat(0,0) end,vector=function(t) return t end}
local sent={}                                        -- (G09) the messages every model component got, in order
msg={url=function(_,id) return id end,post=function(url,message) sent[url]=(sent[url] or "")..message..";" end}
-- the engine as far as the code uses it: the scale every game object got last (a number, or a vector: its y), and every scale write in order
local scales,writes,concerts={}, {}, {}
local function scale_value(v) if type(v)=="table" then return v.y or v.x end return v end
go={PLAYBACK_ONCE_FORWARD=1,PLAYBACK_LOOP_FORWARD=2,PLAYBACK_LOOP_PINGPONG=3,EASING_LINEAR=1,EASING_INOUTSINE=2,
    get=function(_,property) return property=="tint" and vec(1,1,1,1) or 0 end,set=function(id,name,v) if name=="concert" and type(id)=="table" then concerts[id]=v end end,set_position=function() end,set_rotation=function() end,set_parent=function() end,animate=function() end,cancel_animations=function() end,
    set_scale=function(s,id) if type(id)=="table" then scales[id]=scale_value(s);writes[#writes+1]={id=id,scale=scale_value(s)} end end}
require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
local created={}
factory={create=function(url,pos) local o={url=url,x=pos and pos.x,z=pos and pos.z};created[#created+1]=o;return o end}
local plays={}
particlefx={play=function(o) plays[o]=(plays[o] or 0)+1;o.playing=true end,stop=function(o) o.playing=false end,set_constant=function() end}
sys={get_config_string=function(_,default) return default end,get_engine_info=function() return {is_debug=true} end}
local tier={prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=60,deco=1,storm=1}
package.loaded["game.render.quality"]={current=function() return tier end}
package.loaded["game.core.preferences.runtime"]={get=function() return false end}
local viewers=require "game.core.environment.viewers"
local life=require "game.core.environment.life"
local fx=require "game.core.environment.fx"
local catalog=require "game.content.catalog"
local IDS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local WORLD={iron_chorus="game.worlds.metal.life",razorline_riot="game.worlds.metal.razorline_riot.life",cathedral_of_ash="game.worlds.metal.cathedral_of_ash.life",
    machine_reign="game.worlds.metal.machine_reign.life",frostfire_run="game.worlds.metal.frostfire_run.life"}
local function dist(ax,az,bx,bz) return math.sqrt((ax-bx)^2+(az-bz)^2) end

local function make_session(track,humans)
    local drivers={};for i=1,12 do drivers[i]={laps=0,finished=false,position=i} end
    local karts={};for i=1,12 do karts[i]={x=1e5+i*4,z=1e5,y=0,remix_time=0,grounded=true} end
    local list={}
    for _,id in ipairs(humans or {1}) do list[#list+1]={entrant_id=id} end
    return {track=track,race={paused=false,phase="racing",elapsed=20,drivers=drivers},humans=list,karts=karts,clock={time=0},
        world={environment={section_energy={chorus=.5},solo_energy={}},music={bpm=148}},section="chorus"}
end
local function place(s,id,x,z) s.karts[id].x=x;s.karts[id].z=z end

-- 1. The viewers: single player = exactly kart 1 (so every distance is what it was), co-op = both humans, a capture target = that kart, no humans = kart 1; the list is reused.
do
    local s=make_session({id="x"},{1})
    local list,n=viewers.list(s)
    check(n==1 and list[1]==s.karts[1],"single player: the viewer is kart 1")
    local s2=make_session({id="x"},{1,2})
    local l2,n2=viewers.list(s2)
    check(n2==2 and l2[1]==s2.karts[1] and l2[2]==s2.karts[2],"co-op: both human karts are viewers")
    s2.devcap_target=5
    local l3,n3=viewers.list(s2,l2)
    check(n3==1 and l3==l2 and l3[1]==s2.karts[5] and l3[2]==nil,"a capture target is the only viewer, and the list is the same table, trimmed")
    local s3=make_session({id="x"},{});s3.humans=nil
    local l4,n4=viewers.list(s3)
    check(n4==1 and l4[1]==s3.karts[1],"no humans: kart 1")
    local s4=make_session({id="x"},{7})
    local l5,n5=viewers.list(s4)
    check(n5==1 and l5[1]==s4.karts[7],"a human that is not kart 1 is the viewer")
    place(s2,1,0,0);place(s2,2,300,0)
    local lst,cnt=viewers.list(make_session({id="x"},{1,2}))
    lst[1].x,lst[1].z,lst[2].x,lst[2].z=0,0,300,0
    close(viewers.d2(lst,cnt,290,0),100,1e-9,"the squared distance to the nearest of two viewers")
    local who,dd=viewers.nearest(lst,cnt,10,0)
    check(who==lst[1] and dd==100,"the nearest viewer and its squared distance")
end

-- 2. The reach, the band and the rate limit, with the REAL life.step and the real entries of Cathedral (crowd, flames, deco, native sweeps).
local track=require(catalog.track("cathedral_of_ash").runtime_module)
local entries=require(WORLD.cathedral_of_ash)
-- (Cathedral's own flames, `flame-nave`, are no class: they are never thinned by distance. The class `fire` is Iron Chorus's `flame-big` and the like.)
local CLASS_TRACK={crowd="cathedral_of_ash",deco="cathedral_of_ash",fire="iron_chorus"}
local function first_of(class)
    local list=require(WORLD[CLASS_TRACK[class]])
    for i,e in ipairs(list) do if life.class(e.asset)==class and not (e.environment_animation and e.environment_animation.type=="timed") then return i,e end end
end
local function track_of(class) return require(catalog.track(CLASS_TRACK[class]).runtime_module) end
local function fresh(only)
    scales,writes,created={}, {}, {}
    local list=only or entries
    local state=life.new(list,vmath.vector4(.3,.3,.4,1),nil,{})
    return state
end
local function step(state,s,frames)
    for _=1,frames or 1 do s.clock.time=s.clock.time+1/60;life.step(state,s,1/60) end
end
for _,class in ipairs({"crowd","fire","deco"}) do
    local i,e=first_of(class)
    check(e~=nil,"Cathedral has a "..class.." prop")
    local one={e}
    local state=fresh(one)
    local item=state.objects[1]
    local base=e.scale or 1
    local tk=track_of(class)
    local s=make_session(tk,{1})
    local function at(d) place(s,1,e.position[1]+d,e.position[3]) end
    -- inside the inner reach: full size, never hidden
    at(100);step(state,s,3)
    -- (a flickering flame sways by up to a fifth around its size, a crowd block does not: the size within a fifth of its own is full size)
    check(item.hidden==false and (scales[item.id]==nil or math.abs(scales[item.id]/base-1)<=.25) and item.lod==1,class..": 100 m away: full size ("..tostring(scales[item.id])..")")
    -- far beyond the reach: hidden (scale .001), as before
    at(400);step(state,s,40)
    check(item.hidden==true and scales[item.id]==.001,class..": 400 m away: hidden as before")
    check(sent[item.model]=="disable;",class..": and its model disabled, once ("..tostring(sent[item.model])..")")
    at(100);step(state,s,40)
    check(item.hidden==false and sent[item.model]=="disable;enable;",class..": back in reach: enabled again, once ("..tostring(sent[item.model])..")")
    at(400);step(state,s,40);life.reset(state);at(100);step(state,s,3)
    check(sent[item.model]=="disable;enable;disable;enable;",class..": a restart beside a hidden prop shows it again ("..tostring(sent[item.model])..")")
    -- in the middle of the band: about half size, shown
    local state2=fresh(one);local item2=state2.objects[1]
    local s2=make_session(tk,{1})
    place(s2,1,e.position[1]+265,e.position[3])        -- 280 m reach, 30 m band: 15 m from the edge = the middle (smoothstep .5)
    step(state2,s2,2)
    check(item2.hidden==false and math.abs(item2.lod-.5)<1e-9,class..": 15 m inside the edge of the reach: half size ("..tostring(item2.lod)..")")
end

-- 2b. A prop with a NATIVE animation never sets its own scale: in the band the LOD sets it every frame (half size in the middle), and it goes back to its own size when the kart returns.
do
    local list=require(WORLD.cathedral_of_ash)
    local e
    for _,en in ipairs(list) do if life.class(en.asset) and life.class(en.asset)~="crowd" and en.environment_animation and (en.environment_animation.type=="sweep" or en.environment_animation.type=="rotate") then e=en;break end end
    check(e~=nil,"Cathedral has a classed prop with a native animation")
    local state=fresh({e});local item=state.objects[1]
    check(item.native~=nil,"it runs on a native animation")
    local s=make_session(track,{1})
    place(s,1,e.position[1]+265,e.position[3]);step(state,s,3)
    close(scales[item.id],(e.scale or 1)*.5,1e-9,"native prop in the middle of the band: half its own size")
    place(s,1,e.position[1]+50,e.position[3]);step(state,s,40)
    close(scales[item.id],(e.scale or 1),1e-9,"native prop back inside: its own size")
    check(item.lod==1 and item.banded==false,"and no longer banded")
end

-- 3. No pop: a kart that drives out and back in at 60 m/s: the size changes by at most the rate limit from one frame to the next, and ends where the old rule would have it.
for _,class in ipairs({"crowd","fire"}) do
    local i,e=first_of(class)
    local state=fresh({e});local item=state.objects[1]
    local s=make_session(track_of(class),{1})
    local worst,last=0,1
    local seen_hidden,seen_full=false,false
    local d=100
    for frame=1,60*14 do
        d=frame<=60*7 and 100+frame/60*60 or 100+(60*14-frame)/60*60        -- out to 520 m in seven seconds, and back
        place(s,1,e.position[1]+d,e.position[3])
        step(state,s,1)
        local v=item.hidden and 0 or (item.lod or 1)
        worst=math.max(worst,math.abs(v-last));last=v
        if item.hidden then seen_hidden=true end
        if v==1 and frame>60*7 then seen_full=true end
    end
    check(worst<=1/60*4+1e-9,string.format("%s: driving out and back at 60 m/s: no frame changes the size by more than the rate limit (%.4f)",class,worst))
    check(seen_hidden and seen_full and item.lod==1 and not item.hidden,class..": it was hidden far away and is back at full size")
end

-- 4. A quality tier or an AUTO pressure step moves the reach of a whole ring of props at once: they shrink away in a quarter of a second, not in one frame; coming back they grow.
do
    local i,e=first_of("crowd")
    local state=fresh({e});local item=state.objects[1]
    local s=make_session(track,{1})
    place(s,1,e.position[1]+200,e.position[3])
    step(state,s,3)
    check(item.lod==1,"200 m away on HIGH: full size")
    tier.prop_distance=.6                                -- PERFORMANCE: a reach of 168 m
    local worst,prev,frames_to_hide=0,1,nil
    for f=1,40 do
        step(state,s,1)
        worst=math.max(worst,math.abs(item.lod-prev));prev=item.lod
        if item.hidden and not frames_to_hide then frames_to_hide=f end
    end
    tier.prop_distance=1
    check(worst<=1/60*4+1e-9,"a tier change: the size changes by at most the rate limit per frame ("..string.format("%.4f",worst)..")")
    check(frames_to_hide and frames_to_hide>=10 and frames_to_hide<=20,"and the prop is gone after about a quarter of a second ("..tostring(frames_to_hide).." frames)")
    step(state,s,40)
    check(item.lod==1 and not item.hidden and scales[item.id]==(e.scale or 1),"the tier back: it grows back to its own size")
end

-- 5. Re-entry into the field of view, and the jitter at the edge: a kart parked at the edge, its position jittering by half a metre: no flapping (the old rule toggled the prop every frame).
do
    local i,e=first_of("fire")
    local ft=track_of("fire")
    local state=fresh({e});local item=state.objects[1]
    local s=make_session(ft,{1})
    local toggles,was=0,nil
    local biggest=0
    local last=0                                         -- (the prop starts out of reach: hidden)
    for frame=1,600 do
        place(s,1,e.position[1]+280+((frame%2==0) and .5 or -.5),e.position[3])      -- right on the edge of the reach
        step(state,s,1)
        if was~=nil and item.hidden~=was then toggles=toggles+1 end
        was=item.hidden
        local v=item.hidden and 0 or item.lod
        biggest=math.max(biggest,math.abs(v-last));last=v
    end
    check(toggles<=2,"a kart parked on the edge of the reach, jittering by half a metre: the prop is hidden or shown at most twice in 600 frames ("..toggles..")")
    check(biggest<.06,"and never changes its size by more than a few percent in a frame ("..string.format("%.4f",biggest)..")")
    -- a cut (a respawn, a Riff Rewind clip): the kart jumps next to a hidden prop: it grows into place, it does not pop, and ends at its own size
    local state2=fresh({e});local item2=state2.objects[1]
    local s2=make_session(ft,{1})
    place(s2,1,e.position[1]+600,e.position[3]);step(state2,s2,30)
    check(item2.hidden,"far away: hidden")
    place(s2,1,e.position[1]+20,e.position[3])
    local sizes={}
    for f=1,30 do step(state2,s2,1);sizes[f]=scales[item2.id] end
    local jump=0
    for f=2,30 do jump=math.max(jump,math.abs(sizes[f]-sizes[f-1])) end
    check(jump<=(e.scale or 1)*(4/60*1.1+.03) and math.abs(sizes[30]/(e.scale or 1)-1)<=.25 and not item2.hidden,"re-entry after a cut: it grows into place in a quarter of a second and ends at its own size ("..string.format("%.2f of %.2f",sizes[30],e.scale or 1)..")")
    -- a restart takes the distance as it is (no prop shrinks or grows into place)
    place(s2,1,e.position[1]+600,e.position[3]);step(state2,s2,30)
    life.reset(state2)
    place(s2,1,e.position[1]+20,e.position[3]);step(state2,s2,1)
    check(item2.lod==1 and not item2.hidden,"after a restart the first frame already has the right size")
end

-- 6. Single player is what it was: for EVERY classed prop of the five tracks, at the start grid, the new rule hides exactly the props the old rule hid and shows exactly those it showed, apart from the 30 m band.
for _,id in ipairs(IDS) do
    local tr=require(catalog.track(id).runtime_module)
    local list=require(WORLD[id])
    local state=fresh(list)
    local s=make_session(tr,{1})
    local spawn=tr.points[tr.spawns[1].node]
    place(s,1,spawn.x,spawn.z)
    step(state,s,40)
    local classed,mismatch,banded=0,0,0
    for _,item in ipairs(state.objects) do
        if item.class then
            classed=classed+1
            local p=item.config.position
            local d=dist(p[1],p[3],spawn.x,spawn.z)
            if d>=250 and d<280 then banded=banded+1
            else
                local old_shown=d<280 and item.rank<=({crowd=1,deco=tier.deco,storm=tier.storm,fire=tier.fire})[item.class]
                if old_shown==item.hidden then mismatch=mismatch+1 end
                if old_shown then check(item.lod==1,id..": a prop inside the inner reach is at full size") end
            end
        end
    end
    check(classed>0 and mismatch==0,string.format("%s: at the start grid, %d classed props, %d in the band, the others exactly as the old rule (%d differ)",id,classed,banded,mismatch))
end

-- 7. The warning signals and the other unclassed props are never touched by the LOD: the hazard lamps, beacons and gate lamps (timed or blinking) have no class, so no distance ever hides or shrinks them.
for _,id in ipairs(IDS) do
    local tr=require(catalog.track(id).runtime_module)
    local list=require(WORLD[id])
    local state=fresh(list)
    local s=make_session(tr,{1})
    place(s,1,1e5,1e5)                                   -- the viewer is somewhere else entirely: every prop is far away
    step(state,s,60)
    local checked=0
    for _,item in ipairs(state.objects) do
        local asset=item.config.asset or ""
        if asset:find("beacon") or asset:find("gate%-lamp") or (item.config.environment_animation and item.config.environment_animation.type=="timed") then
            checked=checked+1
            check(item.class==nil and not item.hidden and item.lod==nil,id..": "..asset.." is a warning or a hazard: never hidden or shrunk by distance")
        end
    end
    check(checked>0,id..": "..checked.." warning or hazard props checked")
end

-- 8. Co-op: the second player's surroundings are alive too. A prop far from player 1 and next to player 2 is shown; with one human it is hidden. A tight field of twelve karts changes nothing: only humans are viewers.
do
    local i,e=first_of("crowd")
    local s=make_session(track,{1,2})
    place(s,1,e.position[1]+900,e.position[3]);place(s,2,e.position[1]+30,e.position[3])
    local state=fresh({e});local item=state.objects[1]
    step(state,s,40)
    check(not item.hidden and item.lod==1,"co-op: a prop 30 m from player 2 (900 m from player 1) is shown")
    local solo=make_session(track,{1})
    place(solo,1,e.position[1]+900,e.position[3]);place(solo,2,e.position[1]+30,e.position[3])
    local state2=fresh({e});local item2=state2.objects[1]
    step(state2,solo,40)
    check(item2.hidden,"single player with the same karts: hidden (kart 2 is an AI kart, not a viewer)")
    -- twelve karts bunched next to the prop, all AI but the first, which is far: the prop stays hidden (the AI karts are no cameras)
    local pack=make_session(track,{1})
    for k=2,12 do place(pack,k,e.position[1]+10+k,e.position[3]) end
    place(pack,1,e.position[1]+900,e.position[3])
    local state3=fresh({e});local item3=state3.objects[1]
    step(state3,pack,40)
    check(item3.hidden,"a tight field of AI karts beside a prop does not show it: the human's view decides")
end

-- 8b. A lower tier shows every stand: its share of the crowd is taken off inside the stands, person by person (`session.stands.share`, game/render/crowd.vp), never as an empty stand between two full ones.
do
    local list={}
    for _,en in ipairs(require(WORLD.cathedral_of_ash)) do if life.class(en.asset)=="crowd" then list[#list+1]=en end end
    local state=fresh(list)
    local s=make_session(track,{1})
    tier.crowd=.35
    place(s,1,list[1].position[1]+20,list[1].position[3]);step(state,s,3)
    local shown,near=0,0
    for _,item in ipairs(state.objects) do
        local p=item.config.position
        if dist(p[1],p[3],list[1].position[1]+20,list[1].position[3])<250 then near=near+1;if not item.hidden and item.lod==1 then shown=shown+1 end end
    end
    tier.crowd=1
    check(near>=8 and shown==near,string.format("the lowest tier shows every stand in reach (%d of %d)",shown,near))
    close(s.stands.share,.35,1e-9,"and a third of the people on each")
end

-- 9. fx.lua: the flames and plumes near player 2 play in co-op (the nearest viewer decides), nothing else changes, and the emitter budget holds.
do
    local id="cathedral_of_ash"
    local list=entries
    local function emitters_for(humans,positions)
        plays={};created={}
        local state=fx.new(list,nil,nil,{})
        local s=make_session(track,humans)
        for k,pos in pairs(positions) do place(s,k,pos[1],pos[2]) end
        s.clock={time=0}
        for _=1,60 do fx.step(state,s,1/60) end
        local n=0
        for o,c in pairs(plays) do n=n+1 end
        return n,state
    end
    local flame
    for _,e in ipairs(list) do if e.asset=="smoke-plume" then flame=e;break end end      -- Sprint 6 C03-T02: the nave flames are candle lights without embers and smoke, the ruin plumes are the Cathedral's fx sources
    local far={1e5,1e5}
    local n_solo=emitters_for({1},{[1]=far,[2]={flame.position[1]+10,flame.position[3]}})
    local n_coop=emitters_for({1,2},{[1]=far,[2]={flame.position[1]+10,flame.position[3]}})
    check(n_solo==0,"single player, the human far away: no emitter plays at the flames beside an AI kart")
    check(n_coop>0,"co-op, player 2 beside the flames: they play ("..n_coop..")")
    local n_one=emitters_for({1},{[1]={flame.position[1]+10,flame.position[3]}})
    local n_two=emitters_for({1,2},{[1]={flame.position[1]+10,flame.position[3]},[2]={flame.position[1]+12,flame.position[3]}})
    check(n_one==n_two and n_one>0,"two players on the same spot: exactly the effects of one ("..n_one.." / "..n_two..")")
    -- the emitter budget (26 effects of 2 emitters = 52) holds with two viewers far apart on the densest track
    local densest,most=nil,0
    for _,tid in ipairs(IDS) do
        local count=0
        for _,e in ipairs(require(WORLD[tid])) do if e.asset and (e.asset:find("^flame") or e.asset=="smoke-plume" or e.asset=="ambient-sparks" or e.asset=="ember-riot") then count=count+1 end end
        if count>most then densest,most=tid,count end
    end
    local tr=require(catalog.track(densest).runtime_module)
    local l2=require(WORLD[densest])
    plays={};created={}
    local state=fx.new(l2,nil,nil,{})
    local s=make_session(tr,{1,2})
    local a,b=tr.points[1],tr.points[math.floor(#tr.points/2)]
    place(s,1,a.x,a.z);place(s,2,b.x,b.z)
    for _=1,120 do fx.step(state,s,1/60) end
    local running=0
    for _,src in ipairs(state.sources) do if src.playing then running=running+1 end end
    check(running*2<=52,string.format("%s with two players far apart: %d effects = %d emitters of the 52 allowed",densest,running,running*2))
    check(running>0,densest..": and effects do run")
end

-- 10. The development switch racing.cap_lod_hard=1 gives the hard edge of before AP-19 in the same build (for A/B runs): full size to the edge, gone beyond it, in one frame. In a release it is inert.
do
    local i,e=first_of("crowd")
    local function run_with(hard,channel)
        local real=sys.get_config_string
        sys.get_config_string=function(key,default)
            if key=="racing.cap_lod_hard" and hard then return "1" end
            if key=="release.channel" and channel then return channel end
            return default
        end
        local state=fresh({e});local item=state.objects[1]
        sys.get_config_string=real
        local s=make_session(track_of("crowd"),{1})
        place(s,1,e.position[1]+270,e.position[3]);step(state,s,3)
        local at270=item.lod
        place(s,1,e.position[1]+290,e.position[3]);step(state,s,1)
        return at270,item.hidden,item.lod
    end
    local lod270,hidden290,lod290=run_with(true,"dev")
    check(lod270==1 and hidden290==true,"hard LOD: full size at 270 m and gone the very next frame at 290 m (the old rule)")
    local soft270,soft_hidden=run_with(false,"dev")
    check(soft270<1 and soft270>0 and soft_hidden==false,"the soft LOD in the same place: in the band at 270 m, still shown a frame after 290 m")
    local rel270=run_with(true,"stable")
    check(rel270<1 and rel270>0,"in a release build the switch is inert")
end

print(string.format("vfx_lod PASS: %d checks",checks))
