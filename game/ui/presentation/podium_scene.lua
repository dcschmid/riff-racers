-- Native 3D podium: race podium and championship finale share the stage, actors, lights and camera rigs.
-- The GUI only adds typography and controls; every occupant comes from the finalized data in stage_data.
local actors=require "game.ui.presentation.driver_preview"
local camera=require "game.ui.presentation.camera"
local podium=require "game.ui.presentation.podium"
local bridge=require "game.core.session"
local reactions_podium=require "game.core.reactions.podium"
local M={}
local ENTER=podium.RACE_ENTER      -- the winner is revealed last
local function dev(key) return require("game.core.build_info").dev_config(key,"") end
-- Spawn the stage and the real occupants. A driver without an own approved model leaves the slot to the GUI standee.
function M.build(self,data)
    self.podium={data=data,actors={},started={}}
    self.props[#self.props+1]=factory.create(self.theme.stage)
    local override=dev("racing.show_clip")
    local final=data.kind=="final"
    if final then self.podium.trophy=factory.create(self.theme.trophy,vmath.vector3(0,1.75,.2),nil,nil,4.6);self.props[#self.props+1]=self.podium.trophy end
    for i=1,3 do
        local s,slot=podium.SLOT[i],data.slots[i]
        if slot then
            local a=actors.create(slot.driver_id,vmath.vector3(s.x,s.y,s.z),vmath.quat_rotation_y(s.turn),"stand_idle")
            if a then
                self.actors[#self.actors+1]=a;self.podium.actors[i]=a;a.place=i
                -- The finale reveals them one by one: they appear (pop-in) when their turn comes.
                if final then a.hidden=true;go.set_scale(.001,a.root) end
            end
            print("SHOW_PODIUM "..i.." "..slot.driver_id.." model="..tostring(a~=nil))
            if i==1 and a then self.champion=a end
        end
    end
    local out=data.outside
    if out then
        local s=podium.OUTSIDE
        local a=actors.create(out.driver_id,vmath.vector3(s.x,s.y,s.z),vmath.quat_rotation_y(s.turn),"stand_idle")
        if a then
            self.actors[#self.actors+1]=a;self.podium.outside=a
            a.performance=podium.performance(out.place,out.status)
        end
        print("SHOW_OUTSIDE "..out.driver_id.." place="..tostring(out.place).." model="..tostring(a~=nil))
    end
    self.podium.override=override~="" and override or nil
    -- Character reactions: who reacts to the winner is planned from the real result, once (pure plan, played by the scene clock; docs/character-reactions.md).
    local level=require("game.core.reactions.level").current()
    self.podium.beats=reactions_podium.plan(data,{reveal=(final and podium.FINAL.enter[1] or ENTER[1]),level=level})
    self.podium.next_beat=1
end
-- Staged reveal: stand still, then each occupant performs. The champion of a final keeps the trophy-lift sequence.
function M.update(self,dt)
    local p=self.podium;if not p then return end
    local skipped=require("game.app.state").ceremony_skip
    local final=p.data.kind=="final"
    local enter=final and podium.FINAL.enter or ENTER
    if final and p.trophy then
        local k=podium.trophy(skipped and 99 or self.time)
        go.set_scale(k.scale,p.trophy);go.set_position(vmath.vector3(k.x,k.y,k.z),p.trophy);go.set_rotation(vmath.quat_rotation_y(k.spin),p.trophy)
    end
    for i,a in pairs(p.actors) do
        if not p.started[i] and (self.time>=enter[i] or skipped) then
            p.started[i]=true
            local kind=podium.performance(i,"finished")
            if a.hidden then a.hidden=nil;a.appearing=skipped and 1 or 0 end
            if final and i==1 then
                self.raised=true;actors.raise(a,self.theme.trophy);print("SHOW_TROPHY_ATTACH "..a.id.." hand.R")
            elseif p.override then actors.perform(a,p.override,p.override)
            else
                -- A skipped (or repeated) show holds the final performance at once: the winner does not cheer through its entry clip a second time.
                local intro,hold=podium.clips(kind)
                actors.perform(a,skipped and hold or intro,hold)
            end
            if self.probe_clock then print(string.format("SHOW_PERFORM place=%d id=%s skipped=%s t=%.2f",i,a.id,tostring(skipped==true),self.time)) end
        end
    end
    -- Reactions to the winner. Skipping the ceremony skips them too: every actor then simply holds its final performance. Esc / B on the finish after the reveal
    -- (state.podium_hush, finish.lua) ends the gestures that are still to come and settles the one that is playing, the same way.
    local quiet=skipped or require("game.app.state").podium_hush
    if not quiet then p.settled=nil end
    if quiet and not p.settled then
        p.settled=true
        local settled=0
        for _,a in pairs(p.actors) do if actors.settle(a) then settled=settled+1 end end
        if self.probe_clock and (settled>0 or require("game.app.state").podium_hush) then print(string.format("SHOW_HUSH settled=%d next_beat=%d of %d",settled,p.next_beat,#(p.beats or {}))) end
    end
    local beats=p.beats
    if beats and not quiet and not p.override then
        while p.next_beat<=#beats and self.time>=beats[p.next_beat].at do
            local b=beats[p.next_beat];p.next_beat=p.next_beat+1
            local a=p.actors[b.place]
            if a and p.started[b.place] and not a.hidden then
                local ok=actors.react(a,b.clip,b.rate,b.after,b.event=="podium_follow" and .25 or .35)
                print(string.format("SHOW_REACTION %d %s %s -> %s (%s) rate=%.2f at=%.2f t=%.2f played=%s partner=%s",b.place,b.driver,b.event,b.reaction,b.clip,b.rate,b.at,self.time,tostring(ok),tostring(b.partner)))
            end
        end
    end
    local o=p.outside
    if o and not p.outside_started and (self.time>=2.6 or skipped) then
        p.outside_started=true
        local intro,hold=podium.clips(o.performance)
        if o.performance=="gutted" then
            -- Dejected: slow idle, turned away from the cheering podium, shoulders forward.
            local s=podium.OUTSIDE
            go.set_rotation(vmath.quat_rotation_y(-s.turn*1.6)*vmath.quat_rotation_x(.12),o.root)
            actors.perform(o,intro,hold,.5)
        else actors.perform(o,skipped and hold or intro,hold) end
    end
end
function M.camera(self,reduced)
    local p=self.podium;if not p then return end
    if self.probe_clock and p.data.call and not p.flash_logged and podium.flash(p.data.call,require("game.app.state").ceremony_skip and 99 or self.time,reduced)>0 then
        p.flash_logged=true;print(string.format("SHOW_FLASH place=%d kind=%s t=%.2f",p.data.call.place,p.data.call.kind,self.time))
    end
    if self.probe_clock and p.data.kind=="final" and not p.glint_logged and podium.glint(require("game.app.state").ceremony_skip and 99 or self.time,reduced)>0 then
        p.glint_logged=true;print(string.format("SHOW_GLINT t=%.2f",self.time))
    end
    local pos,target,fov=podium.camera(p.data.kind,require("game.app.state").ceremony_skip and 99 or self.time,reduced)
    camera.set(pos,target,fov)
    -- Light pools follow the show: gold on the winner, world colours left/right, a violet back wash.
    local skipped=require("game.app.state").ceremony_skip
    bridge.showcase.pools=podium.pools(self.theme,p.data.kind,skipped and 99 or self.time,p.data.call,reduced)
end
return M
