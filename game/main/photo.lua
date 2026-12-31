-- Opt-in photo camera for track screenshots (racing.photo=<spec>; development builds only, normal play never loads this module).
-- A free camera over the real race scene: overview, isometric and highlight shots with the engine's own lighting, shadows and weather.
-- It only places the "/camera" object; it never touches karts, AI, physics, track or race rules (the race merely pauses when a shot is frozen).
--   racing.photo = "pos=x,y,z;look=x,y,z;up=x,y,z;fov=deg;near=m;far=m;ortho=zoom;rel=kart;haze=start,finish,max;freeze=seconds;trace=seconds"
--     pos/look   camera position and the point it looks at (world metres, y is up; a straight-down view needs an explicit up such as up=0,0,-1)
--     rel        a kart number: pos/look are then offsets in that kart's own frame (x to its left, y above its ground, z ahead) at the moment of the shot
--     fov        vertical field of view in degrees (perspective)       near/far  clip planes
--     ortho      orthographic projection; the value is the zoom in window pixels per world metre (overview and isometric shots)
--     haze       replaces the distance haze of the track (a view from far above would be fogged out otherwise)
--     freeze     pauses the race at this race time (seconds; -1 = as soon as the first frames are drawn, i.e. on the grid)
--     trace      prints PHOTO_TRACE lines of the first kart every this many race seconds (to find the moment of a jump)
--     preroll    runs the track's own weather model this many seconds ahead before the shot (rain and snow build up over several seconds; nothing but the
--                weather is touched, the karts stay where they are)
--     field_n/field_l  with racing.review_node: puts the other karts on the road around the player instead of parking them off the map
--                (field_n = nodes ahead (+) or behind (-) the review node per kart 2, 3, ...; field_l = lane offset in metres per kart); the AI drives them on
--   The engine prints PHOTO_FROZEN when it pauses; a capture script waits a few seconds for shadows and weather to settle, then takes its picture.
local M={}
local function numbers(text)
    local list={}
    for value in tostring(text or ""):gmatch("[^,]+") do list[#list+1]=tonumber(value) end
    return list
end
function M.parse(spec)
    local view={photo=true,fov=50,near=1,far=3000,up={0,1,0}}
    for key,value in spec:gmatch("([%w_]+)=([^;]*)") do
        local list=numbers(value)
        if key=="pos" or key=="look" or key=="up" or key=="haze" or key=="field_n" or key=="field_l" then view[key]=list
        else view[key]=list[1] end
    end
    assert(view.pos and view.look,"racing.photo needs pos=... and look=...")
    return view
end
function M.new()
    local spec=require("game.core.build_info").dev_config("racing.photo","")
    if spec=="" then return nil end
    local view=M.parse(spec)
    view.frames=0
    return view
end
local function apply_haze(view,session)
    if view.haze_done or not view.haze then return end
    view.haze_done=true
    local rig=session.world.environment.lighting
    if rig and rig.haze then
        rig.haze={start=view.haze[1],finish=view.haze[2],max=view.haze[3]}
        print(string.format("PHOTO_HAZE %.0f %.0f %.2f",view.haze[1],view.haze[2],view.haze[3]))
    end
end
-- Offsets in a kart's frame -> world (the same frame the opt-in showcase views use).
local function in_kart_frame(k,o)
    local c,s=math.cos(k.yaw),math.sin(k.yaw)
    return vmath.vector3(k.x+o[1]*c+o[3]*s,k.y-.28+o[2],k.z-o[1]*s+o[3]*c)
end
-- The review start (game/main/review.lua) parks every kart but the player far off the map; a photo may put them back on the road around the player.
local function place_field(view,session)
    if view.field_done or not view.field_n then return end
    view.field_done=true
    local build=require "game.core.build_info"
    local node=tonumber(build.dev_config("racing.review_node","0")) or 0
    if node<1 then return end
    local controller=require "game.core.kart.controller"
    local query=require "game.core.track.query"
    local track=session.track
    local count=#track.points
    local speed=tonumber(build.dev_config("racing.review_speed","18")) or 18
    for j=2,#session.karts do
        local offset=view.field_n[j-1]
        if offset then
            local at=(node+offset-1)%count+1
            local spawn=query.spawn(track,at,view.field_l and view.field_l[j-1] or 0)
            local k,d=session.karts[j],session.race.drivers[j]
            controller.reset(k,spawn)
            k.vx,k.vz,k.speed=math.sin(spawn.yaw)*speed,math.cos(spawn.yaw)*speed,speed
            local last=1
            for i,gate in ipairs(track.checkpoints) do if gate.node<=at then last=i end end
            d.last_gate=last;d.next_gate=last%#track.checkpoints+1;d.passed=last-1;d.finished=false
        end
    end
    print("PHOTO_FIELD placed around node "..node)
end
-- Lets the weather of this race develop for `view.preroll` seconds (the model's own step, so wetness, clouds and precipitation are what a race would have by then).
local function preroll(view,session)
    if view.preroll_done or not view.preroll then return end
    view.preroll_done=true
    local w=session.weather
    if not (w and w.enabled) then return end
    local weather=require "game.core.weather.manager"
    local puddles=require "game.core.weather.puddles"
    local steps=math.floor(view.preroll*30)
    for _=1,steps do
        weather.step(w,1/30,weather.race_progress(session.race))
        puddles.update(session.puddles,w)
    end
    print(string.format("PHOTO_PREROLL %.1fs rain=%.2f wet=%.2f snow=%.2f",view.preroll,w.rain_intensity or 0,w.road_wetness or 0,w.snow_amount or 0))
end
function M.step(view,kart,track)
    local session=require("game.core.session").current
    if not session then return end
    apply_haze(view,session)
    place_field(view,session)
    preroll(view,session)
    local pos,look
    if view.rel and session.karts[view.rel] then
        pos,look=in_kart_frame(session.karts[view.rel],view.pos),in_kart_frame(session.karts[view.rel],view.look)
    else
        pos,look=vmath.vector3(view.pos[1],view.pos[2],view.pos[3]),vmath.vector3(view.look[1],view.look[2],view.look[3])
    end
    local matrix=vmath.matrix4_look_at(pos,look,vmath.vector3(view.up[1],view.up[2],view.up[3]))
    go.set_position(pos,"/camera")
    go.set_rotation(vmath.quat_matrix4(vmath.inv(matrix)),"/camera")
    go.set("/camera#camera","fov",math.rad(view.fov))
    go.set("/camera#camera","near_z",view.near)
    go.set("/camera#camera","far_z",view.far)
    if view.ortho and not view.ortho_sent then
        view.ortho_sent=true
        msg.post("/camera#camera","set_camera",{orthographic_projection=1,orthographic_zoom=view.ortho,near_z=view.near,far_z=view.far,fov=math.rad(view.fov),aspect_ratio=1})
    end
    view.frames=view.frames+1
    local race=session.race
    if view.trace and race.phase=="racing" and race.elapsed>=(view.next_trace or 0) then
        view.next_trace=(view.next_trace or 0)+view.trace
        local k=session.karts[1]
        print(string.format("PHOTO_TRACE t=%.2f x=%.1f y=%.2f z=%.1f yaw=%.2f speed=%.1f grounded=%s",race.elapsed,k.x,k.y,k.z,k.yaw,k.speed,tostring(k.grounded)))
    end
    if view.freeze and not view.frozen and view.frames>=3 then
        if (view.freeze<0) or (race.phase=="racing" and race.elapsed>=view.freeze) then
            view.frozen=view.frames
            race.paused=true
            local k=session.karts[1]
            print(string.format("PHOTO_FROZEN track=%s t=%.2f phase=%s kart1=%.1f,%.2f,%.1f yaw=%.2f speed=%.1f grounded=%s",session.track.id,race.elapsed,race.phase,k.x,k.y,k.z,k.yaw,k.speed,tostring(k.grounded)))
        end
    end
end
return M
