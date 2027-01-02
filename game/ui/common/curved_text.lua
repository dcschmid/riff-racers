-- One line of text on an arc or along a Bézier path, with a straight fallback (Sprint 6.5, package 6.5.17; docs/engineering/defold-1.14.2/gui.md).
-- Uses the documented API of Defold 1.14.2: the text properties "arc_radius" / "arc_angle" and gui.set_curve.
-- For short ornamental lines only (a title, an emblem). Information the player needs while driving or deciding stays straight: nothing under
-- game/ui/hud may require this module (tests/ui_curved_text.lua). So far only the developer sheet uses it (common/kit_sheet.lua, page "curve").
--   local title=curved.arc(self,x,y,"WORLD CHAMPIONSHIP",44,color,{radius=620})      radius > 0: bow, text on top; < 0: bowl, text inside the lower edge
--   local title=curved.path(self,x,y,"IRON CHORUS",44,color,{knots={{position={-200,0},out_handle={90,60}},{position={200,0},in_handle={-90,60}}}})
--   title.set("NEW TEXT")     new content, the same node; fits again and changes between curved and straight when it has to
--   title.refresh()           after curved.set_enabled(...)
--   title.plan                {mode="arc"|"path"|"straight", k=<share of the size that was asked for>, reason=nil|"off"|"engine"|"steep"|"tight"|"long"}
-- (x,y) is the middle of the line in the 1280 x 720 canvas, curved or straight, so a screen keeps its layout when the curve is switched off.
-- Knots are canvas units relative to (x,y); the text is centred on the path. Options: width = widest straight line (default: the chord of the
-- curve), max_tilt = steepest letter in degrees (default 50; 180 only for a pure ornament such as a ring).
-- A line stays curved only while it can be read: every letter tilts at most max_tilt, the curve is no tighter than MIN_BEND x the text size, and the
-- text shrinks to no less than FLOOR of its size and never below the shell's smallest size. Anything else is drawn straight (and there
-- controls.fit shrinks and cuts it like every other shell line). Markup (<color=#FFC857>GOLD</color> TROPHY) works curved and straight; a line that has
-- to be cut loses it, because the cut would leave half a tag.
local layout=require "game.ui.common.layout"
local MIN_TEXT=require("game.ui.common.tokens").type.min
local M={FLOOR=.7,MAX_TILT=50,MIN_BEND=4}
local STEPS=64      -- samples per Bézier segment, the same as the engine bakes (engine/font/src/text_curve.hpp)
local EPS=1e-6
local enabled=true
local handles=setmetatable({},{__mode="k"})      -- text node -> handle, for the layout audit

-- Switches every curved line to straight text (false) or back; lines on screen follow with handle.refresh().
function M.set_enabled(value) enabled=value~=false end
-- Curves are drawn when they are switched on here and the engine has them. racing.curved_text=0 switches them off in development builds.
function M.allowed()
    if not enabled or require("game.core.build_info").dev_config("racing.curved_text","1")=="0" then return false,"off" end
    if not (gui and gui.set_curve) then return false,"engine" end
    return true
end

-- The text the player sees: without markup tags. A single "<" is text for the engine too.
function M.plain(text) return (text:gsub("</?%a[^<>]*>","")) end
local function xy(v) if not v then return 0,0 end;return v.x or v[1],v.y or v[2] end
-- The path as the engine bakes it: samples {x,y,d=distance,a=angle of the tangent}, length, steepest tangent, smallest bend radius, chord.
function M.measure(knots)
    assert(type(knots)=="table" and #knots>=2,"a path needs at least two knots")
    local samples,length={},0
    local tilt,bend=0,math.huge
    for i=1,#knots-1 do
        local x0,y0=xy(knots[i].position)
        local x3,y3=xy(knots[i+1].position)
        local ox,oy=xy(knots[i].out_handle)
        local ix,iy=xy(knots[i+1].in_handle)
        local x1,y1,x2,y2=x0+ox,y0+oy,x3+ix,y3+iy
        for j=(i==1 and 0 or 1),STEPS do
            local t=j/STEPS;local u=1-t
            local a,b,c,d=u*u*u,3*u*u*t,3*u*t*t,t*t*t
            samples[#samples+1]={x=a*x0+b*x1+c*x2+d*x3,y=a*y0+b*y1+c*y2+d*y3}
        end
    end
    for i,s in ipairs(samples) do
        local p,n=samples[i-1] or s,samples[i+1] or s
        if i>1 then length=length+math.sqrt((s.x-p.x)^2+(s.y-p.y)^2) end
        s.d=length
        s.a=math.atan2 and math.atan2(n.y-p.y,n.x-p.x) or math.atan(n.y-p.y,n.x-p.x)
        tilt=math.max(tilt,math.abs(s.a))
    end
    assert(length>EPS,"a path needs a length")
    for i=2,#samples do
        local turn=math.abs(samples[i].a-samples[i-1].a)
        if turn>math.pi then turn=2*math.pi-turn end
        if turn>EPS then bend=math.min(bend,(samples[i].d-samples[i-1].d)/turn) end
    end
    local first,last=samples[1],samples[#samples]
    return {samples=samples,length=length,tilt=math.deg(tilt),bend=bend,chord=math.sqrt((last.x-first.x)^2+(last.y-first.y)^2)}
end

-- How a line is drawn. width = its width at the full size, o = the options, path = M.measure(o.knots) for a path, allowed/why = M.allowed().
function M.plan(width,size,o,path,allowed,why)
    local function straight(reason) return {mode="straight",k=1,reason=reason} end
    if not allowed then return straight(why or "off") end
    local limit=o.max_tilt or M.MAX_TILT
    local k,bend
    if path then
        if path.tilt>limit+.01 then return straight("steep") end
        k,bend=path.length/math.max(width,EPS),path.bend
    else
        bend=math.abs(o.radius)
        k=2*bend*math.rad(limit)/math.max(width,EPS)
    end
    local tight=bend/(M.MIN_BEND*size)
    local floor=math.max(M.FLOOR,MIN_TEXT/size)
    if tight<floor then return straight("tight") end
    if k<floor then return straight("long") end
    return {mode=path and "path" or "arc",k=math.min(1,k,tight)}
end
-- Widest straight line when the caller names none: the chord of the curve.
function M.chord(o,path)
    if path then return path.chord end
    return 2*math.abs(o.radius)*math.sin(math.rad(math.min(90,o.max_tilt or M.MAX_TILT)))
end

-- Distance between the middle of a line of capitals and its baseline, in canvas units (the calibration of common/layout.lua).
local function drop(font,size) return layout.FONT[font].cap*size*(.5+layout.BASELINE) end
-- Rectangle of the visible letters in canvas units relative to the anchor (x,y); the curved counterpart of layout.ink_rect.
function M.bounds(mode,width,size,font,text,o,path)
    local cap=layout.FONT[font].cap*size
    local low=(text or ""):find("[gjpqy,;%(%)]") and -layout.DESCENT*size or 0
    local base=drop(font,size)
    local r={math.huge,math.huge,-math.huge,-math.huge}
    local function add(x,y) r[1],r[2],r[3],r[4]=math.min(r[1],x),math.min(r[2],y),math.max(r[3],x),math.max(r[4],y) end
    local n=48
    for i=0,n do
        local s=(i/n-.5)*width
        local x,y,nx,ny
        if mode=="path" then
            local at=path.length/2+s
            local j=2
            while j<#path.samples and path.samples[j].d<at do j=j+1 end
            local p,q=path.samples[j-1],path.samples[j]
            local f=(at-p.d)/math.max(q.d-p.d,EPS)
            x,y,nx,ny=p.x+(q.x-p.x)*f,p.y+(q.y-p.y)*f,-math.sin(q.a),math.cos(q.a)
        else
            local a=s/o.radius
            nx,ny=math.sin(a),math.cos(a)
            x,y=o.radius*nx,o.radius*ny-o.radius
        end
        y=y-base
        add(x+nx*low,y+ny*low);add(x+nx*cap,y+ny*cap)
    end
    return r
end

local function apply(h)
    local view,node,o=require "game.ui.common.view",h.node,h.o
    gui.set_text(node,h.text)
    local full=h.size/h.em
    local width=view.text_width(node,full)
    local plan=M.plan(width,h.size,o,h.path,M.allowed())
    local size=h.size*plan.k
    local scale=size/h.em
    gui.set_scale(node,vmath.vector3(scale,scale,1))
    local y=h.y
    if gui.set_curve then
        local radius,angle,knots=100,0,nil
        if plan.mode=="arc" then
            radius,angle=o.radius/scale,math.min(360,2*(o.max_tilt or M.MAX_TILT))
            y=y-o.radius-drop(h.font,size)
        elseif plan.mode=="path" then
            knots={}
            for i,knot in ipairs(o.knots) do
                local function local_units(v) local vx,vy=xy(v);return vmath.vector3(vx/scale,vy/scale,0) end
                knots[i]={position=local_units(knot.position),in_handle=local_units(knot.in_handle),out_handle=local_units(knot.out_handle)}
            end
            y=y-drop(h.font,size)
        end
        gui.set(node,"arc_radius",radius);gui.set(node,"arc_angle",angle);gui.set_curve(node,knots)
    end
    gui.set_position(node,vmath.vector3(h.x-640,y-360,0))
    h.plan,h.drawn=plan,width*plan.k
    if plan.mode=="straight" then
        local room=o.width or M.chord(o,h.path)
        if view.text_width(node,MIN_TEXT/h.em)>room then gui.set_text(node,M.plain(h.text)) end
        require("game.ui.common.controls").fit(node,room)
        h.drawn=view.text_width(node)
        plan.k=gui.get_scale(node).x*h.em/h.size
    end
end
local function build(self,x,y,text,size,c,o)
    size=math.max(size or 22,MIN_TEXT)
    local font=size>30 and "display" or "label"
    local node=require("game.ui.common.view").text(self,x,y,text,size,c,true)
    local h={node=node,x=x,y=y,text=text,size=size,o=o,font=font,em=layout.FONT[font].size,path=o.knots and M.measure(o.knots)}
    function h.set(value) if value~=h.text then h.text=value;apply(h) end end
    function h.refresh() apply(h) end
    apply(h);handles[node]=h
    return h
end
function M.arc(self,x,y,text,size,c,o)
    assert(o and o.radius and o.radius~=0,"an arc needs a radius")
    return build(self,x,y,text,size,c,o)
end
function M.path(self,x,y,text,size,c,o)
    assert(o and o.knots,"a path needs knots")
    return build(self,x,y,text,size,c,o)
end
-- For the layout audit (development builds): rectangle of a curved line relative to its anchor and the anchor itself, nil for straight text.
function M.rect_of(node)
    local h=handles[node]
    if not h or h.plan.mode=="straight" then return end
    local r=M.bounds(h.plan.mode,h.drawn,h.size*h.plan.k,h.font,M.plain(h.text),h.o,h.path)
    local origin=gui.get_position(node)      -- the node stands in the centre of the circle or on the baseline of the path, not on the anchor
    local dx,dy=h.x-640-origin.x,h.y-360-origin.y
    return {r[1]+dx,r[2]+dy,r[3]+dx,r[4]+dy}
end
return M
