-- Left column of the finish screen: who won the race (headline) and the player's own result with its series consequence.
local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local motion=require "game.ui.common.motion"
local M={}
local function tone_color(tone)
    if tone=="win" or tone=="podium" then return P.gold end
    if tone=="out" then return {1,.56,.37} end
    return P.cyan
end
function M.build(self,m,frame)
    local winner=m.slots[1]
    self.head={}
    self.head.name=P.display(self,60,640,winner.filled and winner.name or "NO FINISHER",40,P.white,330)
    self.head.sub=P.text(self,62,602,winner.filled and (m.winner_is_player and "YOU WON THE RACE" or "RACE WINNER") or "",22,m.winner_is_player and P.gold or P.white)
    self.head.time=P.text(self,62,576,winner.filled and winner.time or "",18,P.muted)
    local g=view.group(self);self.into=g;self.card=g
    -- The card hangs from the same top edge (y 530) and grows downward by one line for each extra thing a series standing says: the movement and the margin.
    local series_line=m.series and m.series.line
    local move=m.series and m.series.move
    local h=176+(series_line and 26 or 0)+(move and 26 or 0)
    P.panel(self,60,530-h/2,262,h)
    local you,series=m.you,m.series
    local texts={}
    if you then
        view.box(self,64,530-h/2,4,h-4,tone_color(you.tone))
        P.text(self,82,512,"YOUR RACE",18,P.cyan)
        self.card_place=P.display(self,80,474,you.status=="finished" and you.ordinal or string.upper(you.status),50,tone_color(you.tone),160)
        local line=you.line:gsub("^YOUR FINISH %d+%a%a   ","")
        P.text(self,82,430,line,18,P.white,222)
        texts={"YOUR RACE",you.status=="finished" and you.ordinal or string.upper(you.status),line}
    end
    for i,line in ipairs(m.extra or {}) do
        P.text(self,82,402-(i-1)*24,line.text,18,line.tone=="gold" and P.gold or P.cyan,232)
        texts[#texts+1]=line.text
    end
    if series then
        self.card_points=P.text(self,82,402,"+"..series.gained.." SERIES POINTS",19,P.gold,232)
        local standing="SERIES #"..series.position.." / "..series.points.." PTS"
        P.text(self,82,378,standing,18,P.cyan,222)
        texts[#texts+1]="+"..series.gained.." SERIES POINTS";texts[#texts+1]=standing
        local y=378
        if move then
            y=y-26;P.text(self,82,y,move,18,series.from>series.position and P.cyan or P.muted,232);texts[#texts+1]=move
        end
        if series_line then
            y=y-26;P.text(self,82,y,series_line,18,series.leader and series.lead>0 and P.gold or P.white,232);texts[#texts+1]=series_line
        end
        self.card_gain=series.gained
    end
    -- The rival of the race (package 12): two lines hanging below the card in the free column left of the podium, with the card's accent bar. Whatever sits
    -- under the card (the small buttons of a Quick Race) starts below them: self.side_bottom is the lowest y the card and its rival lines use.
    local bottom=530-h
    local rival=m.rival
    if rival then
        local top=bottom-8
        view.box(self,64,top-26,4,48,P.gold)
        P.text(self,82,top-14,rival.title,18,P.gold,198)
        P.text(self,82,top-40,rival.detail,18,P.muted,198)
        texts[#texts+1]=rival.title;texts[#texts+1]=rival.detail
        bottom=top-58
    end
    self.card_bottom=530-h;self.side_bottom=bottom
    self.into=nil
    return texts
end
function M.update(self,t,hide)
    hide=hide or 1
    local a=motion.seg(t,.2,.7,motion.outquad)*hide
    for _,n in pairs(self.head) do gui.set_color(n,vmath.vector4(1,1,1,a)) end
    local k=motion.seg(t,2.9,3.5,motion.outquad)*hide
    gui.set_color(self.card,vmath.vector4(1,1,1,k));gui.set_position(self.card,vmath.vector3(motion.travel(-26)*(1-k),0,0))
    if self.card_points then
        local c=motion.seg(t,3.1,4.0,motion.outcubic)
        gui.set_text(self.card_points,"+"..math.floor(self.card_gain*c+.5).." SERIES POINTS")
    end
end
return M
