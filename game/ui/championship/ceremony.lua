-- Native 3D owns actors, podium and trophy. GUI is only broadcast typography and controls.
local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local C=require "game.ui.championship.common"
local state=require "game.app.state"
local M={}
local function skip()
    state.ceremony_skip=true
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHOW_CEREMONY_SKIP") end
end
function M.enter(self)
    local run=require("game.core.championship.manager").active(state.settings,state.champ_world)
    if not run or not run.completed then C.begin(self,"WORLD CHAMPIONSHIP","RESULTS UNAVAILABLE");C.button(self,60,88,350,"Back to Career","career");C.finish(self);return end
    local w=require("game.core.championship.worlds").get(run.world_id)
    local rows=require("game.core.championship.rules").table(run)
    self.run,self.rows=run,rows;self.carry.keep_clock=true;self.no_pop=true;self.animated=true;self.custom_footer=true
    self.accent=P.cyan
    require("game.ui.common.setup.surface").ensure();require("game.ui.common.glow").ensure()
    P.shade(self,640,657,1280,210,true);P.shade(self,640,80,1280,180,true)
    P.text(self,60,678,string.upper(w.name).." / FINAL SHOW",16,P.cyan)
    self.title=P.display(self,640,629,"WORLD CHAMPION",53,P.gold,1100);gui.set_pivot(self.title,gui.PIVOT_CENTER)
    self.winner=P.display(self,640,582,C.driver(rows[1].driver_id),31,P.white,900);gui.set_pivot(self.winner,gui.PIVOT_CENTER)
    local bindings=require "game.ui.presentation.catalog"
    self.missing={};self.confetti={}
    for i=1,3 do
        local x=({640,335,945})[i]
        P.panel(self,x-112,178,270,57,"panel")
        P.text(self,x-100,188,string.format("%02d",i).."  "..C.driver(rows[i].driver_id),19,i==1 and P.gold or P.white,260)
        P.text(self,x-100,162,rows[i].points.." PTS / "..rows[i].wins.." WINS",13,P.muted)
        if not bindings[rows[i].driver_id] then
            local n=P.text(self,x,360,"3D MODEL PENDING",16,P.gold);gui.set_pivot(n,gui.PIVOT_CENTER)
            self.missing[#self.missing+1]=rows[i].driver_id
        end
    end
    for _,row in ipairs(rows) do if row.driver_id==run.driver_id then
        self.player=P.text(self,640,130,"YOUR FINISH / #"..row.position.." OF 12 / "..row.points.." POINTS",15,P.cyan)
        gui.set_pivot(self.player,gui.PIVOT_CENTER)
    end end
    for i=1,44 do
        local n=view.box(self,60+(i*83)%1160,250+(i*47)%300,4,8,i%3==0 and P.gold or i%2==0 and P.cyan or {1,.28,.5})
        self.confetti[i]={node=n,x=60+(i*83)%1160,phase=i*47}
    end
    self.final_table=require("game.ui.championship.ceremony_final").build(self,rows,run.driver_id)
    P.button(self,60,80,290,"SKIP / SHOW RESULTS","ceremony_skip",false,{size=20})
    P.button(self,380,80,410,"FINAL STANDINGS","champ_classification",true,{size=22})
    P.button(self,910,80,310,"MY RACING CAREER","champ_finish",false,{size=20})
    self.focus=2
    P.finish(self,"ENTER / A  VIEW CLASSIFICATION    ESC / B  SKIP SHOW / CAREER")
    if not self.carry.cue then
        local audio=require "game.ui.championship.audio"
        audio.play("championship_victory");self.carry.cue=true
        local bucket=(state.settings.career.worlds[run.world_id] or {})[run.difficulty]
        if bucket and bucket.trophy and bucket.trophy.instance_id==run.instance_id and not run.ceremony_seen then audio.play("trophy_unlocked") end
    end
end
function M.update(self,dt)
    if not self.rows then return end
    view.animate_buttons(self,dt)
    local reduced=require("game.core.preferences.runtime").get("accessibility.reduced_flashing")
    local t=state.ceremony_skip and 8 or self.time
    require("game.ui.championship.ceremony_final").update(self,t>=7)
    local a=math.min(1,math.max(0,(t-.5)/.3))
    gui.set_color(self.title,vmath.vector4(1,.79,.39,a));gui.set_color(self.winner,vmath.vector4(.96,.97,1,a))
    for _,p in ipairs(self.confetti) do
        gui.set_enabled(p.node,not reduced and t>=2.8)
        local y=220+(p.phase-self.time*47)%350
        gui.set_position(p.node,vmath.vector3(p.x-640+math.sin(self.time+p.phase)*14,y-360,0))
        gui.set_rotation(p.node,vmath.vector3(0,0,self.time*35+p.phase))
    end
end
function M.action(self,name,action)
    if not self.rows then return C.action(self,name,action,"career") end
    if name=="back" then
        if not state.ceremony_skip and self.time<7 then skip() else view.send("champ_finish") end
    elseif name=="confirm" then
        local command=view.target(self,action)
        if command=="ceremony_skip" then skip();view.focus(self,2)
        else view.send(command) end
    elseif name=="left" or name=="up" then view.focus(self,self.focus-1)
    elseif name=="right" or name=="down" then view.focus(self,self.focus+1) end
end
return M
