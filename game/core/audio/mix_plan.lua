-- S4-34: the mix plan of the soundtrack's DUCKS. Pure functions and constants; music.lua owns the clock and the requests, music_player.lua applies the gain (`level(state)`: setting x energy x the deeper of
-- this duck and the duel mix x the sting's duck).
--
-- WHY. Before S4-34 every reason to lower the music was the same: -3 dB, a time constant of 0.12 s both ways, for as long as the request lasted. That is right for a moment (the count, GO, the last lap's
-- flash, the results), it was wrong for two things the engine runs showed (docs/engineering/audio-sprint-4/10-mixing.md section 13):
--   * a pit service: the pit tools stood 8 to 12 LU under the music with the -3 dB (median -10.6 LU), their peaks level with the music's, not above it: "the metal actions are understood" was not true;
--   * a hazard's warning (ambience.lua `telegraph`): 99 requests in one 525 s race, one every 1.6 s in bursts of up to ten, each a -3 dB dip of 0.9 s: ten dips a minute (down through -1 dB), the music
--     1 dB or more under its level in 13 % of the time, its gain moving at up to 28 dB/s. A pump, not a cue.
-- NO limiter, no compressor, no new engine function: the only lever is the gain of the music voices (service.set_loop_gain), as before. The effects (engines, tyres, ...) are 9 dB and more under the music
-- in a race (audio-bus-map.md section 6.3): nothing is gained by lowering them, and nothing is lowered.
--
-- WHAT. A CAUSE is a reason for the music to give way. Each has a DEPTH (dB), a PRIORITY, an ATTACK and a RELEASE (time constants of a one-pole in the dB domain, seconds) and a HOLD (seconds a timed request
-- keeps the cause alive after it ended, so that a burst of requests is ONE dip, not one each). The causes never add: the DEEPEST active cause sets the target, a tie goes to the higher priority, and the
-- gain follows the target with the attack of the cause that is deeper now when it falls, and the release of the cause that held the level when it rises (a pit stop that ends under a hazard's warning
-- leaves with the pit stop's release). Priority therefore decides who owns a tie and who owns the smoothing; depth decides the level.
local M={}
M.CAUSES={
    pit={priority=5,depth=-6,attack=.25,release=1.0,hold=0},              -- a human's pit service (hook `duck` reason `pit_service`): the pit tools are what the player must hear; was -3 dB / 0.12 s
    event={priority=3,depth=-3,attack=.12,release=.12,hold=0},            -- the count, GO, the last lap's flash, the results, the race intro: exactly as before S4-34
    telegraph={priority=2,depth=-1.5,attack=.3,release=1.5,hold=2.0},      -- a hazard's warning: a hint, not an event: half the depth, slower both ways, and a burst of them is one dip (was -3 dB / 0.12 s per request)
}
M.SNAP=.05                  -- dB: a gain this close to its target is there
M.REASON={pit_service="pit"}   -- a persistent duck (reason, on/off) names its cause here; every other reason (`race_intro`) is an `event`

-- the active causes (a set) from the coordinator's three sources: the timer of the events, the timer of the telegraphs (it already includes the hold), and the persistent reasons. `out` is reused.
function M.causes(event_time,telegraph_time,reasons,out)
    out=out or {}
    out.pit,out.event,out.telegraph=false,event_time>0,telegraph_time>0
    for reason in pairs(reasons or {}) do
        local cause=M.REASON[reason] or "event"
        out[cause]=true
    end
    return out
end

-- the target (dB) and the cause that owns it: the deepest, a tie to the higher priority; nothing active is 0 dB and no owner
function M.resolve(active)
    local target,owner=0,nil
    for name,c in pairs(M.CAUSES) do
        if active[name] and (c.depth<target or (c.depth==target and owner and c.priority>M.CAUSES[owner].priority)) then target,owner=c.depth,name end
    end
    return target,owner
end

function M.new() return {db=0,holder=nil,owner=nil} end

-- one step of `dt` seconds; returns the gain in dB (0 = untouched, never above 0)
-- `scale` (S4-35, the player's REDUCED DYNAMICS): the depth of every cause but the pit stop's is multiplied by it (1 = as designed); the pit stop keeps its depth, it is what makes the pit tools heard.
function M.step(s,active,dt,scale)
    local target,owner=M.resolve(active)
    if scale and scale~=1 and owner and owner~="pit" then target=target*scale end
    s.owner=owner
    local d=target-s.db
    if d==0 or dt<=0 then
        if d==0 then s.holder=owner end
        return s.db
    end
    local falling=d<0
    local c=falling and M.CAUSES[owner] or M.CAUSES[s.holder or "event"]
    local tau=falling and c.attack or c.release
    s.db=s.db+d*(1-math.exp(-dt/tau))
    if math.abs(target-s.db)<M.SNAP then s.db=target end
    if falling then s.holder=owner end
    if s.db==target then s.holder=owner end
    return s.db
end

function M.gain(db) return 10^(db/20) end

-- a timed request of `seconds` for `cause`: the time the cause stays alive (the hold is added). A negative request clears (the race intro's end).
function M.lifetime(cause,seconds)
    if seconds and seconds<0 then return 0 end
    return (seconds or .6)+M.CAUSES[cause].hold
end

return M
