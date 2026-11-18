-- Top-right cluster: TIME / LAP / BEST. The race time is the hero (big italic numerals with an accent extrusion), LAP and BEST
-- are smaller. Each row is a right-aligned "m:ss" part plus a ".cc" part pinned to the right edge, so the decimal point never
-- jitters while the digits change. Three leaning accent stripes close the block. Local coordinates: origin at the top-right
-- safe corner, y negative downward.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local layout=require "game.ui.hud.layout"
local M={}
local LABEL_X=layout.TIMES.label_x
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
        local row={def=r,label_y=r.hero and r.y-2 or r.y}
        row.label=ui.text(scene,g,LABEL_X,row.label_y,{scale=18/22})
        row.frac=ui.text(scene,g,0,r.y-1,{font="display",scale=r.scale*FRAC})
        row.whole=ui.text(scene,g,0,r.y,{font="display",scale=r.scale,pivot=gui.PIVOT_E,shadow=true,depth=r.hero and 2 or nil})
        ui.put(row.label,tokens.copy[r.key]);ui.tint(row.label,tokens.muted)
        ui.put(row.frac,".00")
        row.frac_w=ui.width(row.frac)        -- every ".cc" is at most this wide (the 6 is 8 % narrower than the other digits), so the point stays put
        row.label_w=ui.width(row.label)
        row.need=LABEL_X
        local fx=-row.frac_w-2
        ui.at(row.frac,fx,r.y-1);ui.at(row.whole,fx-3,r.y)
        w.rows[r.key]=row
    end
    w.label_x=LABEL_X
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
    if last.whole~=part.whole then
        last.whole=part.whole;ui.put(r.whole,part.whole)
        if last.digits~=#part.whole then     -- the minutes gained (10:00) or lost a digit (a new race): the label column makes room (layout.times_label_x)
            last.digits=#part.whole
            r.need=layout.times_label_x(ui.width(r.whole),r.frac_w,r.label_w)
            local x=LABEL_X
            for _,other in pairs(w.rows) do x=math.min(x,other.need) end
            if w.label_x~=x then
                w.label_x=x
                for _,other in pairs(w.rows) do ui.at(other.label,x,other.label_y) end
                ui.at(w.new,x+60,ROWS[3].y)
            end
        end
    end
    if last.frac~=part.frac then last.frac=part.frac;ui.put(r.frac,part.frac) end
    ui.tint(r.whole,color);ui.tint(r.frac,color,.82)
end
function M.apply(w,v)
    local t=v.times
    row(w,"time",t.time,tokens.white)
    row(w,"lap",t.lap,t.lap.tone=="good" and tokens.good or tokens.white)
    row(w,"best",t.best,t.best.new and tokens.gold or tokens.white)
    ui.show(w.new,t.best.new)
    -- HUD DETAIL: COMPACT hides the BEST row until this race sets a new best lap
    local hide=t.best_hidden and true or false
    if w.last.best_hidden~=hide then
        w.last.best_hidden=hide
        local best=w.rows.best
        ui.show(best.label,not hide);ui.show(best.whole,not hide);ui.show(best.frac,not hide)
    end
    if t.best.new then ui.tint(w.new,tokens.gold) end
    ui.extrude(w.rows.time.whole,v.accent)
    -- the row names carry the world colour (lifted toward white to stay readable)
    local label=ui.mix(tmp,tokens.white,v.accent,.55)
    for _,r in pairs(w.rows) do ui.tint(r.label,label) end
    ui.tint(w.stripes[1],v.accent);ui.tint(w.stripes[2],v.accent,.6);ui.tint(w.stripes[3],v.accent,.32)
end
return M
