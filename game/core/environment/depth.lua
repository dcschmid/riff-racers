-- Depth for a monumental track (Sprint 3, AP-14; docs/engineering/vfx-sprint-3/04-metal-world-effects.md, Into the Cathedral): two small additions that a track's atmosphere profile (vfx.json
-- `tracks.<id>.atmosphere`) can ask for, resolved here from the track's own nodes so they move with the layout and cost nothing on a track without the profile:
--   motes    a few ember sources high above the road (game/core/environment/fx.lua plays them like every other ember source: the same range, density share and emitter budget): warm specks that
--            rise into the vault, a contrast against the cold blue stone. No new asset, no new factory: the existing ember effect, tinted down.
--   accents  light pools for the glazed bays (game/render/lighting.lua ranks them with the other pools: shader-only, six at most per frame, no transparency, no geometry): the stained glass throws its
--            colour onto the road. No `music` entry: nothing here pulses, nothing claims a rhythm.
-- Pure functions of the track data; nothing is written, nothing listens. `racing.cap_fx_arena_off=1|motes|accents` (development only) leaves the part out, for same-build A/B films.
local data=require "game.content.foundation.vfx"
local M={}
local function part(track,name)
    local entry=track and data.tracks[track.id or ""]
    local profile=entry and entry.atmosphere and entry.atmosphere[name]
    if not profile then return nil end
    local off=require("game.core.build_info").dev_config("racing.cap_fx_arena_off","0")
    if off=="1" or off==name then return nil end
    return profile
end
M.part=part
-- The world position of a point given by a node of the track: `lateral` metres to the right of the road's centre line (the frame of game/core/track/landings.lua), `height` metres above the node.
local atan2=math.atan2 or function(y,x) return math.atan(y,x) end
function M.place(track,spec)
    local p=track.points and track.points[spec.node]
    if not p then return nil end
    -- the node's heading: set by track/query.prepare when the race session is made, which is after the world's life is created; the same heading is the direction to the next node
    local yaw=p.yaw
    if not yaw then
        local n=track.points[spec.node+1] or track.points[1]
        yaw=atan2(n.x-p.x,n.z-p.z)
    end
    local lateral=spec.lateral or 0
    return p.x+lateral*math.cos(yaw),(p.y or 0)+(spec.height or 0),p.z-lateral*math.sin(yaw)
end
-- Ember sources for fx.new: {x,y,z,scale,tint}; an empty list without the profile.
function M.motes(track)
    local profile=part(track,"motes")
    local list={}
    if not profile then return list end
    for _,spec in ipairs(profile.sources or {}) do
        local x,y,z=M.place(track,spec)
        if x then list[#list+1]={x=x,y=y,z=z,scale=spec.scale or profile.scale or 1,tint=profile.tint} end
    end
    return list
end
-- Light pools for game/render/lighting.lua, shaped like the track's own `light_pools`: {position,color,radius,intensity,priority}; an empty list without the profile.
function M.accents(track)
    local profile=part(track,"accents")
    local list={}
    if not profile then return list end
    for _,spec in ipairs(profile.pools or {}) do
        local x,y,z=M.place(track,spec)
        if x then list[#list+1]={position={x,y,z},color=spec.color,radius=spec.radius or profile.radius,intensity=spec.intensity or profile.intensity,priority=spec.priority or profile.priority or 1} end
    end
    return list
end
return M
