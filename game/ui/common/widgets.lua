-- Reusable composite widgets for the menu screens (cards, bars, chips, equalizer meter, help bar).
-- All coordinates are canvas units like view.lua; nothing here owns input or state.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local M={}
local function vec(x,y) return vmath.vector3(x-640,y-360,0) end
-- Greedy word wrap by character count. The font is proportional, so layouts leave some slack.
function M.wrap(text,limit)
    local lines,line={},""
    for word in (text or ""):gmatch("%S+") do
        if line~="" and #line+#word+1>limit then lines[#lines+1]=line;line=word
        else line=line=="" and word or line.." "..word end
    end
    if line~="" then lines[#lines+1]=line end
    return lines
end
-- Framed preview with a soft accent glow and an offset shadow. Returns the nodes a screen animates.
function M.card(self,cx,cy,w,h,texture,accent)
    glow.ensure()
    local card={cx=cx,cy=cy,w=w,h=h}
    card.glow=glow.node(self,"glow",cx,cy,w*1.55,h*1.8,{accent[1],accent[2],accent[3],.12},true)
    view.box(self,cx+12,cy-12,w+14,h+14,{0,0,0,.5})
    view.box(self,cx,cy,w+14,h+14,{accent[1],accent[2],accent[3],.95})
    view.box(self,cx,cy,w+8,h+8,{.03,.04,.08,1})
    card.image=view.image(self,cx,cy,w,h,texture)
    return card
end
-- Dim the image and cover it with a scrim (locked content).
function M.dim_card(self,card,tint,scrim_alpha)
    gui.set_color(card.image,vmath.vector4(tint[1],tint[2],tint[3],1))
    return view.box(self,card.cx,card.cy,card.w,card.h,{.02,.03,.07,scrim_alpha})
end
function M.panel(self,x,y,w,h,c) return view.box(self,x+w/2,y,w,h,c or {.07,.09,.15,.92}) end
-- Left-aligned label chip; returns {box,text,w}.
function M.chip(self,x,y,label,c,text_color)
    local box=view.box(self,x,y,10,28,c);gui.set_pivot(box,gui.PIVOT_W)
    local text=view.text(self,x+12,y,label,16,text_color or view.ink)
    gui.set_outline(text,vmath.vector4(0,0,0,0))   -- the default dark outline smudges dark text on a bright chip
    local w=view.text_width(text)+24
    gui.set_size(box,vmath.vector3(w,28,0))
    return {box=box,text=text,w=w}
end
-- Two-layer progress bar (soft = reachable, fill = done); set with M.bar_set(bar,soft,fill,k).
function M.bar(self,x,y,w,h,soft_color,fill_color)
    local bar={x=x,y=y,w=w,h=h}
    bar.track=view.box(self,x+w/2,y,w,h,{.1,.14,.24,1})
    for _,layer in ipairs({{"soft",soft_color},{"fill",fill_color}}) do
        local node=view.box(self,x,y,1,h,layer[2]);gui.set_pivot(node,gui.PIVOT_W);bar[layer[1]]=node
    end
    return bar
end
function M.bar_set(bar,soft,fill,k)
    k=k or 1
    gui.set_size(bar.soft,vmath.vector3(math.max(0,bar.w*soft*k),bar.h,0))
    gui.set_size(bar.fill,vmath.vector3(math.max(0,bar.w*fill*k),bar.h,0))
end
-- Ascending equalizer meter (the music motif doubles as the intensity readout).
function M.meter(self,x,y,level,total,c)
    local meter={x=x,y=y,bars={}}
    for i=1,total do
        local h=12+i*5
        local on=i<=level
        meter.bars[i]={h=h,cx=x+(i-1)*34+13,node=view.box(self,x+(i-1)*34+13,y+h/2,26,h,on and c or {.16,.2,.32,1})}
    end
    return meter
end
-- Grows the bars in sequence; t is seconds since the meter appeared.
function M.meter_set(meter,t)
    for i,b in ipairs(meter.bars) do
        local k=math.max(0,math.min(1,(t-.08*i)/.22));k=1-(1-k)*(1-k)
        gui.set_size(b.node,vmath.vector3(26,b.h*k,0));gui.set_position(b.node,vec(b.cx,meter.y+b.h*k/2))
    end
end
-- "<" ">" markers either side of a card; dim when there is nothing to cycle through.
function M.chevrons(self,cx,cy,half,active,c)
    local a=active and 1 or .25
    local bar={y=cy,x0=cx-half,x1=cx+half,active=active}
    bar.left=view.text(self,bar.x0,cy,"<",46,{c[1],c[2],c[3],a},true)
    bar.right=view.text(self,bar.x1,cy,">",46,{c[1],c[2],c[3],a},true)
    return bar
end
function M.chevrons_update(bar,T)
    local d=bar.active and 5*math.sin(T*3) or 0
    gui.set_position(bar.left,vec(bar.x0-d,bar.y));gui.set_position(bar.right,vec(bar.x1+d,bar.y))
end
-- Keycap help bar. set(kind) relays it out in place for "keyboard" | "gamepad" | "both".
-- mode(M.SKIP) swaps in a single "confirm = skip" cap while an animation blocks the menu; mode(nil) restores it.
local HELP={keyboard={{"ARROWS / WASD","MOVE"},{"ENTER","CONFIRM"},{"ESC","BACK"}},
    gamepad={{"D-PAD / STICK","MOVE"},{"A","CONFIRM"},{"B","BACK"}},
    both={{"ARROWS / WASD / D-PAD","MOVE"},{"ENTER / A","CONFIRM"},{"ESC / B","BACK"}}}
M.SKIP={keyboard={{"ENTER","SKIP"}},gamepad={{"A","SKIP"}},both={{"ENTER / A","SKIP"}}}
-- count: number of keycap cells to allocate (default 3; a screen whose words list is longer passes its size).
function M.help(self,x,y,count)
    local bar={cells={},y=y,kind="keyboard"}
    for i=1,math.max(count or 0,#HELP.keyboard) do
        bar.cells[i]={cap=view.box(self,x,y,10,26,{.13,.17,.28,1}),key=view.text(self,x,y,"",18,view.white),label=view.text(self,x,y,"",18,view.muted)}
    end
    local error=require("game.app.state").controller_error
    if error then bar.error=view.text(self,x,y+24,require("game.ui.common.status").device_error(error),18,view.accent) end
    function bar.set(kind)
        bar.kind=kind or bar.kind
        local cx,cy=x,bar.y
        local list=bar.words or HELP
        list=list[bar.kind] or list.keyboard
        for i,cell in ipairs(bar.cells) do
            local item=list[i]
            for _,node in pairs(cell) do gui.set_enabled(node,item~=nil) end
            if item then
                gui.set_text(cell.key,item[1]);gui.set_text(cell.label,item[2])
                local w=view.text_width(cell.key)+22
                gui.set_size(cell.cap,vmath.vector3(w,26,0));gui.set_position(cell.cap,vec(cx+w/2,cy))
                gui.set_position(cell.key,vec(cx+11,cy));gui.set_position(cell.label,vec(cx+w+10,cy))
                cx=cx+w+10+view.text_width(cell.label)+34
            end
        end
        if bar.error then gui.set_position(bar.error,vec(x,cy+24)) end
    end
    function bar.mode(words) bar.words=words;bar.set() end
    -- Re-anchor to the visible bottom edge (it moves with the window aspect ratio).
    function bar.move(new_y) bar.y=new_y;bar.set() end
    return bar
end
return M
