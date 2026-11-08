-- Static show kart assembled from the race parts (body, four tyres, steering wheel), mirroring core/racers/view.lua:
-- the root sits on the ground, every part is scaled by its own object (the engine ignores component scale in prototypes).
-- Only drivers with their own registered kart have one (kart_catalog is generated from racers.json); others show none.
local catalog=require "game.ui.presentation.kart_catalog"
local M={}
function M.has(driver_id) return catalog[driver_id]~=nil end
function M.info(driver_id) return catalog[driver_id] end
function M.create(driver_id,position,yaw)
    local k=catalog[driver_id];if not k then return nil end
    local root=factory.create("#kart_root",position,vmath.quat_rotation_y(yaw or 0))
    local scale=k.scale
    local function part(name,at,rotation)
        local id=factory.create("#"..k.ids[name])
        go.set_parent(id,root,false);go.set_position(vmath.vector3(at[1]*scale,at[2]*scale,at[3]*scale),id)
        if rotation then go.set_rotation(rotation,id) end
        if scale~=1 then go.set_scale(scale,id) end
        return id
    end
    part("body",{0,0,0})
    for i,w in ipairs(k.wheels) do part(i<=2 and "wf" or "wr",w) end
    if k.steering and k.steering.position then part("st",k.steering.position,vmath.quat_rotation_x(math.rad(k.steering.tilt or 0))) end
    return {root=root,id=driver_id,length=3.2}
end
function M.delete(kart) if kart and go.exists(kart.root) then go.delete(kart.root,true) end end
return M
