-- What lies under a kart, as the SOUND follows it (Sprint 4, S4-16). Pure: no engine call, nothing read back by the simulation.
--
-- The classification itself is not new. game/core/track/material.lua (Sprint 3, AP-08) already names what a kart drives on - asphalt, pit, route, metal, kerb, deck, ground - from the
-- track data the game has and says that sounds may ask it. This module only maps those seven words onto the four rolling sounds the registry has and keeps the sound steady at the borders:
--
--   asphalt, pit, route   surface_road      the racing road, the pit lane and the apron, a shortcut route that is not metal
--   metal                 surface_metal     a shortcut route the audio world lists in `metal_routes` (catwalk_cut, furnace_cut, maintenance_cut, hellfire_leap)
--   kerb                  surface_kerb      the kerb ribbon (a rumble strip's pulse train, since the owner asked for it after S4-16; before that the kerb rolled like the floor)
--   deck, ground          surface_offroad   the rest of what the handling itself calls off-road (query.surface): the shoulder deck of an elevated run, the arena floor
--
-- The kerb is a class of its own for the SOUND only. For everything else that listens (the drift level, the wet and snow layers) it is still off-road: `M.is_offroad`.
--
-- Gravel, sand and grass do not exist in these tracks (material.lua says so, the tests pin it): nothing here claims them. An unknown or missing material falls back to the handling's own
-- word (`surface`: off-road or road), and without that to the road: the sound that is never wrong for a car on a track.
--
-- Steadiness. A kart that grazes the kerb or wobbles on the road edge crosses a border many times a second. The sound must not follow every crossing:
--   * DWELL   a new ground has to hold for this long before the class changes (a graze of the kerb, a one-tick jitter on the edge never gets through; a real change is 0.1 s late and then
--             fades over the usual 0.15 s). The first sample of a race is taken at once.
--   * LINGER  a loop that has faded out is kept running (at no level) this long before it is stopped, so a kart that weaves over an edge twice a second does not start and stop a voice twice a second.
--   * FADE    the level follows its target with this time constant (it was 0.15 s before this package, unchanged).
local M={}
M.CLASS={asphalt="road",pit="road",route="road",metal="metal",kerb="kerb",deck="offroad",ground="offroad"}
M.OFFROAD={offroad=true,kerb=true}          -- the classes the handling calls off-road: what is not the road for everything but the rolling sound itself
M.FALLBACK="road"
M.DWELL,M.LINGER,M.FADE,M.SILENT=.10,.50,.15,.01
function M.new() return {class=M.FALLBACK,seen=false,pending=nil,held=0,gain={},idle={},absorbed=0} end
-- Is this class off the road (the kerb included)? Anything but a known off-road class counts as road, like the fallback does.
function M.is_offroad(class) return M.OFFROAD[class]==true end
-- The class a ground stands for: the material's own, else the handling's word, else the road.
function M.class_of(material,surface)
    local class=material~=nil and M.CLASS[material]
    if class then return class end
    if surface=="offroad" then return "offroad" end
    return M.FALLBACK
end
-- One step of the committed class: `wanted` is what the kart is on now. Returns the class the sound follows.
function M.commit(g,wanted,dt)
    if not g.seen then g.seen=true;g.class=wanted;g.pending=nil;g.held=0;return g.class end
    if wanted==g.class then
        if g.pending then g.absorbed=g.absorbed+1 end          -- a change that was gone before DWELL: counted for the debug line (AUDIO_GROUND)
        g.pending=nil;g.held=0;return g.class
    end
    if wanted~=g.pending then g.pending,g.held=wanted,0 end
    g.held=g.held+dt
    if g.held>=M.DWELL then g.class,g.pending,g.held=wanted,nil,0 end
    return g.class
end
-- The level of the rolling loop `id` one step on: a first-order follow of `target`, and how long it has been silent.
function M.follow(g,id,target,dt)
    local old=g.gain[id] or 0
    local gain=old+(target-old)*(1-math.exp(-dt/M.FADE))
    g.gain[id]=gain
    if gain>M.SILENT or target>0 then g.idle[id]=0 else g.idle[id]=(g.idle[id] or 0)+dt end
    return gain
end
-- Should the loop run: while it is audible, and for LINGER after it has gone silent if it is already running.
function M.keep(g,id,running)
    return (g.gain[id] or 0)>M.SILENT or (running and (g.idle[id] or 0)<M.LINGER)
end
return M
