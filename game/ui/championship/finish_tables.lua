-- Optional full tables on the finish screen, one overlay: race classification (left) and championship table (right).
-- m.race_rows or m.table_rows may be absent: a Quick Race shows its classification alone, the finale the series table alone (centred).
local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local row_ui=require "game.ui.championship.row"
local M={}
local ROW=31
local function race_column(self,m,player,x)
    P.text(self,x+6,620,"RACE RESULT",19,P.cyan);P.text(self,x+354,620,"TIME",18,P.muted)
    if not m.quick then P.text(self,x+282,620,"PTS",18,P.muted) end
    for i,r in ipairs(m.race_rows) do
        local y=588-(i-1)*ROW
        row_ui.build(self,{position=r.position,driver_id=r.driver_id},{player=player,x=x,y=y,w=550,h=ROW-3,panel=r.player,
            rank_x=14,rank_size=19,portrait_x=60,portrait_size=ROW-5,name_x=82,name_size=18,name_w=190,you_tag=true,rank_text=true})
        P.text(self,x+354,y,r.value,18,P.white,130)
        if not m.quick then P.text(self,x+282,y,"+"..r.points,18,r.points>0 and P.gold or P.muted,56) end
    end
end
local function standings_column(self,m,player,x,moves)
    P.text(self,x+32,620,"CHAMPIONSHIP STANDINGS",19,P.gold);P.text(self,x+470,620,"PTS",18,P.muted)
    for i,r in ipairs(m.table_rows) do
        local y=588-(i-1)*ROW
        row_ui.build(self,r,{player=player,x=x,y=y,w=550,h=ROW-3,panel=r.driver_id==player,
            rank_x=14,rank_size=19,portrait_x=60,portrait_size=ROW-5,name_x=82,name_size=18,name_w=250,you_tag=true,rank_text=true})
        P.text(self,x+470,y,tostring(r.points),19,P.gold,70)
        local d=r.change or 0
        if moves then P.text(self,x+355,y,d>0 and "UP "..d or d<0 and "DN "..-d or "",18,d>0 and P.cyan or P.muted,70) end
    end
end
function M.build(self,m,player)
    local g=view.group(self);self.into=g
    local both=m.race_rows and m.table_rows
    local width=both and 1180 or 640
    view.box(self,640,392,width,500,{.012,.016,.04,.985})
    view.box(self,640,641,width,3,P.cyan)
    if both then
        view.box(self,640,392,2,430,{.3,.4,.7,.35})
        race_column(self,m,player,70);standings_column(self,m,player,660,true)
    elseif m.race_rows then race_column(self,m,player,330)
    else standings_column(self,m,player,330,false) end
    self.into=nil;gui.set_enabled(g,false)
    return g
end
return M
