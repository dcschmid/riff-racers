local definitions=require "game.core.racers.definitions"
local driver_motion=require "game.core.racers.driver_motion"
local events=require "game.core.audio.events"
local build=require "game.core.build_info"
local tyres=require "game.core.racers.tyres"
local material=require "game.core.track.material"
local pit_service=require "game.core.racers.pit_service"
local pedal_curve=require "game.core.racers.pedal_curve"
local scratch=require "game.core.scratch"
local rotation=scratch.rotation            -- (yaw, pitch, roll): one reused rotation, only as the argument of the next engine call
local M={}
local REPLAY_BASE={drive_idle=true,drive_left=true,drive_right=true,drive_accel=true,drive_brake=true,drive_hit=true,
    garage_idle=true,victory=true,defeat=true,stand_idle=true}
local function model(id) return msg.url(nil,id,"model") end
-- Animated drivers (`animated` in racers.json) play their baked clips; `driver_motion` decides when a clip (re)starts.
-- The rate is always passed: the model property would otherwise keep a character reaction's rate for the next clip.
local function play(id,clip,review_loop,rate)
    local mode=(review_loop or driver_motion.LOOPING[clip]) and go.PLAYBACK_LOOP_FORWARD or go.PLAYBACK_ONCE_FORWARD
    _G.model.play_anim(model(id),clip,mode,{blend_duration=driver_motion.BLEND[clip],playback_rate=rate or 1})
end
-- Character reactions (game/core/reactions): created on the first step of a race (so headless races never load them), fed to the driver clips through one sink.
local function reactions_sink(state)
    -- Development only (racing.reaction_dry=1): the controller decides and books every reaction but no clip is ever requested, to separate
    -- what the decision logic costs from what playing a clip costs (docs/character-reactions.md, Performance).
    local dry=require("game.core.build_info").dev_config("racing.reaction_dry","")=="1"
    return function(i,req)
        local visual=state.entries[i]
        if not (visual and visual.motion) then return false,0 end
        if dry then return true,(driver_motion.DURATION[req.clip] or 1)/math.max(.5,math.min(1.6,req.rate or 1)) end
        return driver_motion.react(visual.motion,req)
    end
end
local function sync_reactions(state,session,dt)
    if session.rewind_playback or not (session.entries and session.karts and session.race and session.track and session.bus) then return end
    state.rx_check=(state.rx_check or 0)-dt
    if state.rx_check>0 and state.rx_session==session then return end
    state.rx_check,state.rx_session=2,session
    local level=require("game.core.reactions.level").current()
    require("game.core.reactions.controller").configure(session,level,session.seed,reactions_sink(state))
end
-- Hits come from the race's own bus; a restarted race brings a new bus, so the listeners follow it.
local function listen(state,session)
    if not session.bus or state.bus==session.bus then return end
    state.bus=session.bus
    local function motion(data) local visual=state.entries[data.driver_id];return visual and visual.motion end
    events.on(session.bus,"wall_contact",function(data)
        local m=motion(data);if m then driver_motion.wall_contact(m,data.impact_speed) end
    end)
    -- The hand brake is the drift button: a driver with the optional lever clip pulls the lever as the drift starts.
    events.on(session.bus,"drift_start",function(data)
        local m=motion(data);if m then driver_motion.handbrake(m) end
    end)
    events.on(session.bus,"significant_collision",function(data)
        local m=motion(data)
        if not m then return end
        -- The other kart's side lets an optional impact clip lean away from it; the bump logic itself decides who was rammed (severity against closing speed).
        local side=data.kind=="kart" and data.other_id and driver_motion.side_of(session.karts[data.driver_id],session.karts[data.other_id]) or nil
        driver_motion.kart_collision(m,data.severity,side)
        driver_motion.rival_bump(m,data,side)
    end)
end
local function animate(visual,race_driver,kart,dt,phase,field,session,index)
    local clip,restart
    if visual.review_clip then
        clip,restart=driver_motion.present(visual.motion,visual.review_clip)
    elseif race_driver and race_driver.finished then
        local reacted=session and require("game.core.reactions.controller").finish_clip(session,index,visual.motion.extra_clips,field)
        clip,restart=driver_motion.present_result(visual.motion,dt,reacted or driver_motion.result_clip(race_driver.position,nil,visual.motion.extra_clips,field))
    else
        clip,restart=driver_motion.step(visual.motion,dt,kart.speed or 0,kart.visual_steer or 0,
            {phase=phase,grounded=kart.grounded,boosted=(kart.boost_time or 0)>0,drifting=kart.drifting})
    end
    if restart then
        play(visual.driver,clip,visual.review_loop,visual.motion.play_rate)
        -- the optional pedals follow the clip from the frame it (re)starts (docs/kart-pedals-and-calipers.md)
        if visual.pedals then visual.pedals.time=0 end
    end
end
-- Cosmetic weight transfer: the body squats under acceleration and dives under braking. The pitch is smoothed from the speed change and only ever
-- added to the controller's own slope pitch by the caller (`M.pitch`), so the physics and the chase camera never see it. Airborne karts level out.
M.PITCH_GAIN,M.PITCH_LIMIT,M.PITCH_RESPONSE,M.ACCEL_RESPONSE=.05,12,10,8   -- radians at the limit, m/s^2 at the limit, 1/s, 1/s
local function weight_transfer(visual,k,dt)
    local last=visual.last_speed or k.speed
    visual.last_speed=k.speed
    local accel=dt>0 and (k.speed-last)/dt or 0
    visual.accel=(visual.accel or 0)+(accel-(visual.accel or 0))*math.min(1,dt*M.ACCEL_RESPONSE)
    -- Defold turns the nose down for a positive rotation about X, so acceleration (nose up) is negative.
    local target=k.grounded and -math.max(-1,math.min(1,visual.accel/M.PITCH_LIMIT))*M.PITCH_GAIN or 0
    visual.pitch=(visual.pitch or 0)+(target-(visual.pitch or 0))*math.min(1,dt*M.PITCH_RESPONSE)
end
function M.pitch(state,i)
    local visual=state.entries[i]
    return visual and visual.pitch or 0
end
-- Cosmetic landing spring (S5-10, O-42): the controller catches a kart up to `ground_snap` above the road and sets it on its ride height in one step, so the model used to drop by up to 0.76 m
-- in a single frame. The model keeps part of that drop as a height offset that a damped spring brings back to zero (a little compression, then level): `M.lift` is added by the caller to the
-- model's height only, so the physics (kart.y), the camera and the effects never see it. REDUCED MOTION switches it off (comfort.motion): the kart then lands as before.
M.LAND_KEEP,M.LAND_LIMIT,M.LAND_FREQ,M.LAND_DAMP=.6,.45,24,.5      -- share of the drop that is kept, metres at most, rad/s, damping ratio
local function landing_spring(visual,k,dt)
    if not k.y then return end
    local was=visual.was_grounded
    local snap=0
    if was==false and k.grounded then
        local expected=(visual.last_y or k.y)+(visual.last_vy or 0)*dt
        snap=math.max(0,expected-k.y)
    end
    visual.was_grounded=k.grounded and true or false
    visual.last_y,visual.last_vy=k.y,k.vy or 0
    if require("game.core.environment.comfort").motion() then visual.lift,visual.lift_v=0,0;return end        -- REDUCED MOTION: the kart lands as before
    if snap>0 then visual.lift=math.min(M.LAND_LIMIT,(visual.lift or 0)+snap*M.LAND_KEEP);visual.lift_v=0 end
    local lift,velocity=visual.lift or 0,visual.lift_v or 0
    if lift==0 and velocity==0 then return end
    local w=M.LAND_FREQ
    local h=math.min(dt,1/30)                                  -- a long frame (a hitch, the first frame) must not blow the spring up: w x h stays under 1
    velocity=velocity+(-w*w*lift-2*M.LAND_DAMP*w*velocity)*h
    lift=lift+velocity*h
    if lift~=lift or velocity~=velocity or math.abs(lift)>M.LAND_LIMIT*1.5 or (math.abs(lift)<1e-4 and math.abs(velocity)<1e-3) then lift,velocity=0,0 end
    visual.lift,visual.lift_v=lift,velocity
end
function M.lift(state,i)
    local visual=state.entries[i]
    return visual and visual.lift or 0
end
-- Glowing brake discs: the `heat` constant of the wheel models (lowpoly.fp). One value per axle, written only when it changes (and once more when it drops to zero).
local function glow_discs(visual)
    local t=visual.tyres
    for axle=1,2 do
        local value=tyres.glow(axle==1 and t.heat_front or t.heat_rear)
        local last=visual.glow[axle]
        if math.abs(value-last)>=.01 or (value==0 and last~=0) then
            visual.glow[axle]=value
            visual.heat_vector.x=value
            for j,id in ipairs(visual.wheels) do
                if (j<=2 and 1 or 2)==axle then go.set(model(id),"heat",visual.heat_vector) end
            end
        end
    end
end
function M.new(fog,entries,human_count)
    local state={objects={},entries={},spin={}}
    local review_clip=build.dev_config("racing.review_clip","")
    local review_loop=build.dev_config("racing.review_loop","")=="1"
    if review_clip~="" then
        local known=false
        for _,clip in pairs(driver_motion.CLIP) do if clip==review_clip then known=true end end
        assert(known,"Unknown review clip: "..review_clip)
    end
    for i,entry in ipairs(entries or definitions.data.entries) do
        local driver,kart=definitions.resolve(entry)
        local root=factory.create(kart.factory,vmath.vector3(),nil,{driver_id=i})
        local body=factory.create(driver.factory)
        go.set_parent(body,root,false)
        -- A kart may be shown larger or smaller than it was modelled (`scale`, racers.json). Scaling is done on the game objects (the engine ignores
        -- the component scale of a model inside a prototype): every part is scaled by its own object and the anchors measured in the model's space are
        -- multiplied here; the ground stays at -.28. The kart's own object carries the collision shape and the race script and stays at scale 1, so a
        -- scaled kart shows its body as a separate object (`body_factory`); its own prototype then has no model component (the model count is unchanged).
        local scale=kart.scale or 1
        local function scaled(id) if scale~=1 then go.set_scale(scale,id) end end
        local shell
        if kart.body_factory then
            shell=factory.create(kart.body_factory)
            go.set_parent(shell,root,false)
            go.set_position(vmath.vector3(0,-.28,0),shell)
            scaled(shell)
        end
        local seat=kart.seat
        go.set_position(vmath.vector3(seat[1]*scale,seat[2]*scale-.28,seat[3]*scale),body)
        -- The driver's own scale (driver_assets) is set on its game object: the component scale of a skinned, animated model is ignored by the engine.
        if driver.scale and driver.scale~=1 then go.set_scale(driver.scale,body) end
        go.set(model(shell or root),"fog_color",fog); go.set(model(body),"fog_color",fog)
        local wheels={}
        -- Every kart brings its own wheel model and radius (the shared wheel went with the old karts on 2026-11-10).
        -- A kart with smaller front tyres also names `front_wheel_factory` / `front_wheel_radius` (wheels 1-2 are the front pair).
        local wheel_factory=assert(kart.wheel_factory,"a kart needs its own wheel_factory")
        for j,p in ipairs(kart.wheels) do
            local wheel=factory.create(j<=2 and kart.front_wheel_factory or wheel_factory)
            go.set_parent(wheel,root,false)
            go.set_position(vmath.vector3(p[1]*scale,p[2]*scale-.28,p[3]*scale),wheel)
            scaled(wheel)
            go.set(model(wheel),"fog_color",fog)
            wheels[j]=wheel
        end
        -- Optional turning steering wheel: its own model on a pivot tilted about X; it turns about its local Y axis.
        local steering
        if kart.steering_wheel then
            local s=kart.steering_wheel
            local id=factory.create(s.factory)
            go.set_parent(id,root,false)
            go.set_position(vmath.vector3(s.position[1]*scale,s.position[2]*scale-.28,s.position[3]*scale),id)
            scaled(id)
            go.set(model(id),"fog_color",fog)
            steering={id=id,tilt=vmath.quat_rotation_x(math.rad(s.tilt or 0)),max=math.rad(s.max_angle or 45)}
            go.set_rotation(steering.tilt,id)
        end
        -- Optional hand brake lever: its own model with the origin on the hinge, swung about X while the driver's pull clip plays.
        -- `curve` holds the lever angle in degrees per frame of that clip (sampled from the Blender action at `fps`).
        local lever
        if kart.handbrake_lever then
            local l=kart.handbrake_lever
            local id=factory.create(l.factory)
            go.set_parent(id,root,false)
            go.set_position(vmath.vector3(l.position[1]*scale,l.position[2]*scale-.28,l.position[3]*scale),id)
            scaled(id)
            go.set(model(id),"fog_color",fog)
            lever={id=id,curve=l.curve,fps=l.fps or 30,time=0}
        end
        -- Optional pedals: one symmetric model per pedal with the origin on the hinge; each tips about X while the driver's foot presses it.
        -- `curves[clip]` holds the angle in degrees per frame of that clip (sampled from the Blender action at `fps`); see game/core/racers/pedal_curve.lua.
        local pedals
        if kart.pedals then
            local p=kart.pedals
            pedals={curves=p.curves or {},fps=p.fps or 30,time=0}
            for _,name in ipairs({"brake","gas"}) do
                local at=p[name]
                if at then
                    local id=factory.create(p.factory)
                    go.set_parent(id,root,false)
                    go.set_position(vmath.vector3(at.position[1]*scale,at.position[2]*scale-.28,at.position[3]*scale),id)
                    scaled(id)
                    go.set(model(id),"fog_color",fog)
                    pedals[name]={id=id,angle=0}
                end
            end
            -- Followers (pushrod, springs): small parts that move with one pedal, a fraction of its angle (`rotate`) and/or compressed along their axis
            -- (`compress` per degree). Each is its own model with the origin on its pivot.
            pedals.followers={}
            for _,f in ipairs(p.followers or {}) do
                local id=factory.create(f.factory)
                go.set_parent(id,root,false)
                go.set_position(vmath.vector3(f.position[1]*scale,f.position[2]*scale-.28,f.position[3]*scale),id)
                scaled(id)
                go.set(model(id),"fog_color",fog)
                pedals.followers[#pedals.followers+1]={id=id,pedal=f.pedal,rotate=f.rotate or 0,compress=f.compress or 0,angle=0,scale=scale}
            end
        end
        -- Optional front brake calipers: their own models on the front hubs. They steer with the wheel but never spin.
        local calipers
        if kart.front_calipers then
            calipers={}
            for _,c in ipairs(kart.front_calipers) do
                local hub=kart.wheels[c.wheel]
                local id=factory.create(c.factory)
                go.set_parent(id,root,false)
                go.set_position(vmath.vector3(hub[1]*scale,hub[2]*scale-.28,hub[3]*scale),id)
                scaled(id)
                go.set(model(id),"fog_color",fog)
                calipers[#calipers+1]=id
            end
        end
        local radius=(kart.wheel_radius or .33)*scale
        local anchors={}
        for j,p in ipairs(kart.wheels) do anchors[j]={p[1]*scale,p[2]*scale,p[3]*scale} end
        state.objects[i]=root; state.entries[i]={driver=body,shell=shell,wheels=wheels,radius=radius,front_radius=(kart.front_wheel_radius or kart.wheel_radius or .33)*scale,anchors=anchors,swap=0,compound="dry",kart_scale=scale,wheel_factories={kart.front_wheel_factory or wheel_factory,kart.front_wheel_factory or wheel_factory,wheel_factory,wheel_factory},steering=steering,lever=lever,pedals=pedals,calipers=calipers,tyres=tyres.new(anchors),glow={0,0},heat_vector=vmath.vector4(0,0,0,0),
            seat={seat[1]*scale,seat[2]*scale-.28,seat[3]*scale},
            motion=driver.animated and driver_motion.new(driver.motion_clips) or nil}; state.spin[i]=0
        if i==1 and review_clip~="" then
            state.entries[i].review_clip=review_clip
            state.entries[i].review_loop=review_loop
        end
    end
    return state
end
function M.reset(state)
    for i in ipairs(state.spin) do state.spin[i]=0 end
    for _,visual in ipairs(state.entries) do
        visual.front_spin=0
        pit_service.clear(visual)
        visual.pitch,visual.accel,visual.last_speed=0,0,nil
        visual.lift,visual.lift_v,visual.was_grounded,visual.last_y,visual.last_vy=0,0,nil,nil,nil
        -- a restart during a visible swap: the rubber goes back to its hubs (the machine restarts too)
        if visual.swap>0 then
            visual.swap=0
            for j,id in ipairs(visual.wheels) do
                local a=visual.anchors[j];if a then go.set_position(vmath.vector3(a[1],a[2],a[3]),id) end
            end
        end
        tyres.reset(visual.tyres);glow_discs(visual)
        if visual.lever then visual.lever.time=0;go.set_rotation(vmath.quat_rotation_x(0),visual.lever.id) end
        if visual.pedals then
            visual.pedals.time=0
            for _,name in ipairs({"brake","gas"}) do
                local p=visual.pedals[name]
                if p then p.angle=0;go.set_rotation(vmath.quat_rotation_x(0),p.id) end
            end
            for _,f in ipairs(visual.pedals.followers) do
                f.angle=0;go.set_rotation(vmath.quat_rotation_x(0),f.id)
                if f.compress~=0 then go.set_scale(vmath.vector3(f.scale,f.scale,f.scale),f.id) end
            end
        end
        if visual.calipers then for _,id in ipairs(visual.calipers) do go.set_rotation(vmath.quat_rotation_y(0),id) end end
        if visual.motion then visual.motion=driver_motion.new(visual.motion.extra_clips);play(visual.driver,driver_motion.CLIP.idle) end
    end
end
function M.step(state,session,dt)
    local paused=session.race.paused and true or false
    if paused~=(state.paused or false) then
        -- freeze or resume clip playback without restarting anything
        state.paused=paused
        for _,visual in ipairs(state.entries) do
            if visual.motion then go.set(model(visual.driver),"playback_rate",paused and 0 or visual.motion.play_rate or 1) end
        end
    end
    if paused then return end
    listen(state,session)
    sync_reactions(state,session,dt)
    if session.reactions then require("game.core.reactions.controller").step(session,dt) end
    session.tyres=session.tyres or {}
    if state.metal_world~=session.world then state.metal,state.metal_world=material.metal_set(session.world),session.world end
    for i,k in ipairs(session.karts) do
        local visual=state.entries[i]
        -- What lies under the kart (cosmetic: nothing reads it back): dust only on the ground beside the road, not on a kerb or a deck
        local route=session.routes and session.routes[i] and session.routes[i].active
        local under=session.track and material.of(session.track,k,route and route.id,state.metal) or nil
        visual.tyres.material=under
        -- Locked wheels stand still while the kart slides on; the tyre smoke (render/tyre_smoke.lua) and the discs' glow follow the same state.
        tyres.step(visual.tyres,k,dt,tyres.dry(session,k),under);glow_discs(visual)
        session.tyres[i]=visual.tyres
        state.spin[i]=(state.spin[i]+k.speed/visual.radius*dt*(1-visual.tyres.lock_rear))%(2*math.pi)
        local rubber=k.tyres and k.tyres.compound
        if rubber and rubber~=visual.compound then
            -- the fitted rubber is visible: a compound reads on the wheel face (dry warm, wet cool, snow pale)
            visual.compound=rubber
            local c=rubber=="wet" and vmath.vector4(.82,.9,1,1) or rubber=="snow" and vmath.vector4(1.15,1.15,1.2,1) or vmath.vector4(1,1,1,1)
            for _,id in ipairs(visual.wheels) do go.set(model(id),"tint",c) end
        end
        local intro=session.intro
        local rev=intro and not intro.finished and intro.rev or 0
        if require("game.core.preferences.runtime").get("accessibility.reduced_motion") then rev=0 end
        local shake=rev*math.sin((intro and intro.t or 0)*(44+i*.7)+i)*.012
        if rev>0 or visual.rev_shake then
            visual.rev_shake=rev>0
            local seat=visual.seat
            go.set_position(vmath.vector3(seat[1],seat[2]+shake,seat[3]),visual.driver)
            if visual.shell then go.set_position(vmath.vector3(0,-.28+shake,0),visual.shell) end
            for j,id in ipairs(visual.wheels) do
                local a=visual.anchors[j];go.set_position(vmath.vector3(a[1],a[2]-.28+shake*.25,a[3]),id)
            end
        end
        weight_transfer(visual,k,dt)
        landing_spring(visual,k,dt)
        go.set_rotation(rotation(0,0,-(k.roll or 0)*.35),visual.driver)
        if visual.motion then
            if session.rewind_playback and k.rewind_clip then
                local name=k.rewind_clip
                local known=REPLAY_BASE[name]
                for _,clip in pairs(visual.motion.extra_clips) do if clip==name then known=true;break end end
                if not known then name=driver_motion.CLIP.idle end
                if visual.rewind_clip~=name then
                    _G.model.play_anim(model(visual.driver),name,go.PLAYBACK_LOOP_FORWARD,{blend_duration=.08,playback_rate=0})
                    visual.rewind_clip=name
                end
                visual.motion.clip=name
                go.set(model(visual.driver),"cursor",math.min(.9999,known and (k.rewind_cursor or 0) or 0))
            else
                visual.rewind_clip=nil
                animate(visual,session.race.drivers and session.race.drivers[i],k,dt,session.race.phase,#session.karts,session,i)
                -- (only right before the recorder takes its next picture, 20 a second: reading a property of a model leaves garbage in the engine binding)
                if session.rewind and not session.rewind.closed and (not k.rewind_clip or not session.rewind.next or session.race.elapsed+.018>=session.rewind.next) then
                    visual.driver_url=visual.driver_url or model(visual.driver)
                    k.rewind_clip=visual.motion.clip;k.rewind_cursor=go.get(visual.driver_url,"cursor")
                end
            end
        end
        -- Front tyres with a smaller radius turn faster for the same ground speed (own accumulator: no jump at the wrap).
        visual.front_spin=((visual.front_spin or 0)+k.speed/visual.front_radius*dt*(1-visual.tyres.lock_front))%(2*math.pi)
        local front_spin=visual.front_spin
        for j,id in ipairs(visual.wheels) do
            local steer=j<=2 and (k.visual_steer or 0)*.32 or 0
            go.set_rotation(rotation(steer,j<=2 and front_spin or state.spin[i],0),id)
        end
        if visual.steering then
            -- visual_steer > 0 is a left turn: the rim turns counter-clockwise as seen by the driver (+ about the column axis).
            local rim=visual.steering
            rim.parts=rim.parts or scratch.parts(rim.tilt)
            go.set_rotation(scratch.turned(rim.parts,(k.visual_steer or 0)*rim.max),rim.id)
        end
        if visual.lever then
            -- The lever follows the pull clip from the frame it starts; at rest (and after the clip) it stands upright.
            local l=visual.lever
            local pulling=visual.motion and visual.motion.clip~=nil and visual.motion.clip==visual.motion.extra_clips.handbrake
            l.time=pulling and (session.rewind_playback and (k.rewind_cursor or 0)*(driver_motion.DURATION[visual.motion.clip] or 1.2) or l.time+dt) or 0
            -- the review loop (racing.review_loop) repeats the clip: the lever repeats with it
            if pulling and visual.review_loop then l.time=l.time%driver_motion.DURATION[visual.motion.clip] end
            local angle=pulling and l.curve[math.min(math.floor(l.time*l.fps)+1,#l.curve)] or 0
            go.set_rotation(rotation(0,math.rad(angle),0),l.id)
        end
        if visual.pedals then
            -- A pedal tips with the clip that is playing (positive = forward and down about X); it is only written when its angle changes.
            local pd=visual.pedals
            pd.time=pd.time+dt
            local clip=visual.motion and visual.motion.clip
            local wrap=visual.review_loop and clip~=nil and driver_motion.DURATION[clip]~=nil
            for _,name in ipairs({"brake","gas"}) do
                local p=pd[name]
                if p then
                    local angle=pedal_curve.angle(pd.curves,clip,name,pd.time,pd.fps,wrap)
                    if angle~=p.angle then p.angle=angle;go.set_rotation(vmath.quat_rotation_x(math.rad(angle)),p.id) end
                end
            end
            for _,f in ipairs(pd.followers) do
                local lead=pd[f.pedal]
                local angle=lead and lead.angle or 0
                if angle~=f.angle then
                    f.angle=angle
                    if f.rotate~=0 then go.set_rotation(vmath.quat_rotation_x(math.rad(angle*f.rotate)),f.id) end
                    if f.compress~=0 then go.set_scale(vmath.vector3(f.scale,f.scale*(1-f.compress*angle),f.scale),f.id) end
                end
            end
        end
        if visual.calipers then
            -- steered like the front wheels (FRONT_STEER 0.32 rad at full lock), never spun
            local steer=(k.visual_steer or 0)*.32
            for _,id in ipairs(visual.calipers) do go.set_rotation(rotation(steer,0,0),id) end
        end
        local boosted=(k.boost_time or 0)>0
        if boosted~=visual.boosted then          -- (only sent when it changes)
            visual.boosted=boosted
            go.set(model(visual.shell or state.objects[i]),"concert",vmath.vector4(boosted and 1 or .3,boosted and 1 or 0,0,0))
        end
    end
    pit_service.step(state,session)
end
return M
