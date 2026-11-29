-- S4-32: the click governor of the menus. Pure functions and constants; service.lua (`play_ui`) owns the voices and the clock, the screens own what is a navigation, a choice, a back step or a refusal.
--
-- Until S4-32 every UI sound was asked for exactly as often as the screens asked, limited only by the sound's own cooldown (0.08 s). A held direction repeats every 0.1 s after 0.32 s
-- (ui/common/navigation.lua), so a list that is scrolled by holding a key was a click machine of ten clicks per second (and the driver select two sounds per step: G-09); a refused confirm
-- that is pressed over and over (a locked track, a disabled button) a buzzer of twelve. This module decides, for each request, whether it is heard and how loud:
--   * NAVIGATE: a tap (a request at least TAP_GAP after the one before it) is always heard, at the sound's own level. A request that follows within TAP_GAP is a repeat of a held key (or a mash):
--     it is heard at most every REPEAT_GAP seconds and REPEAT_DB quieter; after LONG_RUN of them (about 1.5 s of holding) at most every LONG_GAP and LONG_DB quieter. A repeat never queues.
--     Two requests inside COALESCE seconds are ONE event (the central focus observer and a screen's own cue for the same step): the second is dropped.
--   * DISABLED (a refusal): at most one every REFUSE_GAP seconds, so that pressing a locked button ten times is ten refusals on the screen and a few sounds.
--   * SCREEN_TRANSITION: at most one every TRANSITION_GAP seconds (a mashed Back through four screens is one swish, not four).
--   * Everything else (confirm, back, the reward sounds): unchanged: each one is an answer to a deliberate press and has its own cooldown.
--   * EXACT: a caller that asks for the sound as a measure of something (the volume preview in the settings: the click IS the level of the setting) passes `exact=true`: it is heard as it is, or not at all when muted.
--   * MUTE: with the UI or the master volume at zero nothing is started at all (a voice at zero gain is a voice that is not free for a sound that is heard).
local M={}
M.TAP_GAP=.18            -- s: a request this soon after the one before it is a repeat, not a tap. The held repeat is 0.1 s, but 0.133 s on a 30 fps frame (it fires on the first frame after 0.1 s): a deliberate tap series slower than 5.5 a second is heard in full
M.COALESCE=.04           -- s: two navigation requests closer than this are one event
M.REPEAT_GAP=.25         -- s: between two heard repeats (the held repeat asks every 0.1 s: every third request is heard, 3.3 clicks a second; before S4-32 every second one was, 5 a second)
M.REPEAT_DB=-4           -- dB: a repeat is this much quieter than a tap
M.LONG_RUN=8             -- heard repeats after which the hold counts as long
M.LONG_GAP=.40           -- s: between two heard repeats of a long hold (2.5 a second)
M.LONG_DB=-6             -- dB: and this much quieter
M.REFUSE_GAP=.8          -- s: between two refusals (the sound is 0.4 s long: before S4-32 a refusal pressed ten times a second answered about 2.5 times a second, measured in the engine)
M.TRANSITION_GAP=.30     -- s: between two screen swishes
local NAVIGATE={navigate=true}
local EPS=1e-6          -- s: a gap that is short by a rounding error of the clock is the gap (the shell's clock is a sum of frame times)

function M.new() return {last=-1e9,played=-1e9,heard=0,refuse=-1e9,transition=-1e9} end

local function gain(db) return 10^(db/20) end

-- Decides one request for the sound `id` at time `now` (seconds, any monotone clock). Returns nil when it is not heard, else the factor for the sound's gain (1 = as it is) and the reason.
function M.decide(s,id,now,muted,exact)
    if muted then return nil,"muted" end
    if exact then return 1,"exact" end
    if NAVIGATE[id] then
        local since=now-s.last
        s.last=now
        if now-s.played<M.COALESCE-EPS then return nil,"same event" end
        if since>=M.TAP_GAP-EPS then s.heard=0;s.played=now;return 1,"tap" end
        local long=s.heard>=M.LONG_RUN
        if now-s.played<(long and M.LONG_GAP or M.REPEAT_GAP)-EPS then return nil,"repeat" end
        s.played=now;s.heard=s.heard+1
        return gain(long and M.LONG_DB or M.REPEAT_DB),long and "long hold" or "repeat"
    elseif id=="disabled" then
        if now-s.refuse<M.REFUSE_GAP-EPS then return nil,"refusal repeated" end
        s.refuse=now
        return 1,"refusal"
    elseif id=="screen_transition" then
        if now-s.transition<M.TRANSITION_GAP-EPS then return nil,"swish repeated" end
        s.transition=now
        return 1,"swish"
    end
    return 1,"as asked"
end

return M
