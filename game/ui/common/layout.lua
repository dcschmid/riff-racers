-- Pure layout rules shared by every screen (no gui, no vmath, no engine globals): rectangle maths, the rendered height of a text
-- size, and the audit that decides whether a set of text rectangles is clipped, inside the safe margin, too small, or overlapping.
-- The engine side (common/layout_audit.lua, development builds only) turns real GUI nodes into the items this module judges;
-- tests/ui_layout.lua feeds it synthetic items. Rectangles are {x0,y0,x1,y1} with y up, in whatever unit the caller uses
-- (the audit works in window pixels, the layout code in canvas units).
local M={}

-- Cap height and x-height of the two shell fonts as a fraction of the font size, read from the OS/2 table of the shipped Lato files
-- (tests/test_ui_rendered_size.py re-derives them from the files and fails if they drift). `size` is the font size in the .font file:
-- a text node at scale 1.0 is drawn with an em of `size` canvas units.
M.FONT={
    label={size=22,cap=1446/2000,x=1026/2000},     -- hud_label.font, Lato-Bold
    display={size=56,cap=1457/2000,x=1037/2000},   -- hud_display.font, Lato-BlackItalic
}
-- Valve's handheld guidance in rendered pixels: nothing the player has to read below MIN_CAP, PREFERRED_CAP when there is room.
M.MIN_CAP,M.PREFERRED_CAP=9,12

-- Rendered height in window pixels of the capitals of a text node: font size x node scale x window scale u (= canvas units per pixel^-1,
-- the FIT scale of common/frame.lua).
function M.cap_px(font,scale,u)
    local f=M.FONT[font] or M.FONT.label
    return f.size*scale*u*f.cap
end
-- Node scale that renders capitals `cap` pixels high at window scale u (the inverse of cap_px).
function M.scale_for_cap(font,cap,u)
    local f=M.FONT[font] or M.FONT.label
    return cap/(f.size*u*f.cap)
end

-- Where the visible glyphs of a text node sit. Engine text metrics describe a line box (ascent + descent of the font, padding included), not the
-- ink; the ink of a run of capitals starts at the baseline and is `cap` high. Calibrated against screenshots (layout_probe case `type`):
-- the baseline lies BASELINE x cap below the vertical centre of the node, a descender reaches DESCENT em below the baseline.
M.BASELINE,M.DESCENT=.07,.21
-- Ink rectangle of a text node: px,py = node position (pivot W, E or C: vertical centre), w = string width in pixels, scale = product of the
-- node scale and all parent scales, u = window scale. Strings with descenders (g j p q y , ; parentheses) reach below the baseline.
function M.ink_rect(px,py,w,font,scale,u,text,pivot)
    local f=M.FONT[font] or M.FONT.label
    local em=f.size*scale*u
    local cap=em*f.cap
    local base=py-cap/2-M.BASELINE*cap
    local bottom=(text or ""):find("[gjpqy,;%(%)]") and base-M.DESCENT*em or base
    local r=M.rect(px,py,w,1,pivot)
    return {r[1],bottom,r[3],base+cap}
end

-- Pivots of GUI text nodes as the fraction of the width/height that lies right of / above the node position.
local PIVOT={W={0,.5},E={1,.5},C={.5,.5},N={.5,1},S={.5,0},NW={0,1},NE={1,1},SW={0,0},SE={1,0}}
-- Rectangle of a w x h box whose anchor point (px,py) sits at `pivot` of the box ("W","E","C","N","S","NW","NE","SW","SE").
function M.rect(px,py,w,h,pivot)
    local p=PIVOT[pivot or "C"] or PIVOT.C
    local x0,y0=px-w*p[1],py-h*p[2]
    return {x0,y0,x0+w,y0+h}
end
function M.width(r) return r[3]-r[1] end
function M.height(r) return r[4]-r[2] end
-- Width and height of the intersection of two rectangles (0,0 when they do not overlap).
function M.overlap_size(a,b)
    local w=math.min(a[3],b[3])-math.max(a[1],b[1])
    local h=math.min(a[4],b[4])-math.max(a[2],b[2])
    if w<=0 or h<=0 then return 0,0 end
    return w,h
end
-- Area of the intersection of two rectangles (0 when they only touch).
function M.overlap(a,b)
    local w,h=M.overlap_size(a,b)
    return w*h
end
function M.area(r) return math.max(0,r[3]-r[1])*math.max(0,r[4]-r[2]) end
-- Rectangle shrunk by margins on each side ({l,r,t,b} or one number).
function M.inset(r,l,rt,t,b)
    if type(l)=="table" then l,rt,t,b=l.l or l.left,l.r or l.right,l.t or l.top,l.b or l.bottom end
    rt,t,b=rt or l,t or l,b or l
    return {r[1]+l,r[2]+b,r[3]-rt,r[4]-t}
end
-- How far a rectangle sticks out of `bounds` on each side (all zero = completely inside). Positive numbers only.
function M.spill(r,bounds)
    return {l=math.max(0,bounds[1]-r[1]),r=math.max(0,r[3]-bounds[3]),b=math.max(0,bounds[2]-r[2]),t=math.max(0,r[4]-bounds[4])}
end
function M.inside(r,bounds)
    local s=M.spill(r,bounds)
    return s.l==0 and s.r==0 and s.t==0 and s.b==0
end

-- items: list of {id=, text=, font=, cap=<rendered cap px>, rect=<ink rect in window pixels>}.
-- win: {w=,h=} window size in pixels. o.edge: the hard minimum distance to the window edge in pixels (one number or {l,r,t,b}); o.margin: the
-- design margin of a screen tier in pixels that text and controls should stay out of ({l,r,t,b} or one number, default 0),
-- o.min_cap / o.preferred_cap (default 9 / 12), o.tol: spill/overlap tolerance in pixels (default 1.5: anti-aliasing, outline), o.min_share: smallest
-- shared area of an overlap as a fraction of the smaller rectangle (default 0.08).
-- Returns {clipped,edge,margin,small,tight,overlaps,spill,count,min_cap,min_item}: clipped = leaves the window; edge = inside the window but closer
-- than o.edge to it (a finding); margin = inside the window and the edge limit but inside the tier margin (informational); small = cap below min_cap; tight = below preferred_cap (informational); overlaps = pairs whose rectangles share
-- more than tol pixels in both directions and min_share of the smaller one (decorative duplicates must be removed by the caller, see
-- M.dedupe).
function M.audit(items,win,o)
    o=o or {}
    local tol=o.tol or 1.5
    local min_cap,pref=o.min_cap or M.MIN_CAP,o.preferred_cap or M.PREFERRED_CAP
    local window={0,0,win.w,win.h}
    local safe=o.margin and M.inset(window,o.margin) or window
    local hard=o.edge and M.inset(window,o.edge) or window
    local out={clipped={},edge={},margin={},small={},tight={},overlaps={},spill={},count=#items}
    for _,it in ipairs(items) do
        local s=M.spill(it.rect,window)
        if s.l>tol or s.r>tol or s.t>tol or s.b>tol then out.clipped[#out.clipped+1]={item=it,spill=s}
        else
            if o.edge then   -- the hard minimum distance to the window edge (frame.MIN_MARGIN); every screen must keep it
                local e=M.spill(it.rect,hard)
                if e.l>tol or e.r>tol or e.t>tol or e.b>tol then out.edge[#out.edge+1]={item=it,spill=e} end
            end
            if o.margin then
                local m=M.spill(it.rect,safe)
                if m.l>tol or m.r>tol or m.t>tol or m.b>tol then out.margin[#out.margin+1]={item=it,spill=m} end
            end
        end
        if it.cap then
            if it.cap<min_cap then out.small[#out.small+1]=it
            elseif it.cap<pref then out.tight[#out.tight+1]=it end
            if not out.min_cap or it.cap<out.min_cap then out.min_cap,out.min_item=it.cap,it end
        end
    end
    local share=o.min_share or .08
    for i=1,#items-1 do
        for j=i+1,#items do
            if items[i].box or items[j].box or items[i].surface or items[j].surface then goto continue end      -- boxes carry text by design: only clip, edge and margin apply to them
            -- both extents must exceed the tolerance (a one pixel graze of two line ends is anti-aliasing) and the shared area must be a real part of
            -- the smaller rectangle: the pieces of one number (whole and fraction of a time, italic digits) touch by a few pixels by design
            local w,h=M.overlap_size(items[i].rect,items[j].rect)
            if w>tol and h>tol and w*h>=share*math.min(M.area(items[i].rect),M.area(items[j].rect)) then
                out.overlaps[#out.overlaps+1]={a=items[i],b=items[j],area=w*h}
            end
            ::continue::
        end
    end
    -- Text that sticks out of the surface(s) it stands on. A switch is a track plus two round ends, a card sits on a panel: the surfaces under a text are taken
    -- together. The text rectangle (shrunk by the tolerance) is sampled every ~3 px; when at least half of the points lie on some surface but not all of them, the
    -- text is partly on a surface and partly in the air: a spill. Text on no surface (under half) is not judged here.
    for _,it in ipairs(items) do
        if not (it.box or it.surface) then
            local near={}
            for _,sf in ipairs(items) do
                if (sf.box or sf.surface) and M.overlap(it.rect,sf.rect)>0 then near[#near+1]=sf.rect end
            end
            if #near>0 then
                local r=M.inset(it.rect,tol)
                local w,h=M.width(r),M.height(r)
                if w>0 and h>0 then
                    local nx,ny=math.max(4,math.ceil(w/3)),math.max(2,math.ceil(h/3))
                    local covered=0
                    for i=0,nx-1 do
                        local x=r[1]+(i+.5)/nx*w
                        for j=0,ny-1 do
                            local y=r[2]+(j+.5)/ny*h
                            for _,rect in ipairs(near) do
                                if x>=rect[1] and x<=rect[3] and y>=rect[2] and y<=rect[4] then covered=covered+1;break end
                            end
                        end
                    end
                    local share=covered/(nx*ny)
                    if share>=.5 and share<1 then out.spill[#out.spill+1]={item=it,coverage=share} end
                end
            end
        end
    end
    return out
end
-- Decorative copies: the dark shadow and the stacked extrusion behind a big HUD numeral are the same string, in the same font, at the same
-- size, a few pixels apart. Of such a group (same text, font, cap and rectangle size within 0.5 px, centres within `reach` pixels) only the
-- LAST item stays (it is the one drawn on top). Returns a new list.
function M.dedupe(items,reach)
    reach=reach or 16
    local out={}
    for i,it in ipairs(items) do
        local hidden=false
        for j=i+1,#items do
            local o=items[j]
            if o.text==it.text and o.font==it.font and math.abs((o.cap or 0)-(it.cap or 0))<.05
                and math.abs(M.width(o.rect)-M.width(it.rect))<.5 and math.abs(M.height(o.rect)-M.height(it.rect))<.5
                and math.abs((o.rect[1]+o.rect[3])/2-(it.rect[1]+it.rect[3])/2)<=reach
                and math.abs((o.rect[2]+o.rect[4])/2-(it.rect[2]+it.rect[4])/2)<=reach then hidden=true;break end
        end
        if not hidden then out[#out+1]=it end
    end
    return out
end
-- Wrapped lines without a widow. A greedy wrap fills every line and leaves one short word alone on the last line when the copy only just spills over
-- ("... still resets / you."). `wrap(text,size,width,measure)` is any wrapper (credits/wrap.lua `lines`); when the last line is a single word the width is
-- narrowed in 3 % steps (at most twelve) until the last line has two words, as long as the line count does not grow.
function M.balanced(wrap,text,size,width,measure)
    local lines=wrap(text,size,width,measure)
    if #lines<2 or lines[#lines]:find("%s") then return lines end
    for k=1,12 do
        local try=wrap(text,size,width*(1-.03*k),measure)
        if #try>#lines then break end
        if try[#try]:find("%s") then return try end
    end
    return lines
end
-- The one call screens make for running text: measured wrap, widow control, at most `max` lines ("..." instead of silently lost lines).
-- wrap = credits/wrap.lua `lines`; measure(text,size) -> width in canvas units (credits/measure.lua).
function M.paragraph(wrap,text,size,width,max,measure)
    local lines=M.balanced(wrap,text,size,width,measure)
    return (M.clamp(lines,max,measure,size,width))
end
-- At most `max` lines of already wrapped text: nothing is dropped silently. When the copy needs more, the last allowed line is cut until
-- it and "..." fit `width` at `size` (measure(text,size) -> width) and ends in "...". Returns the lines and whether the copy was cut.
function M.clamp(lines,max,measure,size,width)
    if #lines<=max then return lines,false end
    local out={}
    for i=1,max do out[i]=lines[i] end
    local text=out[max]
    while #text>1 and measure(text.."...",size)>width do text=text:gsub("[%z\1-\127\194-\244][\128-\191]*$","") end
    out[max]=text.."..."
    return out,true
end
-- One-line text for a log or a report.
function M.describe(it)
    return string.format("%q cap=%.1fpx rect=%.0f,%.0f,%.0f,%.0f",it.text or "",it.cap or 0,it.rect[1],it.rect[2],it.rect[3],it.rect[4])
end
return M
