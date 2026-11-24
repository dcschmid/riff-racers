-- S4-15: which of the rivals get a voice, and how a voice comes and goes. Pure functions and constants; engine.lua owns the voices.
--
-- The field has up to eleven rivals, the sound has M.VOICES (four) rival voices at full level and M.SPARE (two) more for rivals that are just fading out: six of the 33 managed voices,
-- always below the sfx category cap (docs/engineering/audio-sprint-4/10-mixing.md has the budget with the measured peaks).
--   * RELEVANCE of a rival is the level it would play: the distance curve times the "behind the listener" factor, i.e. what a listener would actually hear. A voice is not spent on a
--     rival that is nearby but behind and almost inaudible while a louder one waits (until S4-15 the nearest four by distance got the voices).
--   * HYSTERESIS: a rival that has a voice counts M.HOLD more (in level units, 1 = the level at the kart) when the ranking is made, so a challenger has to be clearly louder to take a voice
--     away. The bonus is ADDED, not multiplied: a pair of quiet rivals far away (levels 0.2 and 0.3) does not trade voices back and forth, while a rival that closes in on the player (levels
--     of 0.5 and more) still gets a voice as soon as it is clearly nearer. Chosen on the recorded field, densified (the field test, FIELD_SWEEP, 10-mixing.md section 6).
--   * IMMEDIATE OPPONENTS: a rival within M.NEAR_IN metres gets M.TIER on top of its level, a rival between M.NEAR_IN and M.NEAR_OUT a share of it that falls to zero at M.NEAR_OUT. The tier is
--     steeper than the level and the hold bonus can make up (a level changes 0.03 per metre, the tier 1 per metre in the band), so a rival inside M.NEAR_IN outranks every rival farther
--     than about 12.5 m: as long as at most four are that close every one of them has a voice, whatever the others do. Only when more than four are that close (a start grid, a pack) the
--     voices go to the four loudest of them. (A continuous tier, not a flag with a hysteresis: a flag kept up to 14 m let a holder at 12.3 m beat a rival at 4.7 m behind the camera.)
--   * SOFT: a voice that starts fades in over M.FADE_IN seconds; a voice that loses its place fades out over M.FADE_OUT seconds (and keeps one of the spare voices until then).
local M={}
M.VOICES=4
M.SPARE=2
M.MAX_VOICES=M.VOICES+M.SPARE
M.RANGE=42                -- metres: the distance curve reaches 0 here (and a rival that has a voice is kept until then)
M.ENTER=34                -- metres: a rival without a voice has to be nearer than this to be considered
M.NEAR_IN=12              -- metres: a rival nearer than this has the whole tier ...
M.NEAR_OUT=14             -- ... and one farther than this has none
M.TIER=2                  -- ranking bonus of an immediate opponent: more than any level and hold bonus can make up
M.HOLD=.2                 -- ranking bonus of a rival that has a voice, in level units: a challenger has to be 0.2 louder (chosen on the densified recorded field: 10-mixing.md section 6)
M.FADE_IN=.15             -- seconds
M.FADE_OUT=.25            -- seconds
M.SILENT=.002             -- a leaving rival whose level is below this has nothing left to fade: its voice ends at once

-- the gain a rival has at distance d, behind-factor b (1 in front of the listener, listener.BEHIND directly behind)
function M.level(d,b)
    return (1-math.min(1,d/M.RANGE))^2*b
end

-- ranking order: higher score first, then the nearer, then the lower id (deterministic)
function M.better(a,b)
    if a.score~=b.score then return a.score>b.score end
    if a.d~=b.d then return a.d<b.d end
    return a.id<b.id
end

-- the share of the tier a rival at distance d has: 1 inside NEAR_IN, 0 beyond NEAR_OUT, linear between
function M.immediate(d)
    return math.max(0,math.min(1,(M.NEAR_OUT-d)/(M.NEAR_OUT-M.NEAR_IN)))
end

-- the score a candidate is ranked by: its level, plus the hold bonus if it has a voice that is not on its way out, plus the tier of an immediate opponent
function M.score(level,holding,d)
    return level+(holding and M.HOLD or 0)+M.TIER*M.immediate(d)
end

-- one fade step: a rival that is wanted rises towards 1, one that is not falls towards 0
function M.fade(value,wanted,dt)
    if wanted then return math.min(1,value+dt/M.FADE_IN) end
    return math.max(0,value-dt/M.FADE_OUT)
end

return M
