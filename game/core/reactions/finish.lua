-- Result clip of a driver who has crossed the line (Zielinszenierung). Pure: same inputs, same clip. It extends driver_motion.result_clip's graded rule with
-- what the race actually showed: a lead lost on the final lap or a close finish (under 0.4 s) reads as disappointment, a big climb from the grid is satisfaction, and a quiet driver
-- (profile.finish) celebrates a win more softly. Seated clips only: the podium has its own plan.
local data=require "game.content.foundation.reactions"
local driver_motion=require "game.core.racers.driver_motion"
local choice=require "game.core.reactions.choice"
local M={}
local CLIP=driver_motion.CLIP
-- Every driver ships one seated victory of their own character, so a loud and a quiet win (`victory`, `victory_small` in the profiles) are the same clip.
local function named(name)
    if name=="defeat" then return CLIP.defeat elseif name=="idle" then return CLIP.idle end
    return CLIP.victory
end
-- ctx: id, position, field, podium (default 3), start_position, led_final_lap (bool), close (finished within LIMITS.close_gap = Riff Rewind's close_finish_seconds of the winner; a *photo* finish in the Riff Rewind sense is under 0.05 s, see ui/championship/close_finish.lua), extra (motion_clips),
--      partner/side/level/stream (optional: a related driver finished beside this one -> a calm finisher glances or nods at them).
-- Returns clip, why.
function M.clip(ctx)
    local extra=ctx.extra or {}
    local position,field,podium=ctx.position or 99,ctx.field or 12,ctx.podium or 3
    local profile=data.profiles[ctx.id]
    local fin=profile and profile.finish or {}
    if position==1 then return named(fin.win),"win" end
    if position<=podium then
        if (ctx.led_final_lap or ctx.close) and fin.lost_lead then return named(fin.lost_lead),"lost_lead" end
        return CLIP.victory,"podium"
    end
    local half=math.ceil(field/2)
    local gained=(ctx.start_position or position)-position
    if position<=half then
        if gained>=data.limits.comeback_places then return named(fin.comeback),"comeback" end
        -- a calm finisher who ended beside a related driver acknowledges them (head only; the clip hands over to the idle loop)
        if ctx.partner and ctx.stream then
            local r=choice.choose(ctx.stream,ctx.id,"race_finished",{partner=ctx.partner,side=ctx.side,level=ctx.level or 3})
            if r and r.clip and extra[r.clip] then return extra[r.clip],"acknowledge" end
        end
        return CLIP.idle,"calm"
    end
    return CLIP.defeat,"defeat"
end
return M
