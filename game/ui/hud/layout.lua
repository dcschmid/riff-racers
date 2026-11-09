-- Pure HUD geometry in the 1280 x 720 canvas (y up). The HUD root is ADJUST_FIT, so the canvas scales by
-- u=min(w/1280,h/720) and stays centred; corner clusters pin to the real window edges through the frame bounds
-- (game.ui.common.frame), the centre clusters stay on the canvas centre line. Widget-internal offsets live in
-- the widget modules; this file owns only where each cluster sits and how much room it may use.
local M={}
M.weather={x=-214,y=-142,road_dy=-24,text_size=18,text_dx=24,text_w=188}
function M.weather_bounds()
    local w=M.weather
    return {w.x-14,w.y+w.road_dy-w.text_size/2-3,w.x+w.text_dx+w.text_w+2,w.y+14}
end
M.SAFE_X,M.SAFE_Y=52,38
M.GROUPS={"TL","TR","BL","BR","TC","BC","MM","GP","C"}   -- creation order is draw order; C stays on top
-- Clusters that may share space because they are never visible together: the arrow only shows while racing
-- and never with the finish card; during the 0.8 s GO window it sits below the GO text. The tyre choice (GP) is shown on the grid only,
-- where the Groove meter (BL) and the speed numeral (BR) have nothing to say, so the HUD hides those two while it is up.
M.exclusive={{"BC","C"},{"BC","GP"},{"GP","BL"},{"GP","BR"}}
-- Space each cluster may occupy, relative to its anchor: {x0,y0,x1,y1}. Tests keep these disjoint and on screen.
M.extent={
    TL={0,-182,235,0},        -- position, lap, rivals
    TR={-240,-182,0,0},       -- time / lap / best
    BL={0,0,280,164},         -- Groove meter, drift, riff
    BR={-240,0,0,144},        -- speed, the rubber line and the pit assistant (two short lines above the numerals)
    TC={-220,-150,220,0},     -- callout lanes and the start card
    BC={-170,258,170,346},    -- guidance arrow and route captions, just above the player's kart
    MM={0,-80,172,80},        -- the mini-map: left edge, vertical middle, between the position block and the Groove meter
    GP={-300,-266,300,-166},  -- the tyre choice before the start (forecast, compounds): below the centre cluster; exclusive with the two bottom corners
    C={-210,-160,210,170},    -- countdown, prompts, finish card (place, trophy, crowd line, time, record chips)
}
function M.edges(f)
    return {l=f.x0+M.SAFE_X,r=f.x1-M.SAFE_X,t=f.y1-M.SAFE_Y,b=f.y0+M.SAFE_Y,cx=640,cy=360}
end
function M.anchors(f,scale)
    local e=M.edges(f)
    local grow=math.max(0,(scale or 1)-1)/.2
    return {TL={e.l,e.t},TR={e.r,e.t},BL={e.l,e.b},BR={e.r,e.b},TC={e.cx,e.t+24*grow},BC={e.cx,e.b},GP={e.cx,e.cy-40*grow},MM={e.l,e.cy-8},C={e.cx,e.cy-40*grow}}
end
-- Absolute rectangles {x0,y0,x1,y1} per cluster for a frame.
function M.rects(f,scale)
    scale=scale or 1
    local a=M.anchors(f,scale)
    local out={}
    for name,box in pairs(M.extent) do
        local at=a[name] or a.BL
        out[name]={at[1]+box[1]*scale,at[2]+box[2]*scale,at[1]+box[3]*scale,at[2]+box[4]*scale}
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
M.scrim_box={TL={0,-176,220,0},TR={-230,-180,0,0},BL={0,0,276,160},BR={-190,0,0,112}}
-- Scrim layer for a corner cluster: centre offset from the anchor plus size, padded by `pad` canvas units.
function M.scrim(name,pad,v)
    local b=M.scrim_box[name]
    pad=pad or 14
    local x0,y0,y1=b[1],b[2],b[4]
    if v and name=="BR" and v.pit and (v.pit.advice or (v.pit.sub or "")~="") then x0,y1=-230,142 end      -- the assistant's two lines get their own backing
    if v and name=="TR" then y0=v.weather.show and (v.weather.road~="" and b[2] or -156) or -114 end
    if v and name=="BL" then y1=v.feed.text~="" and b[4] or v.drift.label~="" and 124 or 96 end
    return (x0+b[3])/2,(y0+y1)/2,b[3]-x0+pad*2,y1-y0+pad*2
end
return M
