-- Reusable native actor lifetime. Only the selected actor / actual podium occupants are instantiated.
local catalog=require "game.ui.presentation.catalog"
local M={}
function M.create(id,position,rotation,clip)
    local a=catalog[id]
    if not a then return nil end
    local p=position or vmath.vector3();p=p+vmath.vector3(0,-a.ground,0)
    local root=factory.create(a.factory,p,rotation,nil,a.scale)
    local actor={root=root,url=msg.url(nil,root,"model"),id=id,scale=a.scale,height=a.height}
    model.play_anim(actor.url,clip or "stand_idle",go.PLAYBACK_LOOP_FORWARD,{blend_duration=.12})
    return actor
end
-- Podium performance: an own-rig intro clip once, then its hold loop. `delay` staggers the three podium actors.
function M.perform(actor,intro,hold,rate)
    if not actor then return end
    if intro==hold then model.play_anim(actor.url,hold,go.PLAYBACK_LOOP_FORWARD,{blend_duration=.15,playback_rate=rate or 1});return end
    model.play_anim(actor.url,intro,go.PLAYBACK_ONCE_FORWARD,{blend_duration=.12},function()
        if go.exists(actor.root) then model.play_anim(actor.url,hold,go.PLAYBACK_LOOP_FORWARD,{blend_duration=.2}) end
    end)
end
-- Character reaction on a podium actor: a standing gesture clip once (at `rate`), then back to `after` (default: the standing idle) as a loop.
-- Does nothing when the actor does not carry the clip, so a rig without it keeps its current performance.
function M.react(actor,clip,rate,after,blend)
    if not actor or not go.exists(actor.root) then return false end
    actor.reacting=after or "stand_idle"
    model.play_anim(actor.url,clip,go.PLAYBACK_ONCE_FORWARD,{blend_duration=blend or .25,playback_rate=rate or 1},function()
        actor.reacting=nil
        if go.exists(actor.root) then model.play_anim(actor.url,after or "stand_idle",go.PLAYBACK_LOOP_FORWARD,{blend_duration=.3,playback_rate=1}) end
    end)
    return true
end
-- Ends a gesture that is still playing: the actor goes back to its hold loop at once (a skip or Esc after the reveal). Nothing to do for an actor that is not mid-gesture.
function M.settle(actor)
    if not actor or not actor.reacting or not go.exists(actor.root) then return false end
    local hold=actor.reacting;actor.reacting=nil
    model.play_anim(actor.url,hold,go.PLAYBACK_LOOP_FORWARD,{blend_duration=.3,playback_rate=1})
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
    model.play_anim(actor.url,"trophy_raise",go.PLAYBACK_ONCE_FORWARD,{blend_duration=.12},function()
        if go.exists(actor.root) then model.play_anim(actor.url,"trophy_hold",go.PLAYBACK_LOOP_FORWARD,{blend_duration=.12}) end
    end)
end
function M.update(actor)
    if actor and actor.hand then
        -- The grip follows the actual animated palm; compensate rotation so the heavy cup stays upright.
        go.set_rotation(vmath.conj(go.get_world_rotation(actor.hand)),actor.trophy)
    end
end
return M
