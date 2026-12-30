-- Reusable native actor lifetime. Only the selected actor / actual podium occupants are instantiated.
local catalog=require "game.ui.presentation.catalog"
local definitions=require "game.core.racers.definitions"
local reactions=require "game.content.foundation.reactions"
local M={}
-- Every clip plays as a loop: Defold would show the bind pose after a clip played once. An intro ends in the first pose of its hold, which takes over this long before.
local LEAD,LEAD_BLEND=.08,.06
local TROPHY_RAISE=179/30          -- seconds of trophy_raise (tools/asset_import/reaction_clips.py)
local function seconds(id,clip)
    local frames=reactions.clips.frames[clip]
    if clip=="trophy_raise" then return TROPHY_RAISE end
    return definitions.data.driver_assets[id].clip_seconds[clip] or frames and (frames-1)/30
end
local function loop(actor,clip,blend,rate)
    actor.next=nil
    model.play_anim(actor.url,clip,go.PLAYBACK_LOOP_FORWARD,{blend_duration=blend or .15,playback_rate=rate or 1})
end
-- `clip` once, then `hold` as a loop (M.update hands over).
local function once(actor,clip,hold,blend,rate)
    rate=rate or 1
    model.play_anim(actor.url,clip,go.PLAYBACK_LOOP_FORWARD,{blend_duration=blend,playback_rate=rate})
    actor.next={clip=hold,left=seconds(actor.id,clip)/rate-LEAD}
end
function M.create(id,position,rotation,clip,intro)
    local a=catalog[id]
    if not a then return nil end
    local root=factory.create(a.factory,position,rotation,nil,a.scale)
    local actor={root=root,url=msg.url(nil,root,"model"),id=id,scale=a.scale,height=a.height}
    if intro then once(actor,intro,clip or "standing_idle",0) else loop(actor,clip or "standing_idle",0) end
    return actor
end
-- Podium performance: an own-rig intro clip once, then its hold loop.
function M.perform(actor,intro,hold)
    if not actor then return end
    if intro==hold then loop(actor,hold,.25) else once(actor,intro,hold,.2) end
end
-- Character reaction on a podium actor: a standing gesture clip once (at `rate`), then back to `after` (default: the standing idle) as a loop.
function M.react(actor,clip,rate,after,blend)
    if not actor or not go.exists(actor.root) then return false end
    once(actor,clip,after or "standing_idle",blend or .25,rate)
    actor.reacting=after or "standing_idle"
    return true
end
-- Ends a gesture that is still playing: the actor goes back to its hold loop at once (a skip or Esc after the reveal). Nothing to do for an actor that is not mid-gesture.
function M.settle(actor)
    if not actor or not actor.reacting or not go.exists(actor.root) then return false end
    local hold=actor.reacting;actor.reacting=nil
    loop(actor,hold,.3)
    return true
end
function M.delete(actor) if actor then go.delete(actor.root,true) end end
function M.raise(actor,trophy_factory)
    if not actor then return end
    local hand=model.get_go(actor.url,"hand.R")
    local trophy=factory.create(trophy_factory,nil,nil,nil,1.35)
    go.set_parent(trophy,hand,false)
    actor.hand,actor.trophy=hand,trophy
    go.set_position(vmath.vector3(0,.045,0),trophy)
    once(actor,"trophy_raise","trophy_hold",.2)
end
-- The champion holds the cup up at once (the ceremony was skipped).
function M.hold_trophy(actor) loop(actor,"trophy_hold",.1) end
function M.update(actor,dt)
    if not actor then return end
    local n=actor.next
    if n then
        n.left=n.left-dt
        if n.left<=0 then
            -- a gesture ends in the neutral stance and eases into the hold; every other clip ends exactly where its hold begins
            loop(actor,n.clip,actor.reacting and .3 or LEAD_BLEND);actor.reacting=nil
        end
    end
    if actor.hand then
        -- The grip follows the actual animated palm; compensate rotation so the heavy cup stays upright.
        go.set_rotation(vmath.conj(go.get_world_rotation(actor.hand)),actor.trophy)
    end
end
return M
