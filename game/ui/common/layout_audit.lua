-- Development-only measuring tool (racing.menu_probe=1 plus racing.layout_audit=1; nothing loads or runs it in normal play).
-- It turns the real text nodes of a screen into window-pixel rectangles, judges them with the pure rules of common/layout.lua
-- and prints one line per node and per finding, which tools/validation/layout_probe.py collects:
--   LAYOUT_BEGIN <ctx>                                                  (start of one report)
--   LAYOUT_ITEM  <ctx> <kind> <font> <cap px> <x0> <y0> <x1> <y1> <r> <g> <b> <alpha> <text>   (window pixels, y up; kind = text | button | surface; colour and
--                effective alpha of the node)
--   LAYOUT_AUDIT <ctx> window=WxH u=<scale> items=N boxes=N surfaces=N min_cap=<px> clipped=N edge=N margin=N small=N tight=N overlaps=N spill=N
--   LAYOUT_CLIP / LAYOUT_EDGE / LAYOUT_MARGIN / LAYOUT_OVERLAP / LAYOUT_SMALL / LAYOUT_SPILL  <ctx> ...  (one per finding)
-- Rendered height = font size x node scale x the scales of all parents x the FIT scale u of common/frame.lua; the position is the
-- engine's own gui.get_screen_position, so groups, scales and adjust modes are included. The rectangle is the INK of the string
-- (layout.ink_rect), not the engine's line box. Decorative duplicates (the dark shadow and the
-- stacked extrusion behind big HUD numerals: same string, same font, same size, a few pixels apart) count once (layout.dedupe).
local layout=require "game.ui.common.layout"
local frame=require "game.ui.common.frame"
local M={}
local PIVOT
local function pivots()
    if PIVOT then return PIVOT end
    PIVOT={[gui.PIVOT_W]="W",[gui.PIVOT_E]="E",[gui.PIVOT_CENTER]="C",[gui.PIVOT_N]="N",[gui.PIVOT_S]="S",
        [gui.PIVOT_NW]="NW",[gui.PIVOT_NE]="NE",[gui.PIVOT_SW]="SW",[gui.PIVOT_SE]="SE"}
    return PIVOT
end
-- Product of the scales of a node and all its parents (the root included).
local function chain_scale(node)
    local sx,sy=1,1
    while node do
        local s=gui.get_scale(node);sx,sy=sx*s.x,sy*s.y
        node=gui.get_parent(node)
    end
    return sx,sy
end
local function font_role(node) return gui.get_font(node)==hash("display") and "display" or "label" end
-- Alpha the player sees: the node's own and, while a node inherits alpha, its parents' (screens fade whole groups in and out).
local function effective_alpha(node)
    local a=1
    while node do
        a=a*gui.get_color(node).w
        if not gui.get_inherit_alpha(node) then break end
        node=gui.get_parent(node)
    end
    return a
end
-- True when the node or one of its parents is rotated (decorative racing lines): such rectangles are not axis aligned and are not judged.
local function rotated(node)
    while node do
        if math.abs(gui.get_euler(node).z)>.5 then return true end
        node=gui.get_parent(node)
    end
    return false
end
-- Text items of `nodes` (a list of GUI nodes) for the current window. `u` defaults to the FIT scale of the window. Every item carries the exact colour and
-- effective alpha of its node (the screenshot only supplies the background: tools/validation/layout_pixels.py).
function M.collect(nodes,win)
    local f=frame.get()
    local u=win.u or f.u
    local out={}
    for _,node in ipairs(nodes) do
        if gui.get_type(node)==gui.TYPE_TEXT and gui.is_enabled(node,true) then
            local text=gui.get_text(node)
            local alpha=effective_alpha(node)
            if text~="" and alpha>.05 then
                local font=font_role(node)
                local m=resource.get_text_metrics(gui.get_font_resource(gui.get_font(node)),text)
                local sx,sy=chain_scale(node)
                local pos=gui.get_screen_position(node)
                local rect=layout.ink_rect(pos.x,pos.y,m.width*sx*u,font,sy,u,text,pivots()[gui.get_pivot(node)] or "C")
                local curved=require("game.ui.common.curved_text").rect_of(node)
                if curved then rect={pos.x+curved[1]*u,pos.y+curved[2]*u,pos.x+curved[3]*u,pos.y+curved[4]*u} end
                local c=gui.get_color(node)
                out[#out+1]={id=#out+1,kind="text",text=text,font=font,cap=layout.cap_px(font,sy,u),rect=rect,color={c.x,c.y,c.z},alpha=alpha}
            end
        end
    end
    return layout.dedupe(out)
end
local function box_rect(node,u)
    local size=gui.get_size(node)
    local sx,sy=chain_scale(node)
    local pos=gui.get_screen_position(node)
    return layout.rect(pos.x,pos.y,size.x*sx*u,size.y*sy*u,pivots()[gui.get_pivot(node)] or "C")
end
-- Button rectangles (the focus rectangle and bar of every button, dialog buttons included): they must stay inside the window and the safe margins like text does,
-- and text on them must not stick out, but they are not judged for overlap or glyph size (`box=true`). `buttons` is view.buttons.
function M.collect_boxes(buttons,u)
    local out,seen={},{}
    for _,b in ipairs(buttons or {}) do
        local node=b.box
        if node and gui.is_enabled(node,true) and effective_alpha(node)>.05 then
            seen[node]=true
            out[#out+1]={kind="button",text="["..(b.text or (b.label and gui.get_text(b.label)) or "?").."]",font="box",box=true,rect=box_rect(node,u)}
        end
    end
    return out,seen
end
-- Surfaces: the filled cards, panels, dialog cards and chips of a screen. A box counts when it is enabled, at least half visible, not rotated, not additive (glows),
-- not a bleed layer (covering the whole window width or height: backgrounds and bands may reach the edge) and at least 20 px in both directions (rules, bars and
-- dots are lines, not surfaces). Buttons are collected by collect_boxes. `skip` = the node set collect_boxes already took.
function M.collect_surfaces(nodes,win,skip)
    local out={}
    for _,node in ipairs(nodes) do
        if gui.get_type(node)==gui.TYPE_BOX and not skip[node] and gui.is_enabled(node,true) and gui.get_blend_mode(node)~=gui.BLEND_ADD
            and effective_alpha(node)>=.5 and not rotated(node) then
            local rect=box_rect(node,win.u)
            local w,h=layout.width(rect),layout.height(rect)
            if w>=20 and h>=20 and w<win.w*.97 and h<win.h*.97 then
                out[#out+1]={kind="surface",text="[surface]",font="box",surface=true,rect=rect}
            end
        end
    end
    return out
end
-- True once the text rectangles of `nodes` have not moved for one check (>= 0.25 s apart): entrances, slides and eased scrolls are over and the layout is judged at
-- rest, the state a screenshot shows. `probe` is a table the caller keeps between calls ({} at first).
function M.settled(nodes,probe)
    local now=socket.gettime()
    if probe.at and now-probe.at<.25 then return false end
    probe.at=now
    local items=M.collect(nodes,{})
    local last,same=probe.last,false
    if last and #last==#items then
        same=true
        for i,it in ipairs(items) do
            local o=last[i]
            if o.text~=it.text or math.abs(o.rect[1]-it.rect[1])>.5 or math.abs(o.rect[2]-it.rect[2])>.5 or math.abs(o.rect[3]-it.rect[3])>.5 then same=false;break end
        end
    end
    probe.last=items
    return same
end
local function line(prefix,ctx,it) print(string.format("%s %s %s",prefix,ctx,layout.describe(it))) end
-- Prints the items and the findings. o.buttons = view.buttons (their rectangles join the clip/edge/margin checks), o.surfaces = false: no card/panel rectangles
-- (the HUD draws soft shapes, not surfaces), o.margin = {l,r,t,b} in canvas units (converted to pixels with u).
function M.report(ctx,nodes,o)
    o=o or {}
    local f=frame.get()
    local win={w=f.w,h=f.h,u=f.u}
    local items=M.collect(nodes,win)
    local text_items=#items
    local boxes,seen=M.collect_boxes(o.buttons,f.u)
    for _,box in ipairs(boxes) do items[#items+1]=box end
    local surfaces=o.surfaces==false and {} or M.collect_surfaces(nodes,win,seen)
    for _,surface in ipairs(surfaces) do items[#items+1]=surface end
    local margin=o.margin and {l=o.margin.l*f.u,r=o.margin.r*f.u,t=o.margin.t*f.u,b=o.margin.b*f.u} or nil
    local result=layout.audit(items,win,{margin=margin,edge=frame.MIN_MARGIN*f.u})
    print("LAYOUT_BEGIN "..ctx)
    for _,it in ipairs(items) do
        local c=it.color or {0,0,0}
        print(string.format("LAYOUT_ITEM\t%s\t%s\t%s\t%.2f\t%.1f\t%.1f\t%.1f\t%.1f\t%.4f\t%.4f\t%.4f\t%.3f\t%s",ctx,it.kind,it.font,it.cap or 0,
            it.rect[1],it.rect[2],it.rect[3],it.rect[4],c[1],c[2],c[3],it.alpha or 1,it.text))
    end
    for _,c in ipairs(result.clipped) do line("LAYOUT_CLIP",ctx,c.item) end
    for _,c in ipairs(result.edge) do line("LAYOUT_EDGE",ctx,c.item) end
    for _,c in ipairs(result.margin) do line("LAYOUT_MARGIN",ctx,c.item) end
    for _,it in ipairs(result.small) do line("LAYOUT_SMALL",ctx,it) end
    for _,p in ipairs(result.overlaps) do print(string.format("LAYOUT_OVERLAP %s area=%.0f | %s | %s",ctx,p.area,layout.describe(p.a),layout.describe(p.b))) end
    for _,p in ipairs(result.spill) do print(string.format("LAYOUT_SPILL %s %s | %.0f %% of the text stands on a surface",ctx,layout.describe(p.item),p.coverage*100)) end
    print(string.format("LAYOUT_AUDIT %s window=%dx%d u=%.3f items=%d boxes=%d surfaces=%d min_cap=%.2f clipped=%d edge=%d margin=%d small=%d tight=%d overlaps=%d spill=%d",
        ctx,f.w,f.h,f.u,text_items,#items-text_items-#surfaces,#surfaces,result.min_cap or 0,#result.clipped,#result.edge,#result.margin,#result.small,#result.tight,#result.overlaps,#result.spill))
    return result
end
return M
