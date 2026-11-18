-- Status / warning banner (UI sprint 2, package 01): a glass strip with a status-coloured edge, the status kicker word (the colour is never
-- the only cue), a title and an optional second line. Pure presentation of a status some owner already knows: no timers, no state, no input.
-- Appearance and disappearance are functions of the screen clock (a rebuilt or skipped view leaves nothing running); REDUCED MOTION turns the
-- 160 ms fade-and-slide into the shared 80 ms fade (motion.seg / motion.travel). `ttl` (seconds) makes it a toast that fades out again.
--   local b=banner.build(self,x,y,w,"warning","NOT SAVED","Changes apply now. You can retry saving.")   -- x = left edge, y = centre
--   banner.update(b,self.time)                                                                         -- call from the screen's update
local view=require "game.ui.common.view"
local controls=require "game.ui.common.controls"
local motion=require "game.ui.common.motion"
local core=require "game.ui.common.tokens"
local M={FADE_IN=.16,FADE_OUT=.2,SLIDE=10,H1=32,H2=64}
-- status.lua speaks "normal" / "warning" about the profile; the kit speaks info / success / warning / danger.
local FROM_STATUS={normal="info",warning="warning"}
function M.kind(name) return core.status[FROM_STATUS[name] or name] or core.status.info end
-- Visibility 0..1 of a banner `age` seconds after it appeared; with `ttl` it fades out again over FADE_OUT. Pure.
function M.phase(age,ttl)
    local k=motion.seg(age,0,M.FADE_IN,motion.outcubic)
    if ttl then k=math.min(k,1-motion.seg(age,ttl,ttl+M.FADE_OUT)) end
    return k
end
function M.height(line) return line and M.H2 or M.H1 end
function M.build(self,x,y,w,kind,title,line,o)
    o=o or {}
    local s=M.kind(kind)
    local h=M.height(line)
    local previous=self.into
    local parent=previous or self.root
    local group=gui.new_box_node(vmath.vector3(),vmath.vector3(0,0,0))
    gui.set_parent(group,parent,false);gui.set_position(group,vmath.vector3(0,0,0))
    gui.set_inherit_alpha(group,true);gui.set_color(group,vmath.vector4(1,1,1,0))
    self.nodes[#self.nodes+1]=group
    self.into=group
    view.box(self,x+w/2,y,w,h,core.fill.glass)
    view.box(self,x+core.line.edge/2,y,core.line.edge,h,s.color)
    local ty=line and y+13 or y
    local kicker=view.text(self,x+core.line.edge+14,ty,s.word,core.type.caption,s.color)
    local left=x+core.line.edge+14+view.text_width(kicker)+14
    local head=view.text(self,left,ty,title,line and core.type.body or core.type.caption,view.white)
    controls.fit(head,x+w-14-left)
    local second
    if line then
        second=view.text(self,x+core.line.edge+14,y-14,line,core.type.caption,view.muted)
        controls.fit(second,w-core.line.edge-28)
    end
    self.into=previous
    return {group=group,x=x,y=y,w=w,h=h,kind=kind,ttl=o.ttl,at=self.time or 0,title=head,line=second}
end
-- Returns the visibility; 0 once a toast has faded out (its nodes stay until the view is rebuilt, like every other node).
function M.update(b,T)
    local k=M.phase(T-b.at,b.ttl)
    gui.set_color(b.group,vmath.vector4(1,1,1,k))
    gui.set_position(b.group,vmath.vector3(motion.travel(-M.SLIDE*(1-k)),0,0))
    return k
end
return M
