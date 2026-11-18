-- The hub's top-right card (UI sprint 2, package 08): the series standing of a running or finished championship, or - in the same place - what is wrong with a
-- saved series (it cannot be continued / it cannot be read). Pure drawing: every text comes from hub_model (m.standing, m.notice); nothing is computed here.
local P=require "game.ui.championship.presentation"
local view=require "game.ui.common.view"
local M={}
M.X,M.W,M.Y,M.H=660,560,650,92          -- canvas units: left edge, width, centre line, height; clear of the stage truss (top at ~600) and of the error line (y 704)
local WARN={1,.66,.45,1}
local function underlay(self)
    view.box(self,M.X+M.W/2,M.Y,M.W,M.H,{.018,.025,.061,.92})
end
-- Returns the facts the card drew: {kind="standing"|"notice"|nil, texts={...}} (the probe log prints them).
function M.build(self,m)
    local X,W,Y=M.X,M.W,M.Y
    local n=m.notice
    if n then
        underlay(self);P.panel(self,X,Y,W,M.H,"frame_warm")
        P.text(self,X+20,Y+30,n.title,18,WARN,W-40)
        P.text(self,X+20,Y,n.line,18,P.white,W-40)
        local texts={n.title,n.line}
        if n.line2 then P.text(self,X+20,Y-30,n.line2,18,P.muted,W-40);texts[3]=n.line2 end
        return {kind="notice",texts=texts}
    end
    local st,s=m.standing,m.series
    if not st or not s or s.races<=0 then return {} end
    underlay(self);P.panel(self,X,Y,W,M.H,m.completed and "player_warm" or "panel")
    P.text(self,X+20,Y+30,st.kicker,18,P.cyan,W-40)
    P.display(self,X+20,Y-3,st.place,38,P.gold,100)
    P.display(self,X+136,Y-3,st.points,38,P.white,230)
    P.text(self,X+20,Y-30,st.line,18,P.muted,W-40)
    -- one pip per race, filled for each race driven (a shape as well as a colour)
    for i=1,m.total do
        view.box(self,X+W-24-(m.total-i)*20,Y-3,12,12,i<=s.races and P.gold or {.25,.3,.45,1})
    end
    return {kind="standing",texts={st.kicker,st.place,st.points,st.line}}
end
return M
