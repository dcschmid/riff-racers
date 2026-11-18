-- Top-left cluster, under the lap row: the rival directly ahead and behind with an approximate gap. Secondary
-- information: small, muted, and hidden at the ends of the field and outside the race. Local coordinates: origin
-- at the top-left safe corner, y negative downward.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local layout=require "game.ui.hud.layout"
local M={}
local ROW_Y={ahead=-153,behind=-175}      -- 22 unit pitch: the gap is a value-tier number (layout.TEXT)
local ARM=8
local function chevron(scene,g,y,up)
    local a=ui.box(scene,g,5,y,2.5,ARM,{pivot=gui.PIVOT_CENTER})
    local b=ui.box(scene,g,11,y,2.5,ARM,{pivot=gui.PIVOT_CENTER})
    ui.rotate(a,up and -45 or 45);ui.rotate(b,up and 45 or -45)   -- "^" for ahead, "v" for behind
    return {a,b}
end
function M.build(scene,g)
    local w={rows={},last={}}
    for _,key in ipairs({"ahead","behind"}) do
        local y=ROW_Y[key]
        w.rows[key]={mark=chevron(scene,g,y,key=="ahead"),
            name=ui.text(scene,g,22,y,{scale=18/22,maxw=130}),gap=ui.text(scene,g,226,y,{scale=layout.scale("value"),pivot=gui.PIVOT_E})}
        w.last[key]={}
    end
    return w
end
function M.apply(w,v)
    for key,row in pairs(w.rows) do
        local r,last=v.rivals[key],w.last[key]
        local on=r.show
        for _,box in ipairs(row.mark) do ui.show(box,on) end
        ui.show(row.name,on);ui.show(row.gap,on)
        if on then
            if last.name~=r.name then last.name=r.name;ui.put(row.name,r.name) end
            if last.text~=r.text then last.text=r.text;ui.put(row.gap,r.text) end
            local c=key=="ahead" and tokens.cyan or tokens.muted
            for _,box in ipairs(row.mark) do ui.tint(box,c) end
            ui.tint(row.name,tokens.soft);ui.tint(row.gap,r.fin and tokens.gold or key=="ahead" and tokens.white or tokens.muted)
        end
    end
end
return M
