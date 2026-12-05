-- Pure HUD geometry in the 1280 x 720 canvas (y up). The HUD root is ADJUST_FIT, so the canvas scales by
-- u=min(w/1280,h/720) and stays centred; corner clusters pin to the real window edges through the frame bounds
-- (game.ui.common.frame), the centre clusters stay on the canvas centre line. Widget-internal offsets live in
-- the widget modules; this file owns only where each cluster sits and how much room it may use.
local frame=require "game.ui.common.frame"
local core=require "game.ui.common.tokens"
local M={}
-- Text tiers in canvas units (a node at scale size/22 of the label font). Hero numerals (position, time, speed) are display-font scales in their widgets.
-- `value` is for what a driver reads while driving: the gap to the rivals, the speed unit, the OFF TRACK warning, the field size and the lap count.
-- `label` is for names and captions and is the smallest text there is (core.type.min). UI sprint 2, package 03: the value tier went from 18/20 to 22 units
-- (13.0/14.5 -> 15.9 px capitals at 1280x720 and 1280x800).
M.TEXT={value=core.type.body,label=core.type.caption,base=22}
function M.scale(tier) return M.TEXT[tier]/M.TEXT.base end
-- The pit assistant's first line (bottom right, above the speed numerals) is a value-tier line that shrinks to fit PIT_LINE_W and is never cut: the longest messages
-- ("FROST TYRES RECOMMENDED", 264 units at 18 and 323 at 22) settle just above 18 units, the short machine lines stay at 22. The backing band spans the line plus 14 units.
-- 280 units is also the widest the bottom-right cluster may be: at HUD SCALE 120 % the centre cluster C ends 336 canvas units left of the right edge (tests/hud_ui.lua).
-- The widest known message used to be "TYRE DAMAGE - PIT RECOMMENDED" (319 units at 18, wider than the old band and cluster); its wording is now "TYRE DAMAGE - PIT ADVISED".
M.PIT_LINE_W=266
-- Rows of the pit corner (y up from the safe corner, the speed numerals below): the kicker row (UI sprint 2, package 10: OPTIONAL / ADVICE on the left, the pit button's own word on the right;
-- only while a recommendation or a request is up), the message, the second line (the rejoin estimate and the rubber gauge). The band behind them is 52 high without the kicker row, 72 with it.
M.PIT_ROWS={kick=152,line=132,sub=112}
-- The rubber gauge (w_pit.lua): `n` segments, `gap` units between it and the text beside it. 37.5 units wide (a first try with 31.5 units and 4 x 9 segments was too small to read in the engine, 46 units
-- left no room for "FROST 100% / DAMAGED" beside it, 40 units left 0.6 units of margin: the text would have been cut with "..." if the engine measured it 1 % wider); tests/ui_text_fit.lua checks that every
-- string beside it fits PIT_LINE_W with a margin of at least 2 %.
M.PIT_GAUGE={n=6,seg_w=5,pitch=6.5,seg_h=12,gap=6,pct_gap=4,width=5*6.5+5}
M.PIT_BAND={x0=-(M.PIT_LINE_W+14),x1=31,y0=96,y1=148,y1_kick=168}
-- The one row backing of the plain rubber line (gauge + text): it runs from `pad_l` units left of the gauge to `x1` right of the text edge, `h` high, centred on the line's row. The widest plain line
-- ("FROST 100% / DAMAGED") then ends at -(217.4 + gap + gauge + pad_l) = -269 units, inside the -280 extent (tests/ui_text_fit.lua).
M.PIT_ROW_BAND={pad_l=8,x1=16,h=28,alpha=.62}
-- The TIME / LAP / BEST rows (top right, w_times.lua): the labels stand in one column at TIMES.label_x, the numerals (m:ss and the pinned .cc) are right-aligned to the cluster edge. The digits are
-- 32.5 units wide at size 56 (the 6 is 8 % narrower), so a row only gets wider when the minutes get a second digit (10:00; a Headliner race is 7 laps, Legendary Set 11). Before UI sprint 2, package
-- 09 the numerals then ran over the label (only "TIM" was left: 19 px of overlap measured in the engine at 1280 x 800, 1280 x 720 and 1920 x 1080); the first fix shrank the hero time by 15 % at that
-- moment, which was a visible step in the largest text of the corner. Now the numerals keep their size and the label column yields: it moves left by just what the digit needs (`times_label_x`),
-- never beyond TIMES.reach, the left edge of the TR extent. `pin` are the units that are not digits (2 between ".cc" and the edge, 3 between the point and the whole part).
M.TIMES={label_x=-228,gap=8,pin=5,reach=-262}
-- x of the label column for a row whose whole part is `whole_width` wide at rest scale, whose ".cc" is `frac_width` wide and whose label is `label_width` wide.
function M.times_label_x(whole_width,frac_width,label_width)
    return math.min(M.TIMES.label_x,-(whole_width+frac_width+M.TIMES.pin)-M.TIMES.gap-label_width)
end
-- The OFF TRACK hint stands left of the speed numerals, this far from them. It used to be 18 units, which put a three-digit speed's hint 5.5 units outside the bottom-right cluster (engine, ink)
-- or 8.4 (line box) beyond its extent -280: at 130 km/h and more the numerals are 146 units wide, the hint 120 (docs/engineering/ui-ux-sprint-2/08-hud-improvements.md Teil B).
M.OFF_GAP=8
M.weather={x=-214,y=-142,road_dy=-24,text_size=18,text_dx=24,text_w=188}
function M.weather_bounds()
    local w=M.weather
    return {w.x-14,w.y+w.road_dy-w.text_size/2-3,w.x+w.text_dx+w.text_w+2,w.y+14}
end
-- The safe margins of the corner clusters are the `hud` tier of common/frame.lua (52 left/right, 38 top/bottom canvas units): one source for every screen.
M.SAFE_X,M.SAFE_Y=frame.MARGIN.hud.l,frame.MARGIN.hud.t
M.GROUPS={"TL","TR","BL","BR","TC","BC","MM","GL","GR","C"}   -- creation order is draw order; C stays on top
-- Clusters that may share space because they are never visible together: the arrow only shows while racing
-- and never with the finish card; during the 0.8 s GO window it sits below the GO text. The tyre choice is shown on the grid only, in the two bottom
-- corners (GL: the conditions, GR: the compounds), where the Groove meter (BL) and the speed numeral (BR) have nothing to say, so the HUD hides those two
-- while it is up. It used to be one band across the middle (GP) that hid the player's own kart (UI sprint 2, package 07).
-- The mini-map (MM) stands at the right edge, vertical middle. On the grid the tyre choice (GR) reaches up past its lower edge: the map then stands higher (`map_grid_dy`), or is hidden where it does not
-- fit under the time block, so the two never overlap; the static extents may overlap, hence the pair.
M.exclusive={{"BC","C"},{"GL","BL"},{"GR","BR"},{"MM","GR"}}
-- Space each cluster may occupy, relative to its anchor: {x0,y0,x1,y1}. Tests keep these disjoint and on screen.
M.extent={
    TL={0,-190,235,0},        -- position, lap, rivals (two rows of 22 unit values)
    TR={M.TIMES.reach,-182,0,0},   -- time / lap / best (the label column may slide left to TIMES.reach when the minutes have two digits)
    BL={0,0,280,164},         -- Groove meter, drift, riff
    BR={-280,0,0,168},        -- speed, the rubber line and the pit assistant (a kicker row and two lines above the numerals; the first up to PIT_LINE_W wide, band 280)
    TC={-220,-150,220,0},     -- callout lanes and the start card
    BC={-200,258,200,404},    -- guidance arrow (at the kart's head) and the one route line a row above it (S5-21: 22 units; S5-24, O-102: 400 wide, the longest line "MAINTENANCE TUNNEL  /  HOLD THE LINE" was cut at 340)
    MM={-146,-62,0,62},       -- the mini-map: right edge, vertical middle, between the time block and the speed numerals (left edge and 172 x 160 until UI sprint 2, package 09)
    GL={0,0,280,164},         -- the tyre choice before the start, left: sky and road now, the forecast of the three stretches; exclusive with BL
    GR={-280,0,0,290},        -- the tyre choice, right: the compounds on offer (up to three rows of 56, a title, a hint and the START RACE row while the grid waits); exclusive with BR
    C={-210,-160,210,170},    -- countdown, prompts, finish card (place, trophy, crowd line, time, record chips)
}
-- The HUD SCALE preference (50..200 %, default 100) as a factor; racing.hud_scale (development) overrides it without touching the profile.
function M.hud_scale()
    local scale=require("game.core.preferences.runtime").get("accessibility.hud_scale")/100
    local dev=tonumber(require("game.core.build_info").dev_config("racing.hud_scale",""))
    if dev and dev>=50 and dev<=200 then scale=dev/100 end
    return scale
end
function M.edges(f)
    local m=frame.MARGIN.hud
    return {l=f.x0+m.l,r=f.x1-m.r,t=f.y1-m.t,b=f.y0+m.b,cx=640,cy=360}
end
function M.anchors(f,scale)
    local e=M.edges(f)
    local grow=math.max(0,(scale or 1)-1)/.2
    return {TL={e.l,e.t},TR={e.r,e.t},BL={e.l,e.b},BR={e.r,e.b},TC={e.cx,e.t+24*grow},BC={e.cx,e.b},GL={e.l,e.b},GR={e.r,e.b},MM={e.r,e.cy-8},C={e.cx,e.cy-40*grow}}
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
-- How far the mini-map moves up while the tyre choice is on the grid so that it stands above the panel (GR extent, widest state: three compounds and the START RACE row), or nil when it would then run
-- into the time block (TR): the map is hidden until GO. UI sprint 2, package 09: without this the map was hidden on the whole grid; it fits at HUD SCALE 90 and 100 %, not at 110 and 120 %.
M.MAP_GAP=8
function M.map_grid_dy(f,scale)
    local a=M.anchors(f,scale)
    local e=M.edges(f)
    local gr_top=e.b+M.extent.GR[4]*scale
    local bottom=a.MM[2]+M.extent.MM[2]*scale
    local dy=math.max(0,gr_top+M.MAP_GAP-bottom)
    local top=a.MM[2]+M.extent.MM[4]*scale+dy
    if top+M.MAP_GAP>e.t+M.extent.TR[2]*scale then return nil end
    return dy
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
M.scrim_box={TL={0,-186,220,0},TR={-230,-180,0,0},BL={0,0,276,160},BR={-190,0,0,112}}
-- Scrim layer for a corner cluster: centre offset from the anchor plus size, padded by `pad` canvas units.
function M.scrim(name,pad,v)
    local b=M.scrim_box[name]
    pad=pad or 14
    local x0,y0,y1=b[1],b[2],b[4]
    if v and name=="BR" and v.pit and (v.pit.advice or (v.pit.sub or "")~="" or (v.pit.kicker or "")~="" or (v.pit.hint or "")~="") then      -- the assistant's lines get their own backing
        x0=M.PIT_BAND.x0;y1=((v.pit.kicker or "")~="" or (v.pit.hint or "")~="") and M.PIT_BAND.y1_kick-6 or 142
    end
    if v and name=="TR" then y0=v.weather.show and (v.weather.road~="" and b[2] or -156) or -114;if v.times and #v.times.time.whole>4 then x0=M.TIMES.reach+4 end end
    if v and name=="BL" then y1=v.feed.text~="" and b[4] or v.drift.label~="" and 124 or 96 end
    return (x0+b[3])/2,(y0+y1)/2,b[3]-x0+pad*2,y1-y0+pad*2
end
return M
