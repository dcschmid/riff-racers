-- S4-30: the duel mix. Pure functions and constants; music.lua owns the voices and the clock, music_player.lua applies the gain.
--
-- The soundtrack comes down a little while the player is in a duel (the music state plan's CHASE, S4-28: a human kart has a grudge at the level `rival` or more against a kart that is close along the
-- track) and goes back when the duel is over: the engines and the tyres of the kart next to the player are what the race is about at that moment, and the music stays under them without leaving the
-- room. NOTHING here detects a duel (the plan does, with its own hysteresis: it must hold 2 s, is gone after 4 s, lasts 6 s at least, is not re-armed for 6 s) and nothing here writes to the race.
--   * DEPTH: a duel in the race lowers the music by DEPTH_DB, a duel in the last lap (the plan stays FINAL_LAP, the duel is its overlay) by FINAL_DEPTH_DB: the last lap's cue is the stronger piece on
--     purpose (S4-29), a duel there is the climax, and the music may not fall under the level of the race song. The depth is smaller than the project's own duck (3 dB: the pit stop, the intro, the
--     count), so the stronger duck of the other reasons wins and the two never ADD (music_player.lua takes the deeper of the two gains).
--   * ATTACK / RELEASE: the gain follows the target in the dB domain, a one-pole with a time constant (ATTACK down, RELEASE up: the music leaves quickly enough to hear the duel begin, and comes back
--     slowly, so that a duel that is over is not announced by the music jumping back) AND a cap on the slope (MAX_DOWN, MAX_UP dB per second: a long frame cannot make a step). Together: no corner at
--     the start, no step at the end, a slope that the music's own dynamics (docs/engineering/audio-sprint-4/10-mixing.md, S4-30) are above.
local M={}
M.DEPTH_DB=-1            -- the music in a duel in the race (dB). SOUND-01: it was -2.5; the owner wants the music in front, a duel lasts for a good part of a race
M.FINAL_DEPTH_DB=-.5     -- the music in a duel in the last lap (dB); it was -1.5
M.ATTACK=.6              -- seconds: time constant when the gain falls
M.RELEASE=1.5            -- seconds: time constant when the gain rises
M.MAX_DOWN=1.6           -- dB per second the gain may fall at most: under the 90th percentile of the music's OWN level motion of the calmest race song (Frostfire 1.65 dB/s over 0.5 s, 10-mixing.md S4-30)
M.MAX_UP=.7              -- dB per second the gain may rise at most: under the median of the same (0.74 dB/s): the way back is slower than the music moves by itself most of the time
M.SNAP=.05               -- dB: a gain this close to its target is there (a twentieth of the smallest level change that is heard)

-- where the gain wants to be (dB, 0 = untouched) for the plan's state `name` and its duel overlay `chase`
function M.target(name,chase)
    if name=="CHASE" then return M.DEPTH_DB end
    if name=="FINAL_LAP" and chase then return M.FINAL_DEPTH_DB end
    return 0
end

-- one step of `dt` seconds from the gain `db` towards `target` (both dB); returns the new gain in dB
function M.step(db,target,dt)
    local d=target-db
    if d==0 or dt<=0 then return db end
    local down=d<0
    local move=d*(1-math.exp(-dt/(down and M.ATTACK or M.RELEASE)))
    local cap=(down and M.MAX_DOWN or M.MAX_UP)*dt
    if move<-cap then move=-cap elseif move>cap then move=cap end
    db=db+move
    if math.abs(target-db)<M.SNAP then db=target end
    return db
end

function M.gain(db) return 10^(db/20) end

return M
