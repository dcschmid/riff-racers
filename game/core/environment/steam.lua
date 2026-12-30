-- Steam impulses at the vent stacks of a track (Sprint 3, AP-15; docs/engineering/vfx-sprint-3/04-metal-world-effects.md, Thunderforge): a track's atmosphere profile (vfx.json
-- `tracks.<id>.atmosphere.steam`) names timed hazards (a steam vent: `burst` on Frostfire Run, `grate` on Thunderforge since Sprint 6 T04-T10) and the landmark that is their stack (Thunderforge: `tf-vent-stack`, behind the barrier beside the road at the vent's node; what its nozzles blow over the road is another thing, game/render/steam.vp). This module
-- resolves, from the track's own data, WHERE a puff may come from: the top of the stack that stands within `within` metres of the hazard's node. A hazard without a stack of that kind beside it gets
-- no source: there are no free-floating emitters. game/core/environment/fx.lua plays the puff (the existing one-shot dust effect, tinted pale) when the hazard's burst begins, from the same pure race-clock
-- cycle (game/core/track/gimmicks.lua) that the hazard's jets and its collision use.
-- Pure functions of the track data; nothing is written, nothing listens. `racing.cap_fx_arena_off=1|steam|ash` (development only) leaves a part out, for same-build A/B films.
-- Two parts have the same shape and differ only in their numbers: `steam` (a steam vent: a pale puff, Thunderforge AP-15 and Frostfire Run AP-16) and `ash` (a lava vent: a puff tinted hot, Frostfire Run AP-16).
local depth=require "game.core.environment.depth"
local M={}
local PARTS={"steam","ash"}
local atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local function hazard(track,id)
    for _,h in ipairs(track.timed_hazards or {}) do if h.id==id then return h end end
end
M.hazard=hazard
-- The seconds into its cycle at which the hazard's burst begins (the end of its telegraph, the start of its strike stage: the same bookkeeping as gimmicks.piston / gimmicks.stage), and which burst
-- the race clock `t` is past (-1 before the first one): an integer that only ever grows with the clock.
function M.begins(h) return h.period-h.strike-h.extended-h.retract end
function M.cycle(h,t) return math.floor((t-(h.offset or 0)-M.begins(h))/h.period) end
-- The landmark that is the stack of this hazard: the nearest one of the profile's asset, within `within` metres of the hazard's node (the horizontal distance) and on the side of the road the hazard is on
-- (`side`, right-positive like game/core/track/landings.lua: a stack across the road is another vent's); nil when there is none.
function M.stack(track,profile,h)
    local p=track.points and track.points[h.node]
    if not p then return nil end
    local within=profile.within or 16
    local yaw=p.yaw
    if not yaw then
        local n=track.points[h.node+1] or track.points[1]
        yaw=atan2(n.x-p.x,n.z-p.z)
    end
    local cos,sin=math.cos(yaw),math.sin(yaw)
    local best,best_d
    for _,l in ipairs(track.landmarks or {}) do
        local pos=l.position
        if pos and l.asset and l.asset:find(profile.landmark,1,true) then
            local dx,dz=pos.x-p.x,pos.z-p.z
            local d=math.sqrt(dx*dx+dz*dz)
            local lateral=dx*cos-dz*sin
            if d<=within and lateral*(h.side or 1)>0 and (not best_d or d<best_d) then best,best_d=l,d end
        end
    end
    return best,best_d
end
-- Puff sources for fx.new (`extras` entries of the kind `puff`): {kind,part,hazard,x,y,z,scale,tint,min_smoke}; an empty list without a profile.
function M.puffs(track)
    local list={}
    for _,name in ipairs(PARTS) do
        local profile=depth.part(track,name)
        if profile then
            for _,id in ipairs(profile.hazards or {}) do
                local h=hazard(track,id)
                if h and h.kind==(profile.kind or "burst") then
                    local l=M.stack(track,profile,h)
                    if l then
                        local pos=l.position
                        list[#list+1]={kind="puff",part=name,hazard=id,x=pos.x,y=pos.y+(profile.height or 0),z=pos.z,scale=profile.scale or 1,tint=profile.tint,min_smoke=profile.min_smoke}
                    end
                end
            end
        end
    end
    return list
end
return M
