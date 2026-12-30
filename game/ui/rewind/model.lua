-- Presentation model of the Riff Rewind screens (UI sprint 2, package 14). Pure Lua: no gui calls, no input, no clock of its own.
-- It reads the highlights the recorder kept (game/core/rewind/recorder.lua finish) and describes them; it never changes, selects or keeps one.
--
--   rows(session)        one row per kept highlight, in the order the edit plays them: the label of the moment (config.labels), who it is about,
--                        the lap and how many seconds of the race it shows
--   total(rows)          seconds of recorded race in the whole edit; estimate(rows) what the player will sit through (intro + slow motion)
--   swallow(carry,...)   the entry guard of the decision screens (offer, save question): a key still being hammered from the finish is not an answer
--   progress(player)     where playback is: the clip it is in and how far into it
local C=require "game.core.rewind.config"
local M={GUARD=.5,CHAIN=.4,INTRO=1.15,SLOW_EXTRA=.75}
-- Kinds the player (core/rewind/playback.lua) slows down near the real peak; the extra time is what the slow motion adds on top of the recorded seconds.
local SLOW={photo=true,jump=true,airtime=true,collision=true,pileup=true,winning_pass=true}
local function name_of(session,id)
    local entry=session and session.entries and session.entries[id]
    return string.upper(entry and (entry.short_name or entry.display_name or entry.driver) or ("RACER "..tostring(id)))
end
function M.seconds(clip)
    local f=clip and clip.frames
    if type(f)~="table" or #f<2 then return 0 end
    return math.max(0,f[#f].t-f[1].t)
end
function M.rows(session)
    local out={}
    local clips=session and session.rewind and session.rewind.clips or {}
    local laps=session and session.track and session.track.laps or 1
    for i,c in ipairs(clips) do
        local who=name_of(session,c.driver)
        if c.other then who=who.." / "..name_of(session,c.other) end
        out[i]={n=i,kind=c.kind,label=C.labels[c.kind] or string.upper(tostring(c.kind)),who=who,lap=math.max(1,math.min(laps,c.lap or 1)),seconds=M.seconds(c),
            slow=SLOW[c.kind]==true}
    end
    return out
end
function M.total(rows)
    local sum=0
    for _,r in ipairs(rows) do sum=sum+r.seconds end
    return sum
end
-- What watching takes: the recorded seconds, the title card, and what the slow motion of the clips that have one adds. The player eases to half speed within
-- 0.6 s of the peak (core/rewind/playback.lua); the eased average makes that SLOW_EXTRA = 0.75 s per slowed clip, calibrated on one measured play of five clips
-- (two slowed, 33.5 recorded seconds, 36.1 s on the clock, docs/engineering/ui-ux-sprint-2/07-menu-improvements.md Teil J).
function M.estimate(rows)
    local sum=#rows>0 and M.INTRO or 0
    for _,r in ipairs(rows) do
        sum=sum+r.seconds
        if r.slow then sum=sum+M.SLOW_EXTRA end
    end
    return sum
end
-- "7 S" for a clip, "ABOUT 36 SECONDS" for the whole edit: whole seconds, never a promise to the tenth.
function M.short(seconds) return string.format("%d S",math.max(1,math.floor(seconds+.5))) end
function M.about(seconds)
    local n=math.max(1,math.floor(seconds+.5))
    return string.format("ABOUT %d SECOND%s",n,n==1 and "" or "S")
end
function M.count(n) return n.." HIGHLIGHT"..(n==1 and "" or "S") end
-- The entry guard. A decision screen that opens by itself (the offer comes up when the finish coast ends, the save question when the edit ends) must not take
-- what the player's hand was still doing: a press within GUARD seconds of the screen's entry is swallowed, and so is every press that follows a swallowed one
-- within CHAIN seconds, so a steady mash is swallowed whole and a press after a pause in the rhythm is a deliberate answer. `carry` keeps the time of the last
-- swallowed press for this screen. Pointer clicks are not asked: they are always on purpose.
function M.swallow(carry,entered,now)
    if now==nil then return false end
    local young=entered~=nil and now>=entered and now-entered<M.GUARD
    local last=carry.swallowed
    local chained=last~=nil and now>=last and now-last<M.CHAIN
    if young or chained then carry.swallowed=now;return true end
    return false
end
-- The words of the screens that the tests measure against their columns (tests/ui_text_fit.lua): one place, no copy in the screen.
M.PROMPT={REWIND_OFFER={"ENTER / A  CHOOSE     ESC / B  SKIP HIGHLIGHTS","ENTER  CHOOSE     ESC  SKIP HIGHLIGHTS","A  CHOOSE     B  SKIP HIGHLIGHTS"},
    REWIND_SAVE={"ENTER / A  CHOOSE     ESC / B  DISCARD","ENTER  CHOOSE     ESC  DISCARD","A  CHOOSE     B  DISCARD"},
    REWIND_LIBRARY={"ARROWS / D-PAD  MOVE     ENTER / A  CHOOSE     ESC / B  BACK","ARROWS  MOVE     ENTER  CHOOSE     ESC  BACK","D-PAD  MOVE     A  CHOOSE     B  BACK"}}
M.HINT={"ENTER / A  NEXT     SPACE / START  PAUSE     ESC / B  END","ENTER  NEXT     SPACE  PAUSE     ESC  END","A  NEXT     START  PAUSE     B  END"}
M.WORDS={next="NEXT HIGHLIGHT",finish="FINISH",pause="PAUSE",stop="END HIGHLIGHTS",arm="CONFIRM DELETE",delete="DELETE",
    skip_note="SKIP DISCARDS THE HIGHLIGHTS FOR GOOD.",save_note="NOTHING IS SAVED UNLESS YOU CHOOSE IT.",empty="No saved highlights yet.",
    empty_note="Highlights you choose to save after a race are kept here."}
local function slot(device) return device=="keyboard" and 2 or device=="gamepad" and 3 or 1 end
function M.prompt(mode,device) return M.PROMPT[mode][slot(device)] end
function M.hint(device) return M.HINT[slot(device)] end
-- Playback position: clip index, count, and how far into the clip (0..1). nil before the first clip is shown.
function M.progress(player)
    if not player or not player.clip or (player.index or 0)<1 then return end
    local f=player.clip.frames
    local span=(f[#f].t-f[1].t)
    local at=span>0 and math.max(0,math.min(1,(player.time-f[1].t)/span)) or 0
    return {index=player.index,count=#player.clips,fraction=at}
end
-- The two dim layers of the playback screen: the title card (alpha) and the cut fade (alpha of the black layer over the picture). With REDUCED MOTION the title
-- card stays whole and leaves at once instead of fading, and the cuts between the highlights are hard instead of dipping to black.
function M.dims(player,reduced)
    local card=math.max(0,1-math.max(0,player.intro-.85)/.35)
    if reduced then card=player.intro<1.15 and 1 or 0 end
    local cut=(player.intro<1.15 or reduced) and 0 or player.fade*.9
    return card,cut
end
-- Segment geometry of the progress strip: `count` equal pieces with a gap between them over [x0,x0+width].
function M.segments(count,x0,width,gap)
    local out={}
    if count<1 then return out end
    local w=(width-gap*(count-1))/count
    for i=1,count do out[i]={x=x0+(i-1)*(w+gap),w=w} end
    return out
end
return M
