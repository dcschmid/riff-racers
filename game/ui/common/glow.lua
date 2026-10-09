-- Soft light textures generated once at runtime (no assets, no atlas/registry changes).
-- Texels are premultiplied (rgb == alpha == falloff) so BLEND_ADD (ONE, ONE) gives soft halos, and
-- texels on every texture edge are 0 because dynamic textures default to repeat wrapping.
local M={ok={},names={glow="riff_glow",beam="riff_beam",ramp="riff_ramp",disc="riff_disc",arc="riff_arc"}}
local function smooth(x) x=math.max(0,math.min(1,x));return x*x*(3-2*x) end
local shapes={
    -- radial falloff, bright centre
    glow=function(x,y,w,h)
        local dx,dy=(x+.5)/w*2-1,(y+.5)/h*2-1
        return smooth(1-math.sqrt(dx*dx+dy*dy))^1.4
    end,
    -- light shaft: soft sides, bright near the bottom row (the node's south pivot), fading to the tip
    beam=function(x,y,w,h)
        local side=smooth(1-math.abs((x+.5)/w*2-1))
        local v=(y+.5)/h
        return side*(v^1.5)*(1-v^10)
    end,
    -- horizontal alpha ramp for scrims: 1 at the left edge, 0 at the right
    ramp=function(x,y,w) return 1-smooth((x+.5)/w) end,
    -- crisp round disc with a one texel soft edge (wheels, helmets); use normal blending, not add
    disc=function(x,y,w,h)
        local dx,dy=(x+.5)/w*2-1,(y+.5)/h*2-1
        return smooth((1-math.sqrt(dx*dx+dy*dy))*w/2)
    end,
    -- Perspective racing curve: thin core plus a restrained halo; reused for floor accents.
    arc=function(x,y,w,h)
        local u,v=(x+.5)/w,(y+.5)/h
        local d=math.abs(v-(.18+.65*(u-.35)^2))
        return math.exp(-d*d*22000)*.8+math.exp(-d*d*550)*.16
    end,
}
local sizes={glow={64,64},beam={32,64},ramp={128,2},disc={128,128},arc={256,96}}
local function guarded(kind) return kind~="ramp" end
-- Returns width, height and the raw RGBA string for a texture kind.
function M.build(kind)
    local w,h=sizes[kind][1],sizes[kind][2]
    local shape,rows=shapes[kind],{}
    for y=0,h-1 do
        for x=0,w-1 do
            local f=shape(x,y,w,h)
            if guarded(kind) and (x==0 or y==0 or x==w-1 or y==h-1) then f=0 end
            local v=math.floor(math.max(0,math.min(1,f))*255+.5)
            rows[#rows+1]=string.char(v,v,v,v)
        end
    end
    return w,h,table.concat(rows)
end
-- Creates any missing texture; safe to call every time a view is built.
function M.ensure()
    for kind,name in pairs(M.names) do
        if not M.ok[kind] then
            local w,h,bytes=M.build(kind)
            local created,code=gui.new_texture(name,w,h,"rgba",bytes)
            -- An existing texture (script reload) is as good as a new one.
            M.ok[kind]=(created or (gui.RESULT_TEXTURE_ALREADY_EXISTS~=nil and code==gui.RESULT_TEXTURE_ALREADY_EXISTS)) and true or false
        end
    end
end
-- Box node using a generated texture. It is disabled when the texture is unavailable, so callers
-- can keep driving its size/colour without checking.
function M.node(self,kind,x,y,w,h,color,add)
    local view=require "game.ui.common.view"
    local node=view.box(self,x,y,w,h,color)
    if M.ok[kind] then
        gui.set_texture(node,M.names[kind])
        if add then gui.set_blend_mode(node,gui.BLEND_ADD) end
    else gui.set_enabled(node,false) end
    return node
end
return M
