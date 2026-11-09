-- Top-right cluster: TIME / LAP / BEST. The race time is the hero (big italic numerals with an accent extrusion), LAP and BEST
-- are smaller. Each row is a right-aligned "m:ss" part plus a ".cc" part pinned to the right edge, so the decimal point never
-- jitters while the digits change. Three leaning accent stripes close the block. Local coordinates: origin at the top-right
-- safe corner, y negative downward.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local M={}
local LABEL_X=-228
local ROWS={
    {key="time",label="TIME",y=-30,scale=.98,hero=true},
    {key="lap",label="LAP",y=-76,scale=.6},
    {key="best",label="BEST",y=-106,scale=.6},
}
local FRAC=.78
local tmp={0,0,0,1}
function M.build(scene,g)
    local w={rows={},last={}}
    for _,r in ipairs(ROWS) do
        local row={}
        row.label=ui.text(scene,g,LABEL_X,r.hero and r.y-2 or r.y,{scale=18/22})
        row.frac=ui.text(scene,g,0,r.y-1,{font="display",scale=r.scale*FRAC})
        row.whole=ui.text(scene,g,0,r.y,{font="display",scale=r.scale,pivot=gui.PIVOT_E,shadow=true,depth=r.hero and 2 or nil})
        ui.put(row.label,tokens.copy[r.key]);ui.tint(row.label,tokens.muted)
        ui.put(row.frac,".00")
        local fx=-ui.width(row.frac)-2      -- digit widths vary a little; the point stays put
        ui.at(row.frac,fx,r.y-1);ui.at(row.whole,fx-3,r.y)
        w.rows[r.key]=row
    end
    w.new=ui.text(scene,g,LABEL_X+60,ROWS[3].y,{scale=18/22})
    ui.put(w.new,tokens.copy.new_best_lap:sub(1,3));ui.show(w.new,false)
    w.stripes={
        ui.shape(scene,g,"bar",-112,-130,112,10),
        ui.shape(scene,g,"bar",-160,-130,42,10),
        ui.shape(scene,g,"bar",-190,-130,24,10),
    }
    return w
end
local function row(w,key,part,color)
    local r=w.rows[key]
    local last=w.last[key]
    if not last then last={};w.last[key]=last end
    if last.whole~=part.whole then last.whole=part.whole;ui.put(r.whole,part.whole) end
    if last.frac~=part.frac then last.frac=part.frac;ui.put(r.frac,part.frac) end
    ui.tint(r.whole,color);ui.tint(r.frac,color,.82)
end
function M.apply(w,v)
    local t=v.times
    row(w,"time",t.time,tokens.white)
    row(w,"lap",t.lap,t.lap.tone=="good" and tokens.good or tokens.white)
    row(w,"best",t.best,t.best.new and tokens.gold or tokens.white)
    ui.show(w.new,t.best.new)
    if t.best.new then ui.tint(w.new,tokens.gold) end
    ui.extrude(w.rows.time.whole,v.accent)
    -- the row names carry the world colour (lifted toward white to stay readable)
    local label=ui.mix(tmp,tokens.white,v.accent,.55)
    for _,r in pairs(w.rows) do ui.tint(r.label,label) end
    ui.tint(w.stripes[1],v.accent);ui.tint(w.stripes[2],v.accent,.6);ui.tint(w.stripes[3],v.accent,.32)
end
return M
