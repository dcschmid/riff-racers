-- Opt-in art review camera (racing.showcase=1..21); normal play never loads a view.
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
    {fit=true,fov=50},                                  -- 8 track review: straight down over the whole circuit (top-down readability)
    {offset={0,2.6,-9},target={0,16,70},fov=64},         -- 9 hero review: low behind the kart, looking up at what stands ahead (stage, skull, gantries)
    {offset={-5,3.5,-14},target={0,8,40},fov=70},        -- 10 hero review: wide low three-quarter from behind
    {offset={0,75,-30},target={0,0,30},fov=55},          -- 11 landmark review: high and close above the road ahead (large structures from above)
    {offset={1.5,2.6,-4},target={-13,1.4,-3.5},fov=62}, -- 12 pit review: from the middle of a pit lane across the apron into the service bays on its left (start the kart on the lane)
    {offset={0,1.3,1.55},target={0,1.255,-.1},fov=15},   -- 13 driver face close-up, straight on (likeness review)
    {offset={-.85,1.31,1.3},target={0,1.255,-.1},fov=15}, -- 14 driver face close-up, three-quarter (likeness review)
    {offset={-3.6,.9,0},target={0,.62,0},fov=30},        -- 15 side profile from the driver's right (the hand brake lever side)
    {offset={0,1.14,1.95},target={0,1.11,-.06},fov=15},      -- 16 Daniel Stormforge face close-up, straight on (in the Iron Valkyrie)
    {offset={-1.1,1.17,1.6},target={0,1.11,-.06},fov=15},    -- 17 Daniel Stormforge face close-up, three-quarter
    {offset={2.86,1.3,3},target={0,.65,-.13},fov=30},        -- 18 cockpit three-quarter (driver, steering wheel and seat), fits all twelve pairs
    {offset={0,1.31,1.95},target={0,1.28,-.13},fov=17},      -- 19 Tex Rivers face close-up, straight on (in the Backroad Kart)
    {offset={-1.1,1.34,1.6},target={0,1.28,-.13},fov=17},    -- 20 Tex Rivers face close-up, three-quarter
    {offset={1.5,1.75,1.25},target={0,.85,.05},fov=30},      -- 21 hands on the steering wheel, from the front and above, fits all twelve pairs
}
function M.new()
    local index=tonumber(require("game.core.build_info").dev_config("racing.showcase","0")) or 0
    return VIEWS[index] or require("game.main.photo").new()       -- racing.photo: free camera for track screenshots (photo.lua; nil in normal play)
end
function M.step(view,kart,track)
    if not view then return end
    if view.photo then return require("game.main.photo").step(view,kart,track) end
    if view.fit then
        -- Above the middle of the road network, high enough that its longer side fits the field of view; a little behind the vertical so the look-at stays defined.
        if not view.box then
            local x0,x1,z0,z1=math.huge,-math.huge,math.huge,-math.huge
            for _,pt in ipairs(track.points) do x0,x1,z0,z1=math.min(x0,pt.x),math.max(x1,pt.x),math.min(z0,pt.z),math.max(z1,pt.z) end
            view.box={x=(x0+x1)/2,z=(z0+z1)/2,size=math.max(x1-x0,z1-z0)+90}
        end
        local g=view.box
        local height=g.size/(2*math.tan(math.rad(view.fov)/2))
        local eye,target=vmath.vector3(g.x,height,g.z-height*.02),vmath.vector3(g.x,0,g.z)
        local look=vmath.matrix4_look_at(eye,target,vmath.vector3(0,0,1))
        go.set_position(eye,"/camera")
        go.set_rotation(vmath.quat_matrix4(vmath.inv(look)),"/camera")
        go.set("/camera#camera","fov",math.rad(view.fov))
        go.set("/camera#camera","far_z",height*1.6)           -- the chase camera's far plane (300 m) would cut the map
        return
    end
    local c,s=math.cos(kart.yaw),math.sin(kart.yaw)
    local function world(o) return vmath.vector3(kart.x+o[1]*c+o[3]*s,kart.y-.28+o[2],kart.z-o[1]*s+o[3]*c) end
    local eye,target=world(view.offset),world(view.target)
    local look=vmath.matrix4_look_at(eye,target,vmath.vector3(0,1,0))
    go.set_position(eye,"/camera")
    go.set_rotation(vmath.quat_matrix4(vmath.inv(look)),"/camera")
    go.set("/camera#camera","fov",math.rad(view.fov))
end
return M
