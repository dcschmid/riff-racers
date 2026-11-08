-- Thin GUI helpers for the in-race HUD. Every node is wrapped in an "item" table that remembers its last
-- text/colour/position/scale, so a widget can call put/tint/at/scale every frame and only changed values
-- reach the GUI (no per-frame vector allocation, no redundant gui.set_* calls). Colours are {r,g,b,a} tables.
local view=require "game.ui.common.view"
local M={}
local MIN_PX=require("game.ui.common.tokens").type.min
local V3,V4=vmath.vector3(),vmath.vector4()
local SHADOW_DX,SHADOW_DY=1.6,-2.2
function M.scene() return view.new() end
function M.delete(scene) view.delete(scene) end
local function register(scene,node)
    scene.nodes[#scene.nodes+1]=node
    return node
end
-- Size-0 container (alpha-inheriting) at a canvas offset from the root centre.
function M.group(scene,parent,x,y)
    local g=register(scene,gui.new_box_node(vmath.vector3(),vmath.vector3(0,0,0)))
    gui.set_parent(g,parent and (parent.node or parent) or scene.root,false)
    gui.set_position(g,vmath.vector3(x or 0,y or 0,0))
    gui.set_inherit_alpha(g,true)
    gui.set_color(g,vmath.vector4(1,1,1,1))
    return {node=g,x=x or 0,y=y or 0,a=1,on=true}
end
local function attach(scene,parent,node,x,y)
    register(scene,node)
    gui.set_parent(node,parent.node or parent,false)
    gui.set_position(node,vmath.vector3(x,y,0))
    gui.set_inherit_alpha(node,true)
end
-- o: font ("label"|"display"), scale, pivot, color, outline alpha, shadow (dark duplicate behind hero text)
function M.text(scene,parent,x,y,o)
    o=o or {}
    local function make()
        local n=gui.new_text_node(vmath.vector3(),"")
        attach(scene,parent,n,x,y)
        gui.set_font(n,o.font or "label")
        gui.set_pivot(n,o.pivot or gui.PIVOT_W)
        gui.set_outline(n,vmath.vector4(.02,.025,.06,o.outline or 1))
        return n
    end
    local item={x=x,y=y,s=o.scale or 1,fit=1,str="",on=true,maxw=o.maxw,base=o.font=="display" and 56 or 22}
    if o.shadow then
        item.shade=make()
        gui.set_color(item.shade,vmath.vector4(.01,.012,.03,.75))
    end
    item.node=make()
    M.scale(item,item.s);M.at(item,x,y)
    return item
end
function M.box(scene,parent,x,y,w,h,o)
    o=o or {}
    local n=gui.new_box_node(vmath.vector3(),vmath.vector3(w,h,0))
    attach(scene,parent,n,x,y)
    gui.set_pivot(n,o.pivot or gui.PIVOT_W)
    local item={node=n,x=x,y=y,w=w,h=h,on=true}
    if o.color then M.tint(item,o.color) end
    return item
end
function M.put(item,str)
    if item.str==str then return end
    item.str=str
    gui.set_text(item.node,str)
    if item.shade then gui.set_text(item.shade,str) end
    if item.maxw then   -- long names shrink to fit their column, never below the minimum text height; then they are cut
        local w=view.text_width(item.node,item.s)
        local fit=w>item.maxw and item.maxw/w or 1
        local floor=MIN_PX/(item.s*item.base)
        if floor<1 and fit<floor then
            fit=floor
            local text=str
            while #text>1 and view.text_width(item.node,item.s*fit)>item.maxw do
                text=text:gsub("[%z\1-\127\194-\244][\128-\191]*$","");gui.set_text(item.node,text.."...")
            end
            if item.shade then gui.set_text(item.shade,gui.get_text(item.node)) end
        end
        item.fit=fit
        M.scale(item,item.s,true)
    end
end
function M.tint(item,c,alpha)
    local a=(alpha or 1)*(c[4] or 1)
    if item.r==c[1] and item.g==c[2] and item.b==c[3] and item.a==a then return end
    item.r,item.g,item.b,item.a=c[1],c[2],c[3],a
    V4.x,V4.y,V4.z,V4.w=c[1],c[2],c[3],a
    gui.set_color(item.node,V4)
    if item.shade then
        V4.x,V4.y,V4.z,V4.w=.01,.012,.03,a*.75
        gui.set_color(item.shade,V4)
    end
end
function M.at(item,x,y)
    if item.x==x and item.y==y and item.placed then return end
    item.x,item.y,item.placed=x,y,true
    V3.x,V3.y,V3.z=x,y,0
    gui.set_position(item.node,V3)
    if item.shade then V3.x,V3.y=x+SHADOW_DX,y+SHADOW_DY;gui.set_position(item.shade,V3) end
end
-- Uniform scale of a text node (times its fit factor); `force` re-applies after the fit changed.
function M.scale(item,s,force)
    if item.s==s and item.scaled and not force then return end
    item.s,item.scaled=s,true
    local k=s*item.fit
    V3.x,V3.y,V3.z=k,k,1
    gui.set_scale(item.node,V3)
    if item.shade then gui.set_scale(item.shade,V3) end
end
function M.size(item,w,h)
    if item.w==w and item.h==h then return end
    item.w,item.h=w,h
    V3.x,V3.y,V3.z=w,h,0
    gui.set_size(item.node,V3)
end
function M.rotate(item,degrees)
    if item.rot==degrees then return end
    item.rot=degrees
    V3.x,V3.y,V3.z=0,0,degrees
    gui.set_rotation(item.node,V3)
end
function M.show(item,on)
    on=on and true or false
    if item.on==on then return end
    item.on=on
    gui.set_enabled(item.node,on)
    if item.shade then gui.set_enabled(item.shade,on) end
end
-- Group alpha and offset (children inherit alpha).
function M.fade(group,alpha,dx,dy)
    local x,y=group.x+(dx or 0),group.y+(dy or 0)
    if group.a~=alpha then
        group.a=alpha
        V4.x,V4.y,V4.z,V4.w=1,1,1,alpha
        gui.set_color(group.node,V4)
    end
    if group.px~=x or group.py~=y then
        group.px,group.py=x,y
        V3.x,V3.y,V3.z=x,y,0
        gui.set_position(group.node,V3)
    end
end
-- Uniform scale of a group about its own origin (children scale with it).
function M.gscale(group,s)
    if group.s==s then return end
    group.s=s
    V3.x,V3.y,V3.z=s,s,1
    gui.set_scale(group.node,V3)
end
-- Move a group's base position (layout change) and forget the cached offset position.
function M.place(group,x,y)
    group.x,group.y,group.px,group.py=x,y,nil,nil
    V3.x,V3.y,V3.z=x,y,0
    gui.set_position(group.node,V3)
end
-- Width of an item's text at a given scale (defaults to the current one).
function M.width(item,scale)
    return view.text_width(item.node,(scale or item.s)*item.fit)
end
-- out = a + (b-a)*t without allocating; returns out.
function M.mix(out,a,b,t)
    out[1],out[2],out[3],out[4]=a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t,a[3]+(b[3]-a[3])*t,(a[4] or 1)+((b[4] or 1)-(a[4] or 1))*t
    return out
end
return M
