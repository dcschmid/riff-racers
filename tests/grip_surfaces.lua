-- Grip, tyres and surfaces of the shared kart controller (Sprint 5 S5-07). Analytic (no engine), fixed 60 Hz, flat ground. The numbers are measured by
-- tools/validation/grip_probe.lua. It pins what the game does today: the road's table is continuous in every input, a dry road leaves the kart alone, less grip is felt but stays
-- controllable, a change of the road under a cornering kart changes its state continuously, nothing in the multiplier path asks who drives, and the places where the road
-- state changes in a step (the edges of a 45 m section) are named with their size (docs/engineering/gameplay-sprint-5/02-driving-feel.md section 12).
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local controller=require "game.core.kart.controller"
local tuning=require "game.core.kart.tuning"
local weather=require "game.core.weather.gameplay"
local tyres=require "game.core.pit.tyres"
local lines=require "game.core.weather.lines"
local shelter=require "game.core.weather.shelter"
local catalog=require "game.content.catalog"
local query=require "game.core.track.query"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local ai_driver=require "game.core.ai.driver"
local harness=require "tests.lap_harness"
local overlay=require "game.core.overlay"
local data=require "game.content.foundation.pitstop"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function near(a,b,eps) return math.abs(a-b)<=(eps or 1e-9) end
local DT=1/60
local WORLD={grip_multiplier=1,speed_multiplier=1}
local function emit() end
local function road(spec)
    spec=spec or {}
    local w={road_wetness=spec.wet or 0,snow_amount=spec.snow or 0,snow_packed=spec.packed or 0,rain_intensity=spec.rain or 0,snow_intensity=spec.snowing or 0,wet_cap=0,snow_cap=0,cloud_amount=.8,gameplay=weather.new()}
    weather.update(w)
    return w.gameplay
end
local function forward(k) return k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw) end
local function lateral(k) return k.vx*math.cos(k.yaw)-k.vz*math.sin(k.yaw) end
local function wrap(a) while a>math.pi do a=a-2*math.pi end while a<-math.pi do a=a+2*math.pi end return a end
-- One kart with the multipliers in the order of game/main/runtime.lua: weather table, then the tyre set.
local function sim(spec)
    spec=spec or {}
    local s={k=controller.new({x=0,y=.28,z=0,yaw=0}),g=spec.road or road(),offroad=spec.offroad,set=nil}
    if spec.tyre then s.set=tyres.new(spec.tyre.compound or "dry");s.set.condition=spec.tyre.condition end
    s.env={surface=function() return s.offroad and "offroad" or "road" end,ground=function() return 0,0 end}
    function s.step(input)
        local k=s.k
        k.grip_scale,k.yaw_scale=nil,nil
        weather.apply(k,s.g)
        k.tyre_brake=nil
        if s.set then
            k.grip_scale=(k.grip_scale or 1)*tyres.scale(s.set,s.g)
            local fast,traction,stopping=tyres.pace(s.set,s.g)
            if fast<1 then k.speed_scale,k.traction_scale=(k.speed_scale or 1)*fast,(k.traction_scale or 1)*traction end
            k.tyre_brake=stopping
        end
        local i={steer=0,throttle=0,brake=0,drift=false,jump=false}
        for key,v in pairs(input) do i[key]=v end
        controller.step(k,i,tuning,WORLD,s.env,DT,emit)
    end
    function s.speed(v) s.k.vx,s.k.vz,s.k.speed=0,v,v end
    return s
end
local function cruise(s,v,steer,seconds,on_tick)
    s.speed(v)
    for i=1,math.floor(seconds*60) do
        local err=v-forward(s.k)
        s.step({steer=steer,throttle=math.max(0,math.min(1,err*.6)),brake=math.max(0,math.min(1,-err*.6))})
        if on_tick then on_tick(i) end
    end
end

-- 1. A dry road leaves the kart alone: the default table is the dry one, and a dry cornering kart is the bare controller to the last bit.
local dry=weather.new()
check(dry.dry and dry.grip==1 and dry.brake==1 and dry.traction==1 and dry.steer==1 and dry.speed==1 and dry.lat_limit==nil,"the default table is the dry road")
local a,b=sim({road=road()}),controller.new({x=0,y=.28,z=0,yaw=0})
a.speed(20);b.vx,b.vz,b.speed=0,20,20
for _=1,300 do
    a.step({steer=.6,throttle=1})
    controller.step(b,{steer=.6,throttle=1,brake=0,drift=false,jump=false},tuning,WORLD,a.env,DT,emit)
end
check(a.k.yaw==b.yaw and a.k.x==b.x and a.k.z==b.z,"a dry road changes nothing: the kart equals the bare controller")
local before=road({wet=.5});local kart=controller.new({x=0,z=0,yaw=0})
weather.apply(kart,before);check(kart.brake_scale~=nil,"a wet road sets the slots")
weather.apply(kart,dry);check(kart.brake_scale==nil and kart.traction_scale==nil and kart.slide_scale==nil and kart.lat_limit==nil and kart.speed_scale==nil,"and the dry road clears every slot again")

-- 2. The table is ordered: more water or snow never gives more grip, braking or traction, and every number stays a usable multiplier.
local function ordered(name,make,steps)
    local previous
    for i=0,steps do
        local g=make(i/steps)
        check(g.grip>0 and g.grip<=1 and g.slide>0 and g.exit>0 and g.brake>0 and g.traction>0 and g.steer>0 and g.speed>0,name..": every multiplier stays in (0,1]")
        if previous then check(g.grip<=previous.grip+1e-12 and g.brake<=previous.brake+1e-12 and g.slide<=previous.slide+1e-12,name..": more of it never brings more grip ("..i..")") end
        previous=g
    end
end
ordered("wet",function(x) return road({wet=x}) end,40)
ordered("rain",function(x) return road({wet=x,rain=x}) end,40)
ordered("snow",function(x) return road({snow=x}) end,40)
local loose,packed,slush=road({snow=.75}),road({snow=.75,packed=1}),road({snow=.75,wet=.65})
check(packed.grip<loose.grip and packed.brake<loose.brake,"packed snow grips less and brakes worse than loose snow")
check(slush.traction<loose.traction and slush.speed<1,"slush costs traction and drags the top speed")
check(road({wet=.85}).grip>road({snow=.75}).grip and road({snow=.75}).grip>road({snow=.75,packed=1}).grip,"wet > loose snow > packed snow in grip")

-- 3. Continuity: the largest change of a multiplier for 0.005 of its input, over the whole range, stays small. A step here is a jump in the feel.
local function max_step(make,key,n)
    local worst,prev=0,nil
    for i=0,n do
        local g=make(i/n)
        local v=g[key]
        if prev and v then worst=math.max(worst,math.abs(v-prev)) end
        prev=v
    end
    return worst
end
for _,case in ipairs({
    {"wet",function(x) return road({wet=x}) end},{"wet+rain",function(x) return road({wet=x,rain=1}) end},{"rain on dry",function(x) return road({rain=x}) end},
    {"snow",function(x) return road({snow=x}) end},{"packed",function(x) return road({snow=.75,packed=x}) end},{"slush",function(x) return road({snow=.75,wet=x}) end},{"snowing",function(x) return road({snowing=x}) end}}) do
    for _,key in ipairs({"grip","slide","exit","brake","traction","steer","speed"}) do
        check(max_step(case[2],key,200)<0.005,case[1]..": "..key.." moves less than 0.005 per 0.005")
    end
    check(max_step(case[2],"lat_limit",200)<0.3,case[1]..": the corner limit moves less than 0.3 m/s^2 per 0.005")
end
for _,compound in ipairs(tyres.COMPOUNDS) do
    for _,spec in ipairs({{},{wet=.85},{snow=.75}}) do
        local g,prev=road(spec),nil
        for i=0,200 do
            local set=tyres.new(compound);set.condition=1-i/200
            local scale=tyres.scale(set,g);local fast,traction,brake=tyres.pace(set,g)
            if prev then check(math.abs(scale-prev[1])<0.01 and math.abs(fast-prev[2])<0.01 and math.abs(traction-prev[3])<0.01 and math.abs(brake-prev[4])<0.01,"tyre wear is continuous ("..compound..", step "..i..")") end
            prev={scale,fast,traction,brake}
        end
    end
end
for _,compound in ipairs(tyres.COMPOUNDS) do
    for iw=0,99 do for is=0,99,3 do
        check(math.abs(tyres.fit(compound,(iw+1)/100,is/100)-tyres.fit(compound,iw/100,is/100))<0.005,"the compound fit is continuous in wetness")
        check(math.abs(tyres.fit(compound,iw/100,(is+1)/100)-tyres.fit(compound,iw/100,is/100))<0.005,"the compound fit is continuous in snow")
    end end
end

-- 4. Rubber: the fitting compound is best on its road, a wrong one costs at most `fit_loss`, wear only ever costs grip, and a spent set is capped.
local T=data.tyres
local function scale_of(compound,condition,g) local s=tyres.new(compound);s.condition=condition;return tyres.scale(s,g) end
local wet_road,snow_road=road({wet=.85}),road({snow=.75})
check(scale_of("dry",1,dry)==1 and scale_of("wet",1,wet_road)==1 and scale_of("snow",1,snow_road)>scale_of("dry",1,snow_road),"a new set of the fitting compound loses nothing on its road (snow: the best of the three)")
check(scale_of("wet",1,dry)<1 and scale_of("dry",1,wet_road)<1 and scale_of("dry",1,snow_road)<1,"an ill-chosen compound costs grip")
for _,compound in ipairs(tyres.COMPOUNDS) do
    for _,g in ipairs({dry,wet_road,snow_road}) do
        check(scale_of(compound,1,g)>=1-T.fit_loss-1e-9,"a wrong compound costs at most fit_loss ("..compound..")")
        local previous=2
        for i=0,20 do local c=1-i/20;local v=scale_of(compound,c,g);check(v<=previous+1e-12,"wear never gives grip back");previous=v end
        check(scale_of(compound,0,g)>=(1-T.grip_loss[#T.grip_loss])*(1-T.fit_loss)-1e-9,"a spent set keeps a floor of grip")
        local _,traction=tyres.pace((function() local s=tyres.new(compound);s.condition=0;return s end)(),g)
        check(traction>=1-T.pace_traction*T.pace_loss_cap-1e-9,"the pace loss of a set is capped")
    end
end

-- 5. Less grip is felt but stays controllable (a held full-lock corner at 24 m/s).
local function corner(spec,steer,v)
    local s=sim(spec);local head0,turned,n,slip=nil,0,0,0
    local speed=0
    cruise(s,v,steer,4,function(i)
        if i>180 then
            local h=math.atan2(s.k.vx,s.k.vz)
            if head0 then turned=turned+math.abs(wrap(h-head0)) end
            head0=h;n=n+1;speed=speed+s.k.speed
            slip=math.max(slip,math.abs(wrap(h-s.k.yaw)))
        end
    end)
    local rate=turned/(n*DT);local sp=speed/n
    return sp/rate,sp*rate,slip*180/math.pi
end
local r_dry,l_dry,s_dry=corner({road=road()},1,24)
local r_wet,l_wet,s_wet=corner({road=wet_road},1,24)
local r_snow,l_snow,s_snow=corner({road=packed},1,24)
check(r_wet/r_dry>1.2 and r_wet/r_dry<1.5,string.format("a wet road is felt: the full-lock circle at 24 m/s is 20..50 %% wider (%.2f)",r_wet/r_dry))
check(r_snow/r_dry>1.4 and r_snow/r_dry<2.0 and l_snow<l_wet and l_wet<l_dry,"packed snow is felt more than wet, and the lateral acceleration falls in that order")
check(s_dry<8 and s_wet<12 and s_snow<12,string.format("and it stays controllable: the slip angle stays under 12 degrees (%.1f / %.1f / %.1f)",s_dry,s_wet,s_snow))
local _,_,s_fresh=corner({road=wet_road,tyre={compound="wet",condition=1}},1,24)
local _,_,s_spent=corner({road=wet_road,tyre={compound="dry",condition=0}},1,24)
check(s_spent>1.5*s_fresh and s_spent<12,string.format("a spent wrong set slides far more than a fresh fitting one but stays under 12 degrees (%.1f vs %.1f)",s_spent,s_fresh))

-- 6. A change of the road under a cornering kart changes its STATE continuously (the worst case: an instant switch of the whole table, the real ones are gradual).
local function switch(from,to)
    local s=sim({road=from});s.speed(20)
    local worst_speed,worst_lat,worst_move=0,0,0
    local prev_speed,prev_lat,px,pz
    for i=1,60*4 do
        if i==90 then s.g=to end
        local err=20-forward(s.k)
        s.step({steer=.5,throttle=math.max(0,math.min(1,err*.6)),brake=math.max(0,math.min(1,-err*.6))})
        if px then worst_move=math.max(worst_move,math.abs(math.sqrt((s.k.x-px)^2+(s.k.z-pz)^2)-s.k.speed*DT)) end
        px,pz=s.k.x,s.k.z
        if i>90 then worst_speed=math.max(worst_speed,math.abs(s.k.speed-prev_speed)/DT);worst_lat=math.max(worst_lat,math.abs(lateral(s.k)-prev_lat)/DT) end
        prev_speed,prev_lat=s.k.speed,lateral(s.k)
    end
    return worst_speed,worst_lat,worst_move
end
for _,case in ipairs({{"dry->wet",road(),wet_road},{"wet->dry",wet_road,road()},{"dry->heavy rain",road(),road({wet=1,rain=1})},{"dry->packed",road(),packed},{"snow->slush",loose,slush},{"packed->dry",packed,road()}}) do
    local dv,dl,move=switch(case[2],case[3])
    check(dv<1 and dl<4 and move<1e-9,string.format("%s: an instant switch changes the speed by <1 m/s^2 and the sideways speed by <4 m/s^2 per second, no teleport (%.2f / %.2f / %g)",case[1],dv,dl,move))
end

-- 7. The grass: the cap falls to the off-road factor and the kart is eased down to it at the braking force, never faster; the grip itself is the road's.
local g=sim();g.speed(24)
local previous,worst=forward(g.k),0
for i=1,60 do
    if i==10 then g.offroad=true end
    g.step({throttle=1})
    worst=math.max(worst,(previous-forward(g.k))/DT);previous=forward(g.k)
end
check(worst<=tuning.braking_force+1e-9 and worst>0,"the way onto the grass is one deceleration of at most the braking force")
check(near(forward(g.k),tuning.maximum_speed*tuning.off_road_multiplier,1e-6),"and ends at the off-road cap")

-- 8. The road bands on the five real tracks: across the edge of the racing line nothing steps; along the road the state changes at the edge of a section (45 m), and the size of
--    that step is pinned (a roofed section, a shaded ice spot). The kart state stays continuous (6.), the step itself is the open item O-30.
local steps={}
for _,item in ipairs(catalog.tracks) do
    local ok,track=pcall(require,item.runtime_module)
    if ok then
        query.prepare(track)
        local roofs=shelter.build(item.id)
        local cold=item.id=="frostfire_run"
        local w={enabled=true,profile={ladder=cold and "snow" or "rain"},road_wetness=0,snow_amount=0,snow_packed=0,rain_intensity=cold and 0 or 1,snow_intensity=cold and 1 or 0,
            wet_cap=cold and 0 or .85,snow_cap=cold and .8 or 0,cloud_amount=.3,warm=0,gameplay=weather.new()}
        local z=lines.build(track,w,roofs)
        for _=1,180*60 do lines.step(z,w,DT) end
        local scratch=lines.scratch()
        local worst_along,prev=0,nil
        for d=0,track.length-.5,.5 do
            local grip=lines.gameplay(z,w,track,{track_node=lines.node_at(track,d),track_distance=d,track_lateral=0,grounded=true,speed=25},scratch).grip
            if prev then worst_along=math.max(worst_along,math.abs(grip-prev)) end
            prev=grip
        end
        local worst_across
        do
            local node=lines.node_at(track,100);local previous;worst_across=0
            for l=-6,6,.05 do
                local grip=lines.gameplay(z,w,track,{track_node=node,track_distance=100,track_lateral=l,grounded=true,speed=25},lines.scratch()).grip
                if previous then worst_across=math.max(worst_across,math.abs(grip-previous)) end
                previous=grip
            end
        end
        steps[item.id]=worst_along
        check(worst_across<0.005,item.id..": no step in grip across the edge of the racing line ("..worst_across..")")
        check(lines.gameplay(z,w,track,{track_node=nil},scratch)==w.gameplay,item.id..": a kart with no track position gets the global table")
    end
end
check(steps.iron_chorus<1e-9 and steps.razorline_riot<1e-9 and steps.machine_reign<1e-9,"on an open track the rain wets every section alike: no step along the road")
check(steps.cathedral_of_ash>0.05 and steps.cathedral_of_ash<0.13,string.format("the roof of Cathedral of Ash steps the grip by %.3f at its edge (pinned, open item O-30)",steps.cathedral_of_ash))
check(steps.frostfire_run>0.15 and steps.frostfire_run<0.32,string.format("the shaded ice spots of Frostfire Run step the grip by %.3f at their edge (pinned, open item O-30)",steps.frostfire_run))
check(lines.gameplay(nil,{gameplay=dry},{},{track_node=1},{})==dry,"with no local surface (weather off) every kart gets the global table")

-- 9. Missing data: a missing table, an unknown compound.
check(tyres.scale(tyres.new("dry"),nil)==1,"a set on no table loses nothing from the road")
check(tyres.fit("nonsense",0,0)==tyres.fit("dry",0,0),"an unknown compound is the dry one")
local w0,s0=tyres.road(nil)
check(w0==0 and s0==0,"no table is no water and no snow")

-- 10. Nothing in the multiplier path asks who drives: the numbers of the human racer and of the AI are the same function of road and rubber, in a wet race, and the source of the block has
--     no participant test.
local entry=catalog.track("machine_reign")
local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
local session=runtime.new(world,entry.runtime,harness.environment(entry.runtime),{difficulty="headliner",seed=731,humans={{player_slot=1}},weather={seed=42,scenario="wet_day",laps=2}})
session.track.laps=2
manager.start(session.race)
local checked,bad,human_checked,wet=0,0,0,0
for tick=1,60*28 do
    local k1=session.karts[1]
    local controls=ai_driver.step(session.ai[1],k1,session.track,session.karts,session.ai_config,session.race.drivers[1].laps,session.clock.time,session.race.drivers[1],DT,session.profiles[1])
    runtime.step(session,controls,DT,false)
    for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
    if session.race.phase=="racing" and tick%5==0 then
        for i,k in ipairs(session.karts) do
            local gp=k.road_gameplay
            local puddle=session.puddle_state[i]
            if gp and k.tyres and k.grounded and not (puddle and puddle.depth>.02) then
                local expected=(gp.dry and 1 or gp.grip)*tyres.scale(k.tyres,gp)
                checked=checked+1
                if i==1 then human_checked=human_checked+1 end
                if not gp.dry then wet=wet+1 end
                if not near(k.grip_scale or 1,expected,1e-9) then bad=bad+1 end
            end
        end
    end
end
check(session.participants[1].type=="human" and session.participants[2].type=="ai","entrant 1 is a human, the rest are AI")
check(checked>500 and human_checked>30 and wet>checked*.9,string.format("the wet race was sampled for the human and the AI (%d samples, %d of the human, %d wet)",checked,human_checked,wet))
check(bad==0,"every racer's grip multiplier equals road grip x rubber, human or AI ("..bad.." differ)")
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end
local source=read("game/main/runtime.lua")
local from=source:find("zones.grip(session,i)",1,true)
local to=source:find("controller.step(kart,controls",1,true)
check(from and to and to>from,"the multiplier block of the race step was found")
local block=source:sub(from,to)
check(not block:find("human",1,true) and not block:find("participants",1,true) and not block:find("%.type%s*==") and not block:find("autoplay",1,true),"the block between the zones and the controller step does not ask who drives")
-- 11. S5-07 (O-32): a frozen spot is announced. The grip of an ice spot (a section with ice) is 0.55..0.77 and nothing is drawn there, so the HUD's road line says ICE for as long as
--     the kart is in it (before, it kept saying the global word, "SNOW ON ROAD"); the words and the grip read the same section, so the announcement and the change of grip share one edge.
do
    local model=require "game.ui.hud.model"
    local sample=require "game.ui.hud.sample"
    local hud=sample.session({laps=3,drivers=8})
    hud.weather={enabled=true,current_state="snow",snow_amount=.7,road_wetness=0,snow_packed=.2,precipitation=0,snow_intensity=0}
    local function sec(ice) return {wet={0,0},snow={.7,.7},packed={.2,.2},ice=ice,roof=0,traffic=0} end
    hud.surface={count=4,length=400,sec={sec(0),sec(1),sec(0),sec(0)}}
    local m=model.new()
    local function road_at(distance)
        for _,k in ipairs(hud.karts) do k.track_distance=distance end
        local v
        for _=1,3 do v=model.step(m,hud,{dt=.05,track_id="sample_ring"}) end
        return v.weather.road
    end
    check(road_at(50)=="SNOW ON ROAD" and road_at(250)=="SNOW ON ROAD","outside the ice spot the road line is the global word")
    check(road_at(150)=="ICE","inside the ice spot the road line says ICE")
    check(road_at(99.9)=="SNOW ON ROAD" and road_at(100.1)=="ICE" and road_at(199.9)=="ICE" and road_at(200.1)=="SNOW ON ROAD","and the word changes exactly at the section edge where the grip changes")
end
print(string.format("GRIP SURFACES PASS: %d assertions (%d wet-race samples, %d of them the human racer)",count,checked,human_checked))
