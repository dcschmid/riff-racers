-- Optional full tables on the finish screen, one overlay: race classification (left) and championship table (right).
-- m.race_rows or m.table_rows may be absent: a Quick Race shows its classification alone. The finale has no race classification: its left half is the recap of
-- the five stages (m.stages, ceremony_model), a finale without them shows the series table alone (centred).
local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local row_ui=require "game.ui.championship.row"
local ceremony_model=require "game.ui.championship.ceremony_model"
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
-- The recap of a completed series (package 15): the five stages in route order (thumbnail of the track, its name, the winner of that race, the player's finish and
-- points), the player's season in three tiles and the state of the world's trophy. Everything is read from m (ceremony_model.build): the accepted run and the career record.
local function stages_column(self,m)
    local R,W=ceremony_model.RECAP,ceremony_model.WORDS
    P.text(self,R.x+6,620,W.stages,19,P.cyan);P.text(self,R.x+R.result_x,620,W.you,18,P.muted)
    for i,s in ipairs(m.stages) do
        local y=R.top-(i-1)*R.pitch
        P.panel(self,R.x,y,R.w,R.h,"panel")
        if s.winner_is_player then view.box(self,R.x+3,y,4,R.h-4,P.gold) end
        if s.texture then P.preview(self,R.x+R.thumb.x,y,R.thumb.w,R.thumb.h,s.texture) end
        P.text(self,R.x+R.name_x,y+11,s.name,21,P.white,R.name_w)
        local winner=s.winner_name and (W.winner.."  "..(s.winner_is_player and W.you or s.winner_name)) or W.nobody
        P.text(self,R.x+R.name_x,y-12,winner,18,s.winner_is_player and P.gold or P.muted,R.name_w)
        if s.result then
            P.display(self,R.x+R.result_x,y+10,s.result,22,s.place==1 and s.status=="finished" and P.gold or P.white,R.result_w)
            P.text(self,R.x+R.result_x,y-12,"+"..s.points.." PTS",18,s.points>0 and P.gold or P.muted,R.result_w)
        end
    end
    if m.you then
        P.text(self,R.x+6,R.season_y,W.season,19,P.cyan)
        local w=(R.w-2*R.tile_gap)/3
        local tiles={{W.wins,m.you.wins,P.white},{W.podiums,m.you.podiums,P.white},{W.points,m.you.points,P.gold}}
        for i,t in ipairs(tiles) do
            local x=R.x+(i-1)*(w+R.tile_gap)
            P.panel(self,x,R.tile_y,w,R.tile_h,"panel")
            P.display(self,x+14,R.tile_y+8,tostring(t[2]),28,t[3],w-28)
            P.text(self,x+14,R.tile_y-16,t[1],18,P.muted,w-28)
        end
    end
    if m.trophy then
        local earned=m.trophy.kind=="earned"
        P.panel(self,R.x,R.trophy_y,R.w,R.trophy_h,"panel")
        view.box(self,R.x+3,R.trophy_y,4,R.trophy_h-4,earned and P.gold or P.cyan)
        P.text(self,R.x+18,R.trophy_y+10,m.trophy.title,21,earned and P.gold or P.white,R.w-36)
        P.text(self,R.x+18,R.trophy_y-12,m.trophy.line,18,P.muted,R.w-36)
    end
end
function M.build(self,m,player)
    local g=view.group(self);self.into=g
    local both=(m.race_rows or m.stages) and m.table_rows
    local width=both and 1180 or 640
    view.box(self,640,392,width,500,{.012,.016,.04,.985})
    view.box(self,640,641,width,3,P.cyan)
    if both then
        view.box(self,640,392,2,430,{.3,.4,.7,.35})
        if m.race_rows then race_column(self,m,player,70) else stages_column(self,m) end
        standings_column(self,m,player,660,m.race_rows~=nil)
    elseif m.race_rows then race_column(self,m,player,330)
    else standings_column(self,m,player,330,false) end
    self.into=nil;gui.set_enabled(g,false)
    return g
end
return M
