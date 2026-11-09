-- Shapes for the in-race HUD, generated once per GUI scene at runtime (no assets, no atlas, nothing to register - the same
-- approach as game.ui.common.glow). They replace the flat navy rectangles: a soft pool of shadow instead of a plate, leaning
-- tags and bars that follow the italic display font, round dots and a ring for the map, a halo for lit segments.
-- Texels are premultiplied (rgb == alpha == coverage), so a tinted node blends normally and BLEND_ADD gives a halo, and every
-- texel on the texture edge is 0 (dynamic textures repeat by default). The pure part (`build`) needs no engine and is tested.
local M={names={soft="hud_soft",slant="hud_slant",tag="hud_tag",bar="hud_bar",seg="hud_seg",disc="hud_disc",ring="hud_ring",halo="hud_halo"}}
local function smooth(x) x=math.max(0,math.min(1,x));return x*x*(3-2*x) end
-- distance in texels inside an edge (negative outside) -> one texel of anti-aliasing
local function cover(d) return math.max(0,math.min(1,d+.5)) end
-- A parallelogram leaning to the right (the top edge is `skew` texels right of the bottom edge) inside a one texel margin.
local function parallelogram(skew)
    return function(x,y,w,h)
        local px,py=x+.5,y+.5
        local up=1-py/h                                       -- row 0 is the top of the picture: 0 at the bottom edge, 1 at the top edge
        local left=1+skew*up
        local right=w-1-skew+skew*up
        local k=1/math.sqrt(1+(skew/h)^2)                      -- horizontal distance to the slanted edge -> perpendicular distance
        return cover(math.min(px-left,right-px)*k)*cover(math.min(py-1,h-1-py))
    end
end
local shapes={
    -- a blurred rounded plate: transparent edge, plateau inside; stretched to any size it stays free of hard edges
    soft=function(x,y,w,h)
        local u,v=(x+.5)/w,(y+.5)/h
        u,v=math.min(u,1-u),math.min(v,1-v)
        return smooth(u/.36)*smooth(v/.36)
    end,
    slant=parallelogram(10),
    tag=parallelogram(8),
    bar=parallelogram(4),
    seg=parallelogram(4),
    disc=function(x,y,w,h)
        local dx,dy=x+.5-w/2,y+.5-h/2
        return cover(w/2-1.5-math.sqrt(dx*dx+dy*dy))
    end,
    ring=function(x,y,w,h)
        local dx,dy=x+.5-w/2,y+.5-h/2
        local r=math.sqrt(dx*dx+dy*dy)
        return cover(w/2-1.5-r)*cover(r-(w/2-1.5-w*.11))
    end,
    halo=function(x,y,w,h)
        local dx,dy=(x+.5)/w*2-1,(y+.5)/h*2-1
        return smooth(1-math.sqrt(dx*dx+dy*dy))^1.5
    end,
}
local sizes={soft={64,64},slant={128,32},tag={48,24},bar={128,8},seg={16,16},disc={64,64},ring={64,64},halo={64,64}}
M.sizes=sizes
-- Width, height and the raw RGBA string of one shape.
function M.build(kind)
    local w,h=sizes[kind][1],sizes[kind][2]
    local shape,rows=shapes[kind],{}
    for y=0,h-1 do
        for x=0,w-1 do
            local f=shape(x,y,w,h)
            if x==0 or y==0 or x==w-1 or y==h-1 then f=0 end
            local v=math.floor(math.max(0,math.min(1,f))*255+.5)
            rows[#rows+1]=string.char(v,v,v,v)
        end
    end
    return w,h,table.concat(rows)
end
local cache={}
-- Creates the textures in the current GUI scene; returns kind -> true for every one that is available. Safe to call again
-- (a scene that already has them is fine, and a new scene needs its own copy, so nothing is remembered between scenes).
function M.ensure()
    local ok={}
    for kind,name in pairs(M.names) do
        local c=cache[kind]
        if not c then local w,h,bytes=M.build(kind);c={w,h,bytes};cache[kind]=c end
        local created,code=gui.new_texture(name,c[1],c[2],"rgba",c[3])
        ok[kind]=(created or (gui.RESULT_TEXTURE_ALREADY_EXISTS~=nil and code==gui.RESULT_TEXTURE_ALREADY_EXISTS)) and true or false
    end
    return ok
end
return M
