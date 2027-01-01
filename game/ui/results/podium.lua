-- PODIUM page: first of the four solo result pages. Three plinths (winner centre, 2nd left, 3rd right) with the real top
-- three of the finalized field, a spotlight on the winner, and one honest line about the player's own race.
-- Pure GUI: every value is derived from the page clock e (no timers, no tweens); the same model fields feed
-- tests/results_model.lua. Portraits come from the shared identity-art atlas; a driver without an own approved model
-- gets the same neutral treatment as everywhere else (monogram + "3D MODEL PENDING"), never another character's face.
local view=require "game.ui.common.view"
local icons=require "game.ui.common.icons"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local L=require "game.ui.results.layout"
local M={}
local BASE,HEIGHT,COLUMN={y=222},{190,150,118},{640,372,908}
local DELAY={[3]=0,[2]=.14,[1]=.30}                     -- the third place rises first, the winner last
local SIZE,PLINTH_W=136,250
local TIER={"gold","silver","bronze"}
local FACE={{.25,.2,.1,1},{.17,.2,.27,1},{.24,.15,.1,1}}
local CONFETTI=24
local function tone(place) local c=icons.colors[TIER[place]];return {c[1],c[2],c[3],1} end
local function initials(name)
    local out=""
    for word in (name or ""):gmatch("%S+") do out=out..word:sub(1,1) end
    return out:sub(1,2)
end
-- Portrait tile centred on x,y: the atlas head for drivers with an own approved model, else a neutral monogram card.
local function portrait(self,x,y,slot,c)
    view.box(self,x,y,SIZE+10,SIZE+10,{c[1],c[2],c[3],.95})
    local catalog=require "game.ui.presentation.catalog"
    if catalog[slot.driver_id] then
        return require("game.ui.championship.presentation").art(self,x,y,SIZE,SIZE,slot.driver_id.."_head")
    end
    local tile=view.box(self,x,y,SIZE,SIZE,{.06,.09,.16,1})
    local mark=view.text(self,x,y+12,initials(slot.name),64,{c[1],c[2],c[3],.9},true)
    local note=view.text(self,x,y-48,"3D MODEL PENDING",18,view.muted,true)
    require("game.ui.common.controls").fit(note,SIZE-12)
    return tile,mark,note
end
function M.build(self,m)
    glow.ensure()
    local P={cols={},accent=self.accent,celebrate=m.position<=3}
    -- Confetti is built first so it falls behind every label; only for a podium finish of the player, and never when calm.
    P.confetti={}
    if P.celebrate then
        for i=1,CONFETTI do
            local c=({tone(1),tone(2),self.accent,{1,.3,.55,1}})[i%4+1]
            P.confetti[i]={node=view.box(self,0,0,5,10,{c[1],c[2],c[3],.85}),x=70+(i*97)%1140,phase=i*53}
            gui.set_enabled(P.confetti[i].node,false)
        end
    end
    for place=1,3 do
        local slot,cx,h=m.podium[place],COLUMN[place],HEIGHT[place]
        local c,top=tone(place),BASE.y+h
        local col={place=place,h=h,delay=DELAY[place],filled=slot.filled}
        -- Plinth: face, bright top edge, big place numeral and the time/gap. Rises as one group.
        col.plinth=view.group(self);self.into=col.plinth
        view.box(self,cx,BASE.y+h/2,PLINTH_W,h,FACE[place])
        view.box(self,cx,top-3,PLINTH_W,6,c)
        view.text(self,cx,top-34,tostring(place),56,c,true)
        if slot.filled then
            view.text(self,cx,top-70,slot.time,22,view.white,true)
            if slot.gap then view.text(self,cx,top-98,slot.gap,18,view.muted,true) end
        else
            view.text(self,cx,top-72,"NO FINISH",18,view.muted,true)
        end
        self.into=nil
        if slot.filled then
            -- Cast: spotlight, portrait, kart and name above the plinth; fades and lifts in after the plinth.
            col.cast=view.group(self);self.into=col.cast
            col.light=glow.node(self,"glow",cx,top+100,PLINTH_W*(place==1 and 1.8 or 1.2),330,{c[1],c[2],c[3],0},true)
            portrait(self,cx,top+82,slot,c)
            local kart=view.text(self,cx,top+172,slot.kart,18,view.muted,true);L.fit(kart,PLINTH_W-10)
            local name=view.text(self,cx,top+202,slot.name..(slot.player and "  /  YOU" or ""),place==1 and 28 or 24,slot.player and self.accent or view.white,true)
            L.fit(name,PLINTH_W+20)
            if place==1 then
                col.trophy_at=top+202+42
                col.trophy=L.pivot(self,cx,col.trophy_at);self.into=col.trophy
                col.shine=icons.trophy(self,640,360,76,"gold",m.track_id).shine
            end
            self.into=nil
        end
        P.cols[place]=col
    end
    -- The floor line the plinths stand on, and the note under them: crowd mood and the player's own result.
    P.floor=view.box(self,640,BASE.y-2,1180,3,{self.accent[1],self.accent[2],self.accent[3],.4})
    P.note=view.group(self);self.into=P.note
    local ct=m.crowd_tier and icons.colors[m.crowd_tier]
    view.text(self,640,190,m.crowd,26,ct and {ct[1],ct[2],ct[3],1} or view.white,true)
    -- The player's own result sits in a framed strip so a loss is never lost in muted text. The strip is sized from the
    -- real font metrics first and the text is added after it, so it draws on top.
    if m.you_line~="" then
    local width=math.min(1060,resource.get_text_metrics(gui.get_font_resource(hash("label")),m.you_line).width*20/22)+56
    local a=self.accent
    view.box(self,640,152,width+6,38,{a[1],a[2],a[3],.9})
    view.box(self,640,152,width,32,{.05,.08,.15,1})
    L.fit(view.text(self,640,152,m.you_line,20,view.white,true),width-24)
    end
    self.into=nil
    P.calm=require("game.ui.common.calm")()
    return P
end
function M.update(P,m,e,tl)
    local rise0,rise1=tl.rise[1],tl.rise[2]
    for place,col in ipairs(P.cols) do
        local t0=rise0+col.delay
        local k=motion.seg(e,t0,t0+(rise1-rise0)-.3,motion.outcubic)
        local lift=motion.travel(-(1-k)*col.h)
        gui.set_position(col.plinth,vmath.vector3(0,lift,0));gui.set_color(col.plinth,vmath.vector4(1,1,1,math.min(1,k*2)))
        if col.cast then
            local s=motion.seg(e,t0+(tl.cast[1]-rise0),t0+(tl.cast[2]-rise0),motion.outcubic)
            gui.set_position(col.cast,vmath.vector3(0,motion.travel((1-s)*-30),0));gui.set_color(col.cast,vmath.vector4(1,1,1,s))
            -- Spotlights breathe slowly once seated; the winner's is the brightest.
            local c=({{1,.79,.38},{.8,.86,.95},{.84,.52,.29}})[place]
            local w=place==1 and motion.seg(e,tl.winner[1],tl.winner[2],motion.outcubic) or 0
            local breathe=P.calm and 0 or .04*math.sin(e*2.2+place)
            L.alpha(col.light,c,s*(.07+.05*(place==1 and 1 or 0))+w*.20*(place==1 and 1 or 0)+breathe*s)
            if col.trophy then
                local g=motion.seg(e,tl.winner[1],tl.winner[2],motion.outback)
                gui.set_scale(col.trophy,vmath.vector3(.4+.6*g,.4+.6*g,1));gui.set_color(col.trophy,vmath.vector4(1,1,1,math.min(1,g*1.5)))
                if col.shine then gui.set_color(col.shine,vmath.vector4(1,1,1,.05+(P.calm and 0 or .14*(.5+.5*math.sin(e*8))))) end
            end
        end
    end
    local n=motion.seg(e,tl.note[1],tl.note[2],motion.outcubic)
    gui.set_color(P.note,vmath.vector4(1,1,1,n))
    L.alpha(P.floor,P.accent,.4*motion.seg(e,rise0,rise0+.4))
    if #P.confetti>0 and not P.calm then
        local t=e-tl.winner[1]
        for i,p in ipairs(P.confetti) do
            local on=t>=0
            gui.set_enabled(p.node,on)
            if on then
                local y=700-((t*95+p.phase)%520)
                gui.set_position(p.node,vmath.vector3(p.x-640+math.sin(t*1.7+p.phase)*16,y-360,0))
                gui.set_rotation(p.node,vmath.vector3(0,0,t*80+p.phase))
            end
        end
    end
end
return M
