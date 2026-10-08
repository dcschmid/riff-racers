-- Native focusable buttons retain the shared command/hit API; only their presentation changes.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local hud=require "game.ui.title.hud"
local surface=require "game.ui.main_menu.surface"
local layout=require "game.ui.main_menu.layout"
local M={}
local ITEMS={{"SOLO","play"},{"CO-OP","coop_lobby"},{"GARAGE","garage"},{"SETTINGS","settings"},{"CREDITS","credits"},{"QUIT","quit"}}
local WHITE={1,1,1,1}
function M.build(self,state)
    surface.ensure();self.rows={};self.animated=true
    local l=self.layout
    local unseen=#require("game.core.progression.rewards").unseen(state.settings)
    for i,item in ipairs(ITEMS) do
        local g=view.group(self);self.into=g
        local row={group=g,k=i==self.focus and 1 or 0}
        row.glow=glow.node(self,"glow",640+l.panel_w/2,360,l.panel_w*1.15,100,{.05,.6,1,0},true)
        local b=view.button(self,640,360,l.panel_w,item[1],item[2],{h=layout.PANEL_H,size=32,pad=36,marker=false,nudge=false,
            palette={box={WHITE,WHITE},label={hud.pale,WHITE},bar=hud.cyan}})
        surface.apply(b.box,"idle");row.button=b
        row.active=view.box(self,640+l.panel_w/2,360,l.panel_w,layout.PANEL_H,WHITE);surface.apply(row.active,"active")
        gui.move_above(b.label,row.active)
        row.arrow=view.text(self,662,360,">",26,hud.cyan,true)
        gui.set_font(row.arrow,"display");gui.set_scale(row.arrow,vmath.vector3(26/56,26/56,1))
        row.sweep=glow.node(self,"beam",640+l.panel_w*.6,360,28,layout.PANEL_H-8,{.05,.85,1,0},true)
        gui.set_rotation(row.sweep,vmath.vector3(0,0,-23));gui.move_below(row.sweep,b.label)
        row.slash=view.box(self,640+l.panel_w+9,360,3,30,{1,.06,.65,0});gui.set_rotation(row.slash,vmath.vector3(0,0,-28))
        if i==3 and unseen>0 then
            row.badge=view.text(self,640+l.panel_w-44,360,"NEW",13,hud.cyan,true)
            gui.set_outline(row.badge,vmath.vector4(0,0,0,0))
        end
        self.rows[i]=row
    end
    self.into=nil
end
function M.update(self,dt,leave)
    local l,T=self.layout,self.time
    for i,row in ipairs(self.rows) do
        row.k=motion.damp(row.k,i==self.focus and 1 or 0,dt or 0,.055)
        local k=row.k
        -- A newly focused row is visible immediately, even during the entrance stagger.
        local enter=math.max(motion.seg(T,.20+(i-1)*.045,.47+(i-1)*.045,motion.outcubic),i==self.focus and .9 or 0)
        hud.place(row.group,l.left-12*(1-enter)+8*k-18*leave,l.first_y-(i-1)*layout.STEP)
        hud.tint(row.group,{1,1,1},enter*(1-leave))
        gui.set_enabled(row.button.bar,false)
        hud.tint(row.button.box,{1,1,1},1)
        hud.tint(row.active,{1,1,1},k)
        hud.tint(row.button.label,{motion.lerp(.79,1,k),motion.lerp(.84,1,k),1},1)
        gui.set_scale(row.button.label,vmath.vector3((32+.7*k)/56,(32+.7*k)/56,1))
        hud.place(row.button.label,676+10*k,360)
        hud.tint(row.arrow,hud.cyan,k)
        local flash=self.carry.leave_at and i==self.focus and motion.seg(T-self.carry.leave_at,0,.055)*(1-leave) or 0
        hud.tint(row.glow,i==self.focus and hud.cyan or hud.pink,(.10+.025*motion.pulse(T,.24)+flash*.14)*k)
        hud.tint(row.slash,hud.pink,.8*k)
        local cycle=(T*.12+i*.17)%1
        hud.place(row.sweep,658+cycle*(l.panel_w-38),360)
        hud.tint(row.sweep,hud.cyan,.08*k*math.sin(cycle*math.pi)^2)
    end
end
return M
