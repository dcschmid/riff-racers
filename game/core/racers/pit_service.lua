-- Two nearby services at most (8 skinned mechanics + 8 spare wheels).
-- Distant services retain gameplay; this is bounded presentation, like crowd culling.
local motion=require "game.core.racers.service_motion"
local viewers=require "game.core.environment.viewers"
local M={}
local ACTIVE={PIT_APPROACH=true,PIT_STOPPED=true,PIT_SERVICING=true,PIT_RELEASE=true}
local function model_url(id) return msg.url(nil,id,"model") end
local function tint(compound)
    return compound=="wet" and vmath.vector4(.82,.9,1,1)
        or compound=="snow" and vmath.vector4(1.15,1.15,1.2,1) or vmath.vector4(1,1,1,1)
end
local function world(k,x,y,z)
    local c,s=math.cos(k.yaw),math.sin(k.yaw)
    return vmath.vector3(k.x+x*c+z*s,k.y-.28+y,k.z-x*s+z*c)
end
local function seat(v)
    for j,id in ipairs(v.wheels) do
        local a=v.anchors[j]
        go.set_position(vmath.vector3(a[1],a[2]-.28,a[3]),id)
        go.set(model_url(id),"tint",tint(v.compound))
    end
end
function M.clear(v)
    if v.service then
        if v.service.chief then go.delete(v.service.chief) end
        for _,crew in ipairs(v.service.crew) do go.delete(crew) end
        for _,wheel in ipairs(v.service.spares) do go.delete(wheel) end
        v.service=nil
    end
    seat(v)
end
local function create(v,k,fog)
    local s={crew={},spares={},old=k.tyres and k.tyres.compound or "dry"}
    for j=1,4 do
        local c=factory.create("#pit_technician")
        local w=factory.create(v.wheel_factories[j])
        s.crew[j],s.spares[j]=c,w
        if v.kart_scale~=1 then go.set_scale(v.kart_scale,w) end
        for _,id in ipairs({c,w}) do go.set(model_url(id),"fog_color",fog) end
        local hub=v.anchors[j][2]
        local clip=hub<.245 and "pit_service_low" or hub<.31 and "pit_service_mid" or "pit_service"
        model.play_anim(model_url(c),clip,go.PLAYBACK_LOOP_FORWARD,{playback_rate=0})
    end
    -- the crew chief: one more figure per service (same budget rule: at most two services nearby)
    s.chief=factory.create("#pit_chief")
    go.set(model_url(s.chief),"fog_color",fog)
    model.play_anim(model_url(s.chief),"chief_ready",go.PLAYBACK_LOOP_FORWARD)
    s.chief_clip="chief_ready"
    v.service=s
end
local function bay_pose(session,k)
    local p=k.pit
    if p.state~="PIT_APPROACH" then return k end
    local bay=session.pit.anchors.bays[p.bay]
    if bay then return {x=bay.x,z=bay.z,y=k.y,yaw=bay.yaw} end
    local at=p.stop
    for _,seg in ipairs(session.track.pitlane.segments) do
        if at>=seg.s and at<=seg.s+seg.length then
            return {x=seg.x+seg.dx*(at-seg.s),z=seg.z+seg.dz*(at-seg.s),y=k.y,yaw=seg.yaw}
        end
    end
    return k
end
function M.step(state,session)
    if not session.pit then return end
    -- S4-E5 (A-18): "nearby" is measured from the karts a camera looks at (game/core/environment/viewers.lua, the rule of Sprint 3's AP-19): the capture target, else every human kart (in co-op
    -- split screen both, so the second human's own service has a crew on ITS screen wherever that kart is), else kart 1. Alone, or with a capture target, that is exactly the one kart it always was.
    local list,n=viewers.list(session,state.viewers)
    state.viewers=list
    local selected={}
    for i,k in ipairs(session.karts) do
        local p=k.pit
        if p and ACTIVE[p.state] and p.bay>0 and p.stop-p.s<36 then
            local d=viewers.d2(list,n,k.x,k.z)
            if d<90^2 then selected[#selected+1]={i=i,d=d} end
        end
    end
    table.sort(selected,function(a,b) return a.d<b.d end)
    local keep={}
    for n=1,math.min(2,#selected) do keep[selected[n].i]=true end
    local sky=session.world.environment.sky
    local fog=vmath.vector4(sky[1],sky[2],sky[3],1)
    -- go.delete gives a model back at the end of the frame only, so a crew that leaves still counts now. A new one waits a frame for its place: never three crews (27 models) at once.
    local busy=0
    for i,v in ipairs(state.entries) do
        if v.service then
            busy=busy+1
            if not keep[i] then M.clear(v) end
        end
    end
    for i,v in ipairs(state.entries) do
        local k=session.karts[i]
        if keep[i] and (v.service or busy<2) then
            if not v.service then create(v,k,fog);busy=busy+1 end
            local s,p=v.service,k.pit
            local serving=p.state=="PIT_SERVICING"
            local t=serving and (p.service or 0) or p.state=="PIT_RELEASE" and 1 or 0
            local m=motion.sample(t)
            local base=bay_pose(session,k)
            if serving then s.base={x=k.x,y=k.y,z=k.z,yaw=k.yaw} end
            if p.state=="PIT_RELEASE" and s.base then base=s.base end
            for j,id in ipairs(v.wheels) do
                local a=v.anchors[j];local side=a[1]<0 and -1 or 1
                -- No wheel spins under a mechanic; steering is centered for the tool.
                if serving then
                    go.set_position(vmath.vector3(a[1]+side*m.old_out,a[2]-.28,a[3]+m.old_back),id)
                    go.set_rotation(vmath.quat(),id)
                    go.set(model_url(id),"tint",tint(s.old))
                else seat(v) end
                local new=s.spares[j]
                local released=p.state=="PIT_RELEASE"
                local extra=released and 1.07 or serving and m.new_out or .62
                local ahead=released and -.65 or serving and m.new_ahead or .65
                go.set_position(world(base,a[1]+side*extra,a[2],a[3]+ahead),new)
                go.set_rotation(vmath.quat_rotation_y(base.yaw),new)
                go.set(model_url(new),"tint",tint(released and s.old or k.tyres and k.tyres.compound))
                local c=s.crew[j]
                local stand=.86+.38*(1-m.working)
                go.set_position(world(base,a[1]+side*stand,0,a[3]),c)
                go.set_rotation(vmath.quat_rotation_y(base.yaw-side*math.pi/2),c)
                -- Wheel radius determines a small vertical offset of the tool/contact point.
                go.set(model_url(c),"cursor",math.min(.9999,t))
            end
            -- The chief stands ahead of the kart, beside the bay, facing it: ready, then check, then the release signal. Position and heading
            -- are fixed per service (no walking pose exists, so the chief never slides); only the clip changes with the service state.
            local clip,playback=motion.chief_clip(p.state,t,p.held)
            if clip~=s.chief_clip then
                s.chief_clip=clip
                model.play_anim(model_url(s.chief),clip,playback=="once" and go.PLAYBACK_ONCE_FORWARD or go.PLAYBACK_LOOP_FORWARD)
            end
            go.set_position(world(base,-1.7,0,2.6),s.chief)
            go.set_rotation(vmath.quat_rotation_y(base.yaw+math.pi*.85),s.chief)
        end
    end
end
return M
