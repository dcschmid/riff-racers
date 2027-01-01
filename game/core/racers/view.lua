local definitions=require "game.core.racers.definitions"
local driver_motion=require "game.core.racers.driver_motion"
local layers=require "game.core.racers.animation_layers"
local events=require "game.core.audio.events"
local build=require "game.core.build_info"
local tyres=require "game.core.racers.tyres"
local material=require "game.core.track.material"
local pit_service=require "game.core.racers.pit_service"
local scratch=require "game.core.scratch"
local rotation=scratch.rotation            -- (yaw, pitch, roll): one reused rotation, only as the argument of the next engine call
local M={}
local function model(id) return msg.url(nil,id,"model") end
local KNOWN={}
for _,clip in pairs(driver_motion.CLIP) do KNOWN[clip]=true end
-- Driver and kart play their baked clips together: `driver_motion` decides when a clip (re)starts, the kart follows in the same frame.
-- The rate is always passed: the model property would otherwise keep a character reaction's rate for the next clip.
-- Every clip plays as a loop, one-shots included: `driver_motion` leaves them just before their end. Defold would show the bind pose after a clip played once.
-- The driver goes through `animation_layers` (the clip on the whole body, gestures of the head over it), the kart has no layers.
local function play(visual,clip,rate,blend)
    blend=blend or driver_motion.BLEND[clip]
    layers.base(visual.layers,clip,rate or 1,blend)
    _G.model.play_anim(visual.kart_url,driver_motion.kart_clip(clip),go.PLAYBACK_LOOP_FORWARD,{blend_duration=blend,playback_rate=rate or 1})
end
local function set_cursor(visual,cursor)
    if visual.cursor==cursor then return end
    visual.cursor=cursor
    layers.cursor(visual.layers,cursor)
    go.set(visual.kart_url,"cursor",cursor)
end
-- A reaction while the driver steers or boosts is shown by the head alone, over the clip that drives: the hands never leave the wheel. Driving straight on it stays a clip of the whole
-- body (`driver_motion.react`), because only that moves the face. REDUCED MOTION shows none while steering or boosting, as before the layer existed.
-- Development only: `racing.head_layer=0` switches it off for comparisons.
local LAYERED={steer_left=true,steer_right=true,boost=true}
local head_layer
local function head_gesture(visual)
    if head_layer==nil then head_layer=build.dev_config("racing.head_layer","1")~="0" end
    local clip=visual.motion.clip
    return head_layer and (LAYERED[clip] or clip==driver_motion.CLIP.idle and layers.state(visual.layers,"head")~=nil) and not require("game.core.environment.comfort").motion()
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
        if head_gesture(visual) then
            local shown,seconds=layers.request(visual.layers,"head",{clip=req.clip,priority=req.priority,rate=req.rate})
            return shown,shown and seconds or 0
        end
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
        local m,k=motion(data),session.karts[data.driver_id]
        -- the normal points from the wall to the kart, so the wall stands on its other side
        if m then driver_motion.wall_contact(m,data.impact_speed,k and data.nx and driver_motion.side_of(k,{x=k.x-data.nx,z=k.z-data.nz}) or nil) end
    end)
    events.on(session.bus,"significant_collision",function(data)
        local m=motion(data)
        if not m then return end
        -- The other kart's side picks the impact clip; the bump logic itself decides who was rammed (severity against closing speed).
        local side=data.kind=="kart" and data.other_id and driver_motion.side_of(session.karts[data.driver_id],session.karts[data.other_id]) or nil
        driver_motion.kart_collision(m,data.severity,side)
        driver_motion.rival_bump(m,data)
    end)
end
-- The speed along the nose, negative when the kart drives backwards. `kart.speed` has no sign (kart/controller.lua), so the velocity against the heading tells, as in audio/drive_state.lua.
-- Forwards it is exactly `kart.speed`.
local function rolling_speed(k)
    if k.vx and k.vz and k.yaw then
        local forward=k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw)
        if forward<0 then return forward end
    end
    return k.speed or 0
end
local function animate(visual,race_driver,kart,speed,dt,phase,field,session,index)
    local motion=visual.motion
    local clip,restart
    if visual.review_clip then
        clip,restart=driver_motion.present(motion,visual.review_clip)
    elseif race_driver and race_driver.finished then
        local reacted=session and require("game.core.reactions.controller").finish_clip(session,index,motion.extra_clips,field)
        clip,restart=driver_motion.present_result(motion,dt,reacted or driver_motion.result_clip(race_driver.position,nil,motion.extra_clips,field))
    end
    if not clip then
        local context=visual.context
        context.phase,context.grounded,context.boosted,context.drifting=phase,kart.grounded,(kart.boost_time or 0)>0,kart.drifting
        clip,restart=driver_motion.step(motion,dt,speed,kart.visual_steer or 0,context)
    end
    if restart then play(visual,clip,motion.play_rate,motion.blend);visual.cursor=nil end
    if motion.cursor then set_cursor(visual,motion.cursor) end
end
-- The gesture of a recorded picture: it fades in and out like the live one, between the pictures it follows the recorded place in its clip.
local function replay_gesture(visual,name,cursor)
    if name~=visual.rewind_gesture then
        layers.release(visual.layers,"head")
        visual.rewind_gesture=name and layers.request(visual.layers,"head",{clip=name,cursor=cursor}) and name or nil
    elseif name then layers.seek(visual.layers,"head",cursor) end
end
-- Cosmetic weight transfer: the body squats under acceleration and dives under braking. The pitch is smoothed from the speed change and only ever
-- added to the controller's own slope pitch by the caller (`M.pitch`), so the physics and the chase camera never see it. Airborne karts level out.
M.PITCH_GAIN,M.PITCH_LIMIT,M.PITCH_RESPONSE,M.ACCEL_RESPONSE=.05,12,10,8   -- radians at the limit, m/s^2 at the limit, 1/s, 1/s
local function weight_transfer(visual,k,speed,dt)
    local last=visual.last_speed or speed
    visual.last_speed=speed
    local accel=dt>0 and (speed-last)/dt or 0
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
    if review_clip~="" then
        assert(KNOWN[review_clip],"Unknown review clip: "..review_clip)
    end
    for i,entry in ipairs(entries or definitions.data.entries) do
        local driver,kart=definitions.resolve(entry)
        local root=factory.create(kart.factory,vmath.vector3(),nil,{driver_id=i})
        local body=factory.create(driver.factory)
        go.set_parent(body,root,false)
        -- The kart's own object carries the collision shape and the race script; its body model, with the clips and the steering bones, is an object of its own
        -- (`body_factory`). A kart may be shown larger or smaller than it was modelled (`scale`, racers.json): every part is scaled by its own object (the engine
        -- ignores the component scale of a model inside a prototype) and the anchors measured in the model's space are multiplied here; the ground stays at -.28.
        local scale=kart.scale or 1
        local function scaled(id) if scale~=1 then go.set_scale(scale,id) end end
        local shell=factory.create(kart.body_factory)
        go.set_parent(shell,root,false)
        go.set_position(vmath.vector3(0,-.28,0),shell)
        scaled(shell)
        local seat=kart.seat
        go.set_position(vmath.vector3(seat[1]*scale,seat[2]*scale-.28,seat[3]*scale),body)
        -- The driver's own scale (driver_assets) is set on its game object: the component scale of a skinned, animated model is ignored by the engine.
        if driver.scale and driver.scale~=1 then go.set_scale(driver.scale,body) end
        go.set(model(shell),"fog_color",fog); go.set(model(body),"fog_color",fog)
        local wheels={}
        -- Every kart brings its own four wheel models (order of `wheels`: front right -x, front left, rear right, rear left).
        for j,p in ipairs(kart.wheels) do
            local wheel=factory.create(kart.wheel_factories[j])
            go.set_parent(wheel,root,false)
            go.set_position(vmath.vector3(p[1]*scale,p[2]*scale-.28,p[3]*scale),wheel)
            scaled(wheel)
            go.set(model(wheel),"fog_color",fog)
            wheels[j]=wheel
        end
        local radius=kart.wheel_radius*scale
        local anchors={}
        for j,p in ipairs(kart.wheels) do anchors[j]={p[1]*scale,p[2]*scale,p[3]*scale} end
        state.objects[i]=root; state.entries[i]={driver=body,shell=shell,wheels=wheels,radius=radius,front_radius=kart.front_wheel_radius*scale,anchors=anchors,swap=0,compound="dry",kart_scale=scale,
            wheel_factories=kart.wheel_factories,tyres=tyres.new(anchors),glow={0,0},heat_vector=vmath.vector4(0,0,0,0),
            driver_url=model(body),layers=layers.new(model(body),layers.clips(driver),driver.id),kart_url=model(shell),steer_bone=_G.model.get_go(model(shell),"steer_fl"),context={},
            seat={seat[1]*scale,seat[2]*scale-.28,seat[3]*scale},motion=driver_motion.new(driver.motion_clips,driver.clip_seconds,kart.steer)}
        state.spin[i]=0
        if i==1 and review_clip~="" then
            state.entries[i].review_clip=review_clip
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
        visual.motion=driver_motion.new(visual.motion.extra_clips,visual.motion.seconds,visual.motion.steer_table)
        visual.rewind_clip,visual.cursor,visual.rewind_gesture=nil,nil,nil
        layers.clear(visual.layers)
        play(visual,driver_motion.CLIP.idle)
    end
end
function M.step(state,session,dt)
    local paused=session.race.paused and true or false
    if paused~=(state.paused or false) then
        -- freeze or resume clip playback without restarting anything
        state.paused=paused
        for _,visual in ipairs(state.entries) do
            local rate=paused and 0 or visual.motion.play_rate
            layers.pause(visual.layers,paused);go.set(visual.kart_url,"playback_rate",rate)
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
        local speed=rolling_speed(k)
        state.spin[i]=(state.spin[i]+speed/visual.radius*dt*(1-visual.tyres.lock_rear))%(2*math.pi)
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
            go.set_position(vmath.vector3(0,-.28+shake,0),visual.shell)
            for j,id in ipairs(visual.wheels) do
                local a=visual.anchors[j];go.set_position(vmath.vector3(a[1],a[2]-.28+shake*.25,a[3]),id)
            end
        end
        weight_transfer(visual,k,speed,dt)
        landing_spring(visual,k,dt)
        if session.rewind_playback and k.rewind_clip then
            local name=KNOWN[k.rewind_clip] and k.rewind_clip or driver_motion.CLIP.idle
            if visual.rewind_clip~=name then
                play(visual,name,0,.08)
                visual.rewind_clip,visual.cursor=name,nil
            end
            visual.motion.clip=name
            set_cursor(visual,name==k.rewind_clip and math.min(.9999,k.rewind_cursor or 0) or 0)
            replay_gesture(visual,driver_motion.is_reaction(k.rewind_gesture) and k.rewind_gesture or nil,math.min(.9999,k.rewind_gesture_cursor or 0))
        else
            visual.rewind_clip=nil
            animate(visual,session.race.drivers and session.race.drivers[i],k,speed,dt,session.race.phase,#session.karts,session,i)
            -- (only right before the recorder takes its next picture, 20 a second: reading a property of a model leaves garbage in the engine binding)
            if session.rewind and not session.rewind.closed and (not k.rewind_clip or not session.rewind.next or session.race.elapsed+.018>=session.rewind.next) then
                k.rewind_clip=visual.motion.clip;k.rewind_cursor=go.get(visual.driver_url,"cursor")
                k.rewind_gesture,k.rewind_gesture_cursor=layers.shown(visual.layers,"head")
            end
        end
        layers.step(visual.layers,dt)
        -- Front tyres with a smaller radius turn faster for the same ground speed (own accumulator: no jump at the wrap).
        visual.front_spin=((visual.front_spin or 0)+speed/visual.front_radius*dt*(1-visual.tyres.lock_front))%(2*math.pi)
        local boosted=(k.boost_time or 0)>0
        if boosted~=visual.boosted then          -- (only sent when it changes)
            visual.boosted=boosted
            go.set(visual.kart_url,"concert",vmath.vector4(boosted and 1 or .3,boosted and 1 or 0,0,0))
        end
    end
    pit_service.step(state,session)
    state.moved=true
end
-- The wheels of this picture, called from `late_update`: only then has the engine moved the bones of this picture. In `step` the tyres would stand one picture behind the
-- knuckles and the steering wheel (up to 10 degrees while steering fast; docs/engineering/defold-1.14.2/skinning-and-sync.md).
-- The front wheels stand where the kart's own clip turns its steering bone: hands, steering wheel, knuckles and tyres are one motion.
function M.late(state)
    if not state.moved then return end          -- paused, or the view did not run
    state.moved=false
    for i,visual in ipairs(state.entries) do
        local bone=go.get_rotation(visual.steer_bone)
        local steer=2*math.atan2(bone.y,bone.w)
        for j,id in ipairs(visual.wheels) do
            go.set_rotation(rotation(j<=2 and steer or 0,j<=2 and visual.front_spin or state.spin[i],0),id)
        end
    end
end
return M
