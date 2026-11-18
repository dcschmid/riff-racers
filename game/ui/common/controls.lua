-- Composites for the race-setup screens (Difficulty, Driving Assists): sliding toggle, stat tile, context block and
-- a soft focus cursor. Like widgets.lua they own no input or state; all coordinates are canvas units and every
-- animated value is eased by the caller's update (dt) or derived from view.time.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local M={}
local function vec(x,y) return vmath.vector3(x-640,y-360,0) end
local function mix(a,b,k) return vmath.vector4(a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k,a[3]+(b[3]-a[3])*k,(a[4] or 1)+((b[4] or 1)-(a[4] or 1))*k) end
M.OFF={track={.15,.18,.27,1},label={.62,.67,.8,1},ink={.035,.045,.09,1},knob={.58,.63,.76,1},knob_on={.95,.96,1,1}}

-- Right-aligned text: x is the right edge.
function M.text_right(self,x,y,text,size,c)
    local node=view.text(self,x,y,text,size,c);gui.set_pivot(node,gui.PIVOT_E);return node
end
-- Shrinks a text node so its string is at most maxw canvas units wide, but never below core.type.min canvas
-- units of text height. If it still does not fit, the string is cut and ends in "..." (ASCII; always in the font).
local MIN_TEXT=require("game.ui.common.tokens").type.min
local EPS=1+1e-6      -- a string shrunk to exactly maxw measures maxw*(1+rounding): it fits (UI sprint 2, package 03: "REDUCED BRIGHT EFFECTS" lost its last letters to this)
function M.fit(node,maxw)
    local s=gui.get_scale(node)
    local w=view.text_width(node,s.x)
    if w<=maxw*EPS then return end
    local base=gui.get_font(node)==hash("display") and 56 or 22
    local floor=MIN_TEXT/base
    local k=math.max(maxw/w,floor/s.x)
    if k<1 then s=vmath.vector3(s.x*k,s.y*k,1);gui.set_scale(node,s) end
    w=view.text_width(node,s.x)
    if w<=maxw*EPS then return end
    local text=gui.get_text(node)
    while #text>1 and w>maxw do
        text=text:gsub("[%z\1-\127\194-\244][\128-\191]*$","");gui.set_text(node,text.."...");w=view.text_width(node,s.x)
    end
end
-- Ambience for screens that call it from update: the waveform bars recorded by view.background (self.eq) shimmer
-- and an occasional pulse sweeps across them. A pure function of T, so nothing is left running after a rebuild.
-- self.eq_kick (a view time) starts one stronger sweep on demand, e.g. when the co-op lobby turns BAND READY.
function M.eq_update(self,T)
    if not self.eq then return end
    if require("game.ui.common.calm")() then        -- REDUCED STAGE FLASHES / MOTION: the backdrop bars stand still
        for _,bar in ipairs(self.eq) do gui.set_size(bar.node,vmath.vector3(3,bar.h,0)) end
        return
    end
    local period=4.4
    local phase=(T%period)/period
    local wave=phase<.55 and phase/.55*1.5-.25 or nil
    local kick=self.eq_kick and T-self.eq_kick
    local amp=22
    if kick and kick>=0 and kick<.8 then wave=kick/.8*1.5-.25;amp=36 end
    local n=#self.eq
    for i,bar in ipairs(self.eq) do
        local h=bar.h*(.78+.22*math.sin(T*1.7+i*.8)^2)
        if wave then h=h+amp*math.exp(-(((i-1)/(n-1)-wave)*6)^2) end
        gui.set_size(bar.node,vmath.vector3(3,h,0))
    end
end

-- Pill toggle: the knob slides and the track fills with the accent. State shows as colour, the ON/OFF word and the
-- knob side together, so it never depends on colour alone. `on_color` defaults to the screen accent.
function M.toggle(self,cx,cy,w,h,on,opts)
    opts=opts or {}
    local t={cx=cx,cy=cy,w=w,h=h,k=on and 1 or 0,on=on and true or false,on_color=opts.on_color or self.accent,
        round=opts.round,tau=opts.tau or .06,label_on=opts.label_on,label_off=opts.label_off,knob_on=opts.knob_on or M.OFF.knob_on}
    if opts.round then
        glow.ensure()
        t.halo=glow.node(self,"glow",cx,cy,w+36,h+32,{t.on_color[1],t.on_color[2],t.on_color[3],.12},true)
        t.ends={glow.node(self,"disc",cx-(w-h)/2,cy,h,h,M.OFF.track),glow.node(self,"disc",cx+(w-h)/2,cy,h,h,M.OFF.track)}
    end
    t.track=view.box(self,cx,cy,opts.round and w-h+2 or w,h,M.OFF.track)
    t.knob=opts.round and glow.node(self,"disc",cx,cy,h-8,h-8,{.95,.96,1,1}) or view.box(self,cx,cy,h-8,h-8,{.95,.96,1,1})
    t.label=view.text(self,cx,cy,"OFF",opts.size or 20,view.white,true)
    gui.set_outline(t.label,vmath.vector4(0,0,0,0))
    if opts.round then gui.set_font(t.label,"display");gui.set_scale(t.label,vmath.vector3((opts.size or 20)/56,(opts.size or 20)/56,1)) end
    M.toggle_set(t,t.on)
    return t
end
-- dt=nil snaps to the state; otherwise k eases toward it (call every frame).
function M.toggle_set(t,on,dt)
    t.on=on and true or false
    local target=t.on and 1 or 0
    t.k=dt and motion.damp(t.k,target,dt,t.tau) or target
    local k=t.k
    gui.set_color(t.track,mix(M.OFF.track,{t.on_color[1],t.on_color[2],t.on_color[3],.95},k))
    if t.ends then
        for _,n in ipairs(t.ends) do gui.set_color(n,gui.get_color(t.track)) end
        gui.set_color(t.halo,vmath.vector4(t.on_color[1],t.on_color[2],t.on_color[3],.08+.10*k))
    end
    gui.set_position(t.knob,vec(t.cx+(k-.5)*(t.w-t.h),t.cy))
    gui.set_color(t.knob,mix(M.OFF.knob,t.knob_on,k))
    gui.set_text(t.label,t.on and "ON" or "OFF")
    gui.set_position(t.label,vec(t.cx+(1-2*k)*t.h/2,t.cy))
    gui.set_color(t.label,t.label_on and mix(t.label_off or view.white,t.label_on,k) or t.round and mix(view.white,view.white,k) or mix(M.OFF.label,M.OFF.ink,k))
end
function M.toggle_hit(t,x,y)
    if gui.pick_node(t.track,x,y) or gui.pick_node(t.knob,x,y) then return true end
    for _,n in ipairs(t.ends or {}) do if gui.pick_node(n,x,y) then return true end end
    return false
end

-- Stat tile: big value, small caption and a thin proportional bar. (x,y) is the tile centre.
function M.stat_tile(self,x,y,w,h,opts)
    opts=opts or {}
    local left=x-w/2+16
    local tile={x=x,y=y,w=w,h=h,size=opts.size or 40,bar_w=w-32}
    tile.panel=view.box(self,x,y,w,h,require("game.ui.common.tokens").fill.card)
    tile.value=view.text(self,left,y+h/2-38,"",tile.size,opts.color or view.white)
    tile.caption=view.text(self,left,y+h/2-70,"",18,view.muted)
    tile.back=view.box(self,x,y-h/2+14,tile.bar_w,5,{.12,.16,.26,1})
    tile.fill=view.box(self,left,y-h/2+14,1,5,opts.bar or self.accent);gui.set_pivot(tile.fill,gui.PIVOT_W)
    return tile
end
-- Sets the texts; a long word or caption is shrunk to fit the tile instead of spilling out of it.
function M.stat_set(tile,value,caption)
    gui.set_text(tile.value,value)
    local base=tile.size>30 and tile.size/56 or tile.size/22
    gui.set_scale(tile.value,vmath.vector3(base,base,1));M.fit(tile.value,tile.bar_w)
    gui.set_text(tile.caption,caption)
    gui.set_scale(tile.caption,vmath.vector3(18/22,18/22,1));M.fit(tile.caption,tile.bar_w)
end
-- frac 0..1 sets the thin bar; k (0..1) eases it in after a change.
function M.stat_bar(tile,frac,k)
    gui.set_size(tile.fill,vmath.vector3(math.max(1,tile.bar_w*frac*(k or 1)),5,0))
end

-- Right-aligned context lines (title row, right edge): a bright first line and muted second line.
function M.context(self,right,top,lines)
    local block={}
    block[1]=M.text_right(self,right,top,lines[1] or "",24,view.white)
    block[2]=M.text_right(self,right,top-26,lines[2] or "",18,view.muted)
    for _,node in ipairs(block) do M.fit(node,520) end
    return block
end

-- Soft additive halo that glides to whichever button has focus (smooth focus transition) and breathes gently.
-- Created before the content groups so it sits behind the cards; `a` is the accent colour.
function M.cursor(self,a)
    glow.ensure()
    return {node=glow.node(self,"glow",640,360,10,10,{a[1],a[2],a[3],0},true),a=a,x=0,y=0,w=10,h=10,ready=false}
end
function M.cursor_update(c,b,dt,T,alpha)
    if not b then gui.set_color(c.node,vmath.vector4(0,0,0,0));return end
    local tx,ty,tw,th=b.bx+b.bw/2,b.by,b.bw+90,b.bh+70
    if c.ready and not motion.reduced then       -- REDUCED MOTION: the halo jumps to the focused button instead of gliding
        c.x,c.y=motion.damp(c.x,tx,dt,.05),motion.damp(c.y,ty,dt,.05)
        c.w,c.h=motion.damp(c.w,tw,dt,.05),motion.damp(c.h,th,dt,.05)
    else c.x,c.y,c.w,c.h,c.ready=tx,ty,tw,th,true end
    gui.set_position(c.node,vec(c.x,c.y));gui.set_size(c.node,vmath.vector3(c.w,c.h,0))
    local pulse=.16+.07*(require("game.ui.common.calm").flashes() and .5 or motion.pulse(T,.6))      -- REDUCED STAGE FLASHES: the halo does not breathe
    gui.set_color(c.node,vmath.vector4(c.a[1],c.a[2],c.a[3],pulse*(alpha or 1)))
end
return M
