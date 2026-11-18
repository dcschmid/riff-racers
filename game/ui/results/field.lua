-- Final standings panel: one row per racer (5 to 12 fit without scrolling), the player highlighted.
-- Row height shrinks with the grid; larger grids show a window around the player (model.window).
local view=require "game.ui.common.view"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local L=require "game.ui.results.layout"
local M={}
function M.build(self,m)
    local F,P=L.field,{rows={}}
    P.head=view.group(self);self.into=P.head
    view.text(self,F.x+4,F.title_y,"FINAL STANDINGS",18,view.muted)
    L.right(view.text(self,F.x+F.w,F.title_y,m.field_size.." RACERS",18,view.muted))
    self.into=nil
    local n=math.max(1,#m.field)
    -- A small field gets taller rows so the table fills the column instead of leaving the lower right empty; 12 racers keep 34.
    local rh=math.max(22,math.min(F.max_row,math.floor((F.top-F.bottom)/n)))
    local size=rh>=40 and 24 or rh>=30 and 22 or 18
    local gapw=rh>=30 and 96 or 0      -- the GAP column rides along with every regular row height (5 to 12 racers)
    local tiers={"gold","silver","bronze"}
    for i,row in ipairs(m.field) do
        local g=view.group(self);self.into=g
        local y=F.top-(i-.5)*rh
        view.box(self,F.x+F.w/2,y,F.w,rh-3,row.player and {.12,.27,.37,1} or {.05,.07,.12,.9})
        if row.player then view.box(self,F.x+3,y,6,rh-3,self.accent) end
        local tc=icons.colors[tiers[row.position]] or view.muted
        view.text(self,F.x+16,y,row.label,size,row.player and view.white or {tc[1],tc[2],tc[3],1})
        local name=view.text(self,F.x+66,y,row.name..(row.player and "  /  YOU" or ""),size,row.player and view.white or view.muted)
        L.fit(name,F.w-66-130-gapw)
        L.fit(L.right(view.text(self,F.x+F.w-14,y,row.time,size-2,row.player and view.white or view.muted)),gapw>0 and 100 or 120)
        if gapw>0 and row.gap then   -- the gap sits left of the time: its right edge at x+386, never wider than the column
            L.fit(L.right(view.text(self,F.x+F.w-124,y,row.gap,18,row.player and view.white or view.muted)),gapw)
        end
        self.into=nil;P.rows[i]=g
    end
    return P
end
function M.update(P,e,tl)
    local h=L.stage(e,{tl.field[1],tl.field[1]+.2},motion.outcubic)
    gui.set_color(P.head,vmath.vector4(1,1,1,h))
    for i,g in ipairs(P.rows) do
        local t0=tl.field[1]+(i-1)*.03
        local k=motion.seg(e,t0,t0+.25,motion.outcubic)
        gui.set_position(g,vmath.vector3(motion.travel((1-k)*30),0,0));gui.set_color(g,vmath.vector4(1,1,1,k))
    end
end
return M
