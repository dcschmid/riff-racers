-- Angled chrome using native boxes and the existing distance-field fonts.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local palette=require("game.ui.common.tokens").brand
local M={cyan=palette.cyan,pink=palette.pink,orange=palette.orange,pale=palette.pale}
function M.place(n,x,y) gui.set_position(n,vmath.vector3(x-640,y-360,0)) end
function M.tint(n,c,a) gui.set_color(n,vmath.vector4(c[1],c[2],c[3],a)) end
local function line(self,x1,y1,x2,y2,c,w)
    local dx,dy=x2-x1,y2-y1
    local n=view.box(self,(x1+x2)/2,(y1+y2)/2,math.sqrt(dx*dx+dy*dy),w or 1.5,c)
    gui.set_rotation(n,vmath.vector3(0,0,math.deg(math.atan2(dy,dx))))
    return n
end
local function group(self) local g=view.group(self);self.into=g;return g end
function M.build(self)
    self.head=group(self);self.head_words={}
    for i,word in ipairs({"M U S I C","I S  Y O U R","M O M E N T U M"}) do
        local n=view.text(self,0,360,word,16,i==1 and M.cyan or i==2 and M.pale or M.pink)
        gui.set_font(n,"display");gui.set_scale(n,vmath.vector3(16/56,16/56,1))
        self.head_words[i]=n
    end
    line(self,640,360,692,360,M.cyan);line(self,692,360,700,352,M.cyan)
    self.subtitle=group(self)
    local w=600
    self.sub=view.text(self,640+w/2,360,"D R I F T  I N T O  A  N E W  W O R L D",19,M.pale,true)
    gui.set_font(self.sub,"display");gui.set_scale(self.sub,vmath.vector3(19/56,19/56,1))
    line(self,640,377,640+w,377,M.cyan,1)
    line(self,640,343,674,343,M.cyan);line(self,674,343,686,332,M.cyan)
    line(self,686,332,640+w-44,332,{.22,.24,.52},1)
    line(self,640+w-44,332,640+w-30,347,M.pink);line(self,640+w-30,347,640+w,347,M.pink)
    for i,c in ipairs({M.cyan,M.pink,M.orange}) do
        local n=view.box(self,916+(i-1)*13,377,10,4,c);gui.set_rotation(n,vmath.vector3(0,0,34))
    end
    self.cta=group(self)
    self.prompt_glow=glow.node(self,"glow",848,360,530,116,{.3,.2,1,.22},true)
    view.box(self,849,360,383,48,{.018,.022,.065,.9})
    line(self,640,334,668,386,M.pink,2);line(self,668,386,1058,386,M.pink,2)
    line(self,1058,386,1030,334,M.cyan,2);line(self,1030,334,640,334,M.cyan,2)
    for i=1,3 do
        line(self,640-i*9,334,654-i*9,359,M.pink,2)
        line(self,1040+i*9,334,1053+i*9,359,M.cyan,2)
    end
    self.prompt=view.text(self,849,360,"PRESS ANY KEY",32,view.white,true)
    gui.set_outline(self.prompt,vmath.vector4(.02,.025,.06,.22))
    self.prompt_scale=gui.get_scale(self.prompt).x
    self.footer_group=group(self)
    for i,c in ipairs({M.cyan,M.pink,M.orange}) do
        local n=view.box(self,644+(i-1)*11,360,6,13,c);gui.set_rotation(n,vmath.vector3(0,0,-28))
    end
    self.credit=view.text(self,682,360,"A N  A R C A D E  R A C I N G  M I X",18,M.pale)
    self.into=nil
    self.build_label=view.text(self,0,0,require("game.core.build_info").label(),18,M.pale)
    gui.set_pivot(self.build_label,gui.PIVOT_E)
end
function M.layout(self,l)
    M.place(self.head,l.left,l.headline_y)
    local x=714
    for _,n in ipairs(self.head_words) do M.place(n,x,360);x=x+view.text_width(n)+18 end
    M.place(self.subtitle,l.left,l.subtitle_y);gui.set_scale(self.subtitle,vmath.vector3(l.width/600,l.width/600,1))
    M.place(self.cta,l.left+16,l.prompt_y);gui.set_scale(self.cta,vmath.vector3(l.prompt_w/418,l.prompt_w/418,1))
    M.place(self.footer_group,l.left,l.bottom)
    M.place(self.build_label,l.right,l.bottom-1)
end
function M.prompt(self,kind)
    local text=kind=="gamepad" and "PRESS ANY BUTTON" or kind=="both" and "PRESS ANY KEY / BUTTON" or "PRESS ANY KEY"
    gui.set_text(self.prompt,text)
    local s=self.prompt_scale
    s=s*math.min(1,330/view.text_width(self.prompt,s))
    gui.set_scale(self.prompt,vmath.vector3(s,s,1));self.kind=kind
end
return M
