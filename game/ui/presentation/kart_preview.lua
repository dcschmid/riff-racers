-- Static show kart assembled from the race parts (body, four tyres, steering wheel), mirroring core/racers/view.lua:
-- the root sits on the ground, every part is scaled by its own object (the engine ignores component scale in prototypes).
-- Only drivers with their own registered kart have one (kart_catalog is generated from racers.json); others show none.
local catalog=require "game.ui.presentation.kart_catalog"
local M={}
-- Probe bookkeeping (racing.menu_probe=1): every root ever created and whether the engine still has it, so an orphaned kart is visible as a count.
local roots={}
local function probe() return require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" end
function M.live()
    local n=0
    for root in pairs(roots) do if go.exists(root) then n=n+1 else roots[root]=nil end end
    return n
end
function M.forget() roots={} end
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
    local body=part("body",{0,0,0})
    for i,w in ipairs(k.wheels) do part(i<=2 and "wf" or "wr",w) end
    if k.steering and k.steering.position then part("st",k.steering.position,vmath.quat_rotation_x(math.rad(k.steering.tilt or 0))) end
    roots[root]=true
    if probe() then print(string.format("SHOW_KART create %s live=%d",driver_id,M.live())) end
    return {root=root,id=driver_id,length=3.2,body=body}
end
-- Local box (lo, hi = {x,y,z} metres, registered scale applied) of a created show kart: the engine's own bounds of the body model plus the wheels
-- (+-0.2 m across, +-0.27 m round). nil when the engine cannot tell. Used to keep the kart inside the frame (select_view.fit).
function M.bounds(driver_id,kart)
    local k=catalog[driver_id];if not k or not kart then return nil end
    local ok,box=pcall(model.get_aabb,msg.url(nil,kart.body,"model"))
    if not ok or not box or not box.min then return nil end
    local f=k.scale
    local lo={box.min.x*f,box.min.y*f,box.min.z*f};local hi={box.max.x*f,box.max.y*f,box.max.z*f}
    for _,w in ipairs(k.wheels) do
        lo[1]=math.min(lo[1],(w[1]-.2)*f);hi[1]=math.max(hi[1],(w[1]+.2)*f)
        lo[2]=math.min(lo[2],0);lo[3]=math.min(lo[3],(w[3]-.27)*f);hi[3]=math.max(hi[3],(w[3]+.27)*f)
    end
    return lo,hi
end
function M.delete(kart)
    if kart and go.exists(kart.root) then go.delete(kart.root,true) end
    if kart then roots[kart.root]=nil end
    if probe() and kart then print(string.format("SHOW_KART delete %s live=%d",tostring(kart.id),M.live())) end
end
return M
