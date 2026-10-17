local definitions=require "game.core.racers.definitions"
local driver_motion=require "game.core.racers.driver_motion"
local events=require "game.core.audio.events"
local build=require "game.core.build_info"
local M={}
local function model(id) return msg.url(nil,id,"model") end
-- Animated drivers (`animated` in racers.json) play their baked clips; `driver_motion` decides when a clip (re)starts.
local function play(id,clip,review_loop)
    local mode=(review_loop or driver_motion.LOOPING[clip]) and go.PLAYBACK_LOOP_FORWARD or go.PLAYBACK_ONCE_FORWARD
    _G.model.play_anim(model(id),clip,mode,{blend_duration=driver_motion.BLEND[clip]})
end
-- Hits come from the race's own bus; a restarted race brings a new bus, so the listeners follow it.
local function listen(state,session)
    if not session.bus or state.bus==session.bus then return end
    state.bus=session.bus
    local function motion(data) local visual=state.entries[data.driver_id];return visual and visual.motion end
    events.on(session.bus,"wall_contact",function(data)
        local m=motion(data);if m then driver_motion.wall_contact(m,data.impact_speed) end
    end)
    events.on(session.bus,"significant_collision",function(data)
        local m=motion(data);if m then driver_motion.kart_collision(m,data.severity) end
    end)
end
local function animate(visual,race_driver,kart,dt,phase)
    local clip,restart
    if visual.review_clip then
        clip,restart=driver_motion.present(visual.motion,visual.review_clip)
    elseif race_driver and race_driver.finished then
        clip,restart=driver_motion.present(visual.motion,driver_motion.result_clip(race_driver.position))
    else
        clip,restart=driver_motion.step(visual.motion,dt,kart.speed or 0,kart.visual_steer or 0,
            {phase=phase,grounded=kart.grounded,boosted=(kart.boost_time or 0)>0,drifting=kart.drifting})
    end
    if restart then play(visual.driver,clip,visual.review_loop) end
end
function M.new(fog,entries,appearance,human_count)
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
        if i<=(human_count or 1) and appearance and appearance.color then
            local c=appearance.color;go.set(model(root),"paint",vmath.vector4(c[1],c[2],c[3],1))
        end
        local body=factory.create(driver.factory)
        go.set_parent(body,root,false)
        local seat=kart.seat
        go.set_position(vmath.vector3(seat[1],seat[2]-.28,seat[3]),body)
        go.set(model(root),"fog_color",fog); go.set(model(body),"fog_color",fog)
        local wheels={}
        -- A hero kart may bring its own wheel model and radius; every other kart keeps the shared wheel.
        local wheel_factory=kart.wheel_factory or definitions.data.wheel_factory
        for j,p in ipairs(kart.wheels) do
            local wheel=factory.create(wheel_factory)
            go.set_parent(wheel,root,false)
            go.set_position(vmath.vector3(p[1],p[2]-.28,p[3]),wheel)
            go.set(model(wheel),"fog_color",fog)
            if i<=(human_count or 1) and appearance and appearance.wheel_style then local c=appearance.wheel_style;go.set(model(wheel),"wheel_finish",vmath.vector4(c[1],c[2],c[3],1)) end
            wheels[j]=wheel
        end
        state.objects[i]=root; state.entries[i]={driver=body,wheels=wheels,radius=kart.wheel_radius or .33,motion=driver.animated and driver_motion.new(driver.motion_clips) or nil}; state.spin[i]=0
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
        if visual.motion then visual.motion=driver_motion.new(visual.motion.extra_clips);play(visual.driver,driver_motion.CLIP.idle) end
    end
end
function M.step(state,session,dt)
    local paused=session.race.paused and true or false
    if paused~=(state.paused or false) then
        -- freeze or resume clip playback without restarting anything
        state.paused=paused
        for _,visual in ipairs(state.entries) do
            if visual.motion then go.set(model(visual.driver),"playback_rate",paused and 0 or 1) end
        end
    end
    if paused then return end
    listen(state,session)
    for i,k in ipairs(session.karts) do
        local visual=state.entries[i]
        state.spin[i]=(state.spin[i]+k.speed/visual.radius*dt)%(2*math.pi)
        go.set_rotation(vmath.quat_rotation_z(-(k.roll or 0)*.35),visual.driver)
        if visual.motion then animate(visual,session.race.drivers and session.race.drivers[i],k,dt,session.race.phase) end
        for j,id in ipairs(visual.wheels) do
            local steer=j<=2 and (k.visual_steer or 0)*.32 or 0
            go.set_rotation(vmath.quat_rotation_y(steer)*vmath.quat_rotation_x(state.spin[i]),id)
        end
        local boosted=(k.boost_time or 0)>0
        go.set(model(state.objects[i]),"concert",vmath.vector4(boosted and 1 or .3,boosted and 1 or 0,0,0))
    end
end
return M
