-- Flat, stylized icons built from box nodes (the UI fonts have no lock or arrow glyphs), and the trophies: pictures of the modelled ones.
-- Every builder places the icon centred on x,y inside a box of about s x s canvas units and returns
-- {nodes=..., shine=...}; callers fade or slide an icon by building it inside a view.group.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local M={colors={gold={1,.79,.38},silver={.8,.86,.95},bronze={.84,.52,.29},slate={.55,.6,.72},empty={.34,.4,.54}}}
local function part(self,icon,x,y,w,h,c,rotation)
    local node=view.box(self,x,y,w,h,c)
    if rotation then gui.set_rotation(node,vmath.vector3(0,0,rotation)) end
    icon.nodes[#icon.nodes+1]=node
    return node
end
local function shade(c,k,a) return {c[1]*k,c[2]*k,c[3]*k,a or c[4] or 1} end
-- Every track has a trophy of its own (docs/trophies.md); the champion's cup of the world stands for everything that is not about one track.
M.trophies={iron_chorus=true,razorline_riot=true,cathedral_of_ash=true,machine_reign=true,frostfire_run=true}
function M.trophy_image(track,tier) return "trophy-"..(M.trophies[track] and track or "metal_champion").."-"..(tier or "silver") end
-- tier: "gold" | "silver" | "bronze"; nil shows the dark shape of the trophy ("not earned yet"). `shine` is a second picture on top that
-- brightens the trophy; callers set its alpha.
function M.trophy(self,x,y,s,tier,track)
    local icon={nodes={},earned=tier~=nil}
    local image=M.trophy_image(track,tier)
    local node=part(self,icon,x,y,s,s,tier and {1,1,1,1} or {.34,.42,.60,.8})
    gui.set_texture(node,"career_art");gui.play_flipbook(node,image)
    if tier then
        icon.shine=part(self,icon,x,y,s,s,{1,1,1,.12})
        gui.set_texture(icon.shine,"career_art");gui.play_flipbook(icon.shine,image);gui.set_blend_mode(icon.shine,gui.BLEND_ADD)
    end
    return icon
end
function M.lock(self,x,y,s,c)
    c=c or M.colors.slate
    local icon={nodes={}}
    part(self,icon,x-s*.2,y+s*.2,s*.09,s*.36,c)               -- shackle
    part(self,icon,x+s*.2,y+s*.2,s*.09,s*.36,c)
    part(self,icon,x,y+s*.38,s*.49,s*.09,c)
    part(self,icon,x,y-s*.08,s*.66,s*.46,c)                   -- body
    part(self,icon,x,y-s*.04,s*.1,s*.2,{.035,.045,.09,1})     -- keyhole
    return icon
end
-- Check mark from two rotated bars (the fonts have no check glyph): short arm down-right, long arm up-right.
function M.check(self,x,y,s,c)
    c=c or M.colors.slate
    local icon={nodes={}}
    part(self,icon,x-s*.18,y-s*.06,s*.14,s*.36,c,45)
    part(self,icon,x+s*.12,y+s*.06,s*.14,s*.66,c,-45)
    return icon
end
-- Small rotated square: "unlocked, not completed yet".
function M.diamond(self,x,y,s,c)
    local icon={nodes={}}
    part(self,icon,x,y,s*.5,s*.5,c or M.colors.empty,45)
    return icon
end
-- Profile badge: a medal (diamond with a dark inner diamond and a bright core). c is the medal colour.
function M.badge(self,x,y,s,c)
    c=c or M.colors.gold
    local icon={nodes={}}
    part(self,icon,x,y,s*.78,s*.78,c,45)
    part(self,icon,x,y,s*.5,s*.5,{.035,.045,.09,1},45)
    part(self,icon,x,y,s*.24,s*.24,c,45)
    return icon
end
-- Generic controller (no vendor shapes, no letters): body, two grips, a cross and two buttons.
function M.gamepad(self,x,y,s,c)
    c=c or M.colors.slate
    local icon,ink={nodes={}},{.035,.045,.09,1}
    part(self,icon,x-s*.3,y-s*.2,s*.26,s*.46,c,14);part(self,icon,x+s*.3,y-s*.2,s*.26,s*.46,c,-14)
    part(self,icon,x,y,s*.9,s*.46,c)
    part(self,icon,x-s*.26,y,s*.22,s*.06,ink);part(self,icon,x-s*.26,y,s*.06,s*.22,ink)
    part(self,icon,x+s*.2,y+s*.06,s*.08,s*.08,ink,45);part(self,icon,x+s*.3,y-s*.04,s*.08,s*.08,ink,45)
    return icon
end
function M.keyboard(self,x,y,s,c)
    c=c or M.colors.slate
    local icon,ink={nodes={}},{.035,.045,.09,1}
    part(self,icon,x,y,s,s*.56,c)
    for row=0,1 do for col=-1,1 do part(self,icon,x+col*s*.28,y+s*.1-row*s*.15,s*.2,s*.09,ink) end end
    part(self,icon,x,y-s*.2,s*.5,s*.08,ink)
    return icon
end
-- Round shapes come from a generated disc texture; without it a box stands in, so the icon still reads.
local function disc(self,icon,x,y,d,c)
    glow.ensure()
    if not glow.ok.disc then return part(self,icon,x,y,d*.85,d*.85,c) end
    local node=glow.node(self,"disc",x,y,d,d,c);icon.nodes[#icon.nodes+1]=node;return node
end
-- Wheel rim and six spokes use five primitives, shared by the menu screens.
function M.wheel(self,x,y,s,c)
    local icon={nodes={}};c=c or M.colors.silver
    disc(self,icon,x,y,s,c);disc(self,icon,x,y,s*.72,{.035,.045,.09,1})
    for _,a in ipairs({0,60,120}) do part(self,icon,x,y,s*.65,s*.075,c,a) end
    return icon
end
-- Two racer silhouettes for shared lobby readiness, using the existing disc and box primitives.
function M.players(self,x,y,s,c)
    local icon={nodes={}};c=c or M.colors.slate
    disc(self,icon,x+s*.25,y+s*.12,s*.29,shade(c,.78))
    part(self,icon,x+s*.25,y-s*.25,s*.34,s*.34,shade(c,.78))
    disc(self,icon,x-s*.16,y+s*.22,s*.38,c)
    part(self,icon,x-s*.16,y-s*.24,s*.53,s*.43,c)
    return icon
end
-- Side-view kart silhouette facing right, s units long: paint tints the body, trim the stripe, wings and helmet.
function M.kart(self,x,y,s,paint,trim)
    paint=paint or M.colors.slate;trim=trim or M.colors.silver
    local icon,ink,tyre={nodes={}},{.035,.045,.09,1},{.1,.12,.17,1}
    part(self,icon,x,y-s*.215,s*.86,s*.035,{0,0,0,.35})                    -- ground shadow
    part(self,icon,x-s*.3,y+s*.055,s*.03,s*.13,{trim[1],trim[2],trim[3],(trim[4] or 1)*.55});part(self,icon,x-s*.3,y+s*.13,s*.2,s*.035,trim)   -- rear wing
    part(self,icon,x,y-s*.04,s*.74,s*.13,paint);part(self,icon,x+s*.31,y-s*.07,s*.26,s*.08,paint,10)    -- body, nose
    part(self,icon,x,y-s*.045,s*.58,s*.025,trim)                           -- stripe
    part(self,icon,x-s*.04,y+s*.065,s*.16,s*.11,ink)                       -- seat
    disc(self,icon,x-s*.02,y+s*.17,s*.12,trim);part(self,icon,x+s*.035,y+s*.17,s*.05,s*.03,ink)         -- helmet, visor
    part(self,icon,x+s*.43,y-s*.115,s*.1,s*.03,trim)                       -- front wing
    for _,wx in ipairs({-.25,.27}) do disc(self,icon,x+s*wx,y-s*.125,s*.17,tyre);disc(self,icon,x+s*wx,y-s*.125,s*.07,trim) end
    return icon
end
function M.speaker(self,x,y,s,c)
    local icon={nodes={}};c=c or M.colors.slate
    part(self,icon,x-s*.28,y,s*.22,s*.3,c);part(self,icon,x-s*.08,y,s*.23,s*.52,c)
    for _,a in ipairs({-1,1}) do part(self,icon,x+s*.28,y+a*s*.17,s*.08,s*.32,c,a*25) end
    return icon
end
function M.monitor(self,x,y,s,c)
    local icon={nodes={}};c=c or M.colors.slate
    part(self,icon,x,y+s*.08,s*.92,s*.6,c);part(self,icon,x,y+s*.08,s*.74,s*.42,{.035,.045,.09,1})
    part(self,icon,x,y-s*.3,s*.09,s*.2,c);part(self,icon,x,y-s*.4,s*.47,s*.07,c)
    return icon
end
function M.accessibility(self,x,y,s,c)
    local icon={nodes={}};c=c or M.colors.slate
    disc(self,icon,x,y+s*.32,s*.22,c);part(self,icon,x,y-s*.03,s*.12,s*.4,c)
    part(self,icon,x,y+s*.09,s*.76,s*.09,c)
    for _,a in ipairs({-1,1}) do part(self,icon,x+a*s*.14,y-s*.32,s*.09,s*.4,c,a*24) end
    return icon
end
function M.list(self,x,y,s,c)
    local icon={nodes={}};c=c or M.colors.slate
    for i=-1,1 do part(self,icon,x-s*.32,y+i*s*.25,s*.15,s*.14,c);part(self,icon,x+s*.1,y+i*s*.25,s*.5,s*.1,c) end
    return icon
end
return M
