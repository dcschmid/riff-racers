-- What lies under a kart, as far as the game's own track data says (Sprint 3 / AP-08). READ-ONLY and additive: `query.surface` (road / offroad, the one the handling reads) is not touched and nothing
-- here is read back by the simulation; effects and (later) sounds ask this module which material the kart is on.
-- There is no new data and no guess: every class below is a rule the track builders already apply, with the numbers they use.
--   asphalt   the racing road (|lateral| <= half the road width)                                                    tools/asset_import/track_geometry.py `road_slabs`
--   pit       the pit lane and its apron (outside the racing road, inside `pitlane`)                              game/core/track/pitlane.lua
--   route     a shortcut route the kart is on                                                                     game/core/track/routes.lua (state.active)
--   metal     a shortcut route the audio world lists as metal (`metal_routes`: catwalk_cut, furnace_cut, ...)    game/content/audio/worlds/*.json, game/core/audio/feedback.lua
--   kerb      the kerb ribbon: from the road edge to .525 m beyond it (the ribbon is built at +.075 .. +.525)     tools/blender/build.py `road_edges`
--   deck      beside the kerb, on an ELEVATED run: the shoulder deck under the shoulders (to shoulder + .5 m)    tools/asset_import/track_geometry.py `deck_geometry` (a light grit of dust, see dust_share)
--   ground    beside the kerb on a flat run, and everywhere else off the road: the arena floor, one colour per track (palette.ground)
-- Gras, gravel and sand do not exist in these tracks: nothing in the track data tells them from the floor, so they are not classes. The kerb is 0.45 m wide: a kart is on the kerb only while its
-- centre is. tests/track_material.lua pins every class against `query.surface`; tests/test_track_material.py pins the constants against the builders' source.
local pitlane=require "game.core.track.pitlane"
local vfx=require "game.content.foundation.vfx"       -- the dust design data (foundation/vfx.json "dust": blend, lift, share)
local M={}
M.ASPHALT,M.PIT,M.ROUTE,M.METAL,M.KERB,M.DECK,M.GROUND="asphalt","pit","route","metal","kerb","deck","ground"
M.KERB_OUTER=.525            -- m beyond the road half width where the kerb ribbon ends (tools/blender/build.py road_edges: width/2 + .075 .. width/2 + .525)
M.DUST_DEFAULT={.74,.63,.48}        -- a track without a palette
-- A segment (1-based node) is elevated when it carries a height or a change of height: the rule of track_geometry.py `elevated` for one segment.
function M.elevated(track,node)
    local points=track.points
    local p=points[node]
    if not p then return false end
    local q=points[node%#points+1]
    return (p.y or 0)~=0 or ((q.y or 0)-(p.y or 0))~=0
end
-- The set of route ids that are metal in this world (what game/core/audio/feedback.lua calls `metal`).
function M.metal_set(world)
    local set={}
    for _,id in ipairs(world and world.audio and world.audio.metal_routes or {}) do set[id]=true end
    return set
end
-- Material under kart `k`. `route` = id of the shortcut route the kart is on (session.routes[i].active.id) or nil, `metal` = M.metal_set(world) or nil.
-- Needs k.surface and, for the classes beside the road, k.track_node / k.track_lateral (race/manager.lua, every step); without them an off-road kart is on the ground.
function M.of(track,k,route,metal)
    local node,lateral=k.track_node,k.track_lateral
    local p=node and track.points[node]
    local out=p and lateral and math.abs(lateral)-(p.width or track.width)/2
    if k.surface~="offroad" then
        if route then return metal and metal[route] and M.METAL or M.ROUTE end
        if (not out or out>0) and track.pitlane and pitlane.contains(track,k.x,k.z) then return M.PIT end
        return M.ASPHALT
    end
    if not out then return M.GROUND end
    if out<=M.KERB_OUTER then return M.KERB end
    return M.elevated(track,node) and M.DECK or M.GROUND
end
-- How much of the full dust a kart on this material throws (0..1): the ground all of it, the shoulder deck a light grit (a hard slab, but on Into the Cathedral, Thunderforge and Frostfire Run nearly
-- everything a kart can reach beside the kerb is deck, so without it leaving the road would be silent there), the kerb, the asphalt, the pit lane and the routes none. Data: vfx.json "dust.share".
function M.dust_share(material) return vfx.dust.share[material] or 0 end
-- The colour of the dust on this track, {r,g,b}: its palette ground colour lifted (ground * blend + lift, vfx.json "dust") so that it reads against the floor it comes from.
function M.dust_color(track)
    local ground=track and track.palette and track.palette.ground
    if not ground then return M.DUST_DEFAULT end
    local out={}
    local blend,lift=vfx.dust.blend,vfx.dust.lift
    for i=1,3 do
        local v=ground[i]*blend+lift
        out[i]=v>1 and 1 or v
    end
    return out
end
-- The barrier along the road at `node`, as far as the track data says: the Cathedral names stretches (`barrier_zones`: stone, rail, heavy; the later zone wins, like the builder
-- tools/blender/metal_props.py modular_barriers); every other track has the metal barrier kit unless vfx.json says otherwise (sparks.walls.tracks: Frostfire Run's blocks are snow and ice, not steel).
function M.wall_style(track,node)
    local style
    for _,zone in ipairs(track and track.barrier_zones or {}) do
        if node and zone.nodes and zone.nodes[1]<=node and node<=zone.nodes[2] then style=zone.style end
    end
    return style or vfx.sparks.walls.tracks[track and track.id or ""] or vfx.sparks.walls.default
end
-- Where a kart that touches the barrier touches it, derived from the road geometry the builders use (walls stand at width/2 + shoulder, 0.5 m thick: tools/asset_import/track_geometry.py geometry()):
-- returns x, z (the face of the wall nearest the kart), the unit direction along the road in the kart's direction of travel (tx, tz) and the side (+1/-1), or nil when the kart is not within
-- `reach` metres of that wall line (a wall that is not the roadside barrier: a route wall, a pit wall, a ramp cheek: no point is invented).
function M.wall_hit(track,k,reach)
    local node,lateral=k.track_node,k.track_lateral
    local p=node and track.points[node]
    if not (p and lateral and p.length and p.length>0) then return end
    local side=lateral>=0 and 1 or -1
    local face=side*((p.width or track.width)/2+(p.shoulder or track.shoulder)-.25)
    if math.abs(face-lateral)>(reach or 2.2) then return end
    local sin,cos=math.sin(p.yaw),math.cos(p.yaw)
    local tx,tz=p.dx/p.length,p.dz/p.length
    if (k.vx or 0)*tx+(k.vz or 0)*tz<0 then tx,tz=-tx,-tz end
    -- the road's lateral axis is (cos yaw, -sin yaw), the one track_lateral is measured on (race/manager.lua)
    local move=face-lateral
    return k.x+cos*move,k.z-sin*move,tx,tz,side
end
return M
