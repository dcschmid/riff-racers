-- The GPU side of the weather without an engine: what the render script reads from the weather (rain and snow volumes, wheel spray and splashes for twelve karts,
-- tyre marks), the puddles and the roofed places. The shaders themselves are checked by the native probes and screenshots; here the data that reaches them is.
-- The Defold API is mocked. `python3 tools/validation/run_lua.py tests/weather_gpu.lua`.
local saved={}
for _,name in ipairs({"vmath","render","buffer","resource","go","hash"}) do saved[name]=_G[name] end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end}
render={constant_buffer=function() return {} end}
hash=function(s) return s end
local stored,uploads={},0
buffer={VALUE_TYPE_FLOAT32=1,create=function(n,streams) local b={n=n,streams={}};for _,s in ipairs(streams) do b.streams[s.name]={} end;return b end,
    get_stream=function(b,name) return b.streams[name] end}
resource={create_buffer=function(path,t) stored[path]=t.buffer;return path end,get_buffer=function(path) return stored[path] end,set_buffer=function() uploads=uploads+1 end}
go={set=function() end}
local tier={rain=1,particles=1}
local saved_quality=package.loaded["game.render.quality"]
package.loaded["game.render.quality"]={current=function() return tier end}
for _,name in ipairs({"game.render.weather_fx","game.render.weather_spray","game.render.weather_marks","game.core.weather.puddles","game.core.weather.shelter"}) do package.loaded[name]=nil end
local fx=require "game.render.weather_fx"
local spray=require "game.render.weather_spray"
local marks=require "game.render.weather_marks"
local puddles=require "game.core.weather.puddles"
local shelter=require "game.core.weather.shelter"
local events=require "game.core.audio.events"
local catalog=require "game.content.catalog"
local query=require "game.core.track.query"
local data=require "game.content.foundation.weather"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function track_of(id)
    local track=require(catalog.track(id).runtime_module)
    query.prepare(track)
    return track
end
local function weather(o)
    o=o or {}
    return {enabled=true,seed=483927,rain_intensity=o.rain or 0,snow_intensity=o.snow or 0,road_wetness=o.wet or 0,snow_amount=o.snowy or 0,shelter=o.shelter or 0,
        spray_intensity=math.max(o.wet or 0,(o.snowy or 0)*.7)}
end
local function kart(x,z,speed,o)
    o=o or {}
    return {x=x,y=.28,z=z,yaw=o.yaw or 0,vx=o.vx or 0,vz=o.vz or speed,vy=0,speed=speed,grounded=o.grounded~=false,surface=o.surface or "road",drifting=o.drifting or false}
end
local function session_of(karts,w)
    local drivers={}
    for i=1,#karts do drivers[i]={finished=false} end
    return {karts=karts,weather=w,race={paused=false,drivers=drivers},humans={[1]={entrant_id=1}},bus=events.new(),puddle_state={},puddles={}}
end

-- Puddles: planned on the road itself, they fill with the wetness, and every kart feels them the same.
do
    local total=0
    for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign"}) do
        local track=track_of(id)
        local list=puddles.build(track)
        check(#list>=8 and #list<=26,id..": a handful of puddles, not a flood ("..#list..")")          -- 8 as in weather_content.py (10 until T04-T01: the owner chose eight for Thunderforge)
        total=total+#list
        local nodes,thr={},{}
        for i,p in ipairs(list) do
            check(query.surface(track,p.x,p.z,p.y)=="road",id..": puddle "..i.." lies on the road")
            local half=(track.points[p.node].width or track.width)/2
            check(p.radius*1<=half and math.abs((p.x-track.points[p.node].x)*math.cos(track.points[p.node].yaw)-(p.z-track.points[p.node].z)*math.sin(track.points[p.node].yaw))+p.radius*.6<=half+.01,id..": puddle "..i.." stays inside the road width")
            check(p.thr>=.2 and p.thr<=.9,"a puddle fills between light rain and a soaked road")
            nodes[#nodes+1]=p.node;thr[#thr+1]=p.thr
        end
        table.sort(nodes)
        for i=2,#nodes do check(nodes[i]-nodes[i-1]>=4,id..": puddles are spaced apart (nodes "..nodes[i-1].." "..nodes[i]..")") end
        local w=weather({wet=0})
        puddles.update(list,w)
        for _,p in ipairs(list) do check(p.fill==0,"a dry road has no standing water") end
        local last=-1
        for step=0,20 do
            w.road_wetness=step/20
            puddles.update(list,w)
            local sum=0
            for _,p in ipairs(list) do sum=sum+p.fill end
            check(sum>=last-1e-9,"the puddles only grow while the road gets wetter")
            last=sum
        end
        for _,p in ipairs(list) do check(p.fill==1,"a soaked road: every puddle full") end
        w.road_wetness=.32
        puddles.update(list,w)
        local some,all=0,true
        for _,p in ipairs(list) do if p.fill>.05 then some=some+1 else all=false end end
        check(some>=1 and not all,id..": light rain fills only a few puddles ("..some.." of "..#list..")")
        w.road_wetness=1;w.snow_amount=1
        puddles.update(list,w)
        for _,p in ipairs(list) do check(p.fill<.05,"snow over the water: no puddle") end
    end
    -- The first plan had 65; Sprint 6 took out 26 that lay on a hazard or threw karts into the wall (Iron 5, Razorline 10, Cathedral 5, Thunderforge 6); each track keeps at least the 8 of weather_content.py.
    check(total>=39,"the four rain tracks have their puddles ("..total..")")
    check(#puddles.build(track_of("frostfire_run"))==0,"a snow track has no puddles")
    check(#puddles.build({id="no_such_track",points={}})==0,"a track without data has none")
end

-- The physics: the same numbers for every kart, nothing on a dry road, nothing in the air or beside the puddle.
do
    local track=track_of("iron_chorus")
    local list=puddles.build(track)
    local w=weather({wet=1,rain=1})
    puddles.update(list,w)
    local p=list[1]
    local slow=data.puddle.hydro.speed_from-3                    -- below the aquaplaning speed a puddle costs the same little grip whatever the speed
    local a,b={x=p.x,y=p.y+.28,z=p.z,grounded=true,speed=slow,vx=0,vz=slow},{x=p.x,y=p.y+.28,z=p.z,grounded=true,speed=8,vx=0,vz=8}
    local da,db=puddles.apply(a,list),puddles.apply(b,list)
    check(da>.9 and math.abs(da-db)<1e-9,"two karts in the same water feel the same depth, whatever their speed")
    check(a.grip_scale==b.grip_scale and a.grip_scale<1 and a.grip_scale>=1-data.puddle.grip_loss-1e-9 and a.yaw_kick==nil,"and lose the same grip below the aquaplaning speed (the AI has no bonus)")
    local c,d={x=p.x,y=p.y+.28,z=p.z,grounded=true,speed=26,vx=0,vz=26,yaw=0},{x=p.x,y=p.y+.28,z=p.z,grounded=true,speed=26,vx=0,vz=26,yaw=0}
    puddles.apply(c,list);puddles.apply(d,list)
    check(c.grip_scale==d.grip_scale and c.brake_scale==d.brake_scale and c.yaw_scale==d.yaw_scale and c.grip_scale<a.grip_scale,"two karts at the same speed in the same water lose the same, and more than a slow one (aquaplaning)")
    check(a.slide_scale<1 and a.brake_scale<1,"the slide is looser and the brakes weaker in a puddle")
    local dry={x=p.x+40,y=0,z=p.z,grounded=true,speed=20}
    check(puddles.apply(dry,list)==0 and dry.grip_scale==nil,"outside a puddle nothing changes")
    local air={x=p.x,y=p.y+3,z=p.z,grounded=false,speed=20}
    check(puddles.apply(air,list)==0 and air.grip_scale==nil,"a kart in the air feels no puddle")
    local other_level={x=p.x,y=p.y+6,z=p.z,grounded=true,speed=20}
    check(puddles.depth(list,other_level.x,other_level.z,other_level.y)==0,"another level of the track is not in the puddle")
    local edge=puddles.depth(list,p.x+p.cos*p.radius*.8,p.z-p.sin*p.radius*.8,p.y)
    check(edge>0 and edge<da,"the water is shallower at the edge ("..edge..")")
    puddles.update(list,weather({wet=0}))
    local clean={x=p.x,y=p.y+.28,z=p.z,grounded=true,speed=20}
    check(puddles.apply(clean,list)==0 and clean.grip_scale==nil,"a dry road leaves the kart untouched")
    -- the splash event: on entering, then now and then, only fast enough
    puddles.update(list,w)
    local session=session_of({kart(p.x,p.z,20)},w)
    session.puddles=list
    session.karts[1].y=p.y+.28
    local seen={}
    events.on(session.bus,"puddle_splash",function(d) seen[#seen+1]=d end)
    puddles.kart(session,1,session.karts[1],1/60)
    check(#seen==1 and seen[1].driver_id==1 and seen[1].depth>.9 and seen[1].speed==20,"a fast kart splashes where it enters the water")
    for _=1,6 do puddles.kart(session,1,session.karts[1],1/60) end
    check(#seen==1,"not a splash every step")
    for _=1,20 do puddles.kart(session,1,session.karts[1],1/60) end
    check(#seen>=2 and #seen<=4,"but again while it drives through ("..#seen..")")
    local slow=session_of({kart(p.x,p.z,3)},w)
    slow.puddles=list;slow.karts[1].y=p.y+.28
    local slow_seen=0
    events.on(slow.bus,"puddle_splash",function() slow_seen=slow_seen+1 end)
    puddles.kart(slow,1,slow.karts[1],1/60)
    check(slow_seen==0,"a crawling kart throws no splash")
    -- the shader constants: the nearest eight, reused vectors, fill zero for the rest
    local pa,pb={},{}
    for i=1,8 do pa[i]=vec(0,0,0,1);pb[i]=vec(0,1,0,1) end
    puddles.shader(list,p.x,p.z,pa,pb)
    check(pa[1].x==p.x and pa[1].y==p.z and pb[1].x==1,"the nearest puddle comes first")
    local filled=0
    for i=1,8 do if pb[i].x>0 then filled=filled+1 end end
    local in_range=0
    for _,q in ipairs(list) do if (q.x-p.x)^2+(q.z-p.z)^2<20000 then in_range=in_range+1 end end
    check(filled==math.min(8,in_range) and filled>=2,"the nearest puddles in range reach the shader, eight at most ("..filled.." of "..in_range..")")
    puddles.update(list,weather({wet=0}))
    puddles.shader(list,p.x,p.z,pa,pb)
    for i=1,8 do check(pb[i].x==0,"a dry road uploads no puddle") end
end

-- Roofed places: no rain under the roof, an eased factor, a track without any.
do
    local list=shelter.build("cathedral_of_ash")
    check(#list==1 and #shelter.build("razorline_riot")==0,"the nave is sheltered, a track without a roof has no place")
    -- the ice tunnel of Frostfire's Glacier Cut (Sprint 6 F05-T05) follows a bend with three boxes: no snow falls on the ice, all of it on the loop beside it
    local tunnel,frost=shelter.build("frostfire_run"),require "game.worlds.metal.frostfire_run.track"
    local cut;for _,r in ipairs(frost.shortcuts) do if r.id=="glacier_cut" then cut=r end end
    for i=cut.ice.from,cut.ice.to do local p=cut.points[i];check(shelter.factor(tunnel,p.x,p.y+.3,p.z)>.95,"no snow in the tunnel at point "..i) end
    for i=1,3 do local p=cut.points[i];check(shelter.factor(tunnel,p.x,p.y+.3,p.z)==0,"the approach of the tunnel lies in the open") end
    for n=cut.node,cut.exit_node do local p=frost.points[n];check(shelter.factor(tunnel,p.x,p.y+.3,p.z)==0,"the loop beside the tunnel has no roof at node "..n) end
    check(shelter.factor(list,0,1,30)==1,"in the middle of the nave there is no rain")
    check(shelter.factor(list,0,1,400)==0,"out in the open there is")
    check(shelter.factor(list,0,45,30)==0,"above the roof there is too")
    local last=1
    for z=90,140,5 do
        local f=shelter.factor(list,0,1,z)
        check(f<=last+1e-9,"the shelter fades out toward the end of the nave")
        last=f
    end
    check(last<.05,"and is gone beyond it")
    check(shelter.factor(list,60,1,30)<.05,"beside the building too")
    local session={weather={enabled=true,shelter=0},karts={{x=0,y=1,z=30}},shelter=list}
    for _=1,120 do shelter.step(session,1/60) end
    check(session.weather.shelter>.85,"the shelter eases in over a couple of seconds ("..session.weather.shelter..")")
    session.karts[1].z=400
    shelter.step(session,1/60)
    check(session.weather.shelter>.8,"and does not switch off at once")
    for _=1,200 do shelter.step(session,1/60) end
    check(session.weather.shelter<.02,"it is gone a little later")
end

-- Rain and snow volumes: what the vertex programs get.
do
    local state=fx.new()
    check(fx.new()==state,"one shared state: the race script and the render script see the same tables")
    local function level(rain,o)
        o=o or {}
        local w=weather({rain=rain,wet=.5,shelter=o.shelter})
        local session=session_of({kart(0,0,20)},w)
        if o.paused then session.race.paused=true end
        fx.sample(state,session,1/60)
        return state.rain.level,state.rain.on
    end
    local last=-1
    for i=0,20 do
        local l=level(i/20)
        check(l>=last-1e-9,"the rain volume only gets denser as the rain grows")
        last=l
    end
    local drizzle,on=level(.12)
    check(on and drizzle>.1,"the first drops are visible ("..drizzle..")")
    local light=level(.3)
    local heavy=level(1)
    check(light>drizzle and heavy>light*1.5 and heavy>=.9,"drizzle, light rain and heavy rain are clearly different densities ("..drizzle.." / "..light.." / "..heavy..")")
    local _,off=level(0)
    check(not off,"no rain from a clear sky")
    check(select(1,level(1,{shelter=1}))==0,"under a roof the volume is empty")
    check(select(1,level(1,{shelter=.5}))<heavy*.6,"in a doorway it is thinner")
    tier.rain=0
    local lowest=level(1)
    check(lowest>=.35,"the lowest quality tier still shows plenty of rain ("..lowest..")")
    tier.rain=1.34
    check(level(1)<=1,"the highest tier never goes beyond a full volume")
    tier.rain=1
    -- the animation clock stops with the pause and runs on at every other time
    local t0=state.time
    level(.5)
    check(state.time>t0,"the clock runs")
    local t1=state.time
    level(.5,{paused=true})
    check(state.time==t1,"and stops while the game is paused")
    -- snow follows the snowfall, not the road under it
    local w=weather({snow=.65,snowy=.4})
    fx.sample(state,session_of({kart(0,0,20)},w),1/60)
    check(state.snow.on and not state.rain.on,"snow falls in a snowfall, rain does not")
    w=weather({snowy=.9})
    fx.sample(state,session_of({kart(0,0,20)},w),1/60)
    check(not state.snow.on,"the snowfall ends while the snow stays on the road")
    -- wind grows with the weather and gusts
    local winds={}
    for _,r in ipairs({.1,.5,1}) do
        fx.sample(state,session_of({kart(0,0,20)},weather({rain=r,wet=.5})),1/60)
        winds[#winds+1]=math.sqrt(state.rain.a.y^2+state.rain.a.z^2)
    end
    check(winds[1]<winds[2] and winds[2]<winds[3],"the harder the rain, the stronger the wind")
    -- the per-view constants
    local buffers={rain={},snow={},spray={},burst={}}
    fx.sample(state,session_of({kart(0,0,20)},weather({rain=.8,wet=.8})),1/60)
    local focus=kart(3,4,30)
    local r,s=fx.apply(state,buffers,{cam_world=vec(10,6,-20,1)},focus,session_of({focus},weather({rain=.8,wet=.8})))
    check(r and not s,"the view draws rain, not snow")
    check(buffers.rain.wx_cam.x==10 and buffers.rain.wx_cam.z==-20 and buffers.rain.wx_cam.w==state.time,"each view uses its own camera and the shared clock")
    check(buffers.rain.wx_b.z>0 and buffers.rain.wx_a.x==state.rain.level,"the kart's speed leans the rain, the level is the density")
    local stats=fx.stats(session_of({kart(0,0,20)},weather({rain=.8,wet=.8})))
    check(stats.rain>1000 and stats.snow==0,"the overlay reports what is drawn ("..stats.rain..")")
end

-- Wheel spray, powder and splashes of twelve karts.
do
    local state=spray.new()
    local function power_of(k,w)
        local session=session_of({k},w or weather({wet=.9,rain=.8}))
        spray.sample(state,session,0)
        return state.power[1],state.drift[1]
    end
    local slow=power_of(kart(0,0,1.5))
    local walk=power_of(kart(0,0,6))
    local mid=power_of(kart(0,0,14))
    local fast=power_of(kart(0,0,26))
    check(slow==0,"a crawling kart throws nothing")
    check(walk>0 and walk<mid and mid<fast,"spray grows with speed ("..walk.." / "..mid.." / "..fast..")")
    check(fast<=1,"and never beyond a full power")
    check(power_of(kart(0,0,26,{grounded=false}))==0,"nothing in the air")
    check(power_of(kart(0,0,26,{surface="offroad"}))==0,"nothing off the road")
    local straight,drift_flag=power_of(kart(0,0,20))
    local drifting,drift_amount=power_of(kart(0,0,20,{drifting=true}))
    check(drifting>straight and drift_amount>=.99 and drift_flag<.1,"a drift throws more, and says it drifts")
    local sliding=power_of(kart(0,0,20,{vx=8,vz=18}))
    check(sliding>straight,"a slide throws more than a straight too")
    check(power_of(kart(0,0,20),weather({wet=.25}))<power_of(kart(0,0,20),weather({wet=1})),"a wetter road throws more")
    check(power_of(kart(0,0,20),weather({wet=0}))==0,"a dry road throws nothing")
    check(power_of(kart(0,0,20),weather({snowy=.8,snow=.5}))>0,"powder on a snowy road")
    check(state.cfg.x==1,"the field switches to powder on snow")
    spray.sample(state,session_of({kart(0,0,20)},weather({wet=.8})),0)
    check(state.cfg.x==0 and state.cfg.w==0,"and back to water")
    -- slush (snow and water together): in between powder and water, with its own heavy, grey flag; a packed cover throws less powder
    spray.sample(state,session_of({kart(0,0,20)},weather({wet=.65,snowy=.75})),0)
    check(state.cfg.w>.6 and state.cfg.x>.1 and state.cfg.x<.6,"slush is neither powder nor water ("..state.cfg.x.." / "..state.cfg.w..")")
    spray.sample(state,session_of({kart(0,0,20)},weather({snowy=.75})),0)
    check(state.cfg.x==1 and state.cfg.w==0,"dry snow is all powder and no slush")
    local loose=power_of(kart(0,0,20),weather({snowy=.8,snow=.5}))
    local packed_w=weather({snowy=.8,snow=.5});packed_w.snow_packed=1
    check(power_of(kart(0,0,20),packed_w)<loose,"a packed cover throws less powder than loose snow")
    -- a puddle under the kart adds to it
    local session=session_of({kart(0,0,20)},weather({wet=.35}))
    spray.sample(state,session,0)
    local dry_line=state.power[1]
    session.puddle_state[1]={depth=.9}
    spray.sample(state,session,0)
    check(state.power[1]>dry_line and state.water[1]>.8,"standing water makes a dry-ish road spray ("..dry_line.." to "..state.power[1]..")")
    -- twelve karts, all of them: power for everybody, none for the finished one
    local karts={}
    for i=1,12 do karts[i]=kart((i-1)*5,(i-1)*7,22) end
    session=session_of(karts,weather({wet=.9,rain=.8}))
    session.race.drivers[5].finished=true
    spray.sample(state,session,0)
    local sprayed=0
    for i=1,12 do if state.power[i]>.05 then sprayed=sprayed+1 end end
    check(sprayed==11 and state.power[5]==0,"all twelve karts spray, the one that finished does not ("..sprayed..")")
    check(state.active,"the field is active")
    -- LOD: full at the followed kart, thinner far away, nothing behind the camera
    local buffers={spray={},burst={}}
    local focus=karts[1]
    spray.apply(state,buffers,vec(0,6,-8,1),0,focus,session)
    check(state.c[1].z==1,"the followed kart has the full effect")
    local near,far,behind=state.c[2].z,nil,nil
    karts[2].z=0;karts[2].x=10
    karts[3].x=0;karts[3].z=60
    karts[4].x=0;karts[4].z=-40
    spray.apply(state,buffers,vec(0,6,-8,1),0,focus,session)
    check(state.c[2].z>.95,"a near kart is at full density ("..state.c[2].z..")")
    check(state.c[3].z>0 and state.c[3].z<.5,"a distant one gets a thinner effect ("..state.c[3].z..")")
    check(state.c[4].z==0,"a kart behind the camera costs nothing")
    karts[6].x=0;karts[6].z=300
    spray.apply(state,buffers,vec(0,6,-8,1),0,focus,session)
    check(state.c[6].z==0,"and so does one far away")
    check(buffers.spray.wx_kart_a==state.a and buffers.spray.wx_cam.w==0,"the view's buffer gets the arrays and the clock")
    -- the dry field is not even uploaded
    session=session_of({kart(0,0,24)},weather({wet=0}))
    spray.sample(state,session,5)
    check(not state.active and select(1,spray.apply(state,{spray={},burst={}},vec(0,0,0,1),5,session.karts[1],session))==false,"nothing is drawn on a dry road")
    -- splashes: a ring of eight events that outlive a second
    for i=1,10 do spray.burst(state,10+i*.1,i,0,i,0,20,.8,false) end
    check(state.ev_a[1].x==9 and state.ev_a[2].x==10 and state.ev_a[3].x==3,"the ring of eight events overwrites the oldest")
    spray.sample(state,session_of({kart(0,0,24)},weather({wet=.1})),11.5)
    check(state.bursts_live==true,"a splash keeps the field alive for a second or so")
    spray.sample(state,session_of({kart(0,0,24)},weather({wet=.1})),30)
    check(state.bursts_live==false,"and then it is gone")
    spray.reset(state)
    check(state.ev_a[1].w<-100,"a restart clears every splash")
    -- the shared entry point: a puddle event from the race becomes a splash with its strength from speed and depth
    local shared=fx.new()
    shared.time=40
    fx.splash({x=1,y=.28,z=2,vx=0,vz=26,speed=26,depth=.9},false)
    local last_slot=shared.spray.ev_a[(shared.spray.count-1)%8+1]
    check(last_slot.w==40 and last_slot.x==1 and last_slot.z==2,"the splash starts where and when the kart was")
    local strong=shared.spray.ev_b[(shared.spray.count-1)%8+1].y
    fx.splash({x=1,y=.28,z=2,vx=0,vz=9,speed=9,depth=.3},false)
    local weak=shared.spray.ev_b[(shared.spray.count-1)%8+1].y
    check(strong>weak and weak>=.25 and strong<=1,"a fast, deep splash is stronger ("..weak.." / "..strong..")")
end

-- Tyre marks: ribbons behind the rear wheels, by the kind of surface, bounded, broken where a kart stops marking.
do
    local state=marks.new("#wx_marks")
    check(state.written==0 and stored["/weather_marks.bufferc"]~=nil,"the mark buffer exists and is empty")
    local function drive(k,w,steps,advance)
        local session=session_of({k},w)
        for _=1,steps do
            k.z=k.z+(advance or 1.1)
            marks.step(state,session,10)
        end
        return session
    end
    local k=kart(0,0,24)
    drive(k,weather({wet=0}),8)
    check(state.written==0,"a dry road with no drift leaves no mark")
    k=kart(0,0,24,{drifting=true})
    drive(k,weather({wet=0}),8)
    check(state.written>=6 and state.written<=14,"a drift on a dry road leaves rubber ("..state.written..")")
    local first=state.col[(0)*4+1]
    check(first==0,"rubber is the dry kind")
    check(state.col[2]>.5 and state.col[3]==10,"intense, with its birth time")
    local dry_width=math.abs(state.pos[1]-state.pos[4])
    -- continuous: the new quad starts where the last ended
    check(math.abs(state.pos[3*6*1+3]-state.pos[3*6*0+3*2+3])<1.2,"ribbons follow the wheel path")
    marks.reset(state)
    check(state.written==0 and state.col[2]==0,"a restart empties the ring")
    k=kart(0,0,24)
    drive(k,weather({wet=.7,rain=.6}),8)
    check(state.written>=12 and state.col[1]==1,"a wet road: the water pushed aside, from both rear wheels (and nothing from the front pair)")
    marks.reset(state)
    k=kart(0,0,24)
    drive(k,weather({snowy=.7,snow=.3}),8)
    check(state.written>=12 and state.col[1]==2,"snow: a packed track, from both rear wheels")
    local snow_width=0
    for i=0,5 do local x=state.pos[i*3+1] for j=0,5 do snow_width=math.max(snow_width,math.abs(x-state.pos[j*3+1])) end end
    check(snow_width>.4,"a snow track is wider than a rubber mark ("..snow_width..")")
    marks.reset(state)
    -- only near a human: a kart far from every human leaves nothing
    local far=kart(300,300,24,{drifting=true})
    local session=session_of({kart(0,0,24),far},weather({wet=.7}))
    for _=1,6 do session.karts[2].z=session.karts[2].z+1.2;session.karts[1].z=session.karts[1].z+1.2;marks.step(state,session,10) end
    local near_only=state.written
    check(near_only>=6,"the followed kart marks")
    check(not state.trails[2*4+3].on and not state.trails[2*4+4].on,"a kart far from every human does not")
    -- a kart that stops marking ends its ribbon, and a jump starts a new one
    local trail=state.trails[1*4+4]
    check(trail.on,"the ribbon is running")
    session.karts[1].grounded=false
    marks.step(state,session,10)
    check(not trail.on,"in the air it ends")
    session.karts[1].grounded=true;session.karts[1].z=session.karts[1].z+30
    marks.step(state,session,10)
    local before=state.written
    session.karts[1].z=session.karts[1].z+1.2
    marks.step(state,session,10)
    check(state.written>=before and trail.s<5,"and it starts again where the kart lands, with no ribbon across the gap")
    -- locked wheels leave a black skid on a dry road: all four wheels of a hard brake, the rear pair of a hand brake, none below the lock threshold
    marks.reset(state)
    local locked=kart(0,0,24)
    local lock_session=drive(locked,weather({wet=0}),8)
    lock_session.tyres={{lock_front=1,lock_rear=1,front_x=.655,rear_x=.625,front_z=.698,rear_z=-.979}}
    local base=state.written
    for _=1,8 do locked.z=locked.z+1.1;marks.step(state,lock_session,10) end
    check(state.written-base>=24 and state.written-base<=32,"a hard brake skids with all four wheels ("..(state.written-base)..")")
    check(state.trails[1*4+1].on and state.trails[1*4+2].on and state.trails[1*4+3].on and state.trails[1*4+4].on,"front and rear ribbons run")
    check(state.col[1]==0 and state.col[2]>.7,"a skid is dark rubber, close to full strength")
    local front_left,rear_left=state.trails[1*4+1],state.trails[1*4+3]
    check(front_left.z>rear_left.z+1.5 and front_left.x~=rear_left.x,"the front ribbons lie ahead of the rear ones, at the real wheel positions")
    lock_session.tyres[1].lock_front=0;lock_session.tyres[1].lock_rear=1
    locked.z=locked.z+1.1;marks.step(state,lock_session,10)
    check(not state.trails[1*4+1].on and not state.trails[1*4+2].on and state.trails[1*4+3].on and state.trails[1*4+4].on,"a hand brake skids with the rear pair only")
    lock_session.tyres[1].lock_rear=.4
    locked.z=locked.z+1.1;marks.step(state,lock_session,10)
    check(not state.trails[1*4+3].on and not state.trails[1*4+4].on,"a wheel that is barely locked marks nothing")
    marks.reset(state)
    local rain=kart(0,0,24)
    local rain_session=session_of({rain},weather({wet=.7,rain=.6}))
    rain_session.tyres={{lock_front=1,lock_rear=1,front_x=.655,rear_x=.625,front_z=.698,rear_z=-.979}}
    for _=1,8 do rain.z=rain.z+1.1;marks.step(state,rain_session,10) end
    check(state.col[1]==1 and not state.trails[1*4+1].on and not state.trails[1*4+2].on,"on a wet road there are no black skids, only the rear water tracks")
    marks.reset(state)
    -- the ring is bounded: a very long race overwrites the oldest segments
    marks.reset(state)
    local runner=session_of({kart(0,0,24)},weather({snowy=.8}))
    for _=1,4000 do runner.karts[1].z=runner.karts[1].z+1.2;marks.step(state,runner,10) end
    check(state.written>marks.SEGMENTS and state.head<marks.SEGMENTS,"the ring wraps and stays the same size ("..state.written.." written)")
    check(uploads>0,"the buffer is uploaded while it changes")
    -- no weather system, no marks
    marks.reset(state)
    local off=session_of({kart(0,0,24,{drifting=true})},{enabled=false})
    for _=1,6 do off.karts[1].z=off.karts[1].z+1.2;marks.step(state,off,10) end
    check(state.written==0,"a race without the weather system draws no marks")
end
for name,value in pairs(saved) do _G[name]=value end
package.loaded["game.render.quality"]=saved_quality
for _,name in ipairs({"game.render.weather_fx","game.render.weather_spray","game.render.weather_marks","game.core.weather.puddles","game.core.weather.shelter"}) do package.loaded[name]=nil end

-- S5-13 (O-53): the spray reads the road under THAT kart (k.road_local, the numbers its grip and its marks read), not the one road of the whole sky: 60 s after a rain the racing line is dry
-- (0.01) while the side and the sky are still wet (0.33): the kart on the line throws nothing, the kart beside it still does, a kart without a local road reads the sky as before.
do
    local state=spray.new()
    local w=weather({wet=.33,rain=0})
    local on,beside=kart(0,0,24),kart(3,0,24)
    on.road_local={road_wetness=.01,snow_amount=0,snow_packed=0}
    beside.road_local={road_wetness=.33,snow_amount=0,snow_packed=0}
    local plain=kart(6,0,24,{})
    local clock=0
    for _=1,60 do clock=clock+1/60;spray.sample(state,session_of({on,beside,plain},w),clock) end
    check(state.power[1]<.05,"the kart on the dry line throws no spray while the sky is wet ("..state.power[1]..")")
    check(state.power[2]>.25 and math.abs(state.power[2]-state.power[3])<1e-9,"the kart on the wet side, and the one without a local road, throw the spray of the sky ("..state.power[2].." / "..state.power[3]..")")
end
-- AP-08: the spray of a wheel is born with the spray it was thrown with. Every kart keeps the last 1.75 s of its spray power (render/weather_spray.lua, game/core/racers/trail.lua), and the vertex
-- program of wx_spray.vp reads the moment a puff left the wheel: a kart that lands, takes off or leaves the road starts or ends its cloud at the wheels, along no path it never sprayed on.
do
    local state=spray.new()
    local w=weather({wet=.9,rain=.8})
    local clock=0
    local DT=1/60
    local function tick(k,seconds)
        for _=1,math.floor(seconds/DT+.5) do
            clock=clock+DT
            k.z=k.z+k.vz*DT
            spray.sample(state,session_of({k},w),clock)
        end
    end
    local function samples() local out={};local a,b=state.hist[1],state.hist[2];out={a.x,a.y,a.z,a.w,b.x,b.y,b.z,b.w} return out end
    -- in the air nothing is thrown: after the landing the past of the trail is empty
    local k=kart(0,0,24,{grounded=false})
    tick(k,1)
    check(state.trails[1].peak==0,"a kart in the air has thrown nothing")
    k.grounded=true
    tick(k,.1)
    local s=samples()
    check(s[1]>.5,"the power now is the power of the road ("..s[1]..")")
    check(s[3]==0 and s[4]==0 and s[5]==0 and s[8]==0,"the half second before the landing the wheels threw nothing: the cloud starts at the wheels, not along the flight")
    -- sprayed for a while, then the kart leaves the road: the cloud runs out behind it instead of vanishing
    tick(k,1.5)
    local before=state.power[1]
    k.surface="offroad"
    tick(k,.5)
    s=samples()
    check(state.power[1]==0 and s[1]==0,"offroad the kart throws nothing now")
    check(math.abs(s[4]-before)<.05,"but the spray from before the road ended is still in the trail ("..s[4].." / "..before..")")
    k.surface="road"
    -- the same for a take-off
    tick(k,1)
    k.grounded=false
    tick(k,.5)
    s=samples()
    check(s[1]==0 and s[4]>.5,"after a take-off the cloud is left behind, not removed")
    -- a pause (the clock stands) records nothing and moves nothing
    local frozen=samples()
    for _=1,60 do spray.sample(state,session_of({k},w),clock) end
    local after=samples()
    for j=1,8 do check(frozen[j]==after[j],"a paused clock leaves the trail alone") end
    -- a respawn clears the trail; so do a new race (the clock goes back) and a weather that is off
    k.grounded=true
    tick(k,1)
    check(state.trails[1].peak>.5,"spraying again fills the trail")
    k.x,k.z=k.x+200,k.z+200
    clock=clock+DT
    spray.sample(state,session_of({k},w),clock)
    check(state.trails[1].samples[3]==0,"a respawn far away leaves no spray behind")
    tick(k,1)
    spray.sample(state,session_of({k},w),0)
    check(state.trails[1].peak==0 or state.trails[1].samples[3]==0,"the clock going back (a new race) clears the trail")
    clock=0;tick(k,1)
    spray.reset(state)
    check(state.trails[1].peak==0 and state.power[1]==0,"a reset clears every trail")
    tick(k,1)
    local off=weather({wet=.9})
    off.enabled=false
    spray.sample(state,session_of({k},off),clock+DT)
    check(state.trails[1].peak==0,"a switched-off weather leaves nothing in a trail")
    -- the buffers carry the arrays, and the ground height is the tyre state's trail (or the ground now when there is none)
    local session=session_of({kart(0,0,24)},w)
    session.karts[1].y=1.5
    spray.reset(state)
    clock=0
    for _=1,30 do clock=clock+DT;spray.sample(state,session,clock) end
    local flat=state.gy[1]
    check(math.abs(flat.x-1.22)<1e-9 and math.abs(state.gy[2].w-1.22)<1e-9,"without a tyre state the ground is the ground now")
    session.tyres={{trail_ground={1,2,3,4,5,6,7,8}}}
    clock=clock+DT;spray.sample(state,session,clock)
    check(state.gy[1].x==1 and state.gy[1].w==4 and state.gy[2].x==5 and state.gy[2].w==8,"with a tyre state the ground height is its trail")
    local buffers={spray={},burst={}}
    spray.apply(state,buffers,vec(0,6,-8,1),clock,session.karts[1],session)
    check(buffers.spray.wx_hist_s==state.hist and buffers.spray.wx_gy_s==state.gy,"the view's buffer gets the trail arrays")

    -- steady state: the trail IS the value of now and the ground IS the ground under the kart now (the picture of a long straight must not change)
    do
        local tyres=require "game.core.racers.tyres"
        local st=spray.new()
        local k=kart(0,0,22);k.y=12.3;k.ride=.28
        local tyre=tyres.new()
        local sess=session_of({k},weather({snowy=.8,snow=.8}))
        sess.tyres={tyre}
        local c=0
        for _=1,180 do c=c+DT;k.z=k.z+22*DT;tyres.step(tyre,k,DT,1);spray.sample(st,sess,c) end
        local p=st.power[1]
        check(p>.4,"a kart on a snowy road at 22 m/s throws spray ("..p..")")
        for j=1,8 do check(math.abs(st.trails[1].samples[j]-p)<1e-9,"steady state: sample "..j.." is the power now") end
        check(math.abs(st.gy[1].x-12.02)<1e-9 and math.abs(st.gy[2].w-12.02)<1e-9,"steady state: the ground of every sample is the ground under the kart (a track at 12 m)")
    end
    -- twelve karts keep their own trails
    local karts={}
    for i=1,12 do karts[i]=kart(i*4,0,i%2==0 and 24 or 0) end
    local session12=session_of(karts,w)
    spray.reset(state);clock=0
    for _=1,120 do clock=clock+DT;for i=1,12 do karts[i].z=karts[i].z+karts[i].vz*DT end;spray.sample(state,session12,clock) end
    for i=1,12 do
        if i%2==0 then check(state.trails[i].peak>.5,"kart "..i.." throws spray and has a trail") else check(state.trails[i].peak==0,"kart "..i.." rolls and has none") end
    end
end

print("WEATHER GPU PASS: "..checks.." volume, spray, puddle, shelter and tyre-mark assertions")
