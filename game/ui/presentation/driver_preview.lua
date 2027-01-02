-- Reusable native actor lifetime. Only the selected actor / actual podium occupants are instantiated.
local catalog=require "game.ui.presentation.catalog"
local definitions=require "game.core.racers.definitions"
local reactions=require "game.content.foundation.reactions"
local M={}
-- Every clip plays as a loop: Defold would show the bind pose after a clip played once. An intro ends in the first pose of its hold, which takes over this long before.
local LEAD,LEAD_BLEND=.08,.06
local TROPHY_RAISE=179/30          -- seconds of trophy_raise (tools/asset_import/trophy_lift.py)
-- The trophy stands on the champion's open hand (docs/trophies.md): its size there, its underside below its origin, and the moments of the clip in seconds. It comes down from above, edge on
-- (the horns past the face), lands when the hand is ready and turns its front to the camera while the arm goes up.
M.HELD={scale=1.2,under=.12*1.2,seen=.45,lands=1.05,height=.9,turn=math.rad(-80),turns=1.3,up=3.1}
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
-- Where the trophy is, `t` seconds into the clip: height above the hand, turn, size. `calm` (reduced motion): it grows on the hand instead of coming down.
function M.trophy_at(t,calm)
    local H=M.HELD
    local k=math.min(1,math.max(0,(t-H.seen)/(H.lands-H.seen)))
    local r=math.min(1,math.max(0,(t-H.turns)/(H.up-H.turns)))
    return calm and 0 or H.height*(1-k*k),H.turn*(1-r*r*r*(r*(6*r-15)+10)),H.scale*math.max(.001,math.min(1,k*(calm and 1 or 2.5)))
end
local function carry(actor)
    local height,turn,scale=M.trophy_at(actor.lifted,actor.calm)
    local upright=vmath.conj(go.get_world_rotation(actor.hand))
    go.set_scale(scale,actor.trophy)
    go.set_rotation(upright*vmath.quat_rotation_y(turn),actor.trophy)
    go.set_position(actor.rest+vmath.rotate(upright,vmath.vector3(0,M.HELD.under*scale/M.HELD.scale+height,0)),actor.trophy)
end
function M.raise(actor,trophy_factory,calm)
    if not actor then return end
    local hand=model.get_go(actor.url,"hand.R")
    local trophy=factory.create(trophy_factory,nil,nil,nil,.001)
    local rest=definitions.data.driver_assets[actor.id].trophy_hand
    go.set_parent(trophy,hand,false)
    actor.hand,actor.trophy,actor.lifted,actor.calm,actor.rest=hand,trophy,0,calm,vmath.vector3(rest[1],rest[2],rest[3])
    once(actor,"trophy_raise","trophy_hold",.2)
end
-- The champion holds the trophy up at once (the ceremony was skipped).
function M.hold_trophy(actor)
    actor.lifted=M.HELD.up
    loop(actor,"trophy_hold",.1)
end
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
    if actor.hand then actor.lifted=actor.lifted+dt;carry(actor) end      -- the trophy follows the animated palm and stays upright
end
return M
