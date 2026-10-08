-- Brand, slogan and device-aware keycaps share the title's palette and fonts.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local widgets=require "game.ui.common.widgets"
local motion=require "game.ui.common.motion"
local hud=require "game.ui.title.hud"
local M={}
local function line(self,x,y,w,c)
    return view.box(self,x+w/2,y,w,1,c)
end
function M.build(self,state)
    self.brand=view.group(self);self.into=self.brand
    self.kicker=view.text(self,640,360,"ON THE GRID",17,hud.cyan)
    gui.set_font(self.kicker,"display");gui.set_scale(self.kicker,vmath.vector3(17/56,17/56,1))
    line(self,788,358,118,{.04,.85,1,.65})
    local cut=view.box(self,911,355,14,1,hud.cyan);gui.set_rotation(cut,vmath.vector3(0,0,-30))
    self.logo_glow=glow.node(self,"glow",890,265,550,180,{.3,.1,.6,.08},true)
    self.logo=view.box(self,890,265,1,1,{1,1,1,1})
    gui.set_texture(self.logo,"title_logo");gui.play_flipbook(self.logo,"riff-racers-logo")
    self.into=nil
    self.tagline=view.text(self,0,0,"Every world has a rhythm. Find your racing line.",17,hud.pale)
    gui.set_outline(self.tagline,vmath.vector4(.015,.02,.045,.3))
    self.theme=view.group(self);self.into=self.theme
    self.theme_glow=glow.node(self,"glow",640,370,530,98,{.6,.03,.4,.1},true)
    view.text(self,640,388,"RACE THE RHYTHM",43,view.white,true)
    line(self,404,362,45,{1,.06,.65,.85});line(self,451,362,365,{1,.06,.65,.5});line(self,819,362,45,{.04,.85,1,.85})
    for i,c in ipairs({hud.pink,hud.pink,hud.cyan}) do
        local n=view.box(self,i==3 and 877 or 399-i*8,370,18,2,c)
        gui.set_rotation(n,vmath.vector3(0,0,12))
    end
    local sub=view.text(self,640,341,"D R I F T  /  G R O O V E  /  A M P L I F Y",14,hud.pale,true)
    gui.set_font(sub,"display");gui.set_scale(sub,vmath.vector3(14/56,14/56,1))
    self.fans=view.text(self,640,314,state.settings.fans.." FANS",25,hud.cyan,true)
    gui.set_font(self.fans,"display");gui.set_scale(self.fans,vmath.vector3(25/56,25/56,1))
    self.profile=view.text(self,640,291,require("game.ui.garage.model").profile_line(state.settings),12,{.6,.66,.8,1},true)
    self.into=nil
    self.help_group=view.group(self);self.into=self.help_group
    self.help=widgets.help(self,640,360)
    self.help.set(view.input_kind(self))
    for _,cell in ipairs(self.help.cells) do
        require("game.ui.main_menu.surface").apply(cell.cap,"idle")
        hud.tint(cell.cap,{1,1,1},1);hud.tint(cell.key,hud.cyan,1)
        gui.set_outline(cell.key,vmath.vector4(0,0,0,0));gui.set_outline(cell.label,vmath.vector4(0,0,0,.2))
    end
    line(self,622,381,490,{.04,.85,1,.28})
    self.into=nil
end
function M.layout(self)
    local l=self.layout
    hud.place(self.brand,l.left,l.kicker_y)
    hud.place(self.logo,l.width/2+640,360+l.logo_y-l.kicker_y)
    gui.set_size(self.logo,vmath.vector3(l.width,l.logo_h,0))
    hud.place(self.logo_glow,l.width/2+640,360+l.logo_y-l.kicker_y)
    hud.place(self.tagline,l.left,l.tagline_y)
    hud.place(self.theme,l.theme_x,l.theme_y)
    hud.place(self.help_group,l.left,l.bottom)
    local max_w=470
    local s=math.min(1,max_w/view.text_width(self.profile,12/22))
    gui.set_scale(self.profile,vmath.vector3(12/22*s,12/22*s,1))
end
function M.update(self,leave)
    local T,l=self.time,self.layout
    local fade=1-leave
    local enter=motion.seg(T,.06,.38,motion.outcubic)
    hud.place(self.brand,l.left-8*(1-enter)-14*leave,l.kicker_y)
    hud.tint(self.brand,{1,1,1},enter*fade)
    hud.tint(self.logo_glow,hud.pink,.06+.012*motion.pulse(T,.16))
    local k=motion.seg(T,.17,.46,motion.outcubic)
    hud.tint(self.tagline,hud.pale,k*fade);hud.place(self.tagline,l.left-6*(1-k)-14*leave,l.tagline_y)
    k=motion.seg(T,.38,.75,motion.outcubic)
    hud.tint(self.theme,{1,1,1},k*fade);hud.place(self.theme,l.theme_x+10*(1-k)+12*leave,l.theme_y)
    hud.tint(self.help_group,{1,1,1},motion.seg(T,.18,.48)*fade)
    local kind=view.input_kind(self)
    if kind~=self.kind then self.help.set(kind);self.kind=kind end
end
return M
