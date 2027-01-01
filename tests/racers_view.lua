-- game/core/racers/view.lua against stub engine APIs: the glue between the race session and the driver clips
-- (driver_motion.lua is covered separately). Globals are replaced only for the duration of the test.
local names={"vmath","msg","factory","go","model","hash"}
local saved={}
for _,n in ipairs(names) do saved[n]=rawget(_G,n) end
local calls={shown={},layer={},play={},rate={},rot={},heat={},pos={},scale={},posted={},fog={},cursor={},bone=0}
local ids=0
local made={}
local function quat(axis) return function(angle) return setmetatable({axis=axis,angle=angle,x=0,y=0,z=0,w=math.cos(angle/2),[axis]=math.sin(angle/2)},{__mul=function() return {} end}) end end
vmath={vector3=function(x,y,z) return {x=x,y=y,z=z} end,vector4=function(x,y,z,w) return {x,y,z,w} end,
    quat_rotation_x=quat("x"),quat_rotation_y=quat("y"),quat_rotation_z=quat("z"),
    quat=function() return {x=0,y=0,z=0,w=1} end}
-- The turn about one axis of a rotation the view set, in radians: a stub of a vmath rotation (axis, angle) or the reused quaternion of game/core/scratch.lua, which must not turn about another axis.
local function turn(q,axis)
    if q.angle then assert(q.angle==0 or q.axis==axis,"turned about "..tostring(q.axis));return q.angle end
    for _,other in ipairs({"x","y","z"}) do assert(other==axis or q[other]==0,"also turned about "..other) end
    return 2*math.atan(q[axis]/q.w)
end
msg={url=function(_,id,component) return tostring(id).."#"..component end,post=function(url,message) calls.posted[#calls.posted+1]={url=url,message=message} end}
factory={create=function(proto) ids=ids+1;made[#made+1]=proto;return "go"..ids end}
go={exists=function() return true end,get_rotation=function() return quat("y")(calls.bone or 0) end,PLAYBACK_LOOP_FORWARD="loop",PLAYBACK_ONCE_FORWARD="once",set_parent=function() end,set_position=function(p,id) calls.pos[id]=p end,set_scale=function(s,id) calls.scale[id]=s end,set_rotation=function(q,id) calls.rot[id]=q end,
    get=function(url,property,options)
        if property=="animation" then return hash((options and calls.layer[url] or calls.shown[url] or {}).clip or "") end
        assert(property=="cursor");return options and assert(calls.layer[url],"cursor of a layer the model does not have").cursor or calls.cursor[url] or 0
    end,
    set=function(url,property,value,options)
        if options then assert(calls.layer[url],"property of a layer the model does not have")[property]=value
        elseif property=="playback_rate" then calls.rate[#calls.rate+1]={url=url,value=value}
        elseif property=="cursor" then calls.cursor[url]=value
        elseif property=="heat" then calls.heat[#calls.heat+1]={url=url,value=value.x}
        elseif property=="fog_color" then calls.fog[#calls.fog+1]=url end
    end}
require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
hash=function(v) return "#"..v end
model={get_go=function(url,bone) return url..":"..bone end,animation_layer=function() return 1 end,cancel=function(url,o) assert(o.layer);calls.layer[url]=nil end,play_anim=function(url,clip,mode,props)
    if props.layer then calls.layer[url]={clip=clip,mode=mode,cursor=props.offset or 0,rate=props.playback_rate};return end
    calls.shown[url]={clip=clip}
    calls.play[#calls.play+1]={url=url,clip=clip,mode=mode,blend=props.blend_duration,rate=props.playback_rate} end}

local ok,err=pcall(function()
    package.loaded["game.core.racers.view"]=nil
    local definitions=require "game.core.racers.definitions"
    local events=require "game.core.audio.events"
    local view=require "game.core.racers.view"
    local entry=definitions.data.entries[1]
    local driver,kart=definitions.resolve(entry)

    -- one racer: collision object, driver, body and four wheels of its own, every model gets the fog colour
    local state=view.new({1,1,1,1},{entry},1)
    local visual=state.entries[1]
    local want={kart.factory,driver.factory,kart.body_factory,kart.wheel_factories[1],kart.wheel_factories[2],kart.wheel_factories[3],kart.wheel_factories[4]}
    assert(table.concat(made,",")==table.concat(want,","),"objects of a racer: "..table.concat(made,","))
    assert(#calls.fog==6,"driver, body and wheels know the fog")
    assert(calls.pos[visual.shell].y==-.28 and calls.pos[visual.driver].y==kart.seat[2]-.28,"body and driver share the kart's ground-level origin")
    for j=1,4 do local p,w=calls.pos[visual.wheels[j]],kart.wheels[j];assert(p.x==w[1] and math.abs(p.y-(w[2]-.28))<1e-9 and p.z==w[3],"wheel "..j.." sits on its hub") end
    assert(visual.radius==kart.wheel_radius and visual.front_radius==kart.front_wheel_radius)

    -- a kart shown at another size (racers.json `scale`) has its anchors and tyre radii multiplied, the ground stays at -.28; a driver's own scale is set on its object
    local big_kart,registered_scale=definitions.data.karts.hard_rock_kart,definitions.data.karts.hard_rock_kart.scale
    big_kart.scale=2;driver.scale=1.5
    local big=view.new({1,1,1,1},{{driver=entry.driver,kart="hard_rock_kart"}},1).entries[1]
    big_kart.scale=registered_scale;driver.scale=nil
    local p=calls.pos[big.wheels[3]]
    assert(math.abs(p.x-big_kart.wheels[3][1]*2)<1e-9 and math.abs(p.y-(big_kart.wheels[3][2]*2-.28))<1e-9 and big.radius==big_kart.wheel_radius*2)
    for j=1,4 do assert(calls.scale[big.wheels[j]]==2) end
    assert(calls.scale[big.shell]==2 and calls.scale[big.driver]==1.5 and calls.scale[visual.driver]==nil)

    local k={speed=20,visual_steer=0,roll=0,boost_time=0,grounded=true,x=0,z=0,yaw=0}
    local session={race={paused=false,phase="racing",drivers={{finished=false,position=1}}},karts={k},bus=events.new()}
    local function step(n) for _=1,n do view.step(state,session,1/60) end end
    -- every start goes to the driver and to the kart at once, with the same clip (the kart idles under a reaction), mode, rate and cross-fade
    local seen=0
    local function played()
        local out={}
        assert(#calls.play%2==0)
        for i=seen+1,#calls.play,2 do
            local a,b=calls.play[i],calls.play[i+1]
            assert(a.url:find("#model",1,true) and a.url~=b.url and a.mode==b.mode and a.rate==b.rate and a.blend==b.blend)
            assert(b.clip==a.clip or (a.clip:find("^react_") and b.clip=="drive_idle"),"the kart plays its driver's clip: "..a.clip.." / "..b.clip)
            out[#out+1]=a.clip
        end
        seen=#calls.play
        return table.concat(out,",")
    end
    step(10);assert(played()=="","steady driving restarts nothing")

    -- steering is guided: one start, then the cursor of both models follows the wheel, and the tyres take the yaw of the kart's own steering bone
    calls.bone=-.4                          -- the bone of the picture before
    k.visual_steer=.6;step(40);assert(played()=="steer_left")
    local motion=require "game.core.racers.driver_motion"
    local cursor=motion.steer_cursor(kart.steer.left,.6)
    assert(math.abs(calls.cursor[visual.driver_url]-cursor)<1e-9 and calls.cursor[visual.kart_url]==calls.cursor[visual.driver_url],"hands and wheels share one cursor")
    -- the wheels wait for `late`: only after the update has the engine moved the bones of this picture (in `step` they would stand one picture behind)
    calls.rot={};step(1);assert(calls.rot[visual.wheels[1]]==nil,"`step` leaves the wheels alone: the bone it could read is that of the picture before")
    calls.bone=.21;view.late(state)
    local q=calls.rot[visual.wheels[1]]
    assert(q and math.abs(2*math.atan(q.y/q.w)-.21)<1e-6,"the front tyres stand in the direction of the steering bone")
    local back=calls.rot[visual.wheels[3]];assert(math.abs(back.y)<1e-9,"the rear tyres never steer")
    calls.rot={};view.late(state);assert(next(calls.rot)==nil,"a picture without a step (pause) turns no wheel")
    calls.bone=0
    k.visual_steer=0;step(60);assert(played()=="drive_idle")

    -- a hit comes from the race's own bus; a different driver id and a scrape do nothing; the wall stands on the far side of its normal
    events.emit(session.bus,"wall_contact",{driver_id=2,impact_speed=9})
    events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=1.0})
    step(2);assert(played()=="","other drivers and scrapes are ignored")
    events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=6,nx=-1,nz=0});step(1);assert(played()=="bump_left","a wall at +x of a kart facing +z is on its left")
    step(5);assert(played()=="","a hit is not restarted every frame")
    events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=6,nx=1,nz=0});step(1);assert(played()=="bump_right")
    step(120);assert(played()=="drive_idle")
    session.karts={k,nil,{x=2,z=1,yaw=0}}        -- (the rival is only a position: the view animates the first racer)
    events.emit(session.bus,"significant_collision",{driver_id=1,other_id=3,kind="kart",impact_speed=6,severity=.3});step(1)
    assert(played()=="seated_frustration","the victim of a rival gets angry")
    events.emit(session.bus,"significant_collision",{driver_id=1,other_id=3,kind="kart",impact_speed=6,severity=5});step(1)
    assert(played()=="bump_left","a hard contact from the left comes first")
    step(300);played();session.karts={k}

    -- pause freezes both models, resume restores the rate, and nothing is restarted meanwhile
    session.race.paused=true;step(30)
    assert(calls.rate[#calls.rate].value==0 and calls.rate[#calls.rate-1].value==0 and calls.rate[#calls.rate].url~=calls.rate[#calls.rate-1].url,"pause freezes driver and kart")
    session.race.paused=false;step(1);assert(calls.rate[#calls.rate].value==1 and played()=="","resume restores playback")

    -- countdown, boost, jump, landing, drift, reverse
    session.race.phase="countdown";k.speed=0;step(5);assert(played()=="seated_pre_race")
    k.speed=20;step(5);session.race.phase="racing";step(1);assert(played()=="drive_idle")
    k.boost_time=1;step(1);k.speed=26;step(90);assert(played()=="boost","the speed jump of a boost is no extra acceleration clip")
    k.boost_time=0;step(1);k.grounded=false;step(60);assert(played()=="drive_idle,jump_airborne")
    k.grounded=true;step(1);local landing=calls.play[#calls.play];assert(played()=="jump_landing" and landing.mode=="loop","no clip is ever played once: Defold would show the bind pose at its end")
    step(90);assert(played()=="drive_idle")
    k.visual_steer=.8;k.drifting=true;step(40);assert(played():find("drift_left$"),"a drift to the left")
    k.drifting=false;k.visual_steer=0;step(60);played()
    -- backwards: `kart.speed` never gets a sign in the game (kart/controller.lua), only the velocity against the heading tells. The driver looks back, all wheels turn the other way, the nose goes down.
    k.yaw=.7;local function drive(v) k.speed=math.abs(v);k.vx,k.vz=v*math.sin(k.yaw),v*math.cos(k.yaw) end
    drive(3);step(90);played();local rear,front=state.spin[1],visual.front_spin
    drive(3);step(1);assert((state.spin[1]-rear)%(2*math.pi)<1 and (visual.front_spin-front)%(2*math.pi)<1,"forwards the wheels roll forwards")
    for i=1,30 do drive(3-i*.2);step(1) end;assert(view.pitch(state,1)>.01,"picking up speed backwards dips the nose")
    step(40);assert(played():find("reverse$"),"a kart that drives backwards: the driver looks back")
    rear,front=state.spin[1],visual.front_spin;step(1)
    assert((rear-state.spin[1])%(2*math.pi)<1 and (front-visual.front_spin)%(2*math.pi)<1,"backwards the wheels roll backwards")
    k.vx,k.vz=6*math.cos(k.yaw),-6*math.sin(k.yaw);k.speed=6;step(60);assert(played()=="drive_idle","a slide to the side is not driving backwards")
    k.yaw=0;k.vx,k.vz=nil,nil;k.speed=20;step(120);played()

    -- crossing the line: the podium celebrates, then the driver goes on; the rear of a field is disappointed
    session.race.drivers[1].finished=true;session.race.drivers[1].position=2;step(1);assert(played()=="seated_victory")
    step(30);assert(played()=="","the result clip is requested once")
    step(math.ceil(driver.clip_seconds.seated_victory*60));assert(played()=="drive_idle","after the celebration the driver steers the kart home")
    step(300);assert(played()=="")
    view.reset(state);assert(played()=="drive_idle","a restart begins in the idle loop")
    session.race.drivers[1].finished=false;session.bus=events.new();step(2)
    events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=7});step(1);assert(played():find("^bump_"),"a restarted race listens on its new bus")

    -- Weight transfer is cosmetic: the body squats under acceleration (nose up = negative pitch about X), dives under braking, levels out in the air
    -- and never leaves the limit. `view.pitch` is what the caller adds to the controller's own pitch.
    local ps={race={paused=false,drivers={{finished=false,position=1}}},karts={{speed=20,visual_steer=0,roll=0,boost_time=0,grounded=true}},bus=events.new()}
    local pv=view.new({1,1,1,1},{definitions.data.entries[1]},1)
    local pk=ps.karts[1]
    for _=1,30 do view.step(pv,ps,1/60) end
    assert(math.abs(view.pitch(pv,1))<1e-6,"steady speed adds no pitch")
    for _=1,30 do pk.speed=pk.speed+10/60;view.step(pv,ps,1/60) end
    local squat=view.pitch(pv,1)
    assert(squat<-.02 and squat>=-view.PITCH_GAIN,"accelerating lifts the nose: "..squat)
    for _=1,45 do pk.speed=pk.speed-12/60;view.step(pv,ps,1/60) end
    local dive=view.pitch(pv,1)
    assert(dive>.02 and dive<=view.PITCH_GAIN+1e-9,"braking dips the nose: "..dive)
    pk.speed=80;view.step(pv,ps,1/60)
    for _=1,45 do pk.speed=pk.speed-40/60;view.step(pv,ps,1/60) end
    assert(math.abs(view.pitch(pv,1)-view.PITCH_GAIN)<.002,"an extreme stop is clamped to the limit")
    pk.grounded=false
    for _=1,90 do view.step(pv,ps,1/60) end
    assert(math.abs(view.pitch(pv,1))<.002,"an airborne kart levels out")
    pk.grounded=true;for _=1,20 do pk.speed=pk.speed+10/60;view.step(pv,ps,1/60) end
    view.reset(pv)
    assert(view.pitch(pv,1)==0 and view.pitch(pv,99)==0,"reset and unknown entries have no pitch")

    -- The view only reads the race: steering, drift, flight, landing, a hit and boost leave nothing in the kart except the notes for the rewind.
    local real={x=0,y=0,z=0,yaw=0,speed=18,visual_steer=0,roll=0,boost_time=0,grounded=true,drifting=false}
    local ws={race={paused=false,drivers={{finished=false,position=1}}},bus=events.new()}
    ws.karts={setmetatable({},{__index=real,__newindex=function(_,key,value)
        assert(key=="rewind_clip" or key=="rewind_cursor" or key=="rewind_gesture" or key=="rewind_gesture_cursor","the view writes `"..tostring(key).."` into the kart");real[key]=value
    end})}
    local wv,seen=view.new({1,1,1,1},{definitions.data.entries[1]},1),{}
    for _,now in ipairs({{visual_steer=1},{visual_steer=-.8,drifting=true},{drifting=false,grounded=false,vy=4,y=.5},{grounded=true,vy=0,y=0},{hit=true},{visual_steer=0,boost_time=1},{boost_time=0,speed=-3}}) do
        for key,value in pairs(now) do if key=="hit" then events.emit(ws.bus,"wall_contact",{driver_id=1,impact_speed=7,nx=1,nz=0}) else real[key]=value end end
        for _=1,45 do view.step(wv,ws,1/60);view.late(wv);seen[wv.entries[1].motion.clip]=true end
    end
    for _,clip in ipairs({"steer_left","drift_right","jump_airborne","jump_landing","bump_right","boost","reverse"}) do assert(seen[clip],"the drive above shows "..clip) end

    -- Hard braking on a dry road: the wheels stop turning and smoke, the discs heat up and glow, and a restart cools them down again.
    local tv=view.new({1,1,1,1},{definitions.data.entries[1]},1)
    local tk={speed=25,vx=0,vz=25,yaw=0,grounded=true,surface="road",brake=0,visual_steer=0,roll=0,boost_time=0}
    local ts={race={paused=false,drivers={{finished=false,position=1}}},karts={tk},bus=events.new()}
    local tvis=tv.entries[1]
    local function tstep(n,decel) for _=1,n do if decel then tk.speed=math.max(0,tk.speed-decel/60);tk.vz=tk.speed end;view.step(tv,ts,1/60) end end
    tstep(30)
    assert(ts.tyres and ts.tyres[1]==tvis.tyres,"the race session gets the kart's tyre state (the render script reads it for the smoke)")
    assert(tvis.front_spin>0 and tvis.tyres.lock_front==0,"rolling wheels turn")
    tk.brake=1;tstep(10,26)
    local frozen=tvis.front_spin;local rear_frozen=tv.spin[1]
    tstep(12,26)
    assert(math.abs(tvis.front_spin-frozen)<.05 and math.abs(tv.spin[1]-rear_frozen)<.05,"locked wheels stand still while the kart slides on")
    assert(tvis.tyres.smoke_front>.3 and tvis.tyres.smoke_rear>.3,"locked wheels at speed smoke")
    tk.brake=0;tk.speed,tk.vz=20,20;tstep(90)
    assert(tvis.front_spin~=frozen and tvis.tyres.lock_front<.01,"released wheels turn again")
    for _=1,3 do tk.brake=1;tk.speed,tk.vz=25,25;tstep(54,28);tk.brake=0;tk.speed,tk.vz=18,18;tstep(36) end
    local fronts,rears={},{}
    for _,c in ipairs(calls.heat) do
        local id=tostring(c.url):match("^(go%d+)#model$")
        if id==tvis.wheels[1] or id==tvis.wheels[2] then fronts[#fronts+1]=c.value elseif id==tvis.wheels[3] or id==tvis.wheels[4] then rears[#rears+1]=c.value end
    end
    assert(#fronts>0 and fronts[#fronts]>.2,"repeated hard stops make the front discs glow")
    assert(#rears==0 or rears[#rears]<fronts[#fronts],"the rear discs glow less than the front ones")
    tk.speed,tk.vz=25,25;tstep(60*20)
    assert(calls.heat[#calls.heat].value==0,"the discs go dark again while the kart rolls")
    tk.brake=1;tk.speed,tk.vz=25,25;tstep(40,28);tk.brake=0;tk.speed,tk.vz=25,25
    view.reset(tv)
    assert(tvis.tyres.heat_front==0 and tvis.tyres.lock_front==0 and tvis.tyres.smoke_front==0,"reset clears the tyre state")
    local wet=ts
    wet.weather={enabled=true,road_wetness=.6,snow_amount=0}
    tk.brake=1;tk.speed,tk.vz=25,25;tstep(15,26)
    assert(tvis.tyres.lock_front==0 and tvis.tyres.smoke_front==0,"a wet road locks no wheel and makes no tyre smoke")

    -- The opt-in development review holds one clip; race events cannot replace it.
    local build=require "game.core.build_info"
    local config=build.dev_config
    local review_ok,review_error=pcall(function()
        build.dev_config=function(key,default) return key=="racing.review_clip" and "seated_defeat" or default end
        local review=view.new({1,1,1,1},{entry},1)
        played()
        view.step(review,session,1/60);view.step(review,session,1/60);assert(played()=="seated_defeat","a review clip starts once")
        build.dev_config=function(key,default) return key=="racing.review_clip" and "missing_clip" or default end
        assert(not pcall(view.new,{1,1,1,1},{entry},1),"unknown review clips fail before playback")
    end)
    build.dev_config=config
    assert(review_ok,review_error)

    -- Riff Rewind captures the native cursor and seeks it on its isolated facade.
    calls.cursor[visual.driver_url]=.375
    session.rewind={closed=false};step(1)
    assert(k.rewind_gesture==nil,"no gesture, no note")
    assert(k.rewind_cursor==.375 and k.rewind_clip,"native animation cursor is recorded");played()
    session.rewind_playback=true;k.rewind_clip="steer_left";k.rewind_cursor=.4
    step(1);assert(played()=="steer_left" and calls.cursor[visual.kart_url]==.4 and calls.cursor[visual.driver_url]==.4,"the recorded pose is shown by driver and kart")
    k.rewind_cursor=.6;step(1);assert(played()=="" and calls.cursor[visual.driver_url]==.6,"seeking a clip never restarts it per frame")
    k.rewind_clip="drive_left";step(1);assert(played()=="drive_idle" and calls.cursor[visual.driver_url]==0,"a clip of an older recording has a safe idle fallback")

    -- A reaction while the driver steers or boosts is a gesture of the head over the clip that drives; straight on it stays a clip of the whole body. The rewind records and shows it.
    do
        local comfort=require "game.core.environment.comfort"
        local url=visual.driver_url
        session.rewind_playback,session.rewind=nil,nil;k.rewind_clip,k.rewind_cursor=nil,nil;view.reset(state);step(2);played()
        local sink;local controller=require "game.core.reactions.controller";local configure=controller.configure
        controller.configure=function(_,_,_,s) sink=s end
        session.entries,session.track={{driver=entry.driver}},session.track or {}
        session.bus=session.bus or events.new();view.step(state,session,1/60);controller.configure=configure
        session.entries=nil;played()
        assert(sink,"the view hands its sink to the reactions")
        k.visual_steer=.7;step(40);assert(played()=="steer_left")
        comfort.override{motion=true}
        sink(1,{clip="react_nod",priority=2});step(200);assert(not calls.layer[url] and played()=="","REDUCED MOTION: no gesture while steering")
        comfort.override(nil)
        local ok,seconds=sink(1,{clip="react_nod",priority=2});step(1)
        assert(ok and seconds>.9 and calls.layer[url].clip=="react_nod" and not calls.layer[visual.kart_url] and played()=="","the head nods, hands and kart go on steering")
        local at=calls.cursor[url];k.visual_steer=.5;step(10);assert(calls.cursor[url]~=at and calls.layer[url].clip=="react_nod","the wheel turns on under the gesture")
        assert(not sink(1,{clip="react_shake",priority=2}),"the gesture that came first stays")
        calls.layer[url].cursor=.3;session.rewind={closed=false};step(1)
        assert(k.rewind_clip=="steer_left" and k.rewind_gesture=="react_nod" and k.rewind_gesture_cursor==.3,"the rewind notes the gesture")
        session.race.paused=true;step(2);assert(calls.layer[url].playback_rate==0,"the pause holds the gesture");session.race.paused=false;step(1);assert(calls.layer[url].playback_rate==1)
        k.visual_steer=0;step(60);played();assert(sink(1,{clip="react_shake",priority=3}) ,"a gesture that runs on into the straight is replaced on the same layer")
        step(20);assert(calls.layer[url].clip=="react_shake" and played()=="")
        events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=7});step(1);assert(played():find("^bump_") and calls.layer[url].clip:find("^bump_"),"a hit ends the gesture with its own clip")
        step(1);assert(k.rewind_gesture==nil,"a gesture that leaves is no longer noted")
        step(240);assert(not calls.layer[url],"nothing is left on the layer");played()
        sink(1,{clip="react_nod"});step(3);assert(played()=="react_nod" and not calls.layer[url],"straight on the whole clip plays, face included")
        -- the replay: shown where the picture says, moved with the pictures, gone when the picture has none
        session.rewind=nil;session.rewind_playback=true;view.reset(state);played()
        k.rewind_clip,k.rewind_cursor,k.rewind_gesture,k.rewind_gesture_cursor="steer_right",.5,"react_nod",.2
        step(1);local l=calls.layer[url];assert(l.clip=="react_nod" and l.cursor==.2 and l.rate==0,"the recorded gesture stands at its place")
        k.rewind_gesture_cursor=.4;step(1);assert(calls.layer[url]==l and l.cursor==.4,"it follows the pictures and is not started again")
        k.rewind_gesture,k.rewind_gesture_cursor=nil,nil;step(30);assert(not calls.layer[url],"it leaves with the recorded one")
        k.rewind_gesture,k.rewind_gesture_cursor="drift_left",.4;step(5);assert(not calls.layer[url],"only reactions are gestures")
        k.rewind_gesture,k.rewind_gesture_cursor="react_shake",.4;step(5);assert(calls.layer[url].clip=="react_shake")
        view.reset(state);assert(not calls.layer[url],"leaving the replay takes the gesture off at once")
        session.rewind_playback=nil;k.rewind_clip,k.rewind_gesture=nil,nil;played()
    end
    -- The material under the kart (game/core/track/material.lua) reaches the tyre state: dust on the ground beside the road, none on the kerb, none on a shoulder deck.
    do
        math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
        local catalog=require "game.content.catalog"
        local query=require "game.core.track.query"
        local track=require(catalog.track("iron_chorus").runtime_module);query.prepare(track)
        local flat,high
        for n=6,#track.points do
            local p,q=track.points[n],track.points[n%#track.points+1]
            if not flat and (p.y or 0)==0 and (q.y or 0)==0 then flat=n end
            if not high and ((p.y or 0)~=0 or (q.y or 0)~=0) then high=n end
        end
        assert(flat and high,"the track has flat and elevated segments")
        local function run(node,out)
            local v=view.new({1,1,1,1},{definitions.data.entries[1]},1)
            local k={speed=20,vx=0,vz=20,yaw=0,grounded=true,surface="offroad",brake=0,visual_steer=0,roll=0,boost_time=0,x=0,y=0,z=0,track_node=node,track_lateral=(track.points[node].width or track.width)/2+out}
            local s={race={paused=false,drivers={{finished=false,position=1}}},karts={k},bus=events.new(),track=track,world={audio={metal_routes={}}}}
            for _=1,90 do k.z=k.z+20/60;view.step(v,s,1/60) end
            return s.tyres[1]
        end
        local g=run(flat,2.5)
        assert(g.material=="ground" and g.dust>.3,"the ground beside a flat run throws dust: "..tostring(g.material).." "..g.dust)
        local kerb=run(flat,.3)
        assert(kerb.material=="kerb" and kerb.dust==0,"the kerb is hard: no dust ("..tostring(kerb.material)..")")
        local deck=run(high,2.5)
        assert(deck.material=="deck" and deck.dust>0 and deck.dust<.6*g.dust,"the shoulder deck of an elevated run throws a light grit, less than the ground ("..tostring(deck.material).." "..deck.dust.." / "..g.dust..")")
    end
end)
for _,n in ipairs(names) do _G[n]=saved[n] end
package.loaded["game.core.racers.view"]=nil
assert(ok,err)

print("RACERS VIEW PASS: parts of a racer, scaled kart, driver and kart in step, guided steering, hits by side, pause, boost, jump, drift, reverse, results, weight transfer, locking wheels and glowing discs, review, rewind, gestures of the head while steering")
