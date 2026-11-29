-- The other karts as the SOUND hears them (Sprint 4, S4-18 and S4-19). Presentation only: it reads the karts and plays sounds, nothing in the simulation.
--
-- A rival's jump, landing, wall hit or collision is heard when it happens near the player. The rule is one for all of them, so the player never hears more of the field than the budget allows:
--   * within M.RANGE metres of the first human kart (50 m, not the 34 m of the tyres: a landing or a crash is louder than a squeal);
--   * only the nearest M.RIVALS of the field (the rivals are ranked by their distance to the player; a human kart never counts as a rival: the co-op partner has its own emitter);
--   * at most M.BUDGET cues in M.WINDOW seconds, ONE budget for every kind of cue (the landing of a rival and the crash of another share it);
--   * quieter than the player's own by `scale`, falling with the distance (1 - d/RANGE)^2, panned by the listener model.
-- `new` makes the shared budget; each consumer keeps its own counters (heard / held / far) and passes them in.
local audio=require "game.core.audio.service"
local listener_model=require "game.core.audio.listener"
local M={}
M.RANGE,M.RIVALS,M.BUDGET,M.WINDOW=50,2,2,1.0
local function clamp(v,low,high) return v<low and low or v>high and high or v end
function M.new(session) return {session=session,humans=session.mode=="coop" and 2 or 1,times={}} end
function M.counters() return {heard=0,held=0,far=0} end
function M.is_rival(shared,id) return type(id)=="number" and id>shared.humans end
-- The distance of kart `id` to the first human kart and its rank among the rivals (1 = the nearest), or nil beyond the range.
function M.placed(shared,id)
    local session=shared.session
    local me,k=session.karts[1],session.karts[id]
    if not (me and k) then return nil end
    local d=math.sqrt((k.x-me.x)^2+(k.z-me.z)^2)
    if d>=M.RANGE then return nil end
    local rank=1
    for j,o in ipairs(session.karts) do
        if j>shared.humans and j~=id and (o.x-me.x)^2+(o.z-me.z)^2<d*d then rank=rank+1 end
    end
    return d,rank
end
local function allowed(shared,now)
    local times=shared.times
    for n=#times,1,-1 do if now-times[n]>=M.WINDOW then table.remove(times,n) end end
    if #times>=M.BUDGET then return false end
    times[#times+1]=now;return true
end
-- Play `sound` for kart `id` (the owner of the cue, and the place it comes from; `near` is a second kart of the same cue, a collision of two rivals: the nearer of the two is the place).
-- `gain` is the player's own level times the share `scale`; `pitch` is optional. Returns true when it played. `counts` is the consumer's {heard, held, far}.
function M.cue(shared,counts,id,sound,gain,scale,pitch,near)
    local session=shared.session
    local d,rank=M.placed(shared,id)
    if near then
        local d2,rank2=M.placed(shared,near)
        if d2 and (not d or d2<d) then d,rank,id=d2,rank2,near end
    end
    if not d then counts.far=counts.far+1;return false end
    if rank>M.RIVALS or not allowed(shared,session.race.elapsed) then counts.held=counts.held+1;return false end
    local k=session.karts[id]
    local l=listener_model.of(session.karts[1])
    audio.play_world(sound,{owner=id,gain=clamp(gain*scale*(1-d/M.RANGE)^2,0,1),pan=l and listener_model.pan(l,k.x,k.z) or 0,pitch=pitch})
    counts.heard=counts.heard+1
    return true
end
return M
