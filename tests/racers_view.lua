-- game/core/racers/view.lua against stub engine APIs: the glue between the race session and the driver clips
-- (driver_motion.lua is covered separately). Globals are replaced only for the duration of the test.
local names={"vmath","msg","factory","go","model"}
local saved={}
for _,n in ipairs(names) do saved[n]=rawget(_G,n) end
local calls={play={},rate={},rot={},heat={},pos={},scale={},posted={},fog={}}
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
go={PLAYBACK_LOOP_FORWARD="loop",PLAYBACK_ONCE_FORWARD="once",set_parent=function() end,set_position=function(p,id) calls.pos[id]=p end,set_scale=function(s,id) calls.scale[id]=s end,set_rotation=function(q,id) calls.rot[id]=q end,
    set=function(url,property,value)
        if property=="playback_rate" then calls.rate[#calls.rate+1]={url=url,value=value}
        elseif property=="heat" then calls.heat[#calls.heat+1]={url=url,value=value.x}
        elseif property=="fog_color" then calls.fog[#calls.fog+1]=url end
    end}
require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
model={play_anim=function(url,clip,mode,props) calls.play[#calls.play+1]={url=url,clip=clip,mode=mode,blend=props and props.blend_duration} end}

local ok,err=pcall(function()
    package.loaded["game.core.racers.view"]=nil
    local definitions=require "game.core.racers.definitions"
    local events=require "game.core.audio.events"
    -- Official drivers without their own model show a placeholder figure; pick a driver by the clips of the figure it shows.
    local borrowed={}
    -- Fixture assets with the two optional clip sets that the engine view must support (the placeholder drivers that used to carry them were removed):
    -- one with start/boost/airborne/land, one that adds hard steering, spin-out and recover. Registered for this test only (removed again at its end).
    local fixture_assets={
        kira_volt={id="kira_volt",model="assets/processed/drivers/fixture-a.glb",factory="#drivers_fixture_a",colors={accent={.015,.69,.93}},animated=true,
            motion_clips={start="start_anticipation",boost="drive_boost",airborne="drive_airborne",land="drive_land"}},
        driver_01={id="driver_01",model="assets/processed/drivers/fixture-b.glb",factory="#drivers_fixture_b",colors={accent={.64,.38,.83}},animated=true,
            motion_clips={start="start_anticipation",boost="drive_boost",airborne="drive_airborne",land="drive_land",left_hard="drive_left_hard",right_hard="drive_right_hard",spin="drive_spin",recover="drive_recover"}},
    }
    for id,asset in pairs(fixture_assets) do definitions.data.driver_assets[id]=asset end
    -- Fixture karts (the old Riff Runner and Ironclad were removed on 2026-11-10): the plain hero-wheel kart the first sections check (own wheel, no steering wheel, no lever)
    -- and a kart without its own wheel, which the view must now reject. Registered for this test only (removed again at its end).
    local fixture_karts={
        riff_runner={id="riff_runner",display_name="Riff Runner",model="assets/processed/karts/riff-runner.glb",factory="#karts_riff_runner",
            handling={speed=1,acceleration=1,grip=1,drift=1,steering=1,weight=1,boost_retention=1},seat={0,.66,-.12},
            wheels={{-.77,.355,.78},{.77,.355,.78},{-.77,.355,-.78},{.77,.355,-.78}},wheel_factory="#wheels_riff_runner_wheel",wheel_radius=.355,audio_profile="standard"},
        plain_fixture={id="plain_fixture",display_name="Plain Fixture",model="assets/processed/karts/plain-fixture.glb",factory="#karts_plain_fixture",
            handling={speed=1,acceleration=1,grip=1,drift=1,steering=1,weight=1,boost_retention=1},seat={0,.66,-.12},
            wheels={{-.75,.33,.65},{.75,.33,.65},{-.75,.33,-.65},{.75,.33,-.65}},audio_profile="standard"},
    }
    for id,kart in pairs(fixture_karts) do definitions.data.karts[id]=kart end
    local function showing(asset)
        for _,id in ipairs(definitions.order) do if definitions.driver(id).asset_id==asset then return id end end
        -- Every official slot that maps to this placeholder figure has its own model by now (the pool repeats every six slots): borrow the
        -- first driver that still shows a placeholder and put the asset on its cached view; the originals are restored at the end of the test.
        -- Since the twelfth driver got her model no official driver shows a placeholder any more: the last slot is borrowed then.
        local pick
        for _,id in ipairs(definitions.order) do
            if definitions.driver(id).placeholder then pick=id;break end
        end
        pick=pick or definitions.order[#definitions.order]
        local view=definitions.driver(pick)
        if not borrowed[pick] then borrowed[pick]={};for k,v in pairs(view) do borrowed[pick][k]=v end end
        for k,v in pairs(definitions.data.driver_assets[asset]) do view[k]=v end
        view.asset_id=asset
        return pick
    end
    local view=require "game.core.racers.view"
    -- Fixture: Mika's figure on the Riff Runner, the hero-wheel kart the first sections check (her own pairing is the Hard Rock Kart, tested below).
    local entry={driver=definitions.data.entries[1].driver,kart="riff_runner"}
    -- The first sections check the original clip contract (one hit clip, two result clips), so Mika keeps only the hard-steering clips for them;
    -- the registered map is put back after the animated-seat section below.
    local registered_mika=definitions.driver("mika_blaze")
    local registered_clips=registered_mika.motion_clips
    registered_mika.motion_clips={left_hard="drive_left_hard",right_hard="drive_right_hard"}
    local driver=definitions.resolve(entry)
    assert(driver.animated,"the first Golden Sample driver is animated")
    local state=view.new({1,1,1,1},{entry},1)
    local visual=state.entries[1]
    assert(visual.motion,"an animated driver gets a motion state")
    -- every kart brings its own wheel model and tyre radius
    local kart=definitions.data.karts[entry.kart]
    assert(kart.wheel_factory=="#wheels_riff_runner_wheel" and visual.radius==kart.wheel_radius,"the hero kart uses its own wheel and radius")
    local hero=0;for _,proto in ipairs(made) do if proto==kart.wheel_factory then hero=hero+1 end end
    assert(hero==4,"four hero wheels are spawned, got "..hero)
    -- every kart has its own wheel now (the shared wheel went with the old karts on 2026-11-10): a kart without one fails loudly instead of borrowing another model
    local plain={driver=definitions.data.entries[1].driver,kart="plain_fixture"}
    assert(not definitions.data.karts[plain.kart].wheel_factory and not pcall(view.new,{1,1,1,1},{plain},1),"a kart without its own wheel is rejected")
    -- a kart shown at another size (racers.json `scale`) has its anchors and tyre radii multiplied, the ground stays at -.28
    local scaled_kart=definitions.data.karts["hard_rock_kart"]       -- has a steering wheel and a hand brake lever
    local registered_scale=scaled_kart.scale
    scaled_kart.scale=2
    scaled_kart.body_factory="#wheels_test_body"
    local big=view.new({1,1,1,1},{{driver=entry.driver,kart="hard_rock_kart"}},1)
    local big_driver=calls.pos[big.entries[1].driver]
    assert(math.abs(big_driver.y-(scaled_kart.seat[2]*2-.28))<1e-9 and math.abs(big_driver.z-scaled_kart.seat[3]*2)<1e-9,"the seat is scaled with the kart")
    local wheel_position=calls.pos[big.entries[1].wheels[3]]
    assert(math.abs(wheel_position.x-scaled_kart.wheels[3][1]*2)<1e-9 and math.abs(wheel_position.y-(scaled_kart.wheels[3][2]*2-.28))<1e-9,"the wheel anchors are scaled with the kart")
    assert(math.abs(big.entries[1].radius-(scaled_kart.wheel_radius or .33)*2)<1e-9,"the tyre radius (spin rate) is scaled with the kart")
    -- every part is scaled by its own object, the body is a separate object and the model of the kart's own (collision) object is hidden
    for j=1,4 do assert(calls.scale[big.entries[1].wheels[j]]==2,"each wheel object is scaled") end
    if big.entries[1].steering then assert(calls.scale[big.entries[1].steering.id]==2,"the steering wheel object is scaled") end
    local shell=big.entries[1].shell
    assert(shell and calls.scale[shell]==2,"the kart body is a separate scaled object")
    local root_model=tostring(big.objects[1]).."#model"
    local touched_root=false
    for _,u in ipairs(calls.fog) do if u==root_model then touched_root=true end end
    assert(not touched_root,"a scaled kart's own (collision) object has no model component to address")
    local touched_shell=false
    for _,u in ipairs(calls.fog) do if u==tostring(shell).."#model" then touched_shell=true end end
    assert(touched_shell,"the kart body object gets the fog colour")
    scaled_kart.scale=registered_scale
    scaled_kart.body_factory=nil
    -- a driver with its own scale (driver_assets) is scaled on its game object; an unscaled one is left alone
    local scaled_driver=definitions.driver(entry.driver)
    local registered_driver_scale=scaled_driver.scale
    scaled_driver.scale=1.5
    local grown=view.new({1,1,1,1},{entry},1)
    assert(calls.scale[grown.entries[1].driver]==1.5,"the driver's scale is set on its game object")
    scaled_driver.scale=nil
    local plain=view.new({1,1,1,1},{entry},1)
    assert(calls.scale[plain.entries[1].driver]==nil,"an unscaled driver keeps its size")
    scaled_driver.scale=registered_driver_scale
    local session={race={paused=false,drivers={{finished=false,position=1}}},
        karts={{speed=20,visual_steer=0,roll=0,boost_time=0}},bus=events.new()}
    local function step(n) for _=1,n do view.step(state,session,1/60) end end
    local function played() local out={};for _,c in ipairs(calls.play) do out[#out+1]=c.clip end;return table.concat(out,",") end

    step(10)
    assert(#calls.play==0,"steady driving restarts nothing: "..played())

    session.karts[1].visual_steer=.6;step(40)
    assert(played()=="drive_left","steering plays its clip once: "..played())
    assert(calls.play[1].mode=="loop" and calls.play[1].blend==.18,"steering clip loops and cross-fades")
    assert(calls.play[1].url==visual.driver.."#model","the clip is played on the driver's model component")

    session.karts[1].visual_steer=0;step(60)
    assert(played()=="drive_left,drive_idle")

    -- a hit comes from the race's own bus; a different driver id and a scrape do nothing
    events.emit(session.bus,"wall_contact",{driver_id=2,impact_speed=9})
    events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=1.0})
    step(2)
    assert(played()=="drive_left,drive_idle","other drivers and scrapes are ignored: "..played())
    events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=6})
    step(1)
    local last=calls.play[#calls.play]
    assert(last.clip=="drive_hit" and last.mode=="once" and last.blend==.06,"a wall impact plays the hit once")
    step(5);assert(calls.play[#calls.play].clip=="drive_hit" and #calls.play==3,"hit is not restarted every frame")
    events.emit(session.bus,"significant_collision",{driver_id=1,severity=5})
    step(1);assert(#calls.play==4 and calls.play[4].clip=="drive_hit","a kart collision restarts the hit clip")
    step(60)

    -- pause freezes the clip, resume restores the rate, and nothing is restarted meanwhile
    local before=#calls.play
    session.race.paused=true;step(30)
    assert(calls.rate[#calls.rate].value==0 and #calls.play==before,"pause freezes playback")
    session.race.paused=false;step(1)
    assert(calls.rate[#calls.rate].value==1 and #calls.play==before,"resume restores playback")

    -- crossing the line: the podium celebrates, the rest are disappointed, once
    session.race.drivers[1].finished=true;session.race.drivers[1].position=2;step(1)
    assert(calls.play[#calls.play].clip=="victory" and calls.play[#calls.play].mode=="once","podium finish celebrates")
    local count=#calls.play;step(30);assert(#calls.play==count,"the result clip is requested once")
    local lower=view.new({1,1,1,1},{entry},1)
    session.race.drivers[1].position=7
    view.step(lower,session,1/60)
    assert(calls.play[#calls.play].clip=="defeat","a back-of-field finish is disappointed")

    -- a new race has a new bus: listeners follow it and reset returns to idle
    view.reset(state)
    assert(calls.play[#calls.play].clip=="drive_idle" and calls.play[#calls.play].mode=="loop")
    session.race.drivers[1].finished=false;session.bus=events.new()
    step(2);events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=7});step(1)
    assert(calls.play[#calls.play].clip=="drive_hit","a restarted race listens on its new bus")

    local kira=view.new({1,1,1,1},{{driver=showing("kira_volt"),kart="riff_runner"}},1)
    session.race.phase="countdown";session.karts[1].grounded=true;session.karts[1].boost_time=0
    view.step(kira,session,1/60)
    assert(calls.play[#calls.play].clip=="start_anticipation" and calls.play[#calls.play].mode=="loop")
    session.race.phase="racing";session.karts[1].boost_time=1
    view.step(kira,session,1/60)
    assert(calls.play[#calls.play].clip=="drive_boost" and calls.play[#calls.play].mode=="once")
    session.karts[1].grounded=false;view.step(kira,session,1/60)
    assert(calls.play[#calls.play].clip=="drive_airborne" and calls.play[#calls.play].mode=="loop")
    session.karts[1].grounded=true;view.step(kira,session,1/60)
    assert(calls.play[#calls.play].clip=="drive_land" and calls.play[#calls.play].mode=="once")
    view.reset(kira)
    session.race.phase="countdown";view.step(kira,session,1/60)
    assert(calls.play[#calls.play].clip=="start_anticipation","restart preserves the driver's optional clips")

    -- The Driver 01 figure ships hard-steering, spin-out and recover clips; they follow the same race signals as every other clip.
    local d1=view.new({1,1,1,1},{{driver=showing("driver_01"),kart="riff_runner"}},1)
    session.race.phase="racing";session.race.drivers[1].finished=false
    local k=session.karts[1];k.grounded=true;k.boost_time=0;k.visual_steer=.95;k.drifting=false
    for _=1,60 do view.step(d1,session,1/60) end
    local hard=calls.play[#calls.play]
    assert(hard.clip=="drive_left_hard" and hard.mode=="loop" and hard.blend==.16,"full lock plays the hard steering clip")
    k.visual_steer=0;for _=1,60 do view.step(d1,session,1/60) end
    events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=9})
    view.step(d1,session,1/60)
    assert(calls.play[#calls.play].clip=="drive_spin" and calls.play[#calls.play].mode=="loop","a heavy impact spins the driver")
    local spun=#calls.play
    for _=1,30 do view.step(d1,session,1/60) end
    assert(#calls.play==spun,"the spin loop is not restarted every frame")
    for _=1,40 do view.step(d1,session,1/60) end
    local recovered=false
    for i=spun+1,#calls.play do if calls.play[i].clip=="drive_recover" and calls.play[i].mode=="once" then recovered=true end end
    assert(recovered,"the spin ends with the recover one-shot")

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

    -- The Hard Rock Kart has smaller front tyres and a turning steering wheel; Mika ships the drift-lean (hard steering) clips.
    local hr=definitions.data.karts.hard_rock_kart
    assert(hr and hr.front_wheel_factory and hr.steering_wheel,"the Hard Rock Kart declares front wheels and a steering wheel")
    local first=#made+1
    local rock=view.new({1,1,1,1},{{driver="mika_blaze",kart="hard_rock_kart"}},1)
    local fronts,rears,wheels=0,0,0
    for i=first,#made do
        if made[i]==hr.front_wheel_factory then fronts=fronts+1 end
        if made[i]==hr.wheel_factory then rears=rears+1 end
        if made[i]==hr.steering_wheel.factory then wheels=wheels+1 end
    end
    assert(fronts==2 and rears==2 and wheels==1,"two front tyres, two rear tyres and one steering wheel are spawned")
    -- The Hard Rock Kart ships the optional pedals and front calipers (docs/kart-pedals-and-calipers.md): one pedal model per pedal, one caliper per front hub.
    assert(hr.pedals and hr.front_calipers and #hr.front_calipers==2,"the Hard Rock Kart declares pedals and two front calipers")
    local pedal_models,caliper_models=0,0
    for i=first,#made do
        if made[i]==hr.pedals.factory then pedal_models=pedal_models+1 end
        for _,c in ipairs(hr.front_calipers) do if made[i]==c.factory then caliper_models=caliper_models+1 end end
    end
    assert(pedal_models==2 and caliper_models==2,"two pedals and two front calipers are spawned")
    local follower_models=0
    for i=first,#made do for _,f in ipairs(hr.pedals.followers) do if made[i]==f.factory then follower_models=follower_models+1 end end end
    assert(follower_models==#hr.pedals.followers and follower_models==3,"the pushrod and both pedal springs follow the pedals")
    local pedal_curve=require "game.core.racers.pedal_curve"
    assert(pedal_curve.angle(hr.pedals.curves,"drive_brake_hard","brake",.3,hr.pedals.fps)==21.7,"the hard brake curve peaks at 21.7 degrees on the tenth frame")
    assert(pedal_curve.angle(hr.pedals.curves,"drive_left_hard","brake",.3,hr.pedals.fps)==0,"a clip without a pedal curve leaves the pedal at rest")
    local rv=rock.entries[1]
    assert(rv.radius==hr.wheel_radius and rv.front_radius==hr.front_wheel_radius and rv.steering,"front and rear radii and the steering pivot are kept")
    local rk=session.karts[1];rk.visual_steer=.95;rk.drifting=true;rk.boost_time=0;rk.grounded=true;session.race.phase="racing"
    for _=1,60 do view.step(rock,session,1/60) end
    assert(calls.play[#calls.play].clip=="drive_left_hard","Mika leans into a drift with the hard steering clip")
    assert(rv.front_spin>0 and rv.front_spin<2*math.pi,"front tyres keep their own wrapped spin angle")
    assert(#rv.calipers==2,"both front calipers are tracked")
    for _,id in ipairs(rv.calipers) do
        local q=calls.rot[id]
        assert(q and math.abs(turn(q,"y")-.95*.32)<1e-9,"the front calipers steer with the front wheels and never spin")
    end
    assert(rv.pedals.brake.angle==0 and rv.pedals.gas.angle==0,"no pedal tips while the driver plays a clip without a pedal curve")
    view.reset(rock)
    assert(rv.front_spin==0,"reset returns the front tyres to zero")
    assert(turn(calls.rot[rv.calipers[1]],"y")==0,"reset straightens the front calipers")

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
    rk.visual_steer=0;rk.drifting=false
    local riff=view.new({1,1,1,1},{{driver="mika_blaze",kart="riff_runner"}},1)
    assert(riff.entries[1].steering==nil and riff.entries[1].front_radius==riff.entries[1].radius,"other karts keep a static wheel and one tyre size")

    -- A fully animated seat (drift, side hits, rival bumps, graded results) reacts to the real race bus. The section grants Mika the clip map it needs
    -- (a subset of the registered one) for its own session only.
    local assets=definitions.driver("mika_blaze")      -- the cached merged view that view.new reads
    local saved_clips=assets.motion_clips
    assets.motion_clips={left_hard="drive_left_hard",right_hard="drive_right_hard",drift_left="drive_drift_left",drift_right="drive_drift_right",
        drift_end_left="drive_drift_left_exit",drift_end_right="drive_drift_right_exit",hit_left="drive_hit_left",hit_right="drive_hit_right",
        angry_left="drive_angry_left",angry_right="drive_angry_right",handbrake="drive_handbrake",small_victory="victory_small",
        victory_hold="victory_hold",defeat_hold="defeat_hold",small_victory_hold="victory_small_hold",stand_victory_hold="victory_stand_hold"}
    local seat_ok,seat_error=pcall(function()
        local field={}
        for n=1,12 do field[n]={driver="mika_blaze",kart="hard_rock_kart"} end   -- a full grid, so the field size for graded results is twelve
        local seated=view.new({1,1,1,1},field,1)
        local sv=seated.entries[1]
        assert(sv.motion.extra_clips.angry_left=="drive_angry_left","the driver's optional clips reach the motion state")
        local karts={}
        for n=1,12 do karts[n]={x=n*3,z=0,yaw=0,speed=20,visual_steer=0,roll=0,boost_time=0,grounded=true,drifting=false} end
        karts[1].x,karts[1].z=0,0
        karts[2].x,karts[2].z=2,1          -- a rival on the left of kart 1 (it faces +z, whose left-hand side is +x)
        karts[3].x,karts[3].z=-2,1         -- and one on the right
        local drivers={}
        for n=1,12 do drivers[n]={finished=false,position=n} end
        local driver_motion=require "game.core.racers.driver_motion"
        local sess={race={paused=false,phase="racing",drivers=drivers},karts=karts,bus=events.new()}
        local function go_on(n) for _=1,n do view.step(seated,sess,1/60) end end
        local mu=sv.driver.."#model"
        local function mine() local out={};for _,c in ipairs(calls.play) do if c.url==mu then out[#out+1]=c end end;return out end
        local function last() local m=mine();return m[#m] end
        go_on(20)
        local before=#mine()
        -- the rival rams kart 1 from the left: kart 1 has a low severity at a high closing speed, so it is the victim
        events.emit(sess.bus,"significant_collision",{driver_id=1,other_id=2,kind="kart",impact_speed=6,severity=.3})
        events.emit(sess.bus,"significant_collision",{driver_id=2,other_id=1,kind="kart",impact_speed=6,severity=5.7})
        go_on(1)
        local new_clips={}
        for n=before+1,#mine() do new_clips[#new_clips+1]=mine()[n].clip end
        assert(#mine()==before+1 and last().clip=="drive_angry_left" and last().mode=="once","the victim turns angry towards the rival on the left: "..table.concat(new_clips,","))
        events.emit(sess.bus,"significant_collision",{driver_id=1,other_id=3,kind="kart",impact_speed=6,severity=.3})
        go_on(1)
        assert(last().clip=="drive_angry_left" and #mine()==before+1,"a second bump inside the cooldown changes nothing")
        -- a hard hit from the right while calm: the impact leans the other way
        for _=1,600 do view.step(seated,sess,1/60) end
        local n0=#mine()
        events.emit(sess.bus,"significant_collision",{driver_id=1,other_id=3,kind="kart",impact_speed=6,severity=3})
        go_on(1)
        assert(last().clip=="drive_hit_right" and #mine()==n0+1,"a rammed driver with a heavy contact leans away from a rival on the right: "..tostring(last().clip))
        go_on(60)
        -- the hand brake is the drift button: the lever is pulled as a drift starts, the lever model swings with the clip, then the drift pose resumes
        go_on(400)       -- let the outburst after the hit play out: a hit or an outburst owns the driver, the pull never interrupts them
        local lever=seated.entries[1].lever
        assert(lever and lever.id and #lever.curve>=2,"the Hard Rock Kart builds its hand brake lever")
        assert(sv.motion.extra_clips.handbrake=="drive_handbrake","Mika ships the pull clip")
        local pulls=0
        for _,c in ipairs(mine()) do if c.clip=="drive_handbrake" then pulls=pulls+1 end end
        assert(pulls==0 and calls.rot[lever.id] and turn(calls.rot[lever.id],"x")==0,"no pull and an upright lever before a drift")
        karts[1].drifting=true
        events.emit(sess.bus,"drift_start",{driver_id=1})
        go_on(1)
        assert(last().clip=="drive_handbrake" and last().mode=="once","a drift start pulls the lever once: "..tostring(last().clip))
        local peak=0
        for _=1,math.floor(driver_motion.DURATION.drive_handbrake*60) do
            view.step(seated,sess,1/60)
            local q=calls.rot[lever.id];if q and turn(q,"x")<peak then peak=turn(q,"x") end
        end
        assert(math.abs(math.deg(peak)-(-42))<1,"the lever swings to its full pull: "..math.deg(peak))
        go_on(10)
        assert(turn(calls.rot[lever.id],"x")==0 and last().clip~="drive_handbrake","the lever is back at rest and the pose moved on: "..tostring(last().clip))
        local count_pull=#mine()
        events.emit(sess.bus,"drift_start",{driver_id=1});go_on(30)
        for n=count_pull+1,#mine() do assert(mine()[n].clip~="drive_handbrake","a second drift start inside the wait does not pull again") end
        events.emit(sess.bus,"drift_start",{driver_id=7});go_on(2)
        karts[1].drifting=false;karts[1].visual_steer=0
        go_on(120)
        -- a drift to the left plays the drift pose, ending it plays the exit
        karts[1].visual_steer=.8;karts[1].drifting=true
        go_on(40)
        assert(last().clip=="drive_drift_left","the left drift pose is played: "..tostring(last().clip))
        karts[1].drifting=false;karts[1].visual_steer=0
        go_on(2)
        assert(last().clip=="drive_drift_left_exit" and last().mode=="once","the drift exit is played once")
        go_on(60)
        -- graded results, only after the race confirms the finish
        local count=#mine()
        drivers[1].finished=false;go_on(5)
        assert(#mine()==count or last().clip~="victory","no celebration before the finish is confirmed")
        drivers[1].finished=true;drivers[1].position=1;go_on(1)
        assert(last().clip=="victory","the winner celebrates fully")
        drivers[1].position=3;seated.entries[1].motion.clip=nil;go_on(1)
        assert(last().clip=="victory_small","the rest of the podium pumps a fist")
        drivers[1].position=5;seated.entries[1].motion.clip=nil;go_on(1)
        assert(last().clip=="drive_idle","mid-field stays calm")
        drivers[1].position=11;seated.entries[1].motion.clip=nil;go_on(1)
        assert(last().clip=="defeat","the back of a twelve kart field is disappointed")
        -- the result clip plays out, then the hold of its last pose loops (Defold would otherwise show the bind pose)
        drivers[1].position=1;seated.entries[1].motion.clip=nil;seated.entries[1].motion.result=nil;go_on(1)
        assert(last().clip=="victory" and last().mode=="once","the winner's clip plays once")
        go_on(math.ceil(require("game.core.racers.driver_motion").RESULT_LENGTH.victory*60)+10)
        assert(last().clip=="victory_hold" and last().mode=="loop","the last pose of the victory is held")
        local held=#mine();go_on(120);assert(#mine()==held,"the hold is requested once")
    end)
    assets.motion_clips=registered_clips
    assert(seat_ok,seat_error)
    assert(registered_clips and registered_clips.small_victory=="victory_small" and registered_clips.drift_left=="drive_drift_left","the registered Mika ships the animated-seat clips")

    -- The opt-in development review holds one clip; race events cannot replace it.
    local build=require "game.core.build_info"
    local config=build.dev_config
    local review_ok,review_error=pcall(function()
        build.dev_config=function(key,default) return key=="racing.review_clip" and "victory" or default end
        local review=view.new({1,1,1,1},{{driver=showing("kira_volt"),kart="riff_runner"}},1)
        local before_review=#calls.play
        view.step(review,session,1/60);view.step(review,session,1/60)
        assert(#calls.play==before_review+1 and calls.play[#calls.play].clip=="victory","review clip plays once")
        assert(calls.play[#calls.play].mode=="once","review preserves normal playback by default")
        build.dev_config=function(key,default)
            if key=="racing.review_clip" then return "drive_land" end
            if key=="racing.review_loop" then return "1" end
            return default
        end
        local loop_review=view.new({1,1,1,1},{{driver=showing("kira_volt"),kart="riff_runner"}},1)
        view.step(loop_review,session,1/60)
        assert(calls.play[#calls.play].clip=="drive_land" and calls.play[#calls.play].mode=="loop","opt-in review repeats short reactions")
        assert(kira.entries[1].review_clip==nil,"ordinary races have no review override")
        build.dev_config=function(key,default) return key=="racing.review_clip" and "missing_clip" or default end
        assert(not pcall(view.new,{1,1,1,1},{{driver=showing("kira_volt"),kart="riff_runner"}},1),"unknown review clips fail before playback")
    end)
    build.dev_config=config
    assert(review_ok,review_error)
    -- Riff Rewind captures the actual native cursor and seeks it on its isolated facade.
    go.get=function(_,property) assert(property=="cursor");return .375 end
    session.rewind={closed=false};view.step(state,session,1/60)
    assert(session.karts[1].rewind_cursor==.375 and session.karts[1].rewind_clip,"native animation cursor is recorded")
    session.rewind_playback=true;session.karts[1].rewind_clip="drive_left";session.karts[1].rewind_cursor=.4
    view.step(state,session,1/60)
    assert(calls.play[#calls.play].clip=="drive_left","recorded driver pose selected")
    local seek_count=#calls.play;view.step(state,session,1/60)
    assert(#calls.play==seek_count,"seeking a clip never restarts it per frame")
    session.karts[1].rewind_clip="removed_animation";view.step(state,session,1/60)
    assert(calls.play[#calls.play].clip=="drive_idle","missing replay animation has a safe idle fallback")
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
    for id,original in pairs(borrowed) do local view=definitions.driver(id);for k in pairs(view) do view[k]=nil end;for k,v in pairs(original) do view[k]=v end end
    for id in pairs(fixture_assets) do definitions.data.driver_assets[id]=nil end
    for id in pairs(fixture_karts) do definitions.data.karts[id]=nil end
end)
for _,n in ipairs(names) do _G[n]=saved[n] end
package.loaded["game.core.racers.view"]=nil
assert(ok,err)

print("RACERS VIEW PASS: hero wheel, scaled kart, front tyres, steering wheel, weight transfer, locking wheels and glowing discs, steering, hit from the race bus, pause, result clips, restart")
