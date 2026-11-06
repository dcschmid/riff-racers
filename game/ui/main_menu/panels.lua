-- Core buttons share the same native hit/focus contract as Race Setup.
local view=require "game.ui.common.view"
local buttons=require "game.ui.common.buttons"
local core=require "game.ui.common.tokens"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local hud=require "game.ui.title.hud"
local layout=require "game.ui.main_menu.layout"
local M={}
local ITEMS={{"QUICK RACE","play"},{"WORLD CHAMPIONSHIP","championship"},{"MY RACING CAREER","career"},
    {"CO-OP","coop_lobby"},{"SETTINGS","settings"},{"CREDITS","credits"},{"QUIT","quit"}}
function M.build(self,state)
    self.rows={};self.animated=true
    local l=self.layout
    local items={};for i,item in ipairs(ITEMS) do items[i]=item end
    for _,w in ipairs(require("game.core.championship.worlds").available()) do
        local r=state.settings.championships.active[w.world_id]
        if r and not r.completed then table.insert(items,2,{"CONTINUE CHAMPIONSHIP","champ_resume:"..w.world_id});break end
    end
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local commands={};for _,item in ipairs(items) do commands[#commands+1]=item[2] end
        print("SHELL_MAIN_ACTIONS "..table.concat(commands,"|"))
    end
    for i,item in ipairs(items) do
        local g=view.group(self);self.into=g
        local row={group=g}
        row.glow=glow.node(self,"glow",640+l.panel_w/2,360,l.panel_w*1.1,80,{.36,.89,1,0},true)
        row.button=buttons.build(self,640,360,l.panel_w,item[1],item[2],
            {h=layout.PANEL_H,size=24,pad=24,primary=i==1})
        self.rows[i]=row
    end
    self.into=nil
end
function M.update(self,dt,leave)
    view.animate_buttons(self,dt,core.motion.focus)
    local l,T=self.layout,self.time
    for i,row in ipairs(self.rows) do
        local enter=math.max(motion.seg(T,.12+(i-1)*.035,.34+(i-1)*.035,motion.outcubic),i==self.focus and .9 or 0)
        hud.place(row.group,l.left-12*(1-enter)-18*leave,l.first_y-(i-1)*layout.STEP)
        hud.tint(row.group,{1,1,1},enter*(1-leave))
        hud.tint(row.glow,core.action.primary,.07*row.button.k)
    end
end
return M
