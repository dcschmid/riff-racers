-- One local co-op player card. build() creates the nodes of the card's CURRENT status inside its own group, centred on
-- the card so a scale reaction pivots on it (every status change rebuilds the view anyway); update() derives all motion
-- from view time and the time the status changed, so a rebuild leaves no timer behind. Coordinates inside build are
-- card-local: (0,0) is the card centre, y up.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local controls=require "game.ui.common.controls"
local widgets=require "game.ui.common.widgets"
local identity=require "game.ui.coop.identity"
local M={WARN={1,.38,.3,1}}
local INK,SLATE={.035,.045,.09,1},{.38,.45,.62,1}
local PANEL={empty={.055,.07,.12,.9},joined={.085,.115,.19,.97},ready={.07,.14,.2,.98},lost={.14,.07,.07,.97}}
local function box(self,x,y,w,h,c) return view.box(self,640+x,360+y,w,h,c) end
local function text(self,x,y,s,size,c,center) return view.text(self,640+x,360+y,s,size,c,center) end
local function alpha(c,a) return {c[1],c[2],c[3],a} end
local function sub(self,parent,x,y)
    local g=view.group(self);gui.set_parent(g,parent,false);gui.set_position(g,vmath.vector3(x,y,0));return g
end
local function device_block(self,m,x,tone)
    local pc=tone
    if m.status=="empty" then
        local gx=x+16
        if m.accepts.keyboard then icons.keyboard(self,640+gx,360+62,30,alpha(SLATE,.5));gx=gx+44 end
        icons.gamepad(self,640+gx,360+62,30,alpha(SLATE,.5))
        text(self,x,28,m.accepts.keyboard and "KEYBOARD OR CONTROLLER" or "CONTROLLER",16,view.muted)
        return
    end
    local dim=m.status=="lost"
    local c=dim and alpha(SLATE,.7) or pc
    if m.kind=="keyboard" then icons.keyboard(self,640+x+18,360+62,30,c) else icons.gamepad(self,640+x+18,360+62,30,c) end
    local label=text(self,x+46,62,m.label or "",24,dim and view.muted or view.white);controls.fit(label,170)
    if m.name and not dim then controls.fit(text(self,x,34,m.name,16,view.muted),216) end
end
-- m: lobby model card; rect: {cx,cy,w,h}; ctx: {parent,racer,appearance,is_next}
function M.build(self,m,rect,ctx)
    local w,h,status=rect.w,rect.h,m.status
    local pc=identity.color(m.number)
    local warn=status=="lost"
    local tone=status=="empty" and identity.dim(m.number,.55) or pc
    local g=view.group(self);gui.set_parent(g,ctx.parent,false);gui.set_position(g,vmath.vector3(rect.cx-640,rect.cy-360,0))
    self.into=g
    glow.ensure()
    local card={group=g,status=status,number=m.number,color=warn and M.WARN or pc,w=w,h=h,is_next=ctx.is_next}
    card.glow=glow.node(self,"glow",640,360,w*1.35,h*1.7,alpha(card.color,0),true)
    card.ring=box(self,0,0,w+6,h+6,alpha(card.color,0))
    card.frame=box(self,0,0,w+6,h+6,alpha(card.color,.3))
    box(self,0,0,w,h,PANEL[status])
    box(self,-w/2+3,0,6,h,alpha(card.color,status=="empty" and .45 or 1))
    text(self,-w/2+30,h/2-38,"PLAYER "..m.number,38,tone)
    if m.word then
        local word=controls.text_right(self,640+w/2-26,360+h/2-36,m.word,20,view.muted)
        card.word=word
    end
    -- Kart silhouette in the player's colour; the Garage paint (shared by both karts) tints the body.
    local kx,ky,ks=-w/2+150,22,230
    local paint=ctx.appearance and ctx.appearance.paint.color
    glow.node(self,"glow",640+kx,360+ky-ks*.2,ks*.95,ks*.3,alpha(pc,status=="empty" and .06 or .2),true)
    local fade=status=="empty" and .3 or 1
    icons.kart(self,640+kx,360+ky,ks,paint and alpha(paint,fade) or alpha(SLATE,fade),alpha(card.color,fade))
    local x=-w/2+300
    device_block(self,m,x,pc)
    if status=="joined" or status=="ready" then
        if ctx.racer then
            text(self,x,4,ctx.racer.driver,22,view.white);text(self,x,-18,ctx.racer.kart,16,view.muted)
        end
        if ctx.appearance then
            for row,key in ipairs({"paint","trail"}) do
                local item=ctx.appearance[key];local y=-46-(row-1)*20
                box(self,x+6,y,12,12,item.color and alpha(item.color,1) or alpha(SLATE,.8))
                controls.fit(text(self,x+20,y,key:upper().."  "..item.name,15,view.muted),196)
            end
        end
    elseif status=="lost" then
        for i,line in ipairs(widgets.wrap(m.help,27)) do text(self,x,30-(i-1)*21,line,16,view.muted) end
    end
    -- Prompt strip: the one state line of the card. READY is a filled, locked-in bar with a check mark.
    local sy=-h/2+34
    local fill=status=="ready" and pc or warn and {.3,.1,.08,1} or {.04,.055,.1,.95}
    box(self,0,sy,w-24,46,fill)
    if status=="ready" then
        card.check=sub(self,g,-62,sy);self.into=card.check;icons.check(self,640,360,30,INK);self.into=g
        gui.set_outline(text(self,18,sy,m.prompt,34,INK,true),vmath.vector4(0,0,0,0))   -- dark text on a bright bar needs no outline
    else
        card.prompt=text(self,0,sy,m.prompt,24,warn and M.WARN or status=="joined" and view.white or view.muted,true)
    end
    self.into=nil
    return card
end
-- led.at: view time of the last status change (very negative when nothing changed since the screen opened).
function M.update(card,T,led)
    local age,s=T-led.at,card.status
    local flash=age<1 and math.exp(-age*5) or 0
    local fa,ga
    if s=="empty" then fa=.16+.1*motion.pulse(T,.4,card.number);ga=card.is_next and .05+.05*motion.pulse(T,.8) or 0
    elseif s=="joined" then fa=.55+.1*motion.pulse(T,.9);ga=.1+.45*flash
    elseif s=="ready" then fa=.85+.15*motion.pulse(T,.55);ga=.2+.05*motion.pulse(T,.55)+.4*flash
    else fa=.4+.6*motion.pulse(T,1.4);ga=.12 end
    local c=card.color
    gui.set_color(card.frame,vmath.vector4(c[1],c[2],c[3],fa));gui.set_color(card.glow,vmath.vector4(c[1],c[2],c[3],ga))
    local bump=age<.34 and math.sin(math.pi*age/.34) or 0
    local scale=1+(s=="ready" and .05 or s=="joined" and .03 or 0)*bump
    gui.set_scale(card.group,vmath.vector3(scale,scale,1))
    local g=motion.seg(age,0,.55,motion.outcubic)
    local ring=s=="ready" and age<.6 and .6*(1-g) or 0
    gui.set_size(card.ring,vmath.vector3(card.w+6+g*54,card.h+6+g*38,0));gui.set_color(card.ring,vmath.vector4(c[1],c[2],c[3],ring))
    if card.check then local k=motion.seg(age,.05,.4,motion.outback);gui.set_scale(card.check,vmath.vector3(k,k,1)) end
    if card.prompt and s=="empty" and card.is_next then
        gui.set_color(card.prompt,vmath.vector4(.7+.25*motion.pulse(T,.8),.74+.22*motion.pulse(T,.8),.85+.1*motion.pulse(T,.8),1))
    end
end
return M
