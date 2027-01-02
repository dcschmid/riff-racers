-- Hero block of the RESULTS page: waveform, the finishing position, its trophy, the NEW BEST / TROPHY UPGRADED chips and the
-- stored best finish. build() creates nodes once; update() derives every value from the reveal clock e.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local icons=require "game.ui.common.icons"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local L=require "game.ui.results.layout"
local M={}
local BARS,STEP,SIZE=36,16,150
local function tone(tier) local c=icons.colors[tier];return c and {c[1],c[2],c[3],1} or view.accent end
function M.build(self,m)
    local a,P=self.accent,{accent=self.accent,wave_accent=self.ui_theme.accent,tone=tone(m.trophy and m.trophy.tier)}
    P.calm=require("game.ui.common.calm")()        -- either option: the waveform stops beating (it moves and lights)
    P.flashes=require("game.ui.common.calm").flashes()      -- REDUCED STAGE FLASHES: the trophy shine holds a steady level
    -- Waveform behind the position: static at rest, rising on entry and reacting to each reward.
    P.bars={}
    for i=1,BARS do
        local base=14+92*math.abs(math.sin(i*.43))*(.55+.45*math.sin(i*.11+.7))
        P.bars[i]={base=base,node=view.box(self,L.left+8+(i-1)*STEP,L.hero_y,7,base,{P.wave_accent[1],P.wave_accent[2],P.wave_accent[3],.13})}
    end
    P.pos=view.text(self,L.left,L.hero_y,m.ordinal,SIZE,view.white)
    P.pos_w,P.pos_scale=view.text_width(P.pos),gui.get_scale(P.pos)
    P.line=view.box(self,L.left,L.hero_y-62,P.pos_w,4,P.tone);gui.set_pivot(P.line,gui.PIVOT_W)
    P.kicker=view.text(self,L.left,L.kicker_y,m.kicker,26,a);L.fit(P.kicker,600)
    if m.trophy then
        local cx,cy=L.left+P.pos_w+88,L.hero_y
        P.glow=glow.node(self,"glow",cx,cy,330,280,{P.tone[1],P.tone[2],P.tone[3],0},true)
        P.tg=L.pivot(self,cx,cy);self.into=P.tg
        P.shine=icons.trophy(self,640,360,136,m.trophy.tier,m.trophy.track).shine
        self.into=nil
        -- Under the icon, centred: a label to its right would run into the standings column for wide positions (2ND, 3RD).
        P.label=view.text(self,cx,cy-88,m.trophy.label,22,P.tone,true)
    end
    -- Chips: only real changes. The stored best stays visible whatever the chips say ("BEST FINISH 2ND — SILVER").
    P.bg=view.group(self);self.into=P.bg
    local x=L.left
    for _,b in ipairs(m.badges) do
        local c=b.kind=="upgraded" and P.tone or a
        local chip=widgets.chip(self,x,L.badge_y,b.text,{c[1],c[2],c[3],1});x=x+chip.w+12
    end
    if m.best then
        local bt=m.best.tier and icons.colors[m.best.tier]
        view.text(self,L.left,L.best_y+14,m.best.label,18,view.muted)
        view.text(self,L.left,L.best_y-14,m.best.value,26,bt and {bt[1],bt[2],bt[3],1} or view.white)
    end
    self.into=nil
    return P
end
-- Brightest of the stage envelopes: drives the waveform reaction.
local function burst(e,tl)
    local v=0
    for _,name in ipairs({"position","trophy","badges","banner"}) do
        if tl[name] then v=math.max(v,L.env(e,tl[name][1],.8)) end
    end
    return v
end
function M.update(P,e,tl)
    local a,b=P.accent,burst(e,tl)
    for i,bar in ipairs(P.bars) do
        local rise=motion.seg(e,tl.position[1]+.012*i,tl.position[1]+.012*i+.3,motion.outcubic)
        local wob=1+.55*b*(P.calm and .5 or .5+.5*math.sin(e*17+i*1.37))
        gui.set_size(bar.node,vmath.vector3(7,math.max(2,bar.base*rise*wob),0))
        L.alpha(bar.node,P.wave_accent,.1+.2*b*rise)
    end
    -- The finish card already slammed the place in; here it only settles (a soft 112% to 100%, no overshoot, no shake).
    local k=L.stage(e,tl.position,motion.outcubic)
    local s=1.12-.12*k
    gui.set_scale(P.pos,vmath.vector3(P.pos_scale.x*s,P.pos_scale.y*s,1))
    L.alpha(P.pos,view.white,motion.seg(e,tl.position[1],tl.position[1]+.22))
    gui.set_size(P.line,vmath.vector3(P.pos_w*motion.seg(e,tl.position[1]+.1,tl.position[1]+.5,motion.outexpo),4,0))
    L.alpha(P.kicker,a,motion.seg(e,tl.position[1]+.25,tl.position[1]+.5))
    if P.tg then
        local g=motion.seg(e,tl.trophy[1],tl.trophy[1]+.2)
        local env=L.env(e,tl.trophy[1],.9)
        local sc=.45+.55*L.stage(e,tl.trophy,motion.outback)
        gui.set_scale(P.tg,vmath.vector3(sc,sc,1));gui.set_color(P.tg,vmath.vector4(1,1,1,g))
        -- Glow and shine peak during the reveal and settle to a steady, low value.
        L.alpha(P.glow,P.tone,g*(.14+.36*env))
        gui.set_color(P.shine,vmath.vector4(1,1,1,.04+.34*env*(P.flashes and .5 or .5+.5*math.sin(e*14))))
        L.alpha(P.label,P.tone,g)
    end
    local f=L.stage(e,tl.badges or tl.stats,motion.outcubic)
    gui.set_position(P.bg,vmath.vector3(motion.travel((1-f)*-26),0,0));gui.set_color(P.bg,vmath.vector4(1,1,1,f))
end
return M
