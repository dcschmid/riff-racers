-- Opt-in art review camera (racing.showcase=1..7); normal play never loads a view.
-- Frames the player's driver/kart in the real engine renderer with real lighting.
local M={}
local VIEWS={
    {offset={2.0,1.15,2.9},target={0,.75,0},fov=34},    -- 1 front three-quarter
    {offset={-1.7,1.55,-3.2},target={0,.85,0},fov=34},  -- 2 rear three-quarter
    {offset={3.6,.9,0},target={0,.62,0},fov=30},        -- 3 side profile
    {offset={.55,1.25,1.25},target={0,1.25,-.1},fov=30}, -- 4 driver portrait
    {offset={26,6,-8},target={-3,2,6},fov=58},          -- 5 track review: side view from the outside of the road, a little above
    {offset={-17,-7,-24},target={0,2,12},fov=62},       -- 6 track review: from below and beside raised decks (bridge undersides)
    {offset={0,34,-62},target={0,2,24},fov=52},         -- 7 track review: high overview from behind
}
function M.new()
    local index=tonumber(require("game.core.build_info").dev_config("racing.showcase","0")) or 0
    return VIEWS[index]
end
function M.step(view,kart)
    if not view then return end
    local c,s=math.cos(kart.yaw),math.sin(kart.yaw)
    local function world(o) return vmath.vector3(kart.x+o[1]*c+o[3]*s,kart.y-.28+o[2],kart.z-o[1]*s+o[3]*c) end
    local eye,target=world(view.offset),world(view.target)
    local look=vmath.matrix4_look_at(eye,target,vmath.vector3(0,1,0))
    go.set_position(eye,"/camera")
    go.set_rotation(vmath.quat_matrix4(vmath.inv(look)),"/camera")
    go.set("/camera#camera","fov",math.rad(view.fov))
end
return M
