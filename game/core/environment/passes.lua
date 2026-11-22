-- A pass of a human kart, read from the race STATE (Sprint 3, AP-17, shared with AP-18): the one definition that the crowd (game/core/environment/crowd.lua) and the arena's swell (game/core/environment/cheer.lua)
-- both use, so that "a pass" means the same for the tribunes and for the stage light and the banners. Nothing here is an event of the bus (AP-06 lists `overtake` as BLOCKED: its only detection hangs on the
-- reaction controller and a reliable one would belong to the race flow, which is frozen): it reads `race.drivers[i].position` and the karts' places, once per frame, and writes only its own small tables.
--   a pass is: the human kart's rank improved, the better rank HELD for `hold` seconds, and at least one kart that was ahead of it is now behind it, within `distance` metres, and not in the pit lane;
--   nothing counts in the first `after` seconds of the race (the start's scramble) or while the rank is unknown.
-- Visual only; a Riff Rewind playback is the caller's business (it does not call).
local M={}
M.AFTER,M.HOLD,M.DISTANCE=8,.6,30       -- the defaults: a track profile (crowd: pass_after, pass_hold, pass_distance) may say otherwise
local function in_pit(k) return k.pit~=nil and k.pit.state~=nil and k.pit.state~="RACING" end
function M.new() return {stable={},cand={}} end
function M.reset(state) state.stable,state.cand={}, {} end
-- The places of the field as they were when the human kart's rank last changed: who was ahead of it.
local function snapshot(state,id,race)
    local pos={}
    for j,d in ipairs(race.drivers) do pos[j]=d.position end
    state.stable[id]={rank=race.drivers[id].position,pos=pos}
end
-- Once per frame for the human kart `id`; true exactly once per pass.
function M.step(state,after,hold,distance,session,id,dt)
    after,hold,distance=after or M.AFTER,hold or M.HOLD,distance or M.DISTANCE
    local race=session.race
    local d=race.drivers[id]
    if (race.elapsed or 0)<after or not d or not d.position then state.stable[id]=nil;state.cand[id]=nil;return false end
    local st=state.stable[id]
    if not st then snapshot(state,id,race);return false end
    local rank=d.position
    if rank<st.rank then
        local c=state.cand[id]
        if not c or c.rank~=rank then c={rank=rank,age=0};state.cand[id]=c end
        c.age=c.age+dt
        if c.age>=hold then
            local k=session.karts[id]
            local passed=false
            for j,dj in ipairs(race.drivers) do
                local before=st.pos[j]
                if j~=id and before and before<st.rank and dj.position>rank then
                    local kj=session.karts[j]
                    if kj and k and not in_pit(kj) then
                        local dx,dz=kj.x-k.x,kj.z-k.z
                        if math.sqrt(dx*dx+dz*dz)<=distance then passed=true end
                    end
                end
            end
            state.cand[id]=nil
            snapshot(state,id,race)
            return passed
        end
    else
        state.cand[id]=nil
        if rank~=st.rank then snapshot(state,id,race) end
    end
    return false
end
return M
