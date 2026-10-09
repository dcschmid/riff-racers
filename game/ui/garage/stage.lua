local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local controls=require "game.ui.common.controls"
local widgets=require "game.ui.common.widgets"
local state=require "game.app.state"
local roster=require "game.content.racers"
local garage=require "game.core.progression.garage"
local L=require "game.ui.garage.layout"
local T=require "game.ui.common.setup.tokens"
local M={}
function M.build(self)
    local S=L.stage
    self.cap={name=view.text(self,S.cx,S.name_y,"",23,T.white,true),sub=view.text(self,S.cx,S.sub_y,"",13,T.cyan,true),
        roster=view.text(self,S.cx,601,"",14,T.pale,true),player=view.text(self,S.cx,190,"",12,T.pale,true)}
    self.rotate=view.text(self,S.cx,581,"Q / E  ROTATE",11,T.muted,true)
    skin.panel(self,936,232,304,100)
    skin.text(self,951,271,"KART BASE / COSMETICS KEEP THESE VALUES",10,T.pale,276)
    self.stats={}
    for i=1,4 do local y=251-(i-1)*20
        self.stats[i]={name=skin.text(self,951,y,"",11,T.pale),value=controls.text_right(self,1224,y,"",11,T.pale),
            bar=widgets.bar(self,1061,y,120,7,{.12,.17,.28,1},({T.cyan,T.magenta,T.orange,{.55,.24,1}})[i] or T.cyan)}
    end
end
function M.update(self) gui.set_text(self.rotate,self.device=="gamepad" and "" or "Q / E  ROTATE") end
function M.show(self,row)
    local pv=row.preview;state.garage_preview=pv
    gui.set_text(self.cap.name,string.upper(row.name));controls.fit(self.cap.name,446)
    gui.set_text(self.cap.sub,row.equipped and "EQUIPPED" or row.state=="locked" and "LOCKED / PREVIEW" or "PREVIEW")
    gui.set_text(self.cap.roster,roster.karts[pv.kart].display_name.."  /  "..roster.drivers[pv.driver].display_name)
    controls.fit(self.cap.roster,330)
    local line={};if pv.title then line[#line+1]=pv.title end;if pv.badge then line[#line+1]=pv.badge end
    gui.set_text(self.cap.player,table.concat(line," / "));controls.fit(self.cap.player,446)
    for i,v in ipairs(garage.stats(state.settings,pv.kart).values) do
        local s=self.stats[i];gui.set_text(s.name,v[1]);gui.set_text(s.value,string.format("%.2fx",v[2]))
        widgets.bar_set(s.bar,math.min(1,v[2]/1.5),math.min(1,v[2]/1.5))
    end
end
return M
