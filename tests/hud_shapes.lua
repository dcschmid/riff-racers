-- The generated HUD shapes (game/ui/hud/shapes.lua): every texture has the size it promises, a transparent one-texel border
-- (dynamic textures repeat, so a lit edge would smear), premultiplied texels (rgb == alpha), the intended coverage, and the
-- leaning shapes lean to the right like the italic display font. Pure Lua; the engine probes (hud-shots) show them on screen.
local shapes=require "game.ui.hud.shapes"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function texel(bytes,w,x,y,channel) return bytes:byte((y*w+x)*4+(channel or 1)) end
local function row_extent(bytes,w,y)
    local first,last
    for x=0,w-1 do
        if texel(bytes,w,x,y)>127 then first=first or x;last=x end
    end
    return first,last
end

local kinds={}
for kind in pairs(shapes.names) do kinds[#kinds+1]=kind end
table.sort(kinds)
check(#kinds==8,"eight shapes: "..table.concat(kinds,","))
for _,kind in ipairs(kinds) do
    local w,h,bytes=shapes.build(kind)
    check(w==shapes.sizes[kind][1] and h==shapes.sizes[kind][2],kind.." keeps its declared size")
    check(#bytes==w*h*4,kind.." has four bytes per texel")
    local edge_clear,premultiplied,peak=true,true,0
    for y=0,h-1 do
        for x=0,w-1 do
            local r,g,b,a=texel(bytes,w,x,y,1),texel(bytes,w,x,y,2),texel(bytes,w,x,y,3),texel(bytes,w,x,y,4)
            if r~=a or g~=a or b~=a then premultiplied=false end
            if (x==0 or y==0 or x==w-1 or y==h-1) and a~=0 then edge_clear=false end
            if a>peak then peak=a end
        end
    end
    check(edge_clear,kind.." has a transparent border (the texture repeats)")
    check(premultiplied,kind.." is premultiplied (rgb == alpha)")
    check(peak>=250,kind.." reaches full coverage inside: "..peak)
end

-- the plate shadow: solid in the middle, fading toward every edge, symmetric
local w,h,soft=shapes.build("soft")
check(texel(soft,w,32,32)==255,"soft plate: solid in the middle")
check(texel(soft,w,32,3)<texel(soft,w,32,12) and texel(soft,w,32,12)<=texel(soft,w,32,32),"soft plate: fades toward the top edge")
check(texel(soft,w,3,32)<texel(soft,w,12,32),"soft plate: fades toward the left edge")
check(texel(soft,w,10,32)==texel(soft,w,w-1-10,32) and texel(soft,w,32,10)==texel(soft,w,32,h-1-10),"soft plate: symmetric")
-- a plate stretched wide stays soft: the corner is far fainter than the middle of an edge
check(texel(soft,w,4,4)<texel(soft,w,32,4)+1 and texel(soft,w,4,4)<60,"soft plate: the corner is faint")

-- the leaning shapes: the picture's top rows sit to the right of its bottom rows (row 0 is the top)
for _,kind in ipairs({"slant","tag","bar","seg"}) do
    local sw,sh,bytes=shapes.build(kind)
    local top_first,top_last=row_extent(bytes,sw,2)
    local bottom_first,bottom_last=row_extent(bytes,sw,sh-3)
    check(top_first and bottom_first and top_first>bottom_first and top_last>bottom_last,kind.." leans to the right: top "..tostring(top_first).."-"..tostring(top_last).." bottom "..tostring(bottom_first).."-"..tostring(bottom_last))
end

-- round shapes: the disc is solid, the ring is hollow, the halo is brightest in the middle
local dw,_,disc=shapes.build("disc")
check(texel(disc,dw,32,32)==255 and texel(disc,dw,2,2)==0,"disc: filled, transparent in the corners")
local rw,_,ring=shapes.build("ring")
check(texel(ring,rw,32,32)==0 and texel(ring,rw,32,3)>200,"ring: hollow, solid on the rim")
local hw,_,halo=shapes.build("halo")
check(texel(halo,hw,32,32)>texel(halo,hw,32,48) and texel(halo,hw,32,48)>texel(halo,hw,32,60),"halo: brightest in the middle, fading outward")
print(string.format("HUD SHAPES PASS: %d size, border, premultiplication and coverage assertions",count))
