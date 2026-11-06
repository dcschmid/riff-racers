-- The final broadcast classification follows the trophy moment; skip reveals it immediately.
local P=require "game.ui.championship.presentation"
local view=require "game.ui.common.view"
local M={}
function M.build(self,rows,player)
    local group=view.group(self);self.into=group
    P.panel(self,890,371,330,338,"panel")
    P.text(self,908,520,"FINAL CLASSIFICATION",15,P.gold)
    P.text(self,1168,520,"PTS",13,P.muted)
    for i,row in ipairs(rows) do
        local y=491-(i-1)*23
        require("game.ui.championship.row").build(self,row,{player=player,x=890,y=y,w=330,h=22,rank_text=true,
            rank_x=16,rank_size=15,rank_rest=P.muted,portrait_x=56,portrait_size=22,name_x=74,name_size=15,name_w=179})
        P.text(self,1168,y,tostring(row.points),16,P.gold,48)
    end
    self.into=nil;gui.set_enabled(group,false)
    return group
end
function M.update(self,visible)
    gui.set_enabled(self.final_table,visible)
    if visible and not self.final_table_shown then
        self.final_table_shown=true
        if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHOW_CEREMONY_CLASSIFICATION") end
    end
end
return M
