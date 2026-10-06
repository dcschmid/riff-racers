local definitions=require "game.core.racers.definitions"
local M={}
local function model(id) return msg.url(nil,id,"model") end
function M.new(fog,entries,appearance,human_count)
    local state={objects={},entries={},spin={}}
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
        for j,p in ipairs(kart.wheels) do
            local wheel=factory.create(definitions.data.wheel_factory)
            go.set_parent(wheel,root,false)
            go.set_position(vmath.vector3(p[1],p[2]-.28,p[3]),wheel)
            go.set(model(wheel),"fog_color",fog)
            wheels[j]=wheel
        end
        state.objects[i]=root; state.entries[i]={driver=body,wheels=wheels}; state.spin[i]=0
    end
    return state
end
function M.reset(state)
    for i in ipairs(state.spin) do state.spin[i]=0 end
end
function M.step(state,session,dt)
    if session.race.paused then return end
    for i,k in ipairs(session.karts) do
        state.spin[i]=(state.spin[i]+k.speed/.33*dt)%(2*math.pi)
        local visual=state.entries[i]
        go.set_rotation(vmath.quat_rotation_z(-(k.roll or 0)*.35),visual.driver)
        for j,id in ipairs(visual.wheels) do
            local steer=j<=2 and (k.visual_steer or 0)*.32 or 0
            go.set_rotation(vmath.quat_rotation_y(steer)*vmath.quat_rotation_x(state.spin[i]),id)
        end
        local boosted=(k.boost_time or 0)>0
        go.set(model(state.objects[i]),"concert",vmath.vector4(boosted and 1 or .3,boosted and 1 or 0,0,0))
    end
end
return M
