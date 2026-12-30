-- Driver select: all twelve drivers in a 4 x 3 grid, the highlighted driver live on the 3D stage (own rig + own kart, or approved
-- concept art), colour-matched lights, genre and a few key facts. Moving the focus switches the driver at once; A confirms and
-- returns to the hub, B or the BACK button returns with the previous driver. No dialogs.
local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local state=require "game.app.state"
local model=require "game.ui.championship.hub_model"
local select_view=require "game.ui.presentation.select_view"
local glow=require "game.ui.common.glow"
local beams=require "game.ui.stage.beams"
local M={}
local CW,CH,GAP,X0,Y0=140,112,10,60,521
local function card_pos(i) local c,r=(i-1)%4,math.floor((i-1)/4);return X0+c*(CW+GAP),Y0-r*(CH+GAP) end
function M.enter(self)
    local m=model.build(state,state.settings);self.m=m
    local frame=require("game.ui.common.frame").get();self.f=frame
    self.carry.keep_clock=true;self.animated=true;self.no_pop=true;self.custom_footer=true
    glow.ensure();require("game.ui.common.setup.surface").ensure()
    self.ui_theme=require("game.ui.common.theme").resolve(m.world.world_id,nil,self.theme_definitions);self.accent=P.cyan
    view.background(self,0,{.035,.043,.086},nil,true)
    self.beams=beams.build(self,{{x=1000,tilt=14,w=240,h=600,color=m.driver.accent,alpha=.18,sweep=6,speed=.3},{x=760,tilt=-12,w=200,h=560,color={1,.25,.5},alpha=.10,sweep=6,speed=.26}},frame.y1+10)
    glow.node(self,"ramp",380,360,820,frame.vh+120,{.012,.016,.042,.95})
    require("game.ui.stage.shade").top(self,frame.y1+20,310,{.01,.014,.035,.93},frame.vw+120)   -- keeps the name block legible over the stage backdrop
    P.text(self,60,676,"WORLD CHAMPIONSHIP  /  12 DRIVERS",18,P.cyan)
    P.display(self,58,628,"CHOOSE YOUR DRIVER",46,P.white,640)
    view.box(self,100,594,80,3,P.cyan);view.box(self,162,594,36,3,{1,.32,.46,1})
    self.cards={}
    for i,d in ipairs(m.drivers) do
        local x,y=card_pos(i)
        local b=P.button(self,x,y,CW,require("game.core.racers.definitions").short_name(d.id),"champ_driver:"..d.id,false,{h=CH,size=18,pad=10,dy=-40,nudge=false})
        local art=P.art(self,x+CW/2,y+12,76,76,d.id.."_head")
        gui.move_above(art,b.skin.active);gui.move_above(b.label,art)
        local number=P.text(self,x+10,y+42,string.format("%02d",d.number),18,P.cyan);gui.move_above(number,art)
        local bar=view.box(self,x+CW/2,y-CH/2+3,CW-6,4,{d.accent[1],d.accent[2],d.accent[3],1})
        self.cards[i]={button=b,bar=bar,driver=d}
    end
    -- Detail column over the stage. A dark plate keeps title, genre, kart and style legible where the stage's gold halo and spots run behind them.
    self.plate=view.box(self,961,567,542,94,{.03,.04,.09,.8})
    self.plate_bar=view.box(self,692,567,4,94,{1,1,1,1})
    self.name=P.display(self,704,640,"",54,P.white,520)
    self.title=P.text(self,706,596,"",24,P.gold,500)
    self.genre=P.text(self,706,568,"",18,P.muted,500)
    self.kart=P.text(self,706,538,"",18,P.white,300)
    self.style=P.text(self,1216,538,"",18,P.cyan,260);gui.set_pivot(self.style,gui.PIVOT_E)
    self.select=P.button(self,704,92,516,"SELECT DRIVER","champ_driver_pick",true,{h=64,size=26,pad=44})
    -- BACK keeps the driver that was chosen before browsing (the label names him or her while another one is on stage), so a mouse can leave without picking.
    self.back=P.button(self,60,170,390,"BACK","champ_driver_cancel",false,{h=50,size=20,pad=22,nudge=false})
    self.standee=view.box(self,0,0,192,256,{1,1,1,1});gui.set_texture(self.standee,"concept_art");gui.set_pivot(self.standee,gui.PIVOT_S)
    self.standee_tag=P.text(self,0,0,"CONCEPT ART  /  3D MODEL IN PRODUCTION",18,P.muted);gui.set_pivot(self.standee_tag,gui.PIVOT_CENTER)
    self.focus=1
    for i,d in ipairs(m.drivers) do if d.id==m.driver_id then self.focus=i end end
    self.shown=nil
    P.finish(self,"ARROWS / D-PAD  BROWSE DRIVERS    ENTER / A  SELECT    ESC / B  BACK")
    M.refresh(self)
end
function M.refresh(self)
    local id=state.champ_driver or self.m.driver_id
    if self.shown==id then return end
    self.shown=id
    local info=require("game.ui.championship.driver_info").info(id)
    gui.set_text(self.name,string.upper(info.name));require("game.ui.common.controls").fit(self.name,520)
    gui.set_text(self.title,info.title);gui.set_text(self.genre,info.genre)
    gui.set_text(self.kart,info.kart..(info.own_kart and "" or " (placeholder)"))
    gui.set_text(self.style,info.style)
    gui.set_enabled(self.standee,info.has_concept);gui.set_enabled(self.standee_tag,info.has_concept)
    if info.has_concept then gui.play_flipbook(self.standee,id) end
    for i,c in ipairs(self.cards) do
        local on=c.driver.id==id;c.button.selected=on
        gui.set_color(c.bar,vmath.vector4(c.driver.accent[1],c.driver.accent[2],c.driver.accent[3],on and 1 or .35))
    end
    gui.set_text(self.select.label,"SELECT "..string.upper(info.name));self.select.text=gui.get_text(self.select.label)
    local kept=state.champ_driver_prev or self.m.driver_id
    local keep=kept~=id and require("game.ui.championship.driver_info").info(kept)
    gui.set_text(self.back.label,keep and "BACK  /  KEEP "..string.upper(keep.name) or "BACK");self.back.text=gui.get_text(self.back.label)
    for _,c in ipairs(self.beams) do local a=info.accent;gui.set_color(c.node,vmath.vector4(a[1],a[2],a[3],.18)) end
    gui.set_color(self.plate_bar,vmath.vector4(info.accent[1],info.accent[2],info.accent[3],1))
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        print(string.format("SHELL_DRIVER_SELECT id=%s name=%s number=%02d title=%s genre=%s kart=%s style=%s prev=%s back=%s back_w=%.0f",id,gui.get_text(self.name),info.number,
            gui.get_text(self.title),gui.get_text(self.genre),gui.get_text(self.kart),gui.get_text(self.style),tostring(state.champ_driver_prev),
            gui.get_text(self.back.label),view.text_width(self.back.label,gui.get_scale(self.back.label).x)))
    end
end
function M.update(self,dt)
    if not self.m then return end
    P.update(self,dt)
    local reduced=require("game.ui.common.calm")()
    beams.update(self.beams,self.time or 0,reduced)
    M.refresh(self)
    if self.shown and require("game.ui.presentation.concept")[self.shown] then
        local x,y,ppm=select_view.actor_screen(1.85,0,self.time or 0,reduced)
        if x then
            local scale=1.85*ppm/256
            gui.set_scale(self.standee,vmath.vector3(scale,scale,1));gui.set_position(self.standee,vmath.vector3(x-640,y-360,0))
            gui.set_position(self.standee_tag,vmath.vector3(x-640+40,y-360-22,0))
        end
    end
end
function M.action(self,name,action)
    if not self.m then return end
    if name=="left" or name=="right" or name=="up" or name=="down" then
        local to=model.grid_move(self.focus,name)
        if self.focus>12 and name=="up" then for i,c in ipairs(self.cards) do if c.driver.id==(state.champ_driver or self.m.driver_id) then to=i end end end
        view.focus(self,to)
        if to<=12 then view.send("champ_driver:"..self.cards[to].driver.id,true) end
        return
    end
    if name=="back" then view.send("champ_driver_cancel");return end
    if name=="confirm" then
        if view.carried(action) then return end      -- the second half of a double tap on the driver button
        local command=view.target(self,action)
        if not command then return end
        local id=command:match("^champ_driver:(.+)$")
        if id then
            if action and action.x and state.champ_driver~=id then view.send(command,true);return end
            view.send(command,true);view.send("champ_driver_pick")
        else view.send(command) end
    end
end
return M
