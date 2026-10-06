-- PERFORMANCE & REWARDS page. Left: the score card (the Race Difficulty that was raced, the score rows, the total and the
-- performance rating, each its own labelled value). Right: only the sections that apply, stacked top down: Fans earned,
-- completed challenges, new rewards ("NEW BADGE / RISING FAN / Available in Garage") and the one-time progression banner
-- (NEW TRACK UNLOCKED, WORLD COMPLETE, PERFECT SET). build() creates nodes once; update() derives everything from the clock e.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local L=require "game.ui.results.layout"
local model=require "game.ui.results.model"
local banner=require "game.ui.results.banner"
local M={}
local gold={1,.79,.38,1}
local ROW=33
local H={fans=90,rewards=118,banner=120}
local function challenges_height(n) return 50+28*n end
local function rgba(c,fallback) c=c or fallback;return {c[1],c[2],c[3],1} end
-- A small picture per reward kind so the category reads before the name does.
local function reward_icon(self,reward,x,y)
    local c=rgba(reward.color,gold)
    if reward.kind=="badge" then icons.badge(self,x,y,52,c)
    elseif reward.kind=="kart_color" then view.box(self,x,y,52,52,{1,1,1,.9});view.box(self,x,y,46,46,c)
    elseif reward.kind=="cosmetic_trail" then
        for i=1,3 do view.box(self,x-4+(i-1)*4,y+14-(i-1)*14,48-(i-1)*10,7,{c[1],c[2],c[3],1-(i-1)*.25}) end
    else view.box(self,x,y,58,32,gold);view.box(self,x,y,52,26,{.06,.07,.12,1});view.box(self,x,y,34,5,gold) end
end
local function score_card(self,P,m)
    local A,perf=L.perf,m.perf
    local top,left,right=A.y+A.h/2,A.x+18,A.x+A.w-18
    P.left=view.group(self);self.into=P.left
    widgets.panel(self,A.x,A.y,A.w,A.h)
    view.text(self,left,top-24,"PERFORMANCE",16,self.accent)
    view.text(self,left,top-58,"DIFFICULTY",15,view.muted)
    view.text(self,left,top-90,perf.difficulty,32,view.white)
    L.right(view.text(self,right,top-90,perf.multiplier.." FANS",17,view.muted))
    view.box(self,A.x+A.w/2,top-122,A.w-36,2,{.2,.27,.4,.8})
    self.into=nil
    P.rows={}
    for i,row in ipairs(perf.rows) do
        local g=view.group(self);self.into=g
        local y=top-148-(i-1)*ROW
        view.text(self,left,y,row.label,21,i==1 and gold or view.muted)
        L.right(view.text(self,right,y,row.value,24,view.white))
        self.into=nil;P.rows[i]=g
    end
    P.rate=view.group(self);self.into=P.rate
    local bottom=A.y-A.h/2
    view.box(self,A.x+A.w/2,bottom+128,A.w-36,2,{.2,.27,.4,.8})
    view.text(self,left,bottom+100,"TOTAL",20,view.muted)
    L.right(view.text(self,right,bottom+100,perf.total,38,view.white))
    view.text(self,left,bottom+62,"PERFORMANCE RATING",15,view.muted)
    L.fit(view.text(self,left,bottom+28,perf.rating,36,gold),A.w-36)
    self.into=nil
end
local function fans_section(self,P,m,top)
    local S=L.side
    P.fans=view.group(self);self.into=P.fans
    widgets.panel(self,S.x,top-H.fans/2,S.w,H.fans)
    view.text(self,S.x+18,top-26,"FANS EARNED",16,view.muted)
    P.amount=view.text(self,S.x+18,top-60,m.fans.text,42,self.accent)
    if m.record then widgets.chip(self,S.x+270,top-60,"NEW TIME RECORD",gold) end
    self.into=nil
end
local function challenges_section(self,P,m,top)
    local S,h=L.side,challenges_height(#m.challenges)
    P.challenges=view.group(self);self.into=P.challenges
    widgets.panel(self,S.x,top-h/2,S.w,h)
    view.text(self,S.x+18,top-24,"CHALLENGES COMPLETED",16,gold)
    if m.challenges.more>0 then L.right(view.text(self,S.x+S.w-18,top-24,"+"..m.challenges.more.." MORE",16,view.muted)) end
    for i,c in ipairs(m.challenges) do
        local y=top-56-(i-1)*28
        L.fit(view.text(self,S.x+18,y,c.name,22,view.white),S.w-220)
        L.right(view.text(self,S.x+S.w-18,y,"+"..c.fans.." FANS",20,self.accent))
    end
    self.into=nil
    return h
end
local function rewards_section(self,P,m,top)
    local S=L.side
    P.rewards=view.group(self);self.into=P.rewards
    view.text(self,S.x,top-12,"NEW REWARDS",16,gold)
    if m.rewards.more>0 then L.right(view.text(self,S.x+S.w,top-12,"+"..m.rewards.more.." MORE IN GARAGE",16,view.muted)) end
    local cw=(S.w-12)/2
    for i,reward in ipairs(m.rewards) do
        local x,cy=S.x+(i-1)*(cw+12),top-28-44
        local c=rgba(reward.color,gold)
        widgets.panel(self,x,cy,cw,88,{.07,.09,.15,.96});view.box(self,x+3,cy,6,88,c)
        reward_icon(self,reward,x+48,cy)
        L.fit(view.text(self,x+92,cy+26,reward.kicker,15,{c[1]*.5+.5,c[2]*.5+.5,c[3]*.5+.5,1}),cw-110)
        L.fit(view.text(self,x+92,cy,reward.name,25,view.white),cw-110)
        L.fit(view.text(self,x+92,cy-27,reward.hint,15,view.muted),cw-110)
    end
    self.into=nil
end
function M.build(self,m)
    local P,S={},L.side
    score_card(self,P,m)
    local y=S.top
    local function take(h) local top=y;y=y-h-S.gap;return top end
    if m.fans then fans_section(self,P,m,take(H.fans)) end
    if #m.challenges>0 then local top=take(challenges_height(#m.challenges));challenges_section(self,P,m,top) end
    if #m.rewards>0 then rewards_section(self,P,m,take(H.rewards)) end
    if m.banner.kind~="none" then
        local top=take(H.banner)
        P.banner=banner.build(self,m,{x=S.x,y=top-H.banner/2,w=S.w,h=H.banner})
    end
    return P
end
local function enter(group,k,dx,dy)
    if not group then return end
    gui.set_position(group,vmath.vector3((1-k)*(dx or 0),(1-k)*(dy or 0),0));gui.set_color(group,vmath.vector4(1,1,1,k))
end
function M.update(P,m,e,tl)
    local score=L.stage(e,tl.score,motion.outcubic)
    gui.set_color(P.left,vmath.vector4(1,1,1,score))
    for i,g in ipairs(P.rows) do
        local t0=tl.score[1]+(i-1)*.06
        enter(g,motion.seg(e,t0,t0+.25,motion.outcubic),-26,0)
    end
    enter(P.rate,L.stage(e,tl.rating,motion.outcubic),0,-14)
    enter(P.fans,L.stage(e,tl.fans,motion.outcubic),0,-14)
    if P.amount then
        -- Fans count up while the section enters, then show the exact amount.
        local n=math.floor(m.fans.amount*motion.seg(e,tl.fans[1]+.1,tl.fans[1]+.6,motion.outcubic)+.5)
        gui.set_text(P.amount,"+"..model.thousands(n))
    end
    if tl.challenges then enter(P.challenges,L.stage(e,tl.challenges,motion.outcubic),0,-14) end
    if tl.rewards then enter(P.rewards,L.stage(e,tl.rewards,motion.outcubic),0,-14) end
    banner.update(P.banner,e,tl)
end
return M
