-- Bounded broadcast overlay, sampled from the race manager's cinematic clock.
-- Left: the card (world, track, who is in focus). Bottom right: the skip hint, a key cap and its words for the device in use on a dark plate (the old
-- bare text was unreadable on the bright track and said ENTER / A to a controller-only player), with a thin line that shows how much of the
-- opening is left (UI sprint 2, package 11). The hint's roles come from common/hints.lua, so it can never name an input that does not skip.
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local hints=require "game.ui.common.hints"
local motion=require "game.ui.common.motion"
local bridge=require "game.core.session"
local definitions=require "game.core.racers.definitions"
local M={}
M.SKIP=hints.words({{"confirm","SKIP INTRO"}})
-- Geometry of the hint (canvas units): plate height, padding, gap between cap and words, progress line height.
M.PLATE={h=34,pad=14,gap=10,line=3}
local PLATE_COLOR,CAP_COLOR={.018,.025,.05,.9},{.13,.17,.28,1}
-- The shell canvas is 1280 x 720 around the root at its centre: a node placed by hand uses root-relative coordinates, like view.box does.
local function vec(x,y) return vmath.vector3(x-640,y-360,0) end
-- Words of the hint for a device kind (keyboard | gamepad | both): {key,label}.
function M.words(kind)
    return (M.SKIP[kind] or M.SKIP.keyboard)[1]
end
-- Plate rectangle for the given key and label widths and visible frame: right-aligned to the HUD safe area, its bottom edge above the minimum margin.
function M.layout(f,key_width,label_width)
    local g=M.PLATE
    local cap=key_width+22
    local w=g.pad+cap+g.gap+label_width+g.pad
    local right=f.x1-frame.MARGIN.hud.r
    return {x=right-w,w=w,cap=cap,cy=f.y0+frame.MARGIN.hud.b+g.h/2}
end
local function place(self,kind)
    local f=frame.get();self.hint_rev=f.rev
    local item=M.words(kind)
    gui.set_text(self.hint_key,item[1]);gui.set_text(self.hint_label,item[2])
    local l=M.layout(f,view.text_width(self.hint_key),view.text_width(self.hint_label))
    local g=M.PLATE
    gui.set_size(self.hint_plate,vmath.vector3(l.w,g.h,0));gui.set_position(self.hint_plate,vec(l.x+l.w/2,l.cy))
    gui.set_size(self.hint_cap,vmath.vector3(l.cap,frame.KEYCAP_H,0));gui.set_position(self.hint_cap,vec(l.x+g.pad+l.cap/2,l.cy))
    gui.set_position(self.hint_key,vec(l.x+g.pad+11,l.cy))
    gui.set_position(self.hint_label,vec(l.x+g.pad+l.cap+g.gap,l.cy))
    gui.set_position(self.hint_line,vec(l.x,l.cy-g.h/2+g.line/2))
    self.hint_w=l.w
end
function M.enter(self,track,world)
    self.custom_footer,self.no_pop=true,true
    self.opening=view.group(self);self.into=self.opening
    view.box(self,350,148,580,146,{.018,.025,.05,.9})
    view.box(self,62,148,4,146,view.accent)
    view.text(self,86,190,string.upper(world.name),18,view.accent)
    view.text(self,84,149,string.upper(track.name),40)
    self.driver=view.text(self,86,106,"",22,view.white)
    self.into=nil
    self.hint_plate=view.box(self,0,0,10,M.PLATE.h,PLATE_COLOR)
    self.hint_line=view.box(self,0,0,0,M.PLATE.line,view.accent);gui.set_pivot(self.hint_line,gui.PIVOT_W)
    self.hint_cap=view.box(self,0,0,10,frame.KEYCAP_H,CAP_COLOR)
    self.hint_key=view.text(self,0,0,"",18,view.white)
    self.hint_label=view.text(self,0,0,"",18,view.white)
    self.on_device=function(v) place(v,view.input_kind(v)) end
    place(self,view.input_kind(self))
end
function M.update(self)
    local session=bridge.current;local p=session and session.intro
    if not p then return end
    local f=frame.get()
    if self.hint_rev~=f.rev then place(self,view.input_kind(self)) end
    gui.set_size(self.hint_line,vmath.vector3(self.hint_w*math.min(1,p.t/p.duration),M.PLATE.line,0))
    local alpha=math.min(1,p.t/.35)
    gui.set_color(self.opening,vmath.vector4(1,1,1,alpha))
    gui.set_position(self.opening,vmath.vector3(motion.travel(-24*(1-alpha)),0,0))
    local id=p.focus
    if id and id~=self.focus_driver then
        self.focus_driver=id
        local entry=session.entries[id]
        local driver,kart=definitions.resolve(entry)
        local prefix=id==1 and "PLAYER  /  " or p.rival==id and "RIVAL  /  " or ""
        gui.set_text(self.driver,prefix..driver.display_name.."   /   P"..entry.grid_slot.."   /   "..(kart.name or kart.display_name or ""))
    elseif not id then
        self.focus_driver=nil;gui.set_text(self.driver,"THE GRID IS SET  /  "..#session.karts.." DRIVERS")
    end
end
return M
