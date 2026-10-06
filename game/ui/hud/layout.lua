-- Pure HUD geometry in the 1280 x 720 canvas (y up). The HUD root is ADJUST_FIT, so the canvas scales by
-- u=min(w/1280,h/720) and stays centred; corner clusters pin to the real window edges through the frame bounds
-- (game.ui.common.frame), the centre clusters stay on the canvas centre line. Widget-internal offsets live in
-- the widget modules; this file owns only where each cluster sits and how much room it may use.
local M={}
M.SAFE_X,M.SAFE_Y=60,38
M.GROUPS={"TL","TR","BL","BR","TC","BC","C"}   -- creation order is draw order; C stays on top
-- Clusters that may share space because they are never visible together: the arrow only shows while racing
-- and never with the finish card; during the 0.8 s GO window it sits below the GO text.
M.exclusive={{"BC","C"}}
-- Space each cluster may occupy, relative to its anchor: {x0,y0,x1,y1}. Tests keep these disjoint and on screen.
M.extent={
    TL={0,-172,330,0},        -- position, lap, rivals
    TR={-270,-116,0,0},       -- time / lap / best
    BL={0,0,300,150},         -- Groove meter, drift, riff
    BR={-170,0,0,120},        -- speed
    TC={-220,-150,220,0},     -- callout lanes and the start card
    BC={-170,258,170,346},    -- guidance arrow and route captions, just above the player's kart
    C={-210,-160,210,170},    -- countdown, prompts, finish card (place, trophy, crowd line, time, record chips)
}
function M.edges(f)
    return {l=f.x0+M.SAFE_X,r=f.x1-M.SAFE_X,t=f.y1-M.SAFE_Y,b=f.y0+M.SAFE_Y,cx=640,cy=360}
end
function M.anchors(f)
    local e=M.edges(f)
    return {TL={e.l,e.t},TR={e.r,e.t},BL={e.l,e.b},BR={e.r,e.b},TC={e.cx,e.t},BC={e.cx,e.b},C={e.cx,e.cy}}
end
-- Absolute rectangles {x0,y0,x1,y1} per cluster for a frame.
function M.rects(f)
    local a=M.anchors(f)
    local out={}
    for name,box in pairs(M.extent) do
        local at=a[name] or a.BL
        out[name]={at[1]+box[1],at[2]+box[2],at[1]+box[3],at[2]+box[4]}
    end
    return out
end
function M.exclusive_pair(a,b)
    for _,pair in ipairs(M.exclusive) do
        if (pair[1]==a and pair[2]==b) or (pair[1]==b and pair[2]==a) then return true end
    end
    return false
end
function M.overlap(a,b) return a[1]<b[3] and b[1]<a[3] and a[2]<b[4] and b[2]<a[4] end
function M.inside(r,f) return r[1]>=f.x0 and r[3]<=f.x1 and r[2]>=f.y0 and r[4]<=f.y1 end
-- Content bounds of the four corner clusters, used for the soft backing scrim (tighter than the extents above).
M.scrim_box={TL={0,-172,210,0},TR={-200,-114,0,0},BL={0,0,282,148},BR={-110,0,0,106}}
-- Scrim layer for a corner cluster: centre offset from the anchor plus size, padded by `pad` canvas units.
function M.scrim(name,pad)
    local b=M.scrim_box[name]
    pad=pad or 14
    return (b[1]+b[3])/2,(b[2]+b[4])/2,b[3]-b[1]+pad*2,b[4]-b[2]+pad*2
end
return M
